"""
Authentication API routes
Provides endpoints for user registration, login, and user information
"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token
from app.services.auth_service import AuthService
from app.exceptions import EventBookingException
from app.api.deps import (
    get_auth_service_dependency,
    get_current_active_user,
    require_any_authenticated
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Create router for authentication endpoints
router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,
    auth_service: AuthService = Depends(get_auth_service_dependency)
) -> UserResponse:
    """
    Register a new user (organizer or customer)

    Args:
        user_data: User registration data
        auth_service: Authentication service instance
        db: Database session

    Returns:
        Created user information

    Raises:
        HTTPException: If registration fails due to validation errors
    """
    try:
        logger.info(
            f"Processing registration request for username: {user_data.username}",
            extra={'username': user_data.username, 'email': user_data.email, 'role': user_data.role}
        )

        # Register the user
        user = auth_service.register_user(user_data)

        logger.info(
            f"User registration successful: {user.username}",
            extra={'user_id': user.id, 'username': user.username, 'role': user.role.value}
        )
        return UserResponse.model_validate(user)

    except EventBookingException:
        # Custom exceptions are handled by the global exception handler
        raise
    except Exception as e:
        logger.error(f"Unexpected error during registration: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed due to server error"
        )


@router.post("/login", response_model=Token)
async def login_user(
    login_data: UserLogin,
    auth_service: AuthService = Depends(get_auth_service_dependency)
) -> Token:
    """
    Authenticate user and return access token

    Args:
        login_data: User login credentials
        auth_service: Authentication service instance

    Returns:
        JWT access token

    Raises:
        HTTPException: If authentication fails
    """
    try:
        logger.info(
            f"Processing login request for: {login_data.username}",
            extra={'username': login_data.username}
        )

        # Authenticate user and get token
        token = auth_service.login_user(login_data.username, login_data.password)

        if not token:
            logger.warning(
                f"Login failed for: {login_data.username}",
                extra={'username': login_data.username}
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        logger.info(
            f"Login successful for: {login_data.username}",
            extra={'username': login_data.username}
        )
        return token

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during login: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed due to server error"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(require_any_authenticated)
) -> UserResponse:
    """
    Get current authenticated user's information

    Args:
        current_user: Authenticated user from token

    Returns:
        Current user information
    """
    try:
        logger.debug(f"Retrieving user info for: {current_user.username}")
        return UserResponse.model_validate(current_user)

    except Exception as e:
        logger.error(f"Error retrieving user info for {current_user.username}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user information"
        )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: int,
    auth_service: AuthService = Depends(get_auth_service_dependency),
    current_user: User = Depends(require_any_authenticated)
) -> UserResponse:
    """
    Get user information by ID

    Args:
        user_id: User ID to retrieve
        auth_service: Authentication service instance
        current_user: Authenticated user

    Returns:
        User information

    Raises:
        HTTPException: If user not found
    """
    try:
        logger.debug(f"Retrieving user info for ID: {user_id}")

        user = auth_service.get_user_by_id(user_id)

        if not user:
            logger.warning(f"User not found with ID: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        logger.debug(f"User info retrieved for ID: {user_id}")
        return UserResponse.model_validate(user)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user with ID {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user information"
        )