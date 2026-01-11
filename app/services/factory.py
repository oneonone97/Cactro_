"""
Service factory implementing Factory Pattern
Creates service instances with proper dependency injection
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.event_repository import EventRepository
from app.repositories.booking_repository import BookingRepository
from app.services.auth_service import AuthService
from app.services.event_service import EventService
from app.services.booking_service import BookingService


class ServiceFactory:
    """
    Factory class for creating service instances with dependencies
    Implements Factory Pattern for dependency injection
    """

    def __init__(self, db: Session):
        """
        Initialize factory with database session

        Args:
            db: Database session for repositories
        """
        self.db = db
        self._user_repo = None
        self._event_repo = None
        self._booking_repo = None

    @property
    def user_repository(self) -> UserRepository:
        """
        Lazy-loaded user repository instance

        Returns:
            UserRepository instance
        """
        if self._user_repo is None:
            self._user_repo = UserRepository(self.db)
        return self._user_repo

    @property
    def event_repository(self) -> EventRepository:
        """
        Lazy-loaded event repository instance

        Returns:
            EventRepository instance
        """
        if self._event_repo is None:
            self._event_repo = EventRepository(self.db)
        return self._event_repo

    @property
    def booking_repository(self) -> BookingRepository:
        """
        Lazy-loaded booking repository instance

        Returns:
            BookingRepository instance
        """
        if self._booking_repo is None:
            self._booking_repo = BookingRepository(self.db)
        return self._booking_repo

    def create_auth_service(self) -> AuthService:
        """
        Create AuthService instance with dependencies

        Returns:
            AuthService instance
        """
        return AuthService(
            user_repository=self.user_repository
        )

    def create_event_service(self) -> EventService:
        """
        Create EventService instance with dependencies

        Returns:
            EventService instance
        """
        return EventService(
            event_repository=self.event_repository,
            user_repository=self.user_repository
        )

    def create_booking_service(self) -> BookingService:
        """
        Create BookingService instance with dependencies

        Returns:
            BookingService instance
        """
        return BookingService(
            booking_repository=self.booking_repository,
            event_repository=self.event_repository,
            user_repository=self.user_repository
        )


def get_service_factory(db = Depends(get_db)) -> ServiceFactory:
    """
    Factory function to create ServiceFactory instance
    FastAPI dependency injection function

    Args:
        db: Database session (injected via Depends)

    Returns:
        ServiceFactory instance
    """
    return ServiceFactory(db)


def get_auth_service(service_factory: ServiceFactory) -> AuthService:
    """
    Dependency injection function for AuthService

    Args:
        service_factory: Service factory instance

    Returns:
        AuthService instance
    """
    return service_factory.create_auth_service()


def get_event_service(service_factory: ServiceFactory) -> EventService:
    """
    Dependency injection function for EventService

    Args:
        service_factory: Service factory instance

    Returns:
        EventService instance
    """
    return service_factory.create_event_service()


def get_booking_service(service_factory: ServiceFactory) -> BookingService:
    """
    Dependency injection function for BookingService

    Args:
        service_factory: Service factory instance

    Returns:
        BookingService instance
    """
    return service_factory.create_booking_service()