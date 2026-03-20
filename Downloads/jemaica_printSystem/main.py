from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from enum import Enum
import json
import os
import uuid

app = FastAPI(title="Print Management System", version="1.0.0")

# ==================== DATA FILE ====================
DATA_FILE = "orders.json"


def load_orders() -> List[dict]:
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_orders(orders: List[dict]):
    with open(DATA_FILE, "w") as f:
        json.dump(orders, f, indent=2, default=str)


# ==================== MODELS ====================
class ServiceType(str, Enum):
    DOCUMENT_PRINT = "document_print"
    PHOTO_PRINT = "photo_print"
    PHOTOCOPY = "photocopy"
    LAMINATION = "lamination"
    BINDING = "binding"
    BANNER = "banner"
    FLYER = "flyer"
    ID_PHOTO = "id_photo"


class OrderStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ServiceItem(BaseModel):
    service: ServiceType
    quantity: int
    price: float
    notes: Optional[str] = None


class OrderCreate(BaseModel):
    customer_name: str
    customer_contact: Optional[str] = None
    services: List[ServiceItem]


class OrderUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    services: Optional[List[ServiceItem]] = None
    status: Optional[OrderStatus] = None


# ==================== ORDERS API ====================

@app.post("/orders")
def create_order(order: OrderCreate):
    """Create a new customer order."""
    orders = load_orders()
    
    # Check for duplicate (same customer + same services within 5 minutes)
    now = datetime.now()
    for existing in orders:
        if existing["customer_name"].lower() == order.customer_name.lower():
            created = datetime.fromisoformat(existing["created_at"])
            if (now - created).seconds < 300:
                raise HTTPException(400, f"Duplicate order detected. Existing order ID: {existing['id']}")
    
    # Calculate total
    total = sum(s.quantity * s.price for s in order.services)
    
    new_order = {
        "id": str(uuid.uuid4())[:8].upper(),
        "customer_name": order.customer_name,
        "customer_contact": order.customer_contact,
        "services": [s.model_dump() for s in order.services],
        "status": OrderStatus.PENDING.value,
        "total": total,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat()
    }
    
    orders.append(new_order)
    save_orders(orders)
    return {"message": "Order created", "order": new_order}


@app.get("/orders")
def get_orders(
    status: Optional[OrderStatus] = None,
    customer: Optional[str] = None,
    date_filter: Optional[date] = None
):
    """Get all orders with optional filters."""
    orders = load_orders()
    
    if status:
        orders = [o for o in orders if o["status"] == status.value]
    
    if customer:
        orders = [o for o in orders if customer.lower() in o["customer_name"].lower()]
    
    if date_filter:
        orders = [o for o in orders if o["created_at"][:10] == str(date_filter)]
    
    return orders


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    """Get a specific order by ID."""
    orders = load_orders()
    for order in orders:
        if order["id"] == order_id:
            return order
    raise HTTPException(404, "Order not found")


@app.put("/orders/{order_id}")
def update_order(order_id: str, update: OrderUpdate):
    """Update an existing order."""
    orders = load_orders()
    
    for i, order in enumerate(orders):
        if order["id"] == order_id:
            if update.customer_name:
                order["customer_name"] = update.customer_name
            if update.customer_contact:
                order["customer_contact"] = update.customer_contact
            if update.services:
                order["services"] = [s.model_dump() for s in update.services]
                order["total"] = sum(s.quantity * s.price for s in update.services)
            if update.status:
                order["status"] = update.status.value
            order["updated_at"] = datetime.now().isoformat()
            orders[i] = order
            save_orders(orders)
            return {"message": "Order updated", "order": order}
    
    raise HTTPException(404, "Order not found")


@app.patch("/orders/{order_id}/status")
def update_status(order_id: str, status: OrderStatus):
    """Update order status."""
    orders = load_orders()
    
    for i, order in enumerate(orders):
        if order["id"] == order_id:
            order["status"] = status.value
            order["updated_at"] = datetime.now().isoformat()
            orders[i] = order
            save_orders(orders)
            return {"message": f"Status updated to {status.value}"}
    
    raise HTTPException(404, "Order not found")


@app.delete("/orders/{order_id}")
def delete_order(order_id: str):
    """Delete an order."""
    orders = load_orders()
    original_len = len(orders)
    orders = [o for o in orders if o["id"] != order_id]
    
    if len(orders) == original_len:
        raise HTTPException(404, "Order not found")
    
    save_orders(orders)
    return {"message": "Order deleted"}


@app.get("/orders/search/{query}")
def search_orders(query: str):
    """Search orders by customer name or order ID."""
    orders = load_orders()
    query = query.lower()
    results = [
        o for o in orders
        if query in o["customer_name"].lower() or query in o["id"].lower()
    ]
    return results


# ==================== REPORTS API ====================

@app.get("/reports/daily")
def daily_report(report_date: Optional[date] = None):
    """Get daily summary report."""
    if not report_date:
        report_date = date.today()
    
    orders = load_orders()
    daily_orders = [o for o in orders if o["created_at"][:10] == str(report_date)]
    
    # Count by status
    status_count = {}
    for status in OrderStatus:
        status_count[status.value] = len([o for o in daily_orders if o["status"] == status.value])
    
    # Count by service
    service_count = {}
    for order in daily_orders:
        for service in order["services"]:
            stype = service["service"]
            service_count[stype] = service_count.get(stype, 0) + service["quantity"]
    
    return {
        "date": str(report_date),
        "total_orders": len(daily_orders),
        "total_revenue": sum(o["total"] for o in daily_orders),
        "orders_by_status": status_count,
        "services_summary": service_count
    }


@app.get("/reports/monthly")
def monthly_report(year: int, month: int):
    """Get monthly summary report."""
    orders = load_orders()
    
    monthly_orders = [
        o for o in orders
        if o["created_at"][:7] == f"{year}-{month:02d}"
    ]
    
    # Service breakdown
    service_summary = {}
    for order in monthly_orders:
        for service in order["services"]:
            stype = service["service"]
            if stype not in service_summary:
                service_summary[stype] = {"quantity": 0, "revenue": 0}
            service_summary[stype]["quantity"] += service["quantity"]
            service_summary[stype]["revenue"] += service["quantity"] * service["price"]
    
    # Top customers
    customer_totals = {}
    for order in monthly_orders:
        name = order["customer_name"]
        customer_totals[name] = customer_totals.get(name, 0) + order["total"]
    top_customers = sorted(customer_totals.items(), key=lambda x: x[1], reverse=True)[:5]
    
    return {
        "year": year,
        "month": month,
        "total_orders": len(monthly_orders),
        "total_revenue": sum(o["total"] for o in monthly_orders),
        "services_summary": service_summary,
        "top_customers": dict(top_customers)
    }


@app.get("/reports/stats")
def overall_stats():
    """Get overall business statistics."""
    orders = load_orders()
    today = date.today()
    today_orders = [o for o in orders if o["created_at"][:10] == str(today)]
    
    return {
        "total_orders": len(orders),
        "total_revenue": sum(o["total"] for o in orders),
        "unique_customers": len(set(o["customer_name"].lower() for o in orders)),
        "today_orders": len(today_orders),
        "today_revenue": sum(o["total"] for o in today_orders),
        "pending_orders": len([o for o in orders if o["status"] == "pending"]),
        "completed_orders": len([o for o in orders if o["status"] == "completed"])
    }


# ==================== SERVICES API ====================

@app.get("/services")
def get_services():
    """Get list of available services."""
    return [{"type": s.value, "name": s.value.replace("_", " ").title()} for s in ServiceType]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
