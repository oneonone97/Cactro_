"""
Booking API routes
Provides endpoints for booking management with role-based access control
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends, Query, BackgroundTasks

from app.models.user import User
from app.schemas.booking import BookingCreate, BookingResponse, BookingDetailResponse, BookingSummary
from app.services.booking_service import BookingService
from app.exceptions import EventBookingException
from app.api.deps import (
    get_booking_service_dependency,
    require_customer,
    require_any_authenticated
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Create router for booking endpoints
router = APIRouter()


@router.get("/", response_model=List[BookingSummary])
async def get_my_bookings(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, le=100, description="Maximum number of records to return"),
    booking_service: BookingService = Depends(get_booking_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> List[BookingSummary]:
    """
    Get bookings for the current user
    - Customers see their own bookings
    - Organizers see bookings for all their events

    Args:
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        booking_service: Booking service instance
        current_user: Authenticated user

    Returns:
        List of booking summaries
    """
    try:
        logger.info(f"Retrieving bookings for user: {current_user.username} (role: {current_user.role.value})")

        bookings = booking_service.get_user_bookings(current_user.id, skip, limit)

        logger.debug(f"Retrieved {len(bookings)} bookings for user {current_user.id}")
        return [BookingSummary.model_validate(booking) for booking in bookings]

    except Exception as e:
        logger.error(f"Error retrieving bookings for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve bookings"
        )


@router.get("/{booking_id}", response_model=BookingDetailResponse)
async def get_booking(
    booking_id: int,
    booking_service: BookingService = Depends(get_booking_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> BookingDetailResponse:
    """
    Get booking details by ID
    Users can only access bookings they're authorized to see

    Args:
        booking_id: Booking ID to retrieve
        booking_service: Booking service instance
        current_user: Authenticated user

    Returns:
        Booking details

    Raises:
        HTTPException: If booking not found or access denied
    """
    try:
        logger.info(f"Retrieving booking {booking_id} for user: {current_user.username}")

        booking = booking_service.get_booking_by_id(booking_id)

        if not booking:
            logger.warning(f"Booking not found: {booking_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )

        # Check access permissions
        has_access = False

        if current_user.role.name == "CUSTOMER":
            # Customers can only see their own bookings
            has_access = booking.customer_id == current_user.id
        else:
            # Organizers can see bookings for their events
            if booking.event and booking.event.organizer_id == current_user.id:
                has_access = True

        if not has_access:
            logger.warning(f"Access denied: user {current_user.id} cannot access booking {booking_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )

        logger.debug(f"Retrieved booking: ID {booking_id}")
        return BookingDetailResponse.model_validate(booking)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving booking {booking_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve booking"
        )


@router.post("/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking_data: BookingCreate,
    background_tasks: BackgroundTasks,
    booking_service: BookingService = Depends(get_booking_service_dependency),
    current_user: User = Depends(require_customer)
) -> BookingResponse:
    """
    Create a new booking (customers only)

    Args:
        booking_data: Booking creation data
        booking_service: Booking service instance
        current_user: Authenticated customer

    Returns:
        Created booking details

    Raises:
        HTTPException: If creation fails due to validation
    """
    try:
        logger.info(f"Creating booking for customer: {current_user.username}, event: {booking_data.event_id}")

        # Validate the booking request
        validation = booking_service.validate_booking_request(
            current_user.id,
            booking_data.event_id,
            booking_data.number_of_tickets
        )

        if not validation["valid"]:
            logger.warning(f"Booking validation failed: {validation.get('error', 'Unknown error')}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=validation["error"]
            )

        # Create the booking
        booking = booking_service.create_booking(booking_data, current_user.id, background_tasks)

        logger.info(f"Booking created successfully: ID {booking.id}")
        return BookingResponse.model_validate(booking)

    except EventBookingException:
        # Custom exceptions are handled by the global exception handler
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating booking: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create booking"
        )


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_booking(
    booking_id: int,
    background_tasks: BackgroundTasks,
    booking_service: BookingService = Depends(get_booking_service_dependency),
    current_user: User = Depends(require_customer)
) -> None:
    """
    Cancel a booking (customers can only cancel their own bookings)

    Args:
        booking_id: Booking ID to cancel
        booking_service: Booking service instance
        current_user: Authenticated customer

    Raises:
        HTTPException: If cancellation fails due to permissions or constraints
    """
    try:
        logger.info(f"Cancelling booking {booking_id} by customer: {current_user.username}")

        cancelled_booking = booking_service.cancel_booking(booking_id, current_user.id, background_tasks)

        if not cancelled_booking:
            logger.warning(f"Booking not found for cancellation: {booking_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )

        logger.info(f"Booking cancelled successfully: ID {booking_id}")

    except EventBookingException:
        # Custom exceptions are handled by the global exception handler
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling booking {booking_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel booking"
        )


@router.get("/event/{event_id}", response_model=List[BookingSummary])
async def get_bookings_for_event(
    event_id: int,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, le=100, description="Maximum number of records to return"),
    booking_service: BookingService = Depends(get_booking_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> List[BookingSummary]:
    """
    Get all bookings for a specific event
    Only the event organizer can access this endpoint

    Args:
        event_id: Event ID
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        booking_service: Booking service instance
        current_user: Authenticated user

    Returns:
        List of booking summaries for the event

    Raises:
        HTTPException: If user is not the event organizer
    """
    try:
        logger.info(f"Retrieving bookings for event {event_id} by user: {current_user.username}")

        # Verify user is the event organizer
        from app.repositories.event_repository import EventRepository
        event_repo = EventRepository(booking_service.event_repository.db)
        event = event_repo.get_by_id(event_id)

        if not event:
            logger.warning(f"Event not found: {event_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found"
            )

        if event.organizer_id != current_user.id:
            logger.warning(f"Access denied: user {current_user.id} is not organizer of event {event_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only event organizers can view bookings for their events"
            )

        bookings = booking_service.get_bookings_by_event(event_id, skip, limit)

        logger.debug(f"Retrieved {len(bookings)} bookings for event {event_id}")
        return [BookingSummary.model_validate(booking) for booking in bookings]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving bookings for event {event_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve event bookings"
        )