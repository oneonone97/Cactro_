"""
Event service implementing business logic for event management
Handles CRUD operations and business rules for events
"""

from typing import List, Optional
from datetime import datetime, timezone
from fastapi import BackgroundTasks

from app.models.event import Event
from app.models.user import User, UserRole
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.repositories.booking_repository import BookingRepository
from app.schemas.event import EventCreate, EventUpdate, EventResponse, EventSummary
from app.exceptions import NotFoundError, ValidationError, AuthorizationError, BusinessLogicError
from app.tasks.notification_tasks import notify_event_update
from app.utils.logger import get_logger

logger = get_logger(__name__)


class EventService:
    """
    Service for event-related business logic
    Handles event CRUD operations with business rules enforcement
    """

    def __init__(
        self,
        event_repository: EventRepository,
        user_repository: UserRepository
    ):
        """
        Initialize event service with dependencies

        Args:
            event_repository: Event repository instance
            user_repository: User repository instance
        """
        self.event_repository = event_repository
        self.user_repository = user_repository
        # Initialize booking repository for notifications
        self.booking_repository = BookingRepository(event_repository.db)

    def create_event(self, event_data: EventCreate, organizer_id: int) -> Event:
        """
        Create a new event

        Args:
            event_data: Event creation data
            organizer_id: ID of the organizer creating the event

        Returns:
            Created event instance

        Raises:
            ValueError: If organizer not found or validation fails
        """
        logger.info(f"Creating event '{event_data.title}' for organizer {organizer_id}")

        # Verify organizer exists and has correct role
        organizer = self.user_repository.get_by_id(organizer_id)
        if not organizer:
            logger.warning(f"Event creation failed: organizer {organizer_id} not found")
            raise NotFoundError("Organizer", organizer_id)

        if organizer.role != UserRole.ORGANIZER:
            logger.warning(f"Event creation failed: user {organizer_id} is not an organizer")
            raise AuthorizationError("Only organizers can create events")

        # Validate event timing
        # Use timezone-aware datetime for comparison
        now = datetime.now(timezone.utc)
        # Ensure start_datetime is timezone-aware for comparison
        start_dt = event_data.start_datetime
        if start_dt.tzinfo is None:
            # If naive, assume UTC
            start_dt = start_dt.replace(tzinfo=timezone.utc)
        if start_dt <= now:
            logger.warning("Event creation failed: start time must be in the future")
            raise ValidationError("Event start time must be in the future")

        # Create the event
        event = self.event_repository.create(
            organizer_id=organizer_id,
            title=event_data.title,
            description=event_data.description,
            venue=event_data.venue,
            start_datetime=event_data.start_datetime,
            end_datetime=event_data.end_datetime,
            total_tickets=event_data.total_tickets,
            available_tickets=event_data.total_tickets,  # Initially all tickets available
            price_per_ticket=event_data.price_per_ticket
        )

        logger.info(f"Event created successfully: {event.title} (ID: {event.id})")
        return event

    def get_event_by_id(self, event_id: int) -> Optional[Event]:
        """
        Get event by ID

        Args:
            event_id: Event ID

        Returns:
            Event instance or None if not found
        """
        event = self.event_repository.get_by_id(event_id)
        if event:
            logger.debug(f"Retrieved event: {event.title} (ID: {event_id})")
        else:
            logger.debug(f"No event found with ID: {event_id}")
        return event

    def get_all_events(self, skip: int = 0, limit: Optional[int] = None) -> List[Event]:
        """
        Get all events with pagination

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of event instances
        """
        events = self.event_repository.get_all(skip, limit)
        logger.debug(f"Retrieved {len(events)} events")
        return events

    def get_available_events(self, skip: int = 0, limit: Optional[int] = None) -> List[Event]:
        """
        Get events with available tickets

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of events with available tickets
        """
        events = self.event_repository.get_available_events(skip, limit)
        logger.debug(f"Retrieved {len(events)} events with available tickets")
        return events

    def get_upcoming_events(self, limit: Optional[int] = None) -> List[Event]:
        """
        Get upcoming events

        Args:
            limit: Maximum number of records to return

        Returns:
            List of upcoming event instances
        """
        events = self.event_repository.get_upcoming_events(limit)
        logger.debug(f"Retrieved {len(events)} upcoming events")
        return events

    def get_events_by_organizer(self, organizer_id: int, skip: int = 0, limit: Optional[int] = None) -> List[Event]:
        """
        Get events by organizer ID

        Args:
            organizer_id: Organizer user ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of event instances for the organizer
        """
        events = self.event_repository.get_by_organizer_id(organizer_id, skip, limit)
        logger.debug(f"Retrieved {len(events)} events for organizer {organizer_id}")
        return events

    def update_event(self, event_id: int, event_data: EventUpdate, organizer_id: int, background_tasks: BackgroundTasks) -> Optional[Event]:
        """
        Update an event

        Args:
            event_id: Event ID to update
            event_data: Updated event data
            organizer_id: ID of the organizer making the update

        Returns:
            Updated event instance or None if not found

        Raises:
            ValueError: If organizer doesn't own the event or validation fails
        """
        logger.info(f"Updating event {event_id} by organizer {organizer_id}")

        # Get existing event
        event = self.get_event_by_id(event_id)
        if not event:
            logger.warning(f"Event update failed: event {event_id} not found")
            return None

        # Verify organizer owns the event
        if event.organizer_id != organizer_id:
            logger.warning(f"Event update failed: organizer {organizer_id} doesn't own event {event_id}")
            raise AuthorizationError("You can only update your own events")

        # Prepare update data
        update_data = {}

        # Handle ticket updates with validation
        if event_data.total_tickets is not None:
            if event_data.total_tickets < (event.total_tickets - event.available_tickets):
                logger.warning(f"Event update failed: cannot reduce total tickets below already booked amount")
                raise BusinessLogicError("Cannot reduce total tickets below already booked amount")

            # Update available tickets proportionally
            booked_tickets = event.total_tickets - event.available_tickets
            new_available_tickets = event_data.total_tickets - booked_tickets

            update_data["total_tickets"] = event_data.total_tickets
            update_data["available_tickets"] = new_available_tickets

        # Handle other fields
        if event_data.title is not None:
            update_data["title"] = event_data.title
        if event_data.description is not None:
            update_data["description"] = event_data.description
        if event_data.venue is not None:
            update_data["venue"] = event_data.venue
        if event_data.start_datetime is not None:
            update_data["start_datetime"] = event_data.start_datetime
        if event_data.end_datetime is not None:
            update_data["end_datetime"] = event_data.end_datetime
        if event_data.price_per_ticket is not None:
            update_data["price_per_ticket"] = event_data.price_per_ticket

        # Track updated fields for notifications
        updated_fields = list(update_data.keys())

        # Update the event
        updated_event = self.event_repository.update(event_id, **update_data)

        if updated_event and updated_fields:
            # Get all confirmed bookings for this event to notify customers
            confirmed_bookings = self.booking_repository.get_confirmed_bookings_by_event(event_id)

            if confirmed_bookings:
                # Prepare customer notification data
                customer_notifications = []
                organizer = self.user_repository.get_by_id(organizer_id)

                for booking in confirmed_bookings:
                    customer_notifications.append({
                        "email": booking.customer.email,
                        "name": booking.customer.username,
                        "booking_id": booking.id,
                        "number_of_tickets": booking.number_of_tickets,
                        "total_amount": float(booking.total_amount)
                    })

                # REQUIREMENT: Background Task 2 - Event Update Notification
                logger.info("="*80)
                logger.info("REQUIREMENT: Triggering Background Task 2 - Event Update Notification")
                logger.info(f"Event ID: {event_id}, Event: {updated_event.title}")
                logger.info(f"Updated Fields: {updated_fields}")
                logger.info(f"Customers to Notify: {len(customer_notifications)}")
                logger.info("="*80)
                
                # Trigger background task for event update notifications
                background_tasks.add_task(
                    notify_event_update,
                    event_id=event_id,
                    event_title=updated_event.title,
                    organizer_name=organizer.username if organizer else "Event Organizer",
                    updated_fields=updated_fields,
                    customer_notifications=customer_notifications
                )
                
                logger.info("Background Task 2 queued successfully - will execute after response is sent")

            logger.info(
                f"Event updated successfully: {updated_event.title} (ID: {event_id})",
                extra={
                    'event_id': event_id,
                    'event_title': updated_event.title,
                    'organizer_id': organizer_id,
                    'updated_fields': updated_fields
                }
            )

        return updated_event

    def delete_event(self, event_id: int, organizer_id: int) -> bool:
        """
        Delete an event

        Args:
            event_id: Event ID to delete
            organizer_id: ID of the organizer making the deletion

        Returns:
            True if deleted, False if not found

        Raises:
            ValueError: If organizer doesn't own the event
        """
        logger.info(f"Deleting event {event_id} by organizer {organizer_id}")

        # Get existing event
        event = self.get_event_by_id(event_id)
        if not event:
            logger.warning(f"Event deletion failed: event {event_id} not found")
            return False

        # Verify organizer owns the event
        if event.organizer_id != organizer_id:
            logger.warning(f"Event deletion failed: organizer {organizer_id} doesn't own event {event_id}")
            raise AuthorizationError("You can only delete your own events")

        # Check if event has bookings
        from app.repositories.booking_repository import BookingRepository
        # Note: In a real implementation, we'd inject this dependency
        # For now, we'll create it here (this could be improved)
        booking_repo = BookingRepository(self.event_repository.db)
        existing_bookings = booking_repo.get_by_event_id(event_id)

        if existing_bookings:
            logger.warning(f"Event deletion failed: event {event_id} has existing bookings")
            raise BusinessLogicError("Cannot delete event with existing bookings")

        # Delete the event
        deleted = self.event_repository.delete(event_id)

        if deleted:
            logger.info(f"Event deleted successfully: ID {event_id}")

        return deleted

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
        events = self.event_repository.search_events(query, skip, limit)
        logger.debug(f"Found {len(events)} events matching query '{query}'")
        return events

    def check_ticket_availability(self, event_id: int, requested_tickets: int) -> bool:
        """
        Check if requested number of tickets is available for an event

        Args:
            event_id: Event ID
            requested_tickets: Number of tickets requested

        Returns:
            True if tickets are available, False otherwise
        """
        event = self.get_event_by_id(event_id)
        if not event:
            return False

        available = event.is_available_for_booking(requested_tickets)
        logger.debug(f"Ticket availability check for event {event_id}: requested {requested_tickets}, available {available}")
        return available

    def reserve_tickets(self, event_id: int, num_tickets: int) -> Optional[Event]:
        """
        Reserve tickets for an event

        Args:
            event_id: Event ID
            num_tickets: Number of tickets to reserve

        Returns:
            Updated event instance or None if not available
        """
        try:
            event = self.event_repository.decrease_available_tickets(event_id, num_tickets)
            if event:
                logger.info(f"Reserved {num_tickets} tickets for event {event_id}")
            return event
        except Exception as e:
            logger.error(f"Error reserving tickets for event {event_id}: {str(e)}")
            return None

    def release_tickets(self, event_id: int, num_tickets: int) -> Optional[Event]:
        """
        Release tickets back to availability

        Args:
            event_id: Event ID
            num_tickets: Number of tickets to release

        Returns:
            Updated event instance or None if not found
        """
        try:
            event = self.event_repository.increase_available_tickets(event_id, num_tickets)
            if event:
                logger.info(f"Released {num_tickets} tickets for event {event_id}")
            return event
        except Exception as e:
            logger.error(f"Error releasing tickets for event {event_id}: {str(e)}")
            return None