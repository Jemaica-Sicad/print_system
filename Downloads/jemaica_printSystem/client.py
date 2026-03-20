#!/usr/bin/env python3
"""
Print Management System - Command Line API Client
"""
import requests
import json
import argparse
import sys
from typing import Optional
from datetime import datetime

BASE_URL = "http://localhost:8000"

class PrintClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()
    
    def _handle_response(self, response):
        """Handle API response and display results."""
        try:
            if response.status_code >= 400:
                error_msg = response.json().get('detail', 'Unknown error')
                print(f"❌ Error ({response.status_code}): {error_msg}")
                return None
            return response.json()
        except requests.exceptions.ConnectionError:
            print("❌ Connection error. Is the server running on http://localhost:8000?")
            return None
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return None
    
    def _print_result(self, result, title: str = ""):
        """Pretty print result."""
        if result is None:
            return
        if title:
            print(f"\n{'='*60}")
            print(f"📋 {title}")
            print(f"{'='*60}")
        print(json.dumps(result, indent=2, default=str))
    
    # Orders Commands
    def create_order(self, customer_name: str, contact: Optional[str] = None):
        """Create a new order."""
        payload = {
            "customer_name": customer_name,
            "customer_contact": contact,
            "services": []
        }
        response = self.session.post(f"{self.base_url}/orders", json=payload)
        result = self._handle_response(response)
        if result:
            self._print_result(result, "Order Created")
        return result
    
    def list_orders(self, status: Optional[str] = None, customer: Optional[str] = None):
        """List all orders with optional filters."""
        params = {}
        if status:
            params["status"] = status
        if customer:
            params["customer"] = customer
        response = self.session.get(f"{self.base_url}/orders", params=params)
        result = self._handle_response(response)
        if result:
            self._print_result(result, f"Orders List ({len(result)} found)")
        return result
    
    def get_order(self, order_id: str):
        """Get specific order details."""
        response = self.session.get(f"{self.base_url}/orders/{order_id}")
        result = self._handle_response(response)
        if result:
            self._print_result(result, f"Order {order_id}")
        return result
    
    def update_status(self, order_id: str, status: str):
        """Update order status."""
        response = self.session.patch(f"{self.base_url}/orders/{order_id}/status", params={"status": status})
        result = self._handle_response(response)
        if result:
            self._print_result(result, f"Status Updated")
        return result
    
    def delete_order(self, order_id: str):
        """Delete an order."""
        response = self.session.delete(f"{self.base_url}/orders/{order_id}")
        result = self._handle_response(response)
        if result:
            self._print_result(result, "Order Deleted")
        return result
    
    def search_orders(self, query: str):
        """Search orders by customer name or order ID."""
        response = self.session.get(f"{self.base_url}/orders/search/{query}")
        result = self._handle_response(response)
        if result:
            self._print_result(result, f"Search Results for '{query}'")
        return result
    
    # Reports Commands
    def daily_report(self, report_date: Optional[str] = None):
        """Get daily report."""
        params = {}
        if report_date:
            params["report_date"] = report_date
        response = self.session.get(f"{self.base_url}/reports/daily", params=params)
        result = self._handle_response(response)
        if result:
            self._print_result(result, "Daily Report")
        return result
    
    def monthly_report(self, year: int, month: int):
        """Get monthly report."""
        params = {"year": year, "month": month}
        response = self.session.get(f"{self.base_url}/reports/monthly", params=params)
        result = self._handle_response(response)
        if result:
            self._print_result(result, f"Monthly Report - {year}-{month:02d}")
        return result
    
    def stats(self):
        """Get overall statistics."""
        response = self.session.get(f"{self.base_url}/reports/stats")
        result = self._handle_response(response)
        if result:
            self._print_result(result, "Overall Statistics")
        return result
    
    # Services Commands
    def list_services(self):
        """List available services."""
        response = self.session.get(f"{self.base_url}/services")
        result = self._handle_response(response)
        if result:
            self._print_result(result, "Available Services")
        return result


def main():
    parser = argparse.ArgumentParser(
        description="Print Management System - CLI Client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python client.py services
  python client.py list
  python client.py list --status pending
  python client.py list --customer john
  python client.py get ABC123
  python client.py create --name "John Doe" --contact "555-1234"
  python client.py status ABC123 completed
  python client.py delete ABC123
  python client.py search john
  python client.py daily-report
  python client.py monthly-report 2026 3
  python client.py stats
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Services
    subparsers.add_parser("services", help="List available services")
    
    # List orders
    list_parser = subparsers.add_parser("list", help="List orders")
    list_parser.add_argument("--status", help="Filter by status (pending, in_progress, completed, cancelled)")
    list_parser.add_argument("--customer", help="Filter by customer name")
    
    # Get order
    get_parser = subparsers.add_parser("get", help="Get order details")
    get_parser.add_argument("order_id", help="Order ID")
    
    # Create order
    create_parser = subparsers.add_parser("create", help="Create new order")
    create_parser.add_argument("--name", required=True, help="Customer name")
    create_parser.add_argument("--contact", help="Customer contact")
    
    # Update status
    status_parser = subparsers.add_parser("status", help="Update order status")
    status_parser.add_argument("order_id", help="Order ID")
    status_parser.add_argument("status", help="New status (pending, in_progress, completed, cancelled)")
    
    # Delete order
    delete_parser = subparsers.add_parser("delete", help="Delete order")
    delete_parser.add_argument("order_id", help="Order ID")
    
    # Search
    search_parser = subparsers.add_parser("search", help="Search orders")
    search_parser.add_argument("query", help="Search query")
    
    # Daily report
    daily_parser = subparsers.add_parser("daily-report", help="Get daily report")
    daily_parser.add_argument("--date", help="Report date (YYYY-MM-DD)")
    
    # Monthly report
    monthly_parser = subparsers.add_parser("monthly-report", help="Get monthly report")
    monthly_parser.add_argument("year", type=int, help="Year")
    monthly_parser.add_argument("month", type=int, help="Month")
    
    # Stats
    subparsers.add_parser("stats", help="Get overall statistics")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    client = PrintClient()
    
    if args.command == "services":
        client.list_services()
    elif args.command == "list":
        client.list_orders(status=args.status, customer=args.customer)
    elif args.command == "get":
        client.get_order(args.order_id)
    elif args.command == "create":
        client.create_order(args.name, args.contact)
    elif args.command == "status":
        client.update_status(args.order_id, args.status)
    elif args.command == "delete":
        client.delete_order(args.order_id)
    elif args.command == "search":
        client.search_orders(args.query)
    elif args.command == "daily-report":
        client.daily_report(args.date)
    elif args.command == "monthly-report":
        client.monthly_report(args.year, args.month)
    elif args.command == "stats":
        client.stats()


if __name__ == "__main__":
    main()
