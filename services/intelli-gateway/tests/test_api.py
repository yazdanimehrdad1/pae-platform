"""The HTTP API end to end, in process, with fake data and a scripted Claude."""

import asyncio

import httpx
from doubles.conversation_store import InMemoryConversationStore
from doubles.fakes import ScriptedLLMClient, fixed_clock, make_settings, response, text, tool_use
from doubles.services import build_test_services

from intelli_gateway.app import create_app
from intelli_gateway.config import Settings
from intelli_gateway.schemas.agent import ChatMessage, LLMRequest, LLMResponse
from intelli_gateway.schemas.api_models.responses import (
    AskResponse,
    ConversationResponse,
    ConversationSummaryResponse,
    ErrorResponse,
    SiteResponse,
    ToolSpecResponse,
    TurnResponse,
)
from intelli_gateway.utils.exceptions import LLMUnavailableError

# Asking needs a real user (conversations are saved per user): in dev-header mode, a numeric id.
USER = {"X-User-Id": "1"}


def make_client(settings: Settings, llm: ScriptedLLMClient) -> httpx.AsyncClient:
    services = build_test_services(settings, llm=llm, clock=fixed_clock)
    app = create_app(settings, services)
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test", headers=USER
    )


class FailingLLMClient(ScriptedLLMClient):
    async def create(self, request: LLMRequest) -> LLMResponse:
        raise LLMUnavailableError(
            "Claude is busy (529); retry later",
            public_message="The AI is busy right now. Try again in a minute.",
        )


