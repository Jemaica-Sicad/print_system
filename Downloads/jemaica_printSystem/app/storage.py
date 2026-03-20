import json
import os
from datetime import datetime, date
from typing import List, Optional, Dict
from pathlib import Path
from .models import Order, OrderCreate, OrderUpdate, OrderStatus, ServiceType, DailySummary

# Data directory
DATA_DIR = Path(__file__).parent.parent / "data"
ORDERS_FILE = DATA_DIR / "orders.json"
PRICING_FILE = DATA_DIR / "pricing.json"


def ensure_data_directory():
    """Ensure data directory and files exist."""
    DATA_DIR.mkdir(exist_ok=True)
    
    if not ORDERS_FILE.exists():
        with open(ORDERS_FILE, 'w') as f:
            json.dump([], f)
    
    if not PRICING_FILE.exists():
        default_pricing = {
            "document_printing": {"base_price": 5.00, "description": "Standard document printing per page"},
            "photo_printing": {"base_price": 15.00, "description": "Photo printing various sizes"},
            "banner_printing": {"base_price": 150.00, "description": "Banner printing per sqm"},
            "flyer_printing": {"base_price": 3.00, "description": "Flyer printing per piece"},
            "business_card": {"base_price": 2.00, "description": "Business card per piece"},
            "poster_printing": {"base_price": 50.00, "description": "Poster printing per piece"},
            "lamination": {"base_price": 10.00, "description": "Lamination per piece"},
            "binding": {"base_price": 25.00, "description": "Document binding per document"},
            "scanning": {"base_price": 5.00, "description": "Scanning per page"},
            "photocopy": {"base_price": 2.00, "description": "Photocopy per page"}
        }
        with open(PRICING_FILE, 'w') as f:
            json.dump(default_pricing, f, indent=2)


