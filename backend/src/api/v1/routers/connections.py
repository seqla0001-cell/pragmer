"""Marketplace connections router."""

from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Path, status

from src.api.deps import CurrentUser, DBSession
from src.api.v1.schemas import (
    ConnectionCreateRequest,
    ConnectionListResponse,
    ConnectionResponse,
    ConnectionUpdateRequest,
    SyncStatusResponse,
)
from src.core.exceptions import ConnectorError
from src.core.security import decrypt_api_key, encrypt_api_key
from src.infrastructure.connectors import ConnectorRegistry
from src.infrastructure.repositories import (
    ConnectionRepository,
    OrganizationMemberRepository,
    ProductRepository,
)

router = APIRouter(prefix="/organizations/{org_id}/connections", tags=["connections"])


async def _verify_org_access(
    session: DBSession,
    current_user: CurrentUser,
    org_id: UUID,
) -> None:
    """Verify user has access to organization."""
    member_repo = OrganizationMemberRepository(session)
    membership = await member_repo.get_membership(current_user.id, org_id)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this organization",
        )


@router.get("", response_model=ConnectionListResponse)
async def list_connections(
    org_id: UUID,
    current_user: CurrentUser,
    session: DBSession,
):
    """List all marketplace connections for an organization."""
    await _verify_org_access(session, current_user, org_id)
    
    conn_repo = ConnectionRepository(session)
    product_repo = ProductRepository(session)
    
    connections = await conn_repo.get_by_organization(org_id)
    
    items = []
    for conn in connections:
        products_count = await product_repo.count_by_organization(org_id)
        items.append(
            ConnectionResponse(
                id=conn.id,
                marketplace=conn.marketplace,
                external_account_id=conn.external_account_id,
                status=conn.status,
                last_sync_at=conn.last_sync_at,
                created_at=conn.created_at,
                products_count=products_count,
            )
        )
    
    return ConnectionListResponse(items=items)


@router.post("", response_model=ConnectionResponse, status_code=status.HTTP_201_CREATED)
async def create_connection(
    org_id: UUID,
    request: ConnectionCreateRequest,
    current_user: CurrentUser,
    session: DBSession,
):
    """
    Create new marketplace connection.
    
    Validates API key before saving. Triggers initial sync job.
    """
    await _verify_org_access(session, current_user, org_id)
    
    # Validate API key with marketplace
    try:
        connector = ConnectorRegistry.get_connector(request.marketplace, request.api_key)
        is_valid = await connector.validate_credentials()
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid API key",
            )
        
        account_info = await connector.get_account_info()
    except ConnectorError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to validate API key: {e.message}",
        )
    finally:
        await connector.close()
    
    # Create connection
    conn_repo = ConnectionRepository(session)
    connection = await conn_repo.create(
        id=uuid4(),
        organization_id=org_id,
        marketplace=request.marketplace.value,
        api_key_encrypted=encrypt_api_key(request.api_key),
        external_account_id=str(account_info.get("id", "")),
        status="active",
    )
    
    # TODO: Trigger initial sync job via Celery
    # sync_products.delay(str(connection.id))
    
    return ConnectionResponse(
        id=connection.id,
        marketplace=connection.marketplace,
        external_account_id=connection.external_account_id,
        status=connection.status,
        last_sync_at=connection.last_sync_at,
        created_at=connection.created_at,
        products_count=0,
    )


@router.delete("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connection(
    org_id: UUID,
    connection_id: UUID,
    current_user: CurrentUser,
    session: DBSession,
):
    """Delete marketplace connection and all associated data."""
    await _verify_org_access(session, current_user, org_id)
    
    conn_repo = ConnectionRepository(session)
    connection = await conn_repo.get_by_id(connection_id)
    
    if not connection or connection.organization_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found",
        )
    
    await conn_repo.delete(connection_id)


@router.post("/{connection_id}/sync", response_model=SyncStatusResponse)
async def trigger_sync(
    org_id: UUID,
    connection_id: UUID,
    current_user: CurrentUser,
    session: DBSession,
):
    """Manually trigger data synchronization for a connection."""
    await _verify_org_access(session, current_user, org_id)
    
    conn_repo = ConnectionRepository(session)
    connection = await conn_repo.get_by_id(connection_id)
    
    if not connection or connection.organization_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found",
        )
    
    if connection.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Connection is not active",
        )
    
    # TODO: Trigger sync job via Celery
    # task = sync_products.delay(str(connection.id))
    
    return SyncStatusResponse(
        connection_id=connection_id,
        status="pending",
        started_at=datetime.utcnow(),
        finished_at=None,
        error_message=None,
    )
