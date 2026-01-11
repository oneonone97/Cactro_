"""
Booking service implementing business logic for booking management
Handles booking creation, validation, and ticket management
"""

from typing import List, Optional
from decimal import Decimal
from fastapi import BackgroundTasks

from app.models.booking import Booking, BookingStatus
from app.models.user import User, UserRole
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.schemas.booking import BookingCreate, BookingUpdate, BookingResponse, BookingSummary
from app.exceptions import NotFoundError, ValidationError, AuthorizationError
from app.tasks.email_tasks import send_booking_confirmation_email, send_booking_cancellation_email
from app.utils.logger import get_logger

logger = get_logger(__name__)


class BookingService:
    """
    Service for booking-related business logic
    Handles booking operations with ticket availability and business rules
    """

    def __init__(
        self,
        booking_repository: BookingRepository,
        event_repository: EventRepository,
        user_repository: UserRepository
    ):
        """
        Initialize booking service with dependencies

        Args:
            booking_repository: Booking repository instance
            event_repository: Event repository instance
            user_repository: User repository instance
        """
        self.booking_repository = booking_repository
        self.event_repository = event_repository
        self.user_repository = user_repository

    def create_booking(self, booking_data: BookingCreate, customer_id: int, background_tasks: BackgroundTasks) -> Booking:
        """
        Create a new booking with ticket validation

        Args:
            booking_data: Booking creation data
            customer_id: ID of the customer making the booking

        Returns:
            Created booking instance

        Raises:
            ValueError: If validation fails (event not found, insufficient tickets, etc.)
        """
        logger.info(f"Creating booking for customer {customer_id}, event {booking_data.event_id}, tickets {booking_data.number_of_tickets}")

        # Verify customer exists and has correct role
        customer = self.user_repository.get_by_id(customer_id)
        if not customer:
            logger.warning(f"Booking creation failed: customer {customer_id} not found")
            raise NotFoundError("Customer", customer_id)

        if customer.role != UserRole.CUSTOMER:
            logger.warning(f"Booking creation failed: user {customer_id} is not a customer")
            raise AuthorizationError("Only customers can create bookings")

        # Get event with row-level locking to prevent race conditions
        # This ensures no other transaction can modify the event while we're booking
        event = self.booking_repository.db.query(self.event_repository.model).with_for_update().filter(
            self.event_repository.model.id == booking_data.event_id
        ).first()

        if not event:
            logger.warning(f"Booking creation failed: event {booking_data.event_id} not found")
            raise NotFoundError("Event", booking_data.event_id)

        # Check ticket availability (now with exclusive lock)
        if not event.is_available_for_booking(booking_data.number_of_tickets):
            logger.warning(f"Booking creation failed: insufficient tickets for event {booking_data.event_id}")
            raise ValidationError(f"Only {event.available_tickets} tickets available, requested {booking_data.number_of_tickets}")

        # Calculate total amount
        total_amount = float(event.price_per_ticket) * booking_data.number_of_tickets

        # Use single transaction for both ticket reservation and booking creation
        # This ensures atomicity - both operations succeed or both fail
        # Note: SQLAlchemy sessions already manage transactions automatically
        try:
            # Reserve tickets (modifies event in current transaction)
            event.reserve_tickets(booking_data.number_of_tickets)

            # Create the booking instance directly
            booking = Booking(
                customer_id=customer_id,
                event_id=booking_data.event_id,
                number_of_tickets=booking_data.number_of_tickets,
                total_amount=Decimal(str(total_amount)),  # Ensure proper decimal conversion
                booking_status=BookingStatus.CONFIRMED
            )
            self.booking_repository.db.add(booking)
            self.booking_repository.db.flush()  # Flush to get the ID without committing
            
            # Commit the transaction (both ticket reservation and booking creation)
            self.booking_repository.db.commit()
            self.booking_repository.db.refresh(booking)  # Refresh to get generated fields

            logger.info(
                f"Booking created successfully with atomic transaction: ID {booking.id}, customer {customer_id}, event {booking_data.event_id}",
                extra={
                    'booking_id': booking.id,
                    'customer_id': customer_id,
                    'event_id': booking_data.event_id,
                    'number_of_tickets': booking_data.number_of_tickets,
                    'total_amount': float(total_amount)
                }
            )

            # Transaction committed successfully, now trigger background task
            # REQUIREMENT: Background Task 1 - Booking Confirmation Email
            logger.info("="*80)
            logger.info("REQUIREMENT: Triggering Background Task 1 - Booking Confirmation Email")
            logger.info(f"Booking ID: {booking.id}, Customer: {customer.email}, Event: {event.title}")
            logger.info("="*80)
            
            background_tasks.add_task(
                send_booking_confirmation_email,
                booking_id=booking.id,
                customer_email=customer.email,
                customer_name=customer.username,
                event_title=event.title,
                event_venue=event.venue,
                event_datetime=event.start_datetime.isoformat() if event.start_datetime else "TBD",
                number_of_tickets=booking_data.number_of_tickets,
                total_amount=float(total_amount)
            )
            
            logger.info("Background Task 1 queued successfully - will execute after response is sent")

            return booking

        except Exception as e:
            self.booking_repository.db.rollback()  # Rollback on error
            logger.error(f"Error creating booking with atomic transaction: {str(e)}", exc_info=True)
            # Include actual error in message for debugging
            raise ValidationError(f"Failed to create booking: {str(e)}")

    def get_booking_by_id(self, booking_id: int) -> Optional[Booking]:
        """
        Get booking by ID

        Args:
            booking_id: Booking ID

        Returns:
            Booking instance or None if not found
        """
        booking = self.booking_repository.get_by_id(booking_id)
        if booking:
            logger.debug(f"Retrieved booking: ID {booking_id}")
        else:
            logger.debug(f"No booking found with ID: {booking_id}")
        return booking

    def get_user_bookings(self, user_id: int, skip: int = 0, limit: Optional[int] = None) -> List[Booking]:
        """
        Get bookings for a user (different logic based on role)

        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of booking instances
        """
        user = self.user_repository.get_by_id(user_id)
        if not user:
            logger.warning(f"Cannot get bookings: user {user_id} not found")
            return []

        if user.role == UserRole.CUSTOMER:
            # Customers see their own bookings
            bookings = self.booking_repository.get_by_customer_id(user_id, skip, limit)
            logger.debug(f"Retrieved {len(bookings)} bookings for customer {user_id}")
        else:
            # Organizers see bookings for all their events
            organizer_events = self.event_repository.get_by_organizer_id(user_id)
            event_ids = [event.id for event in organizer_events]

            bookings = []
            for event_id in event_ids:
                event_bookings = self.booking_repository.get_by_event_id(event_id, skip, limit)
                bookings.extend(event_bookings)

            logger.debug(f"Retrieved {len(bookings)} bookings for organizer {user_id}'s events")

        return bookings

    def get_bookings_by_event(self, event_id: int, skip: int = 0, limit: Optional[int] = None) -> List[Booking]:
        """
        Get all bookings for a specific event

        Args:
            event_id: Event ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of booking instances for the event
        """
        bookings = self.booking_repository.get_by_event_id(event_id, skip, limit)
        logger.debug(f"Retrieved {len(bookings)} bookings for event {event_id}")
        return bookings

    def cancel_booking(self, booking_id: int, user_id: int, background_tasks: BackgroundTasks) -> Optional[Booking]:
        """
        Cancel a booking (customers can cancel their own bookings)

        Args:
            booking_id: Booking ID
            user_id: User ID making the cancellation

        Returns:
            Updated booking instance or None if not found

        Raises:
            ValueError: If user doesn't own the booking or booking cannot be cancelled
        """
        logger.info(f"Cancelling booking {booking_id} by user {user_id}")

        # Get the booking
        booking = self.get_booking_by_id(booking_id)
        if not booking:
            logger.warning(f"Booking cancellation failed: booking {booking_id} not found")
            return None

        # Verify user owns the booking
        if booking.customer_id != user_id:
            logger.warning(f"Booking cancellation failed: user {user_id} doesn't own booking {booking_id}")
            raise AuthorizationError("You can only cancel your own bookings")

        # Check if booking can be cancelled
        if booking.booking_status != BookingStatus.CONFIRMED:
            logger.warning(f"Booking cancellation failed: booking {booking_id} is not confirmed")
            raise ValidationError("Only confirmed bookings can be cancelled")

        # Cancel the booking
        cancelled_booking = self.booking_repository.cancel_booking(booking_id)

        if cancelled_booking:
            # Release the tickets back to availability
            try:
                self.event_repository.increase_available_tickets(
                    booking.event_id,
                    booking.number_of_tickets
                )
                logger.info(f"Released {booking.number_of_tickets} tickets back to event {booking.event_id}")
            except Exception as e:
                logger.error(f"Error releasing tickets for cancelled booking {booking_id}: {str(e)}")
                # Don't fail the cancellation if ticket release fails

            # Trigger background task for booking cancellation email
            background_tasks.add_task(
                send_booking_cancellation_email,
                booking_id=booking_id,
                customer_email=booking.customer.email,
                customer_name=booking.customer.username,
                event_title=booking.event.title,
                refund_amount=float(booking.total_amount)
            )

        logger.info(
            f"Booking cancelled successfully: ID {booking_id}",
            extra={
                'booking_id': booking_id,
                'customer_id': cancelled_booking.customer_id if cancelled_booking else None,
                'event_id': cancelled_booking.event_id if cancelled_booking else None,
                'number_of_tickets': cancelled_booking.number_of_tickets if cancelled_booking else None
            }
        )
        return cancelled_booking

    def get_customer_bookings_for_event(self, customer_id: int, event_id: int) -> List[Booking]:
        """
        Get all bookings for a specific customer and event

        Args:
            customer_id: Customer user ID
            event_id: Event ID

        Returns:
            List of booking instances
        """
        bookings = self.booking_repository.get_customer_bookings_for_event(customer_id, event_id)
        logger.debug(f"Retrieved {len(bookings)} bookings for customer {customer_id} and event {event_id}")
        return bookings

    def validate_booking_request(self, customer_id: int, event_id: int, num_tickets: int) -> dict:
        """
        Validate a booking request without creating the booking

        Args:
            customer_id: Customer user ID
            event_id: Event ID
            num_tickets: Number of tickets requested

        Returns:
            Validation result dictionary with 'valid' boolean and optional 'error' message
        """
        try:
            # Check if customer exists and is a customer
            customer = self.user_repository.get_by_id(customer_id)
            if not customer or customer.role != UserRole.CUSTOMER:
                return {"valid": False, "error": "Invalid customer"}

            # Check if event exists
            event = self.event_repository.get_by_id(event_id)
            if not event:
                return {"valid": False, "error": "Event not found"}

            # Check ticket availability
            if not event.is_available_for_booking(num_tickets):
                return {"valid": False, "error": f"Only {event.available_tickets} tickets available"}

            # Check if customer already has bookings for this event
            existing_bookings = self.get_customer_bookings_for_event(customer_id, event_id)
            if existing_bookings:
                logger.warning(f"Customer {customer_id} already has bookings for event {event_id}")
                # Allow multiple bookings for now, but log it

            return {"valid": True}

        except Exception as e:
            logger.error(f"Error validating booking request: {str(e)}")
            return {"valid": False, "error": "Validation failed"}

    def calculate_booking_amount(self, event_id: int, num_tickets: int) -> Optional[Decimal]:
        """
        Calculate total booking amount for an event and ticket count

        Args:
            event_id: Event ID
            num_tickets: Number of tickets

        Returns:
            Total amount or None if event not found
        """
        event = self.event_repository.get_by_id(event_id)
        if not event:
            return None

        return event.price_per_ticket * num_tickets