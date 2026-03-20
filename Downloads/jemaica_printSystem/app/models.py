from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid


class OrderStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ServiceType(str, Enum):
    DOCUMENT_PRINTING = "document_printing"
    PHOTO_PRINTING = "photo_printing"
    BANNER_PRINTING = "banner_printing"
    FLYER_PRINTING = "flyer_printing"
    BUSINESS_CARD = "business_card"
    POSTER_PRINTING = "poster_printing"
    LAMINATION = "lamination"
    BINDING = "binding"
    SCANNING = "scanning"
    PHOTOCOPY = "photocopy"


class ServiceItem(BaseModel):
    service_type: ServiceType
    quantity: int = Field(ge=1, description="Quantity of items")
    unit_price: float = Field(ge=0, description="Price per unit")
    specifications: Optional[str] = None  # e.g., "A4 colored", "Glossy finish"

    @property
    def subtotal(self) -> float:
        return self.quantity * self.unit_price


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=100)
    customer_contact: Optional[str] = None
    services: List[ServiceItem] = Field(min_length=1)
    notes: Optional[str] = None


class OrderUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    services: Optional[List[ServiceItem]] = None
    status: Optional[OrderStatus] = None
    notes: Optional[str] = None


class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8].upper())
    customer_name: str
    customer_contact: Optional[str] = None
    services: List[ServiceItem]
    status: OrderStatus = OrderStatus.PENDING
    total_amount: float = 0.0
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def calculate_total(self) -> float:
        return sum(s.quantity * s.unit_price for s in self.services)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DailySummary(BaseModel):
    date: str
    total_orders: int
    total_revenue: float
    orders_by_status: dict
    services_count: dict
    pending_orders: int
    completed_orders: int


class ServicePricing(BaseModel):
    service_type: ServiceType
    base_price: float
    description: str
