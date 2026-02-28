"""SQLAlchemy database models - Infrastructure layer."""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class UserModel(Base):
    """User database model."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    memberships: Mapped[list["OrganizationMemberModel"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class OrganizationModel(Base):
    """Organization database model."""

    __tablename__ = "organizations"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    members: Mapped[list["OrganizationMemberModel"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    connections: Mapped[list["MarketplaceConnectionModel"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    products: Mapped[list["ProductModel"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )


class OrganizationMemberModel(Base):
    """Organization membership model."""

    __tablename__ = "organization_members"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="viewer")

    # Relationships
    user: Mapped["UserModel"] = relationship(back_populates="memberships")
    organization: Mapped["OrganizationModel"] = relationship(back_populates="members")

    __table_args__ = (
        Index("idx_org_member_user_org", "user_id", "organization_id", unique=True),
    )


class MarketplaceConnectionModel(Base):
    """Marketplace API connection model."""

    __tablename__ = "marketplace_connections"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    marketplace: Mapped[str] = mapped_column(String(50), nullable=False)  # wildberries, ozon, etc.
    api_key_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    external_account_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    organization: Mapped["OrganizationModel"] = relationship(back_populates="connections")
    products: Mapped[list["ProductModel"]] = relationship(back_populates="connection")
    sync_logs: Mapped[list["SyncLogModel"]] = relationship(
        back_populates="connection", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("idx_connection_org_marketplace", "organization_id", "marketplace"),)


class ProductModel(Base):
    """Product database model."""

    __tablename__ = "products"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("marketplace_connections.id", ondelete="CASCADE"), nullable=False
    )
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)  # SKU/nmID
    barcode: Mapped[str | None] = mapped_column(String(100), nullable=True)
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    current_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    raw_data: Mapped[dict] = mapped_column(JSONB, default=dict)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    organization: Mapped["OrganizationModel"] = relationship(back_populates="products")
    connection: Mapped["MarketplaceConnectionModel"] = relationship(back_populates="products")
    costs: Mapped[list["ProductCostModel"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    sales: Mapped[list["SaleModel"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_product_org", "organization_id"),
        Index("idx_product_external", "connection_id", "external_id", unique=True),
    )


class ProductCostModel(Base):
    """Product cost structure model (COGS)."""

    __tablename__ = "product_costs"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    cogs: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    additional_costs: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Relationships
    product: Mapped["ProductModel"] = relationship(back_populates="costs")

    __table_args__ = (Index("idx_cost_product_dates", "product_id", "effective_from"),)


class SaleModel(Base):
    """Sale transaction model."""

    __tablename__ = "sales"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    external_order_id: Mapped[str] = mapped_column(String(255), nullable=False)
    sale_date: Mapped[date] = mapped_column(Date, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sale_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    commission: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    logistics_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    storage_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    is_return: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_data: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Relationships
    product: Mapped["ProductModel"] = relationship(back_populates="sales")

    __table_args__ = (
        Index("idx_sale_product_date", "product_id", "sale_date"),
        Index("idx_sale_external_order", "external_order_id"),
    )


class SyncLogModel(Base):
    """Sync job log model."""

    __tablename__ = "sync_logs"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("marketplace_connections.id", ondelete="CASCADE"), nullable=False
    )
    sync_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    connection: Mapped["MarketplaceConnectionModel"] = relationship(back_populates="sync_logs")

    __table_args__ = (Index("idx_sync_log_connection", "connection_id", "started_at"),)
