"""
Pydantic schemas for Event model validation
Provides request/response validation for event-related operations
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from decimal import Decimal


class EventBase(BaseModel):
    """
    Base event schema with common fields
    """
    title: str = Field(..., min_length=1, max_length=200, description="Event title", examples=["Tech Conference 2024"])
    description: Optional[str] = Field(None, description="Event description", examples=["Annual technology conference featuring AI and backend development"])
    venue: str = Field(..., min_length=1, max_length=300, description="Event venue", examples=["Convention Center, Downtown"])
    start_datetime: datetime = Field(..., description="Event start date and time", examples=["2024-03-15T09:00:00Z"])
    end_datetime: datetime = Field(..., description="Event end date and time", examples=["2024-03-15T17:00:00Z"])
    total_tickets: int = Field(..., gt=0, le=10000, description="Total number of tickets available (max 10,000)", examples=[500])
    price_per_ticket: Decimal = Field(..., ge=0, le=Decimal('10000.00'), description="Price per ticket (max $10,000)", examples=[99.99])

    @field_validator('end_datetime')
    @classmethod
    def validate_event_timing(cls, v, info):
        """
        Validate event timing: end must be after start, and reasonable duration
        """
        if info.data and 'start_datetime' in info.data:
            start = info.data['start_datetime']
            if v <= start:
                raise ValueError('End datetime must be after start datetime')

            # Check for reasonable event duration (not longer than 30 days)
            duration = v - start
            if duration.days > 30:
                raise ValueError('Event cannot be longer than 30 days')

            # Check for minimum duration (at least 30 minutes)
            if duration.total_seconds() < 1800:  # 30 minutes
                raise ValueError('Event must be at least 30 minutes long')

        return v


class EventCreate(EventBase):
    """
    Schema for event creation requests
    """
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "title": "Tech Conference 2024",
                    "description": "Annual technology conference featuring AI and backend development",
                    "venue": "Convention Center, Downtown",
                    "start_datetime": "2024-03-15T09:00:00Z",
                    "end_datetime": "2024-03-15T17:00:00Z",
                    "total_tickets": 500,
                    "price_per_ticket": 99.99
                }
            ]
        }
    }


class EventUpdate(BaseModel):
    """
    Schema for event update requests
    All fields are optional for partial updates
    """
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="Event title")
    description: Optional[str] = Field(None, description="Event description")
    venue: Optional[str] = Field(None, min_length=1, max_length=300, description="Event venue")
    start_datetime: Optional[datetime] = Field(None, description="Event start date and time")
    end_datetime: Optional[datetime] = Field(None, description="Event end date and time")
    total_tickets: Optional[int] = Field(None, gt=0, le=10000, description="Total number of tickets available (max 10,000)")
    price_per_ticket: Optional[Decimal] = Field(None, ge=0, le=Decimal('10000.00'), description="Price per ticket (max $10,000)")

    @field_validator('end_datetime')
    @classmethod
    def validate_event_timing(cls, v, info):
        """
        Validate event timing when both start and end are provided
        """
        if v is not None and info.data and 'start_datetime' in info.data and info.data['start_datetime'] is not None:
            start = info.data['start_datetime']
            if v <= start:
                raise ValueError('End datetime must be after start datetime')

            # Check for reasonable event duration (not longer than 30 days)
            duration = v - start
            if duration.days > 30:
                raise ValueError('Event cannot be longer than 30 days')

        return v


class EventResponse(EventBase):
    """
    Schema for event response data
    """
    id: int
    organizer_id: int
    available_tickets: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EventSummary(BaseModel):
    """
    Schema for event summary (list view)
    """
    id: int
    title: str
    venue: str
    start_datetime: datetime
    end_datetime: datetime
    available_tickets: int
    price_per_ticket: Decimal
    organizer_id: int

    model_config = {"from_attributes": True}