"""
Event model for the Event Booking System
Defines event entities managed by organizers
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Numeric, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class Event(Base):
    """
    Event database model
    Represents events created by organizers for booking
    """
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    organizer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Event details
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    venue = Column(String(300), nullable=False)

    # Event timing
    start_datetime = Column(DateTime(timezone=True), nullable=False, index=True)
    end_datetime = Column(DateTime(timezone=True), nullable=False)

    # Ticket information
    total_tickets = Column(Integer, nullable=False)
    available_tickets = Column(Integer, nullable=False)
    price_per_ticket = Column(Numeric(10, 2), nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    organizer = relationship("User", backref="organized_events")

    def __repr__(self):
        return f"<Event(id={self.id}, title='{self.title}', available_tickets={self.available_tickets})>"

    def to_dict(self):
        """
        Convert event instance to dictionary
        """
        return {
            "id": self.id,
            "organizer_id": self.organizer_id,
            "title": self.title,
            "description": self.description,
            "venue": self.venue,
            "start_datetime": self.start_datetime.isoformat() if self.start_datetime else None,
            "end_datetime": self.end_datetime.isoformat() if self.end_datetime else None,
            "total_tickets": self.total_tickets,
            "available_tickets": self.available_tickets,
            "price_per_ticket": float(self.price_per_ticket) if self.price_per_ticket else 0.0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def is_available_for_booking(self, requested_tickets: int) -> bool:
        """
        Check if requested number of tickets is available

        Args:
            requested_tickets: Number of tickets requested

        Returns:
            True if tickets are available, False otherwise
        """
        return self.available_tickets >= requested_tickets

    def reserve_tickets(self, num_tickets: int) -> None:
        """
        Reserve tickets by reducing available count

        Args:
            num_tickets: Number of tickets to reserve
        """
        if self.available_tickets >= num_tickets:
            self.available_tickets -= num_tickets
        else:
            raise ValueError("Insufficient tickets available")

    def release_tickets(self, num_tickets: int) -> None:
        """
        Release tickets by increasing available count

        Args:
            num_tickets: Number of tickets to release
        """
        self.available_tickets += num_tickets
        # Ensure we don't exceed total tickets
        if self.available_tickets > self.total_tickets:
            self.available_tickets = self.total_tickets