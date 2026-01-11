"""
Pydantic schemas for Booking model validation
Provides request/response validation for booking-related operations
"""


from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal
from app.models.booking import BookingStatus


class BookingBase(BaseModel):
    """
    Base booking schema with common fields
    """
    event_id: int = Field(..., gt=0, description="Event ID", examples=[1])
    number_of_tickets: int = Field(..., gt=0, le=100, description="Number of tickets to book (max 100 per booking)", examples=[2])


class BookingCreate(BookingBase):
    """
    Schema for booking creation requests
    """
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "event_id": 1,
                    "number_of_tickets": 2
                }
            ]
        }
    }


class BookingUpdate(BaseModel):
    """
    Schema for booking update requests
    """
    booking_status: Optional[BookingStatus] = Field(None, description="Booking status")


class BookingResponse(BookingBase):
    """
    Schema for booking response data
    """
    id: int
    customer_id: int
    total_amount: Decimal
    booking_status: BookingStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BookingDetailResponse(BookingResponse):
    """
    Schema for detailed booking response including event and customer info
    """
    event: Optional['EventResponse'] = None
    customer: Optional['UserResponse'] = None

    model_config = {"from_attributes": True}


class BookingSummary(BaseModel):
    """
    Schema for booking summary (list view)
    """
    id: int
    event_id: int
    number_of_tickets: int
    total_amount: Decimal
    booking_status: BookingStatus
    created_at: datetime
    event_title: Optional[str] = None

    model_config = {"from_attributes": True}


# Import here to avoid circular imports (after __future__ import annotations)
from app.schemas.event import EventResponse
from app.schemas.user import UserResponse

# Rebuild model to resolve forward references for Pydantic v2
BookingDetailResponse.model_rebuild()