def load_orders() -> List[dict]:
    """Load all orders from JSON file."""
    ensure_data_directory()
    try:
        with open(ORDERS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_orders(orders: List[dict]):
    """Save all orders to JSON file."""
    ensure_data_directory()
    with open(ORDERS_FILE, 'w') as f:
        json.dump(orders, f, indent=2, default=str)


def load_pricing() -> dict:
    """Load pricing from JSON file."""
    ensure_data_directory()
    try:
        with open(PRICING_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def save_pricing(pricing: dict):
    """Save pricing to JSON file."""
    ensure_data_directory()
    with open(PRICING_FILE, 'w') as f:
        json.dump(pricing, f, indent=2)


# Order CRUD Operations
def create_order(order_data: OrderCreate) -> Order:
    """Create a new order."""
    orders = load_orders()
    
    # Check for duplicate (same customer, same services within 5 minutes)
    now = datetime.now()
    for existing in orders:
        if existing['customer_name'].lower() == order_data.customer_name.lower():
            existing_time = datetime.fromisoformat(existing['created_at'])
            time_diff = (now - existing_time).total_seconds()
            if time_diff < 300:  # 5 minutes
                existing_services = set(s['service_type'] for s in existing['services'])
                new_services = set(s.service_type.value for s in order_data.services)
                if existing_services == new_services:
                    raise ValueError(f"Potential duplicate order detected for {order_data.customer_name}. Order ID: {existing['id']}")
    
    order = Order(
        customer_name=order_data.customer_name,
        customer_contact=order_data.customer_contact,
        services=order_data.services,
        notes=order_data.notes
    )
    order.total_amount = order.calculate_total()
    
    orders.append(order.model_dump())
    save_orders(orders)
    return order


def get_all_orders(
    status: Optional[OrderStatus] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    customer_search: Optional[str] = None
) -> List[dict]:
    """Get all orders with optional filters."""
    orders = load_orders()
    
    filtered = []
    for order in orders:
        # Status filter
        if status and order['status'] != status.value:
            continue
        
        # Date filters
        order_date = datetime.fromisoformat(order['created_at']).date()
        if date_from and order_date < date_from:
            continue
        if date_to and order_date > date_to:
            continue
        
        # Customer search
        if customer_search:
            if customer_search.lower() not in order['customer_name'].lower():
                continue
        
        filtered.append(order)
    
    # Sort by created_at descending (newest first)
    filtered.sort(key=lambda x: x['created_at'], reverse=True)
    return filtered


def get_order_by_id(order_id: str) -> Optional[dict]:
    """Get a specific order by ID."""
    orders = load_orders()
    for order in orders:
        if order['id'] == order_id:
            return order
    return None


def update_order(order_id: str, update_data: OrderUpdate) -> Optional[dict]:
    """Update an existing order."""
    orders = load_orders()
    
    for i, order in enumerate(orders):
        if order['id'] == order_id:
            # Update fields if provided
            if update_data.customer_name is not None:
                order['customer_name'] = update_data.customer_name
            if update_data.customer_contact is not None:
                order['customer_contact'] = update_data.customer_contact
            if update_data.services is not None:
                order['services'] = [s.model_dump() for s in update_data.services]
                # Recalculate total
                order['total_amount'] = sum(s['quantity'] * s['unit_price'] for s in order['services'])
            if update_data.status is not None:
                order['status'] = update_data.status.value
            if update_data.notes is not None:
                order['notes'] = update_data.notes
            
            order['updated_at'] = datetime.now().isoformat()
            orders[i] = order
            save_orders(orders)
            return order
    
    return None


def delete_order(order_id: str) -> bool:
    """Delete an order."""
    orders = load_orders()
    original_count = len(orders)
    orders = [o for o in orders if o['id'] != order_id]
    
    if len(orders) < original_count:
        save_orders(orders)
        return True
    return False


# Reporting Functions
def get_daily_summary(target_date: Optional[date] = None) -> DailySummary:
    """Get summary for a specific date (default: today)."""
    if target_date is None:
        target_date = date.today()
    
    orders = load_orders()
    daily_orders = [
        o for o in orders 
        if datetime.fromisoformat(o['created_at']).date() == target_date
    ]
    
    # Count orders by status
    status_counts = {}
    for status in OrderStatus:
        status_counts[status.value] = sum(1 for o in daily_orders if o['status'] == status.value)
    
    # Count services
    services_count = {}
    for order in daily_orders:
        for service in order['services']:
            stype = service['service_type']
            services_count[stype] = services_count.get(stype, 0) + service['quantity']
    
    # Calculate total revenue
    total_revenue = sum(o['total_amount'] for o in daily_orders)
    
    return DailySummary(
        date=target_date.isoformat(),
        total_orders=len(daily_orders),
        total_revenue=total_revenue,
        orders_by_status=status_counts,
        services_count=services_count,
        pending_orders=status_counts.get('pending', 0),
        completed_orders=status_counts.get('completed', 0)
    )


def get_monthly_report(year: int, month: int) -> Dict:
    """Get monthly report."""
    orders = load_orders()
    
    monthly_orders = [
        o for o in orders 
        if datetime.fromisoformat(o['created_at']).year == year
        and datetime.fromisoformat(o['created_at']).month == month
    ]
    
    # Daily breakdown
    daily_totals = {}
    for order in monthly_orders:
        day = datetime.fromisoformat(order['created_at']).day
        if day not in daily_totals:
            daily_totals[day] = {'orders': 0, 'revenue': 0}
        daily_totals[day]['orders'] += 1
        daily_totals[day]['revenue'] += order['total_amount']
    
    # Services breakdown
    services_summary = {}
    for order in monthly_orders:
        for service in order['services']:
            stype = service['service_type']
            if stype not in services_summary:
                services_summary[stype] = {'quantity': 0, 'revenue': 0}
            services_summary[stype]['quantity'] += service['quantity']
            services_summary[stype]['revenue'] += service['quantity'] * service['unit_price']
    
    # Top customers
    customer_orders = {}
    for order in monthly_orders:
        name = order['customer_name']
        if name not in customer_orders:
            customer_orders[name] = {'orders': 0, 'total_spent': 0}
        customer_orders[name]['orders'] += 1
        customer_orders[name]['total_spent'] += order['total_amount']
    
    top_customers = sorted(
        customer_orders.items(), 
        key=lambda x: x[1]['total_spent'], 
        reverse=True
    )[:10]
    
    return {
        'year': year,
        'month': month,
        'total_orders': len(monthly_orders),
        'total_revenue': sum(o['total_amount'] for o in monthly_orders),
        'daily_breakdown': daily_totals,
        'services_summary': services_summary,
        'top_customers': dict(top_customers)
    }


def search_orders(query: str) -> List[dict]:
    """Search orders by customer name or order ID."""
    orders = load_orders()
    query_lower = query.lower()
    
    results = [
        o for o in orders
        if query_lower in o['customer_name'].lower()
        or query_lower in o['id'].lower()
        or (o.get('notes') and query_lower in o['notes'].lower())
    ]
    
    results.sort(key=lambda x: x['created_at'], reverse=True)
    return results
