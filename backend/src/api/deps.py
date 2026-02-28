"""FastAPI dependencies for authentication and database."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AuthenticationError
from src.core.security import decode_token
from src.infrastructure.database import get_session
from src.infrastructure.database.models import UserModel
from src.infrastructure.repositories import (
    OrganizationMemberRepository,
    OrganizationRepository,
    UserRepository,
)


async def get_db_session() -> AsyncSession:
    """Get database session dependency."""
    async for session in get_session():
        yield session


DBSession = Annotated[AsyncSession, Depends(get_db_session)]


async def get_current_user(
    session: DBSession,
    authorization: str = Header(..., alias="Authorization"),
) -> UserModel:
    """Get current authenticated user from JWT token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
        )
    
    token = authorization[7:]  # Remove "Bearer " prefix
    
    try:
        payload = decode_token(token, expected_type="access")
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(UUID(user_id))
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    
    return user


CurrentUser = Annotated[UserModel, Depends(get_current_user)]


async def get_organization_access(
    session: DBSession,
    current_user: CurrentUser,
    organization_id: UUID,
) -> UUID:
    """Verify user has access to organization and return org ID."""
    member_repo = OrganizationMemberRepository(session)
    membership = await member_repo.get_membership(current_user.id, organization_id)
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this organization",
        )
    
    return organization_id


def require_org_access(organization_id: UUID):
    """Dependency factory for organization access check."""
    async def _check(
        session: DBSession,
        current_user: CurrentUser,
    ) -> UUID:
        return await get_organization_access(session, current_user, organization_id)
    return Depends(_check)
