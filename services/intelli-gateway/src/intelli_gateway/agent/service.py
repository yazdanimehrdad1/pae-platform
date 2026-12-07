"""What the API routes call: ask a question about a site, the user's saved conversations (open,
rename, delete) and their feedback, list sites, list tools.

Conversations belong to a real user (the users table) and one site. A user only ever sees their
own conversations, and only for the sites they can access; anything else looks missing (404).
A conversation is kept until its user deletes it (for good: its turns go with it).

Asking is limited per user (`AskLimiter`, shared by every instance): at most
`AskLimits.quota_per_hour` asks in any rolling hour and one running at a time; over it, a
RateLimitedError (429). Only an ask that gets as far as Claude counts: a refused one (no access,
missing site or conversation, over the limit) doesn't."""

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from intelli_gateway.agent.loop import AgentLoop, recent_history_start
from intelli_gateway.interfaces.ask_limiter import AskLimiter
from intelli_gateway.interfaces.conversation_store import ConversationStore
from intelli_gateway.interfaces.site_data import SiteDataConnector
from intelli_gateway.interfaces.tool_provider import ToolProvider
from intelli_gateway.knowledge.loader import KnowledgeLoader
from intelli_gateway.prompts.system import (
    ANSWER_FORMAT,
    STATIC_INSTRUCTIONS,
    render_site_block,
    render_user_turn,
)
from intelli_gateway.schemas.agent import AgentResult, Conversation, SystemBlock
from intelli_gateway.schemas.ask_limits import AskAdmission, AskLimits, retry_after_seconds
from intelli_gateway.schemas.context import RequestContext
from intelli_gateway.schemas.conversations import (
    ConversationSummary,
    Feedback,
    NewTurn,
    StoredToolCall,
    Turn,
)
from intelli_gateway.schemas.site_data import Site
from intelli_gateway.schemas.tools import ToolSpec
from intelli_gateway.utils.exceptions import (
    ForbiddenError,
    NotFoundError,
    RateLimitedError,
    UnauthorizedError,
)

TITLE_CHARS = 80


@dataclass(frozen=True)
class AskResult:
    conversation_id: str
    turn: Turn
    result: AgentResult


@dataclass(frozen=True)
class ConversationView:
    conversation: Conversation
    turns: list[Turn]


def user_id_of(ctx: RequestContext) -> int:
    """The asking user's id in the users table. Conversations are kept per user, so asking needs
    a real user (a session, or a numeric X-User-Id in dev-header mode)."""
    if not ctx.user_id.isdigit():
        raise UnauthorizedError("log in to ask the AI: conversations are saved per user")
    return int(ctx.user_id)


def title_of(question: str) -> str:
    words = " ".join(question.split())
    return words if len(words) <= TITLE_CHARS else words[: TITLE_CHARS - 1].rstrip() + "…"


