"""
Event API routes
Provides endpoints for event management with role-based access control
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends, Query, BackgroundTasks

from app.models.user import User
from app.schemas.event import EventCreate, EventUpdate, EventResponse, EventSummary
from app.services.event_service import EventService
from app.exceptions import EventBookingException
from app.api.deps import (
    get_event_service_dependency,
    require_organizer,
    require_any_authenticated
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Create router for event endpoints
router = APIRouter()


@router.get("/", response_model=List[EventSummary])
async def get_events(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, le=100, description="Maximum number of records to return"),
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> List[EventSummary]:
    """
    Get all events (available to all authenticated users)

    Args:
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        event_service: Event service instance
        current_user: Authenticated user

    Returns:
        List of event summaries
    """
    try:
        logger.info(f"Retrieving events for user: {current_user.username}")

        events = event_service.get_available_events(skip, limit)

        logger.debug(f"Retrieved {len(events)} events")
        return [EventSummary.model_validate(event) for event in events]

    except Exception as e:
        logger.error(f"Error retrieving events: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve events"
        )


@router.get("/upcoming", response_model=List[EventSummary])
async def get_upcoming_events(
    limit: Optional[int] = Query(10, ge=1, le=50, description="Maximum number of records to return"),
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> List[EventSummary]:
    """
    Get upcoming events (available to all authenticated users)

    Args:
        limit: Maximum number of records to return
        event_service: Event service instance
        current_user: Authenticated user

    Returns:
        List of upcoming event summaries
    """
    try:
        logger.info(f"Retrieving upcoming events for user: {current_user.username}")

        events = event_service.get_upcoming_events(limit)

        logger.debug(f"Retrieved {len(events)} upcoming events")
        return [EventSummary.model_validate(event) for event in events]

    except Exception as e:
        logger.error(f"Error retrieving upcoming events: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve upcoming events"
        )


@router.get("/my-events", response_model=List[EventSummary])
async def get_my_events(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, le=100, description="Maximum number of records to return"),
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_organizer)
) -> List[EventSummary]:
    """
    Get events created by the current organizer

    Args:
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        event_service: Event service instance
        current_user: Authenticated organizer

    Returns:
        List of event summaries created by the organizer
    """
    try:
        logger.info(f"Retrieving events for organizer: {current_user.username}")

        events = event_service.get_events_by_organizer(current_user.id, skip, limit)

        logger.debug(f"Retrieved {len(events)} events for organizer {current_user.id}")
        return [EventSummary.model_validate(event) for event in events]

    except Exception as e:
        logger.error(f"Error retrieving organizer events: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve your events"
        )


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> EventResponse:
    """
    Get event details by ID

    Args:
        event_id: Event ID to retrieve
        event_service: Event service instance
        current_user: Authenticated user

    Returns:
        Event details

    Raises:
        HTTPException: If event not found
    """
    try:
        logger.info(f"Retrieving event {event_id} for user: {current_user.username}")

        event = event_service.get_event_by_id(event_id)

        if not event:
            logger.warning(f"Event not found: {event_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found"
            )

        logger.debug(f"Retrieved event: {event.title} (ID: {event_id})")
        return EventResponse.model_validate(event)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving event {event_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve event"
        )


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventCreate,
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_organizer)
) -> EventResponse:
    """
    Create a new event (organizers only)

    Args:
        event_data: Event creation data
        event_service: Event service instance
        current_user: Authenticated organizer

    Returns:
        Created event details

    Raises:
        HTTPException: If creation fails due to validation
    """
    try:
        logger.info(f"Creating event '{event_data.title}' for organizer: {current_user.username}")

        event = event_service.create_event(event_data, current_user.id)

        logger.info(f"Event created successfully: {event.title} (ID: {event.id})")
        return EventResponse.model_validate(event)

    except EventBookingException:
        # Custom exceptions are handled by the global exception handler
        raise
    except Exception as e:
        logger.error(f"Error creating event: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create event"
        )


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    event_data: EventUpdate,
    background_tasks: BackgroundTasks,
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_organizer)
) -> EventResponse:
    """
    Update an event (organizers only, must own the event)

    Args:
        event_id: Event ID to update
        event_data: Updated event data
        event_service: Event service instance
        current_user: Authenticated organizer

    Returns:
        Updated event details

    Raises:
        HTTPException: If update fails due to validation or permissions
    """
    try:
        logger.info(f"Updating event {event_id} by organizer: {current_user.username}")

        event = event_service.update_event(event_id, event_data, current_user.id, background_tasks)

        if not event:
            logger.warning(f"Event not found for update: {event_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found"
            )

        logger.info(f"Event updated successfully: {event.title} (ID: {event_id})")
        return EventResponse.model_validate(event)

    except EventBookingException:
        # Custom exceptions are handled by the global exception handler
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating event {event_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update event"
        )


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_organizer)
) -> None:
    """
    Delete an event (organizers only, must own the event)

    Args:
        event_id: Event ID to delete
        event_service: Event service instance
        current_user: Authenticated organizer

    Raises:
        HTTPException: If deletion fails due to permissions or constraints
    """
    try:
        logger.info(f"Deleting event {event_id} by organizer: {current_user.username}")

        deleted = event_service.delete_event(event_id, current_user.id)

        if not deleted:
            logger.warning(f"Event not found for deletion: {event_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found"
            )

        logger.info(f"Event deleted successfully: ID {event_id}")

    except EventBookingException:
        # Custom exceptions are handled by the global exception handler
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting event {event_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete event"
        )


@router.get("/search/", response_model=List[EventSummary])
async def search_events(
    q: str = Query(..., min_length=1, max_length=100, description="Search query"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, le=100, description="Maximum number of records to return"),
    event_service: EventService = Depends(get_event_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> List[EventSummary]:
    """
    Search events by title or description

    Args:
        q: Search query string
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        event_service: Event service instance
        current_user: Authenticated user

    Returns:
        List of matching event summaries
    """
    try:
        logger.info(f"Searching events with query '{q}' for user: {current_user.username}")

        events = event_service.search_events(q, skip, limit)

        logger.debug(f"Found {len(events)} events matching query '{q}'")
        return [EventSummary.model_validate(event) for event in events]

    except Exception as e:
        logger.error(f"Error searching events with query '{q}': {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search events"
        )