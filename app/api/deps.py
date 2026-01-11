"""
API dependencies for authentication and authorization
Implements Strategy Pattern for role-based access control
"""

from typing import Generator, Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError

from app.database import get_db
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import TokenData
from app.services.factory import get_service_factory, ServiceFactory
from app.utils.security import verify_token
from app.utils.logger import get_logger

logger = get_logger(__name__)

# OAuth2 scheme for token authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token

    Args:
        token: JWT access token
        db: Database session

    Returns:
        User instance

    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Verify and decode token
        token_data = verify_token(token)
        if token_data is None:
            logger.warning("Token verification failed")
            raise credentials_exception

        # Get user from database
        user_repo = UserRepository(db)
        user = user_repo.get_by_username(token_data.username)

        if user is None:
            logger.warning(f"User not found for token: {token_data.username}")
            raise credentials_exception

        logger.debug(f"Current user authenticated: {user.username}")
        return user

    except JWTError as e:
        logger.warning(f"JWT error during token verification: {str(e)}")
        raise credentials_exception
    except Exception as e:
        logger.error(f"Unexpected error during authentication: {str(e)}")
        raise credentials_exception


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """
    Get current active user (no additional checks needed)

    Args:
        current_user: Authenticated user

    Returns:
        User instance
    """
    return current_user


# Role-based access control strategies (Strategy Pattern)

def require_organizer(current_user: User = Depends(get_current_active_user)) -> User:
    """
    Require organizer role for access

    Args:
        current_user: Authenticated user

    Returns:
        User instance if organizer

    Raises:
        HTTPException: If user is not an organizer
    """
    if current_user.role != UserRole.ORGANIZER:
        logger.warning(f"Access denied: user {current_user.username} is not an organizer")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions. Organizer role required."
        )
    logger.debug(f"Organizer access granted for user: {current_user.username}")
    return current_user


def require_customer(current_user: User = Depends(get_current_active_user)) -> User:
    """
    Require customer role for access

    Args:
        current_user: Authenticated user

    Returns:
        User instance if customer

    Raises:
        HTTPException: If user is not a customer
    """
    if current_user.role != UserRole.CUSTOMER:
        logger.warning(f"Access denied: user {current_user.username} is not a customer")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions. Customer role required."
        )
    logger.debug(f"Customer access granted for user: {current_user.username}")
    return current_user


def require_any_authenticated(current_user: User = Depends(get_current_active_user)) -> User:
    """
    Require any authenticated user (organizer or customer)

    Args:
        current_user: Authenticated user

    Returns:
        User instance
    """
    logger.debug(f"Authenticated user access granted for: {current_user.username}")
    return current_user


# Service dependency functions (Factory Pattern integration)

def get_auth_service_dependency(
    service_factory: ServiceFactory = Depends(get_service_factory)
) -> "AuthService":
    """
    Get AuthService instance (dependency injection)

    Args:
        service_factory: Service factory instance

    Returns:
        AuthService instance
    """
    return service_factory.create_auth_service()


def get_event_service_dependency(
    service_factory: ServiceFactory = Depends(get_service_factory)
) -> "EventService":
    """
    Get EventService instance (dependency injection)

    Args:
        service_factory: Service factory instance

    Returns:
        EventService instance
    """
    return service_factory.create_event_service()


def get_booking_service_dependency(
    service_factory: ServiceFactory = Depends(get_service_factory)
) -> "BookingService":
    """
    Get BookingService instance (dependency injection)

    Args:
        service_factory: Service factory instance

    Returns:
        BookingService instance
    """
    return service_factory.create_booking_service()


# Import services at the end to avoid circular imports
from app.services.auth_service import AuthService
from app.services.event_service import EventService
from app.services.booking_service import BookingService