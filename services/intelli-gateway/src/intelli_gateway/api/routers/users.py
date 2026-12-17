"""Account management for super admins: list users, add one, change a role or name, disable, set
which sites it works on, reset a password or a lost second factor. There is no self-signup; the
first super admin of an environment comes from its secret (BOOTSTRAP_ADMIN_PASSWORD), and adds
everyone else here."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response, status

from intelli_gateway.api.dependencies import (
    get_auth_service,
    get_client_ip,
    require_super_admin,
)
from intelli_gateway.auth.service import AuthService
from intelli_gateway.schemas.api_models.requests import (
    PasswordResetRequest,
    SiteAccessRequest,
    UserCreateRequest,
    UserUpdateRequest,
)
from intelli_gateway.schemas.api_models.responses import ErrorResponse, UserResponse
from intelli_gateway.schemas.users import User

Responses = dict[int | str, dict[str, Any]]
router = APIRouter(
    prefix="/v1/users",
    tags=["users"],
    responses={
        401: {"model": ErrorResponse, "description": "Not logged in"},
        403: {"model": ErrorResponse, "description": "Not a super admin"},
    },
)
NOT_FOUND: Responses = {404: {"model": ErrorResponse, "description": "No such user"}}
Admin = Annotated[User, Depends(require_super_admin)]
Auth = Annotated[AuthService, Depends(get_auth_service)]
ClientIp = Annotated[str, Depends(get_client_ip)]


def _response(user: User) -> UserResponse:
    values = user.model_dump(include=set(UserResponse.model_fields))
    return UserResponse.model_validate(values | {"all_sites": user.sees_all_sites()})


@router.get("", response_model=list[UserResponse], summary="Every account, by email")
async def list_users(admin: Admin, auth: Auth) -> list[UserResponse]:
    del admin
    return [_response(user) for user in await auth.list_users()]


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "The email is taken"}},
    summary="Add an account",
)
async def create_user(
    body: UserCreateRequest, admin: Admin, auth: Auth, client_ip: ClientIp
) -> UserResponse:
    return _response(
        await auth.create_user(
            body.email,
            body.display_name,
            body.role,
            body.password,
            all_sites=body.all_sites,
            site_ids=body.site_ids,
            actor_id=admin.id,
            client_ip=client_ip,
        )
    )


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    responses={
        **NOT_FOUND,
        422: {"model": ErrorResponse, "description": "e.g. demoting or disabling yourself"},
    },
    summary="Change an account's name, role, or disabled state",
)
async def update_user(
    user_id: int, body: UserUpdateRequest, admin: Admin, auth: Auth, client_ip: ClientIp
) -> UserResponse:
    return _response(
        await auth.update_user(
            admin,
            user_id,
            display_name=body.display_name,
            role=body.role,
            disabled=body.disabled,
            client_ip=client_ip,
        )
    )


@router.put(
    "/{user_id}/sites",
    response_model=UserResponse,
    responses=NOT_FOUND,
    summary="Set which sites an account works on (every site, or a list)",
)
async def set_site_access(
    user_id: int, body: SiteAccessRequest, admin: Admin, auth: Auth, client_ip: ClientIp
) -> UserResponse:
    return _response(
        await auth.set_site_access(
            admin, user_id, all_sites=body.all_sites, site_ids=body.site_ids, client_ip=client_ip
        )
    )


@router.delete(
    "/{user_id}/mfa",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=NOT_FOUND,
    summary="Reset an account's two-factor sign-in (a lost phone); ends its sessions",
)
async def reset_mfa(user_id: int, admin: Admin, auth: Auth, client_ip: ClientIp) -> Response:
    await auth.reset_totp(admin, user_id, client_ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/{user_id}/password",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=NOT_FOUND,
    summary="Set an account's password (ends its sessions)",
)
async def reset_password(
    user_id: int, body: PasswordResetRequest, admin: Admin, auth: Auth, client_ip: ClientIp
) -> Response:
    await auth.reset_password(user_id, body.password, actor_id=admin.id, client_ip=client_ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
