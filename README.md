# Print Management System

Simple FastAPI backend for printing business order management.

## Setup

```
pip install -r requirements.txt
python main.py
```

Open http://localhost:8000/docs for API documentation.

## API Endpoints

### Orders
- `POST /orders` - Create order
- `GET /orders` - List orders (filters: status, customer, date_filter)
- `GET /orders/{id}` - Get order
- `PUT /orders/{id}` - Update order
- `PATCH /orders/{id}/status?status=` - Update status
- `DELETE /orders/{id}` - Delete order
- `GET /orders/search/{query}` - Search orders

### Reports
- `GET /reports/daily?report_date=` - Daily summary
- `GET /reports/monthly?year=&month=` - Monthly report
- `GET /reports/stats` - Overall statistics

### Services
- `GET /services` - List available services

## Example: Create Order

```json
POST /orders
{
  "customer_name": "Juan Dela Cruz",
  "customer_contact": "09171234567",
  "services": [
    {"service": "document_print", "quantity": 10, "price": 5},
    {"service": "photocopy", "quantity": 20, "price": 2}
  ]
}
```

## Data Storage

Orders are saved to `orders.json` in the same directory.
