"""
Booking repository implementing Repository Pattern
Provides data access operations specific to Booking model
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

from app.models.booking import Booking, BookingStatus
from app.repositories.base import BaseRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)


class BookingRepository(BaseRepository[Booking]):
    """
    Repository for Booking model operations
    Extends BaseRepository with booking-specific methods
    """

    def __init__(self, db: Session):
        """
        Initialize booking repository

        Args:
            db: Database session
        """
        super().__init__(Booking, db)

    def get_by_customer_id(self, customer_id: int, skip: int = 0, limit: Optional[int] = None) -> List[Booking]:
        """
        Get bookings by customer ID with pagination

        Args:
            customer_id: Customer user ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of booking instances
        """
        try:
            query = self.db.query(Booking).filter(Booking.customer_id == customer_id).offset(skip)
            if limit:
                query = query.limit(limit)
            bookings = query.all()
            logger.debug(f"Found {len(bookings)} bookings for customer {customer_id}")
            return bookings
        except Exception as e:
            logger.error(f"Error getting bookings for customer {customer_id}: {str(e)}")
            raise

    def get_by_event_id(self, event_id: int, skip: int = 0, limit: Optional[int] = None) -> List[Booking]:
        """
        Get bookings by event ID with pagination

        Args:
            event_id: Event ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of booking instances
        """
        try:
            query = self.db.query(Booking).filter(Booking.event_id == event_id).offset(skip)
            if limit:
                query = query.limit(limit)
            bookings = query.all()
            logger.debug(f"Found {len(bookings)} bookings for event {event_id}")
            return bookings
        except Exception as e:
            logger.error(f"Error getting bookings for event {event_id}: {str(e)}")
            raise

    def get_confirmed_bookings_by_event(self, event_id: int) -> List[Booking]:
        """
        Get confirmed bookings for a specific event

        Args:
            event_id: Event ID

        Returns:
            List of confirmed booking instances
        """
        try:
            bookings = self.db.query(Booking).filter(
                and_(
                    Booking.event_id == event_id,
                    Booking.booking_status == BookingStatus.CONFIRMED
                )
            ).all()
            logger.debug(f"Found {len(bookings)} confirmed bookings for event {event_id}")
            return bookings
        except Exception as e:
            logger.error(f"Error getting confirmed bookings for event {event_id}: {str(e)}")
            raise

    def get_by_status(self, status: BookingStatus, skip: int = 0, limit: Optional[int] = None) -> List[Booking]:
        """
        Get bookings by status with pagination

        Args:
            status: Booking status
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of booking instances
        """
        try:
            query = self.db.query(Booking).filter(Booking.booking_status == status).offset(skip)
            if limit:
                query = query.limit(limit)
            bookings = query.all()
            logger.debug(f"Found {len(bookings)} bookings with status '{status}'")
            return bookings
        except Exception as e:
            logger.error(f"Error getting bookings by status '{status}': {str(e)}")
            raise

    def cancel_booking(self, booking_id: int) -> Optional[Booking]:
        """
        Cancel a booking by setting status to CANCELLED

        Args:
            booking_id: Booking ID

        Returns:
            Updated booking instance or None if not found
        """
        try:
            booking = self.get_by_id(booking_id)
            if not booking:
                logger.warning(f"No booking found with id {booking_id} for cancellation")
                return None

            if booking.booking_status == BookingStatus.CANCELLED:
                logger.warning(f"Booking {booking_id} is already cancelled")
                return booking

            old_status = booking.booking_status
            booking.booking_status = BookingStatus.CANCELLED
            self.db.commit()
            self.db.refresh(booking)

            logger.info(f"Cancelled booking {booking_id} (was {old_status})")
            return booking
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error cancelling booking {booking_id}: {str(e)}")
            raise

    def confirm_booking(self, booking_id: int) -> Optional[Booking]:
        """
        Confirm a booking by setting status to CONFIRMED

        Args:
            booking_id: Booking ID

        Returns:
            Updated booking instance or None if not found
        """
        try:
            booking = self.get_by_id(booking_id)
            if not booking:
                logger.warning(f"No booking found with id {booking_id} for confirmation")
                return None

            if booking.booking_status == BookingStatus.CONFIRMED:
                logger.info(f"Booking {booking_id} is already confirmed")
                return booking

            old_status = booking.booking_status
            booking.booking_status = BookingStatus.CONFIRMED
            self.db.commit()
            self.db.refresh(booking)

            logger.info(f"Confirmed booking {booking_id} (was {old_status})")
            return booking
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error confirming booking {booking_id}: {str(e)}")
            raise

    def get_recent_bookings(self, limit: int = 10) -> List[Booking]:
        """
        Get most recent bookings

        Args:
            limit: Maximum number of records to return

        Returns:
            List of recent booking instances
        """
        try:
            bookings = self.db.query(Booking).order_by(
                desc(Booking.created_at)
            ).limit(limit).all()
            logger.debug(f"Found {len(bookings)} recent bookings")
            return bookings
        except Exception as e:
            logger.error(f"Error getting recent bookings: {str(e)}")
            raise

    def get_customer_bookings_for_event(self, customer_id: int, event_id: int) -> List[Booking]:
        """
        Get all bookings for a specific customer and event

        Args:
            customer_id: Customer user ID
            event_id: Event ID

        Returns:
            List of booking instances
        """
        try:
            bookings = self.db.query(Booking).filter(
                and_(
                    Booking.customer_id == customer_id,
                    Booking.event_id == event_id
                )
            ).all()
            logger.debug(f"Found {len(bookings)} bookings for customer {customer_id} and event {event_id}")
            return bookings
        except Exception as e:
            logger.error(f"Error getting customer bookings for event: {str(e)}")
            raise