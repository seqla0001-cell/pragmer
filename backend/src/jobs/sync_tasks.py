"""Sync tasks for marketplace data synchronization."""

import asyncio
from datetime import date, datetime, timedelta
from uuid import UUID

from src.core.security import decrypt_api_key
from src.domain.enums import Marketplace
from src.infrastructure.connectors import ConnectorRegistry
from src.infrastructure.database import get_session_context
from src.infrastructure.repositories import ConnectionRepository, ProductRepository
from src.jobs.celery_app import celery_app


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3)
def sync_products(self, connection_id: str):
    """
    Sync products from marketplace.
    
    Fetches all products and upserts into database.
    """
    return run_async(_sync_products_async(self, connection_id))


async def _sync_products_async(task, connection_id: str):
    """Async implementation of product sync."""
    async with get_session_context() as session:
        conn_repo = ConnectionRepository(session)
        product_repo = ProductRepository(session)
        
        connection = await conn_repo.get_by_id(UUID(connection_id))
        if not connection:
            return {"error": "Connection not found"}
        
        if connection.status != "active":
            return {"error": "Connection is not active"}
        
        # Decrypt API key
        api_key = decrypt_api_key(connection.api_key_encrypted)
        marketplace = Marketplace(connection.marketplace)
        
        # Get connector
        connector = ConnectorRegistry.get_connector(marketplace, api_key)
        
        try:
            synced_count = 0
            async for product_data in connector.fetch_products():
                await product_repo.upsert_from_connector(
                    connection_id=connection.id,
                    org_id=connection.organization_id,
                    external_id=product_data.external_id,
                    barcode=product_data.barcode,
                    name=product_data.name,
                    brand=product_data.brand,
                    category=product_data.category,
                    current_price=product_data.current_price,
                    raw_data=product_data.raw_data,
                    updated_at=datetime.utcnow(),
                )
                synced_count += 1
            
            # Update last sync timestamp
            connection.last_sync_at = datetime.utcnow()
            
            return {"synced_products": synced_count}
        
        except Exception as e:
            connection.status = "error"
            raise task.retry(exc=e, countdown=300)  # Retry in 5 minutes
        
        finally:
            await connector.close()


@celery_app.task(bind=True, max_retries=3)
def sync_sales(self, connection_id: str, days_back: int = 30):
    """
    Sync sales from marketplace.
    
    Fetches sales for the specified period.
    """
    return run_async(_sync_sales_async(self, connection_id, days_back))


async def _sync_sales_async(task, connection_id: str, days_back: int):
    """Async implementation of sales sync."""
    from src.infrastructure.repositories import SaleRepository
    
    async with get_session_context() as session:
        conn_repo = ConnectionRepository(session)
        product_repo = ProductRepository(session)
        sale_repo = SaleRepository(session)
        
        connection = await conn_repo.get_by_id(UUID(connection_id))
        if not connection:
            return {"error": "Connection not found"}
        
        api_key = decrypt_api_key(connection.api_key_encrypted)
        marketplace = Marketplace(connection.marketplace)
        connector = ConnectorRegistry.get_connector(marketplace, api_key)
        
        date_to = date.today()
        date_from = date_to - timedelta(days=days_back)
        
        try:
            synced_count = 0
            async for sale_data in connector.fetch_sales(date_from, date_to):
                # Find product by external ID
                product = await product_repo.get_by_external_id(
                    connection.id, 
                    sale_data.external_product_id
                )
                
                if not product:
                    continue  # Skip sales for unknown products
                
                # Check if sale already exists
                existing = await sale_repo.get_by_external_order(sale_data.external_order_id)
                if existing:
                    continue
                
                await sale_repo.create(
                    product_id=product.id,
                    external_order_id=sale_data.external_order_id,
                    sale_date=sale_data.sale_date,
                    quantity=sale_data.quantity,
                    sale_price=sale_data.sale_price,
                    commission=sale_data.commission,
                    logistics_cost=sale_data.logistics_cost,
                    storage_cost=sale_data.storage_cost,
                    is_return=sale_data.is_return,
                    raw_data=sale_data.raw_data,
                )
                synced_count += 1
            
            return {"synced_sales": synced_count}
        
        except Exception as e:
            raise task.retry(exc=e, countdown=300)
        
        finally:
            await connector.close()


@celery_app.task
def sync_all_active_connections():
    """
    Periodic task to sync all active connections.
    
    Should be scheduled via Celery Beat (e.g., every 6 hours).
    """
    return run_async(_sync_all_connections_async())


async def _sync_all_connections_async():
    """Sync all active connections."""
    async with get_session_context() as session:
        conn_repo = ConnectionRepository(session)
        connections = await conn_repo.get_active_connections()
        
        for connection in connections:
            # Queue individual sync tasks
            sync_products.delay(str(connection.id))
            sync_sales.delay(str(connection.id))
        
        return {"queued_connections": len(connections)}
