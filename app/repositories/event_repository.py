"""
Event repository implementing Repository Pattern
Provides data access operations specific to Event model
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.models.event import Event
from app.repositories.base import BaseRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)


class EventRepository(BaseRepository[Event]):
    """
    Repository for Event model operations
    Extends BaseRepository with event-specific methods
    """

    def __init__(self, db: Session):
        """
        Initialize event repository

        Args:
            db: Database session
        """
        super().__init__(Event, db)

    def get_by_organizer_id(self, organizer_id: int, skip: int = 0, limit: Optional[int] = None) -> List[Event]:
        """
        Get events by organizer ID with pagination

        Args:
            organizer_id: Organizer user ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of event instances
        """
        try:
            query = self.db.query(Event).filter(Event.organizer_id == organizer_id).offset(skip)
            if limit:
                query = query.limit(limit)
            events = query.all()
            logger.debug(f"Found {len(events)} events for organizer {organizer_id}")
            return events
        except Exception as e:
            logger.error(f"Error getting events for organizer {organizer_id}: {str(e)}")
            raise

    def get_upcoming_events(self, limit: Optional[int] = None) -> List[Event]:
        """
        Get upcoming events (starting after current time)

        Args:
            limit: Maximum number of records to return

        Returns:
            List of upcoming event instances
        """
        try:
            now = datetime.utcnow()
            query = self.db.query(Event).filter(
                Event.start_datetime > now
            ).order_by(Event.start_datetime)

            if limit:
                query = query.limit(limit)

            events = query.all()
            logger.debug(f"Found {len(events)} upcoming events")
            return events
        except Exception as e:
            logger.error(f"Error getting upcoming events: {str(e)}")
            raise

    def get_available_events(self, skip: int = 0, limit: Optional[int] = None) -> List[Event]:
        """
        Get events with available tickets

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of events with available tickets
        """
        try:
            query = self.db.query(Event).filter(
                Event.available_tickets > 0
            ).offset(skip)

            if limit:
                query = query.limit(limit)

            events = query.all()
            logger.debug(f"Found {len(events)} events with available tickets")
            return events
        except Exception as e:
            logger.error(f"Error getting available events: {str(e)}")
            raise

    def update_available_tickets(self, event_id: int, new_count: int) -> Optional[Event]:
        """
        Update available tickets count for an event

        Args:
            event_id: Event ID
            new_count: New available tickets count

        Returns:
            Updated event instance or None if not found
        """
        try:
            event = self.get_by_id(event_id)
            if not event:
                logger.warning(f"No event found with id {event_id} for ticket update")
                return None

            old_count = event.available_tickets
            event.available_tickets = new_count
            self.db.commit()
            self.db.refresh(event)

            logger.info(f"Updated event {event_id} tickets from {old_count} to {new_count}")
            return event
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating tickets for event {event_id}: {str(e)}")
            raise

    def decrease_available_tickets(self, event_id: int, count: int) -> Optional[Event]:
        """
        Decrease available tickets count (for booking)

        Args:
            event_id: Event ID
            count: Number of tickets to reserve

        Returns:
            Updated event instance or None if not found or insufficient tickets
        """
        try:
            # Get event with row-level locking to prevent race conditions
            event = self.db.query(Event).with_for_update().filter(Event.id == event_id).first()
            if not event:
                logger.warning(f"No event found with id {event_id} for ticket decrease")
                return None

            if event.available_tickets < count:
                logger.warning(f"Insufficient tickets for event {event_id}: requested {count}, available {event.available_tickets}")
                return None

            event.available_tickets -= count
            self.db.commit()
            self.db.refresh(event)

            logger.info(f"Decreased tickets for event {event_id} by {count}, now available: {event.available_tickets}")
            return event
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error decreasing tickets for event {event_id}: {str(e)}")
            raise

    def increase_available_tickets(self, event_id: int, count: int) -> Optional[Event]:
        """
        Increase available tickets count (for cancellation)

        Args:
            event_id: Event ID
            count: Number of tickets to release

        Returns:
            Updated event instance or None if not found
        """
        try:
            event = self.get_by_id(event_id)
            if not event:
                logger.warning(f"No event found with id {event_id} for ticket increase")
                return None

            old_count = event.available_tickets
            event.available_tickets += count

            # Ensure we don't exceed total tickets
            if event.available_tickets > event.total_tickets:
                event.available_tickets = event.total_tickets

            self.db.commit()
            self.db.refresh(event)

            logger.info(f"Increased tickets for event {event_id} by {count}, now available: {event.available_tickets}")
            return event
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error increasing tickets for event {event_id}: {str(e)}")
            raise

    def search_events(self, query: str, skip: int = 0, limit: Optional[int] = None) -> List[Event]:
        """
        Search events by title or description

        Args:
            query: Search query string
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of matching event instances
        """
        try:
            search_filter = f"%{query}%"
            events_query = self.db.query(Event).filter(
                or_(
                    Event.title.ilike(search_filter),
                    Event.description.ilike(search_filter)
                )
            ).offset(skip)

            if limit:
                events_query = events_query.limit(limit)

            events = events_query.all()
            logger.debug(f"Found {len(events)} events matching query '{query}'")
            return events
        except Exception as e:
            logger.error(f"Error searching events with query '{query}': {str(e)}")
            raise