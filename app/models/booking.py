"""
Booking model for the Event Booking System
Defines booking entities for customers booking event tickets
"""

from sqlalchemy import Column, Integer, Numeric, DateTime, Enum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class BookingStatus(str, enum.Enum):
    """
    Booking status enumeration
    """
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Booking(Base):
    """
    Booking database model
    Represents customer bookings for events
    """
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)

    # Booking details
    number_of_tickets = Column(Integer, nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    booking_status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.CONFIRMED)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    customer = relationship("User", backref="bookings")
    event = relationship("Event", backref="bookings")

    def __repr__(self):
        return f"<Booking(id={self.id}, customer_id={self.customer_id}, event_id={self.event_id}, status='{self.booking_status}')>"

    def to_dict(self):
        """
        Convert booking instance to dictionary
        """
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "event_id": self.event_id,
            "number_of_tickets": self.number_of_tickets,
            "total_amount": float(self.total_amount) if self.total_amount else 0.0,
            "booking_status": self.booking_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def calculate_total_amount(self) -> float:
        """
        Calculate total booking amount based on event price

        Returns:
            Total amount for the booking
        """
        if self.event and self.event.price_per_ticket:
            return float(self.event.price_per_ticket) * self.number_of_tickets
        return 0.0

    def is_confirmed(self) -> bool:
        """
        Check if booking is confirmed

        Returns:
            True if booking is confirmed, False otherwise
        """
        return self.booking_status == BookingStatus.CONFIRMED

    def cancel(self) -> None:
        """
        Cancel the booking
        """
        self.booking_status = BookingStatus.CANCELLED

    def confirm(self) -> None:
        """
        Confirm the booking
        """
        self.booking_status = BookingStatus.CONFIRMED