class TestReadEndpoints:
    async def test_healthz(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.get("/api/healthz")
        assert response_.json() == {"ok": True}
        assert response_.headers["X-Request-Id"]

    async def test_request_id_is_echoed(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.get("/api/healthz", headers={"X-Request-Id": "abc"})
        assert response_.headers["X-Request-Id"] == "abc"

    async def test_sites_are_filtered_by_access(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            every = await client.get("/api/v1/sites")
            limited = await client.get("/api/v1/sites", headers={"X-Site-Ids": "2"})
        assert [SiteResponse.model_validate(site).site_id for site in every.json()] == [1, 2]
        assert [site["site_id"] for site in limited.json()] == [2]

    async def test_bad_site_ids_header(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.get("/api/v1/sites", headers={"X-Site-Ids": "one"})
        assert response_.status_code == 400

    async def test_tools(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.get("/api/v1/tools")
        names = [ToolSpecResponse.model_validate(spec).name for spec in response_.json()]
        assert names == [
            "explain_point",
            "get_active_alarms",
            "get_alarm_history",
            "get_device_script",
            "get_device_status",
            "get_load_forecast",
            "get_point_history",
            "get_point_values",
            "get_pv_forecast",
            "get_site_overview",
            "list_points",
            "list_site_functions",
            "lookup_fault",
            "run_site_function",
            "search_experience_notes",
        ]

    async def test_forecast_tool_not_registered_when_forecast_disabled(self) -> None:
        settings = make_settings(
            ANTHROPIC_API_KEY="test-key", FORECAST_ENABLED="false", AUTH_DEV_HEADERS="true"
        )
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.get("/api/v1/tools")
        names = [ToolSpecResponse.model_validate(spec).name for spec in response_.json()]
        assert "get_pv_forecast" not in names


class TestAsk:
    async def test_answer_tool_calls_and_usage(self, settings: Settings) -> None:
        llm = ScriptedLLMClient(
            response(
                tool_use("t1", "get_point_values", {"point_names": ["INV2.Status"]}),
                stop_reason="tool_use",
            ),
            response(text("INV2 is derated.")),
        )
        async with make_client(settings, llm) as client:
            response_ = await client.post("/api/v1/sites/1/ask", json={"question": "INV2 state?"})
        assert response_.status_code == 200
        body = AskResponse.model_validate(response_.json())
        assert body.answer == "INV2 is derated."
        assert body.stop_reason == "end_turn"
        assert body.iterations == 2
        assert body.tool_calls[0].name == "get_point_values"
        assert body.tool_calls[0].args == {"point_names": ["INV2.Status"]}
        assert body.usage.input_tokens == 200
        assert body.conversation_id
        assert body.turn_id
        assert body.created_at == fixed_clock()

    async def test_prompt_layout_static_then_cached_site_block(self, settings: Settings) -> None:
        llm = ScriptedLLMClient(response(text("ok")))
        async with make_client(settings, llm) as client:
            await client.post("/api/v1/sites/1/ask", json={"question": "hi"})
        static, site_block = llm.requests[0].system
        assert not static.cache
        assert site_block.cache
        # The answer format is part of the static (cache-stable) prompt.
        assert "At most 150 words" in static.text
        assert "Based on:" in static.text
        assert "Sunfield" in site_block.text
        assert "INV2 derating on warm days" in site_block.text
        # The current time goes in the user turn, never in the cached system prompt.
        assert "2026-06-15T12:00:00" not in static.text + site_block.text
        first_user_block = llm.requests[0].messages[0]["content"][0]
        assert "2026-06-15T12:00:00" in str(first_user_block["text"])

    async def test_conversation_continues(self, settings: Settings) -> None:
        llm = ScriptedLLMClient(response(text("first")), response(text("second")))
        async with make_client(settings, llm) as client:
            first = (await client.post("/api/v1/sites/1/ask", json={"question": "a"})).json()
            await client.post(
                "/api/v1/sites/1/ask",
                json={"question": "b", "conversation_id": first["conversation_id"]},
            )
        roles = [message["role"] for message in llm.requests[1].messages]
        assert roles == ["user", "assistant", "user"]

    async def test_conversation_of_another_user_is_not_found(self, settings: Settings) -> None:
        llm = ScriptedLLMClient(response(text("first")))
        async with make_client(settings, llm) as client:
            first = (await client.post("/api/v1/sites/1/ask", json={"question": "a"})).json()
            response_ = await client.post(
                "/api/v1/sites/1/ask",
                json={"question": "b", "conversation_id": first["conversation_id"]},
                headers={"X-User-Id": "2"},
            )
        assert response_.status_code == 404

    async def test_conversation_of_another_site_is_not_found(self, settings: Settings) -> None:
        llm = ScriptedLLMClient(response(text("first")))
        async with make_client(settings, llm) as client:
            first = (await client.post("/api/v1/sites/1/ask", json={"question": "a"})).json()
            response_ = await client.post(
                "/api/v1/sites/2/ask",
                json={"question": "b", "conversation_id": first["conversation_id"]},
            )
        assert response_.status_code == 404

    async def test_unknown_site(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.post("/api/v1/sites/99/ask", json={"question": "a"})
        assert response_.status_code == 404

    async def test_asking_needs_a_real_user(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            client.headers.pop("X-User-Id")
            response_ = await client.post("/api/v1/sites/1/ask", json={"question": "a"})
        assert response_.status_code == 401

    async def test_an_engineer_may_ask(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient(response(text("ok")))) as client:
            response_ = await client.post(
                "/api/v1/sites/1/ask", json={"question": "a"}, headers={"X-Roles": "engineer"}
            )
        assert response_.status_code == 200

    async def test_site_outside_users_access(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.post(
                "/api/v1/sites/1/ask", json={"question": "a"}, headers={"X-Site-Ids": "2"}
            )
        assert response_.status_code == 403

    async def test_empty_question_is_rejected(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            response_ = await client.post("/api/v1/sites/1/ask", json={"question": ""})
        assert response_.status_code == 422

    async def test_claude_unavailable(self, settings: Settings) -> None:
        async with make_client(settings, FailingLLMClient()) as client:
            response_ = await client.post("/api/v1/sites/1/ask", json={"question": "a"})
        assert response_.status_code == 503
        body = ErrorResponse.model_validate(response_.json())
        assert body.detail == "The AI is busy right now. Try again in a minute."
        assert body.request_id == response_.headers["X-Request-Id"]


class GatedLLMClient(ScriptedLLMClient):
    """Answers only once `release` is set, so a test can ask again while an ask is running."""

    def __init__(self) -> None:
        super().__init__(response(text("first")), response(text("third")))
        self.called = asyncio.Event()
        self.release = asyncio.Event()

    async def create(self, request: LLMRequest) -> LLMResponse:
        self.called.set()
        await self.release.wait()
        return await super().create(request)


class TestAskLimits:
    """Per user: at most ASK_QUOTA_PER_HOUR asks in any rolling hour and one running at a time
    (429 + Retry-After); only an ask that reaches Claude counts."""

    async def test_over_the_hourly_quota(self) -> None:
        settings = make_settings(AUTH_DEV_HEADERS="true", ASK_QUOTA_PER_HOUR="2")
        llm = ScriptedLLMClient(response(text("a")), response(text("b")), response(text("c")))
        async with make_client(settings, llm) as client:
            for _ in range(2):
                ok = await client.post("/api/v1/sites/1/ask", json={"question": "a"})
                assert ok.status_code == 200
            refused = await client.post("/api/v1/sites/1/ask", json={"question": "a"})
            other_user = await client.post(
                "/api/v1/sites/1/ask", json={"question": "a"}, headers={"X-User-Id": "2"}
            )
        assert refused.status_code == 429
        # Both asks were at the (fixed) same moment: a slot frees in an hour.
        assert refused.headers["Retry-After"] == "3600"
        assert "2 questions in the last hour" in refused.json()["detail"]
        # Another user has their own quota.
        assert other_user.status_code == 200
        assert len(llm.requests) == 3

    async def test_one_ask_at_a_time(self, settings: Settings) -> None:
        llm = GatedLLMClient()
        async with make_client(settings, llm) as client:
            first = asyncio.create_task(
                client.post("/api/v1/sites/1/ask", json={"question": "first"})
            )
            await llm.called.wait()
            busy = await client.post("/api/v1/sites/2/ask", json={"question": "second"})
            llm.release.set()
            assert (await first).status_code == 200
            third = await client.post("/api/v1/sites/1/ask", json={"question": "third"})
        assert busy.status_code == 429
        assert "still being answered" in busy.json()["detail"]
        assert int(busy.headers["Retry-After"]) > 0
        assert third.status_code == 200

    async def test_refused_asks_are_not_counted(self) -> None:
        settings = make_settings(AUTH_DEV_HEADERS="true", ASK_QUOTA_PER_HOUR="1")
        async with make_client(settings, ScriptedLLMClient(response(text("ok")))) as client:
            missing = await client.post("/api/v1/sites/99/ask", json={"question": "a"})
            forbidden = await client.post(
                "/api/v1/sites/1/ask", json={"question": "a"}, headers={"X-Site-Ids": "2"}
            )
            ok = await client.post("/api/v1/sites/1/ask", json={"question": "a"})
        assert [missing.status_code, forbidden.status_code, ok.status_code] == [404, 403, 200]

    async def test_a_failed_ask_counts_and_frees_its_lease(self) -> None:
        settings = make_settings(AUTH_DEV_HEADERS="true", ASK_QUOTA_PER_HOUR="2")
        async with make_client(settings, FailingLLMClient()) as client:
            statuses = [
                (await client.post("/api/v1/sites/1/ask", json={"question": "a"})).status_code
                for _ in range(3)
            ]
        # Not "busy" after a failure (the lease was freed); the failures used the quota.
        assert statuses == [503, 503, 429]


class TestConversations:
    """Saved conversations: a user sees only their own, for sites they can access; every answer
    keeps what the AI read (tools and arguments), its tokens and the user's feedback."""

    async def ask_twice(self, client: httpx.AsyncClient) -> AskResponse:
        first = AskResponse.model_validate(
            (
                await client.post("/api/v1/sites/1/ask", json={"question": "  INV2   state?  "})
            ).json()
        )
        await client.post(
            "/api/v1/sites/1/ask",
            json={"question": "and INV1?", "conversation_id": first.conversation_id},
        )
        return first

    def llm(self) -> ScriptedLLMClient:
        return ScriptedLLMClient(
            response(
                tool_use("t1", "get_point_values", {"point_names": ["INV2.Status"]}),
                stop_reason="tool_use",
            ),
            response(text("INV2 is derated.")),
            response(text("INV1 is fine.")),
        )

    async def test_list_and_open_a_conversation(self, settings: Settings) -> None:
        async with make_client(settings, self.llm()) as client:
            first = await self.ask_twice(client)
            listed = (await client.get("/api/v1/conversations")).json()
            for_site_2 = (await client.get("/api/v1/conversations?site_id=2")).json()
            opened = await client.get(f"/api/v1/conversations/{first.conversation_id}")
        summaries = [ConversationSummaryResponse.model_validate(item) for item in listed]
        assert [(s.conversation_id, s.site_id, s.title, s.turns) for s in summaries] == [
            (first.conversation_id, 1, "INV2 state?", 2)
        ]
        assert for_site_2 == []
        assert opened.status_code == 200
        conversation = ConversationResponse.model_validate(opened.json())
        assert [turn.question for turn in conversation.turns] == ["  INV2   state?  ", "and INV1?"]
        assert [turn.answer for turn in conversation.turns] == ["INV2 is derated.", "INV1 is fine."]
        first_turn = conversation.turns[0]
        assert first_turn.turn_id == first.turn_id
        # What the AI read is kept (tools and arguments), with the tokens it used.
        assert [(call.name, call.args) for call in first_turn.tool_calls] == [
            ("get_point_values", {"point_names": ["INV2.Status"]})
        ]
        assert first_turn.usage.input_tokens == 200
        # The site's local time when asked (Europe/Berlin: UTC+2 in June).
        assert first_turn.site_local_time == "2026-06-15T14:00:00+02:00"
        assert first_turn.feedback is None

    async def test_feedback_on_an_answer(self, settings: Settings) -> None:
        async with make_client(settings, self.llm()) as client:
            first = await self.ask_twice(client)
            url = f"/api/v1/conversations/{first.conversation_id}/turns/{first.turn_id}/feedback"
            rated = await client.put(url, json={"rating": "down", "comment": "wrong inverter"})
            cleared = await client.put(url, json={"rating": None, "comment": "ignored"})
            missing = await client.put(
                f"/api/v1/conversations/{first.conversation_id}/turns/999/feedback",
                json={"rating": "up"},
            )
            bad = await client.put(url, json={"rating": "meh"})
        turn = TurnResponse.model_validate(rated.json())
        assert (turn.feedback, turn.feedback_comment, turn.feedback_at) == (
            "down",
            "wrong inverter",
            fixed_clock(),
        )
        cleared_turn = TurnResponse.model_validate(cleared.json())
        assert (cleared_turn.feedback, cleared_turn.feedback_comment) == (None, None)
        assert (missing.status_code, bad.status_code) == (404, 422)

    async def test_rename_a_conversation(self, settings: Settings) -> None:
        async with make_client(settings, self.llm()) as client:
            first = await self.ask_twice(client)
            url = f"/api/v1/conversations/{first.conversation_id}"
            renamed = await client.patch(url, json={"title": "  Inverter   2 derate "})
            blank = await client.patch(url, json={"title": "   "})
            listed = (await client.get("/api/v1/conversations")).json()
            missing = await client.patch("/api/v1/conversations/nope", json={"title": "x"})
        summary = ConversationSummaryResponse.model_validate(renamed.json())
        assert (summary.title, summary.turns) == ("Inverter 2 derate", 2)
        assert [item["title"] for item in listed] == ["Inverter 2 derate"]
        assert (blank.status_code, missing.status_code) == (422, 404)

    async def test_delete_a_conversation_for_good(self, settings: Settings) -> None:
        async with make_client(settings, self.llm()) as client:
            first = await self.ask_twice(client)
            url = f"/api/v1/conversations/{first.conversation_id}"
            deleted = await client.delete(url)
            opened = await client.get(url)
            listed = (await client.get("/api/v1/conversations")).json()
            again = await client.delete(url)
        assert (deleted.status_code, deleted.content) == (204, b"")
        assert (opened.status_code, listed, again.status_code) == (404, [], 404)

    async def test_another_users_conversation_is_not_found(self, settings: Settings) -> None:
        async with make_client(settings, self.llm()) as client:
            first = await self.ask_twice(client)
            other = {"X-User-Id": "2"}
            listed = (await client.get("/api/v1/conversations", headers=other)).json()
            opened = await client.get(
                f"/api/v1/conversations/{first.conversation_id}", headers=other
            )
            rated = await client.put(
                f"/api/v1/conversations/{first.conversation_id}/turns/{first.turn_id}/feedback",
                json={"rating": "up"},
                headers=other,
            )
            renamed = await client.patch(
                f"/api/v1/conversations/{first.conversation_id}",
                json={"title": "mine now"},
                headers=other,
            )
            deleted = await client.delete(
                f"/api/v1/conversations/{first.conversation_id}", headers=other
            )
            still_there = await client.get(f"/api/v1/conversations/{first.conversation_id}")
        assert listed == []
        assert (opened.status_code, rated.status_code) == (404, 404)
        assert (renamed.status_code, deleted.status_code) == (404, 404)
        assert ConversationResponse.model_validate(still_there.json()).title == "INV2 state?"

    async def test_conversations_of_sites_out_of_reach_are_hidden(self, settings: Settings) -> None:
        async with make_client(settings, self.llm()) as client:
            first = await self.ask_twice(client)
            only_site_2 = {"X-Site-Ids": "2"}
            listed = (await client.get("/api/v1/conversations", headers=only_site_2)).json()
            opened = await client.get(
                f"/api/v1/conversations/{first.conversation_id}", headers=only_site_2
            )
        assert listed == []
        assert opened.status_code == 404

    async def test_conversations_need_a_real_user(self, settings: Settings) -> None:
        async with make_client(settings, ScriptedLLMClient()) as client:
            client.headers.pop("X-User-Id")
            response_ = await client.get("/api/v1/conversations")
        assert response_.status_code == 401


class TestHistoryCap:
    """Claude sees only the last AGENT_HISTORY_MAX_TURNS questions of a conversation; the whole
    history stays saved."""

    async def test_older_questions_are_saved_but_not_sent(self, settings: Settings) -> None:
        capped = settings.model_copy(update={"agent_history_max_turns": 1})
        store = InMemoryConversationStore()
        llm = ScriptedLLMClient(response(text("a1")), response(text("a2")), response(text("a3")))
        services = build_test_services(capped, llm=llm, clock=fixed_clock, conversation_store=store)
        transport = httpx.ASGITransport(app=create_app(capped, services))
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test", headers=USER
        ) as client:
            first = AskResponse.model_validate(
                (await client.post("/api/v1/sites/1/ask", json={"question": "q1"})).json()
            )
            for question in ("q2", "q3"):
                answered = await client.post(
                    "/api/v1/sites/1/ask",
                    json={"question": question, "conversation_id": first.conversation_id},
                )
                assert answered.status_code == 200

        def texts(messages: list[ChatMessage]) -> list[str]:
            return [
                str(block["text"]).rsplit("\n\n", 1)[-1]  # drop the time lines of a question
                for message in messages
                for block in message["content"]
            ]

        # The third ask sent the second question and answer, then the new question.
        assert texts(llm.requests[2].messages) == ["q2", "a2", "q3"]
        saved = await store.get(first.conversation_id)
        assert saved is not None
        assert texts(saved.messages) == ["q1", "a1", "q2", "a2", "q3", "a3"]
