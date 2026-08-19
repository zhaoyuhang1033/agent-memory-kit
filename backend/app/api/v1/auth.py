from fastapi import APIRouter, status

from app.api.dependencies import AuthServiceDependency, CurrentUser
from app.schemas.auth import AccessTokenResponse, UserLogin, UserRegister
from app.schemas.user import UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(data: UserRegister, auth_service: AuthServiceDependency) -> UserResponse:
    user = await auth_service.register(data)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=AccessTokenResponse)
async def login(data: UserLogin, auth_service: AuthServiceDependency) -> AccessTokenResponse:
    return await auth_service.login(str(data.email), data.password)


@router.get("/me", response_model=UserResponse)
async def current_user(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)
