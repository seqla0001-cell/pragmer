"""Authentication router."""

from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from src.api.deps import CurrentUser, DBSession
from src.api.v1.schemas import (
    LoginRequest,
    OrganizationResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    UserWithOrganizationsResponse,
)
from src.core.exceptions import AuthenticationError
from src.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from src.infrastructure.repositories import (
    OrganizationMemberRepository,
    OrganizationRepository,
    UserRepository,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    session: DBSession,
):
    """
    Register a new user with their first organization.
    
    Creates user, default organization, and membership with owner role.
    """
    user_repo = UserRepository(session)
    org_repo = OrganizationRepository(session)
    member_repo = OrganizationMemberRepository(session)
    
    # Check if email already exists
    existing = await user_repo.get_by_email(request.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create user
    user = await user_repo.create(
        id=uuid4(),
        email=request.email,
        password_hash=hash_password(request.password),
    )
    
    # Create default organization
    org = await org_repo.create(
        id=uuid4(),
        name=request.organization_name,
    )
    
    # Create membership
    await member_repo.create(
        id=uuid4(),
        user_id=user.id,
        organization_id=org.id,
        role="owner",
    )
    
    # Generate tokens
    token_data = {"sub": str(user.id)}
    
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    session: DBSession,
):
    """Authenticate user and return JWT tokens."""
    user_repo = UserRepository(session)
    
    user = await user_repo.get_by_email(request.email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    if not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )
    
    token_data = {"sub": str(user.id)}
    
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    session: DBSession,
):
    """Get new access token using refresh token."""
    try:
        payload = decode_token(request.refresh_token, expected_type="refresh")
    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    # Verify user still exists and is active
    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(user_id)
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )
    
    token_data = {"sub": str(user.id)}
    
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.get("/me", response_model=UserWithOrganizationsResponse)
async def get_current_user_info(
    current_user: CurrentUser,
    session: DBSession,
):
    """Get current user info with their organizations."""
    org_repo = OrganizationRepository(session)
    orgs = await org_repo.get_user_organizations(current_user.id)
    
    return UserWithOrganizationsResponse(
        user=UserResponse.model_validate(current_user),
        organizations=[OrganizationResponse.model_validate(org) for org in orgs],
    )
