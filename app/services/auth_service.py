"""
Authentication service implementing business logic for user auth
Handles user registration, login, and authentication operations
"""

from typing import Optional

from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserUpdate, Token
from app.exceptions import ConflictError, ValidationError
from app.utils.security import get_password_hash, authenticate_user, create_user_token
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AuthService:
    """
    Service for authentication-related business logic
    Handles user registration, login, and user management
    """

    def __init__(self, user_repository: UserRepository):
        """
        Initialize auth service with dependencies

        Args:
            user_repository: User repository instance
        """
        self.user_repository = user_repository

    def register_user(self, user_data: UserCreate) -> User:
        """
        Register a new user

        Args:
            user_data: User creation data

        Returns:
            Created user instance

        Raises:
            ValueError: If username or email already exists
        """
        logger.info(f"Attempting to register user: {user_data.username}")

        # Check if username is already taken
        if self.user_repository.is_username_taken(user_data.username):
            logger.warning(f"Registration failed: username '{user_data.username}' already taken")
            raise ConflictError("Username already registered")

        # Check if email is already taken
        if self.user_repository.is_email_taken(user_data.email):
            logger.warning(f"Registration failed: email '{user_data.email}' already taken")
            raise ConflictError("Email already registered")

        # Hash the password
        hashed_password = get_password_hash(user_data.password)

        # Create the user
        user = self.user_repository.create(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hashed_password,
            role=user_data.role
        )

        logger.info(f"User registered successfully: {user.username} (ID: {user.id})")
        return user

    def authenticate_user(self, username_or_email: str, password: str) -> Optional[User]:
        """
        Authenticate user with username/email and password

        Args:
            username_or_email: Username or email
            password: Plain text password

        Returns:
            User instance if authentication successful, None otherwise
        """
        logger.info(f"Attempting authentication for: {username_or_email}")

        # Get user by username or email
        user = self.user_repository.get_by_username_or_email(username_or_email)

        if not user:
            logger.warning(f"Authentication failed: user '{username_or_email}' not found")
            return None

        # Verify password
        if not authenticate_user(user, password):
            logger.warning(f"Authentication failed: invalid password for '{username_or_email}'")
            return None

        logger.info(f"Authentication successful for user: {user.username}")
        return user

    def login_user(self, username_or_email: str, password: str) -> Optional[Token]:
        """
        Login user and return access token

        Args:
            username_or_email: Username or email
            password: Plain text password

        Returns:
            Token if login successful, None otherwise
        """
        user = self.authenticate_user(username_or_email, password)

        if not user:
            return None

        # Create access token
        access_token = create_user_token(user)

        logger.info(f"Login successful for user: {user.username}")
        return Token(access_token=access_token, token_type="bearer")

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID

        Args:
            user_id: User ID

        Returns:
            User instance or None if not found
        """
        user = self.user_repository.get_by_id(user_id)
        if user:
            logger.debug(f"Retrieved user by ID: {user.username}")
        else:
            logger.debug(f"No user found with ID: {user_id}")
        return user

    def get_user_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username

        Args:
            username: Username

        Returns:
            User instance or None if not found
        """
        user = self.user_repository.get_by_username(username)
        if user:
            logger.debug(f"Retrieved user by username: {username}")
        else:
            logger.debug(f"No user found with username: {username}")
        return user

    def update_user(self, user_id: int, user_data: UserUpdate) -> Optional[User]:
        """
        Update user information

        Args:
            user_id: User ID to update
            user_data: Updated user data

        Returns:
            Updated user instance or None if not found

        Raises:
            ValueError: If username or email already exists
        """
        logger.info(f"Attempting to update user ID: {user_id}")

        # Get existing user
        user = self.get_user_by_id(user_id)
        if not user:
            logger.warning(f"User update failed: user ID {user_id} not found")
            return None

        # Check username uniqueness if being updated
        if user_data.username and user_data.username != user.username:
            if self.user_repository.is_username_taken(user_data.username, exclude_user_id=user_id):
                logger.warning(f"User update failed: username '{user_data.username}' already taken")
                raise ConflictError("Username already taken")

        # Check email uniqueness if being updated
        if user_data.email and user_data.email != user.email:
            if self.user_repository.is_email_taken(user_data.email, exclude_user_id=user_id):
                logger.warning(f"User update failed: email '{user_data.email}' already taken")
                raise ConflictError("Email already taken")

        # Prepare update data
        update_data = {}
        if user_data.username:
            update_data["username"] = user_data.username
        if user_data.email:
            update_data["email"] = user_data.email
        if user_data.password:
            update_data["hashed_password"] = get_password_hash(user_data.password)

        # Update user
        updated_user = self.user_repository.update(user_id, **update_data)

        if updated_user:
            logger.info(f"User updated successfully: {updated_user.username} (ID: {user_id})")

        return updated_user

    def get_users_by_role(self, role: UserRole, skip: int = 0, limit: Optional[int] = None) -> list[User]:
        """
        Get users by role

        Args:
            role: User role to filter by
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of user instances
        """
        users = self.user_repository.get_by_role(role.value, skip, limit)
        logger.debug(f"Retrieved {len(users)} users with role: {role.value}")
        return users