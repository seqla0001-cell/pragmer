"""User and organization repositories."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.infrastructure.database.models import (
    OrganizationMemberModel,
    OrganizationModel,
    UserModel,
)
from src.infrastructure.repositories.base import BaseRepository


class UserRepository(BaseRepository[UserModel]):
    """Repository for User operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, UserModel)

    async def get_by_email(self, email: str) -> UserModel | None:
        """Get user by email."""
        stmt = select(UserModel).where(UserModel.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_organizations(self, user_id: UUID) -> UserModel | None:
        """Get user with their organization memberships."""
        stmt = (
            select(UserModel)
            .where(UserModel.id == user_id)
            .options(selectinload(UserModel.memberships).selectinload(OrganizationMemberModel.organization))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class OrganizationRepository(BaseRepository[OrganizationModel]):
    """Repository for Organization operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, OrganizationModel)

    async def get_user_organizations(self, user_id: UUID) -> list[OrganizationModel]:
        """Get all organizations a user belongs to."""
        stmt = (
            select(OrganizationModel)
            .join(OrganizationMemberModel)
            .where(OrganizationMemberModel.user_id == user_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_with_members(self, org_id: UUID) -> OrganizationModel | None:
        """Get organization with its members."""
        stmt = (
            select(OrganizationModel)
            .where(OrganizationModel.id == org_id)
            .options(selectinload(OrganizationModel.members).selectinload(OrganizationMemberModel.user))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class OrganizationMemberRepository(BaseRepository[OrganizationMemberModel]):
    """Repository for OrganizationMember operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, OrganizationMemberModel)

    async def get_membership(self, user_id: UUID, org_id: UUID) -> OrganizationMemberModel | None:
        """Get specific membership."""
        stmt = select(OrganizationMemberModel).where(
            OrganizationMemberModel.user_id == user_id,
            OrganizationMemberModel.organization_id == org_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