def refusal_error(admission: AskAdmission, limits: AskLimits, now: datetime) -> RateLimitedError:
    retry_after_s = retry_after_seconds(admission, now)
    if admission.refusal == "busy":
        return RateLimitedError(
            "your previous question is still being answered: wait for its answer, then ask again",
            retry_after_s,
        )
    minutes = max(1, -(-(retry_after_s or 60) // 60))
    return RateLimitedError(
        f"you have asked {limits.quota_per_hour} questions in the last hour, the most allowed: "
        f"ask again in about {minutes} min",
        retry_after_s,
    )


def site_local_time(now: datetime, timezone: str) -> str:
    """`now` at the site, ISO 8601 with its offset (UTC if the zone is unknown)."""
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        zone = UTC
    return now.astimezone(zone).isoformat(timespec="seconds")


class GatewayService:
    def __init__(
        self,
        site_data: SiteDataConnector,
        knowledge: KnowledgeLoader,
        conversations: ConversationStore,
        tools: ToolProvider,
        loop: AgentLoop,
        ask_limiter: AskLimiter,
        ask_limits: AskLimits,
        history_max_turns: int,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._history_max_turns = history_max_turns
        self._site_data = site_data
        self._knowledge = knowledge
        self._conversations = conversations
        self._tools = tools
        self._loop = loop
        self._ask_limiter = ask_limiter
        self._ask_limits = ask_limits
        self._clock = clock

    async def list_sites(self, ctx: RequestContext) -> list[Site]:
        return [
            site for site in await self._site_data.list_sites() if ctx.can_access_site(site.site_id)
        ]

    async def list_tools(self) -> list[ToolSpec]:
        return await self._tools.list_tools()

    async def ask(
        self, ctx: RequestContext, site_id: int, question: str, conversation_id: str | None
    ) -> AskResult:
        user_id = user_id_of(ctx)
        if not ctx.can_access_site(site_id):
            raise ForbiddenError("no access to this site")
        site = await self._site_data.get_site(site_id)
        if site is None:
            raise NotFoundError("site not found")
        site_ctx = ctx.for_site(site_id)
        now = self._clock()

        if conversation_id is None:
            conversation = Conversation(
                conversation_id=str(uuid.uuid4()),
                user_id=user_id,
                site_id=site_id,
                title=title_of(question),
                created_at=now,
                updated_at=now,
            )
        else:
            found = await self._conversations.get(conversation_id)
            # Another user's or another site's conversation looks the same as a missing one.
            if found is None or found.user_id != user_id or found.site_id != site_id:
                raise NotFoundError("conversation not found")
            conversation = found

        admission = await self._ask_limiter.start(user_id, site_id, now, self._ask_limits)
        if not admission.allowed or admission.lease_token is None:
            raise refusal_error(admission, self._ask_limits, now)
        try:
            return await self._answer(site_ctx, site, conversation, question, now)
        finally:
            await self._ask_limiter.finish(user_id, admission.lease_token)

    async def _answer(
        self,
        site_ctx: RequestContext,
        site: Site,
        conversation: Conversation,
        question: str,
        now: datetime,
    ) -> AskResult:
        knowledge = await self._knowledge.load(site.site_id)
        system = [
            SystemBlock(STATIC_INSTRUCTIONS + "\n" + ANSWER_FORMAT),
            SystemBlock(render_site_block(site, knowledge.text), cache=True),
        ]
        started = time.perf_counter()
        # Claude sees only the last questions; the older history stays saved, untouched.
        history_start = recent_history_start(conversation.messages, self._history_max_turns)
        result = await self._loop.run(
            site_ctx,
            system,
            conversation.messages[history_start:],
            render_user_turn(question, now, site.timezone),
        )
        duration_ms = (time.perf_counter() - started) * 1000
        conversation.messages = conversation.messages[:history_start] + result.messages
        conversation.updated_at = now
        turn = await self._conversations.save(
            conversation,
            NewTurn(
                question=question,
                answer=result.answer,
                model=result.model,
                stop_reason=result.stop_reason,
                iterations=result.iterations,
                tool_calls=[
                    StoredToolCall(
                        name=call.name,
                        args=call.args,
                        summary=call.summary,
                        duration_ms=call.duration_ms,
                        is_error=call.is_error,
                    )
                    for call in result.tool_calls
                ],
                input_tokens=result.usage.input_tokens,
                output_tokens=result.usage.output_tokens,
                cache_read_input_tokens=result.usage.cache_read_input_tokens,
                cache_creation_input_tokens=result.usage.cache_creation_input_tokens,
                duration_ms=round(duration_ms, 1),
                created_at=now,
                site_local_time=site_local_time(now, site.timezone),
            ),
        )
        return AskResult(conversation_id=conversation.conversation_id, turn=turn, result=result)

    async def list_conversations(
        self, ctx: RequestContext, site_id: int | None
    ) -> list[ConversationSummary]:
        """The user's conversations, newest first, only for sites they can access."""
        user_id = user_id_of(ctx)
        return [
            summary
            for summary in await self._conversations.list_for_user(user_id, site_id)
            if ctx.can_access_site(summary.site_id)
        ]

    async def get_conversation(self, ctx: RequestContext, conversation_id: str) -> ConversationView:
        conversation = await self._own_conversation(ctx, conversation_id)
        return ConversationView(conversation, await self._conversations.turns(conversation_id))

    async def set_feedback(
        self,
        ctx: RequestContext,
        conversation_id: str,
        turn_id: int,
        feedback: Feedback | None,
        comment: str | None,
    ) -> Turn:
        await self._own_conversation(ctx, conversation_id)
        turn = await self._conversations.set_feedback(
            conversation_id, turn_id, feedback, comment, self._clock()
        )
        if turn is None:
            raise NotFoundError("answer not found")
        return turn

    async def rename_conversation(
        self, ctx: RequestContext, conversation_id: str, title: str
    ) -> ConversationSummary:
        await self._own_conversation(ctx, conversation_id)
        renamed = await self._conversations.rename(conversation_id, " ".join(title.split()))
        if renamed is None:  # deleted meanwhile
            raise NotFoundError("conversation not found")
        return renamed

    async def delete_conversation(self, ctx: RequestContext, conversation_id: str) -> None:
        """Deletes one of the user's conversations for good, with every question and answer."""
        await self._own_conversation(ctx, conversation_id)
        if not await self._conversations.delete(conversation_id):
            raise NotFoundError("conversation not found")

    async def _own_conversation(self, ctx: RequestContext, conversation_id: str) -> Conversation:
        user_id = user_id_of(ctx)
        conversation = await self._conversations.get(conversation_id)
        if (
            conversation is None
            or conversation.user_id != user_id
            or not ctx.can_access_site(conversation.site_id)
        ):
            raise NotFoundError("conversation not found")
        return conversation
