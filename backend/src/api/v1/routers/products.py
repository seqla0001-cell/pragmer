"""Products router."""

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from src.api.deps import CurrentUser, DBSession
from src.api.v1.schemas import (
    ProductCostRequest,
    ProductCostResponse,
    ProductListResponse,
    ProductResponse,
    ProductWithAnalytics,
)
from src.domain.calculators import BreakEvenCalculator, ProfitCalculator
from src.infrastructure.repositories import (
    OrganizationMemberRepository,
    ProductCostRepository,
    ProductRepository,
    SaleRepository,
)

router = APIRouter(prefix="/organizations/{org_id}/products", tags=["products"])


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


@router.get("", response_model=ProductListResponse)
async def list_products(
    org_id: UUID,
    current_user: CurrentUser,
    session: DBSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None),
):
    """List products for an organization with pagination."""
    await _verify_org_access(session, current_user, org_id)
    
    product_repo = ProductRepository(session)
    cost_repo = ProductCostRepository(session)
    
    products = await product_repo.get_by_organization(org_id, limit=limit, offset=offset)
    total = await product_repo.count_by_organization(org_id)
    
    items = []
    for product in products:
        current_cost = await cost_repo.get_active_cost(product.id)
        
        product_response = ProductResponse(
            id=product.id,
            external_id=product.external_id,
            barcode=product.barcode,
            name=product.name,
            brand=product.brand,
            category=product.category,
            current_price=product.current_price,
            updated_at=product.updated_at,
            current_cost=ProductCostResponse.model_validate(current_cost) if current_cost else None,
        )
        items.append(product_response)
    
    return ProductListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{product_id}", response_model=ProductWithAnalytics)
async def get_product_with_analytics(
    org_id: UUID,
    product_id: UUID,
    current_user: CurrentUser,
    session: DBSession,
):
    """Get product details with profit analytics."""
    await _verify_org_access(session, current_user, org_id)
    
    product_repo = ProductRepository(session)
    cost_repo = ProductCostRepository(session)
    sale_repo = SaleRepository(session)
    
    product = await product_repo.get_by_id(product_id)
    if not product or product.organization_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    
    current_cost = await cost_repo.get_active_cost(product.id)
    sales = await sale_repo.get_by_product(product.id)
    
    # Calculate metrics
    profit_calc = ProfitCalculator()
    break_even_calc = BreakEvenCalculator()
    
    total_sales = sum(1 for s in sales if not s.is_return)
    total_returns = sum(1 for s in sales if s.is_return)
    
    revenue = Decimal("0")
    gross_profit = Decimal("0")
    
    cogs_per_unit = (current_cost.cogs + current_cost.additional_costs) if current_cost else Decimal("0")
    
    for sale in sales:
        if not sale.is_return:
            # Use a default commission rate from sale data
            commission_rate = sale.commission / sale.sale_price if sale.sale_price > 0 else Decimal("0.15")
            
            metrics = profit_calc.calculate_sale_profit(
                sale_price=sale.sale_price,
                quantity=sale.quantity,
                cogs_per_unit=cogs_per_unit,
                commission_rate=commission_rate,
                logistics_cost=sale.logistics_cost,
                storage_cost=sale.storage_cost,
            )
            revenue += metrics.revenue.amount
            gross_profit += metrics.gross_profit.amount
    
    margin_percent = (gross_profit / revenue * 100) if revenue > 0 else Decimal("0")
    
    # Calculate break-even price
    min_break_even = None
    if current_cost:
        avg_logistics = Decimal("100")  # Default estimate
        if sales:
            logistics_list = [s.logistics_cost for s in sales if not s.is_return and s.logistics_cost > 0]
            if logistics_list:
                avg_logistics = sum(logistics_list) / len(logistics_list)
        
        break_even = break_even_calc.calculate(
            cogs=current_cost.cogs + current_cost.additional_costs,
            commission_rate=Decimal("0.15"),  # Default rate
            avg_logistics_cost=avg_logistics,
        )
        min_break_even = break_even.min_price.amount
    
    product_response = ProductResponse(
        id=product.id,
        external_id=product.external_id,
        barcode=product.barcode,
        name=product.name,
        brand=product.brand,
        category=product.category,
        current_price=product.current_price,
        updated_at=product.updated_at,
        current_cost=ProductCostResponse.model_validate(current_cost) if current_cost else None,
    )
    
    return ProductWithAnalytics(
        product=product_response,
        total_sales=total_sales,
        total_returns=total_returns,
        revenue=revenue.quantize(Decimal("0.01")),
        gross_profit=gross_profit.quantize(Decimal("0.01")),
        margin_percent=margin_percent.quantize(Decimal("0.01")),
        min_break_even_price=min_break_even,
    )


@router.put("/{product_id}/cost", response_model=ProductCostResponse)
async def set_product_cost(
    org_id: UUID,
    product_id: UUID,
    request: ProductCostRequest,
    current_user: CurrentUser,
    session: DBSession,
):
    """Set or update product cost (COGS)."""
    await _verify_org_access(session, current_user, org_id)
    
    product_repo = ProductRepository(session)
    cost_repo = ProductCostRepository(session)
    
    product = await product_repo.get_by_id(product_id)
    if not product or product.organization_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    
    cost = await cost_repo.set_cost(
        product_id=product_id,
        cogs=request.cogs,
        additional_costs=request.additional_costs,
        effective_from=request.effective_from,
    )
    
    return ProductCostResponse.model_validate(cost)
