from fastapi import FastAPI, HTTPException, Query
from datetime import date
from typing import Optional, List

from .models import (
    Order, OrderCreate, OrderUpdate, OrderStatus, 
    ServiceType, DailySummary
)
from .storage import (
    create_order, get_all_orders, get_order_by_id, update_order, delete_order,
    get_daily_summary, get_monthly_report, search_orders, load_pricing, save_pricing,
    ensure_data_directory
)

app = FastAPI(
    title="Print Management System",
    description="A simple system to manage printing business operations",
    version="1.0.0"
)

ensure_data_directory()


# Orders

@app.post("/orders", tags=["Orders"])
def create_new_order(order: OrderCreate):
    """Create a new order."""
    try:
        new_order = create_order(order)
        return {"success": True, "order": new_order.model_dump(), "message": "Order created"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/orders", tags=["Orders"])
def get_orders(
    status: Optional[OrderStatus] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    customer: Optional[str] = None
):
    """Get all orders with optional filters."""
    return get_all_orders(status, date_from, date_to, customer)


@app.get("/orders/search", tags=["Orders"])
def search(q: str = Query(..., min_length=1)):
    """Search orders by customer name, order ID, or notes."""
    return search_orders(q)


@app.get("/orders/{order_id}", tags=["Orders"])
def get_order(order_id: str):
    """Get a specific order by ID."""
    order = get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.put("/orders/{order_id}", tags=["Orders"])
def update_existing_order(order_id: str, update_data: OrderUpdate):
    """Update an existing order."""
    order = update_order(order_id, update_data)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"success": True, "order": order, "message": "Order updated"}


@app.patch("/orders/{order_id}/status", tags=["Orders"])
def update_status(order_id: str, status: OrderStatus):
    """Update order status only."""
    order = update_order(order_id, OrderUpdate(status=status))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"success": True, "order": order}


@app.delete("/orders/{order_id}", tags=["Orders"])
def delete_existing_order(order_id: str):
    """Delete an order."""
    if delete_order(order_id):
        return {"success": True, "message": "Order deleted"}
    raise HTTPException(status_code=404, detail="Order not found")


# Reports

@app.get("/reports/daily", tags=["Reports"])
def daily_summary(target_date: Optional[date] = None):
    """Get daily summary report."""
    return get_daily_summary(target_date)


@app.get("/reports/monthly", tags=["Reports"])
def monthly_report(year: int = Query(..., ge=2020), month: int = Query(..., ge=1, le=12)):
    """Get monthly report."""
    return get_monthly_report(year, month)


# Pricing

@app.get("/pricing", tags=["Pricing"])
def get_pricing():
    """Get all service pricing."""
    return load_pricing()


@app.put("/pricing/{service_type}", tags=["Pricing"])
def update_pricing(service_type: ServiceType, base_price: float):
    """Update pricing for a service type."""
    pricing = load_pricing()
    pricing[service_type.value] = {"base_price": base_price}
    save_pricing(pricing)
    return {"success": True}


# Services

@app.get("/services", tags=["Services"])
def get_services():
    """Get all available service types."""
    pricing = load_pricing()
    return [
        {
            "type": st.value,
            "name": st.value.replace("_", " ").title(),
            "base_price": pricing.get(st.value, {}).get("base_price", 0)
        }
        for st in ServiceType
    ]


# Stats

@app.get("/stats", tags=["Statistics"])
def get_stats():
    """Get overall business statistics."""
    orders = get_all_orders()
    today = get_daily_summary()
    
    return {
        "total_orders": len(orders),
        "total_revenue": sum(o['total_amount'] for o in orders),
        "unique_customers": len(set(o['customer_name'].lower() for o in orders)),
        "today": today.model_dump()
    }
