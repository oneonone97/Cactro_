"""
User repository implementing Repository Pattern
Provides data access operations specific to User model
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.user import User
from app.repositories.base import BaseRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UserRepository(BaseRepository[User]):
    """
    Repository for User model operations
    Extends BaseRepository with user-specific methods
    """

    def __init__(self, db: Session):
        """
        Initialize user repository

        Args:
            db: Database session
        """
        super().__init__(User, db)

    def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username

        Args:
            username: Username to search for

        Returns:
            User instance or None if not found
        """
        try:
            user = self.db.query(User).filter(User.username == username).first()
            if user:
                logger.debug(f"Found user with username '{username}'")
            else:
                logger.debug(f"No user found with username '{username}'")
            return user
        except Exception as e:
            logger.error(f"Error getting user by username '{username}': {str(e)}")
            raise

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email

        Args:
            email: Email to search for

        Returns:
            User instance or None if not found
        """
        try:
            user = self.db.query(User).filter(User.email == email).first()
            if user:
                logger.debug(f"Found user with email '{email}'")
            else:
                logger.debug(f"No user found with email '{email}'")
            return user
        except Exception as e:
            logger.error(f"Error getting user by email '{email}': {str(e)}")
            raise

    def get_by_username_or_email(self, identifier: str) -> Optional[User]:
        """
        Get user by username or email (for login)

        Args:
            identifier: Username or email

        Returns:
            User instance or None if not found
        """
        try:
            user = self.db.query(User).filter(
                or_(User.username == identifier, User.email == identifier)
            ).first()
            if user:
                logger.debug(f"Found user with identifier '{identifier}'")
            else:
                logger.debug(f"No user found with identifier '{identifier}'")
            return user
        except Exception as e:
            logger.error(f"Error getting user by identifier '{identifier}': {str(e)}")
            raise

    def is_username_taken(self, username: str, exclude_user_id: Optional[int] = None) -> bool:
        """
        Check if username is already taken

        Args:
            username: Username to check
            exclude_user_id: User ID to exclude from check (for updates)

        Returns:
            True if username is taken, False otherwise
        """
        try:
            query = self.db.query(User).filter(User.username == username)
            if exclude_user_id:
                query = query.filter(User.id != exclude_user_id)
            exists = query.first() is not None
            logger.debug(f"Username '{username}' taken: {exists}")
            return exists
        except Exception as e:
            logger.error(f"Error checking if username '{username}' is taken: {str(e)}")
            raise

    def is_email_taken(self, email: str, exclude_user_id: Optional[int] = None) -> bool:
        """
        Check if email is already taken

        Args:
            email: Email to check
            exclude_user_id: User ID to exclude from check (for updates)

        Returns:
            True if email is taken, False otherwise
        """
        try:
            query = self.db.query(User).filter(User.email == email)
            if exclude_user_id:
                query = query.filter(User.id != exclude_user_id)
            exists = query.first() is not None
            logger.debug(f"Email '{email}' taken: {exists}")
            return exists
        except Exception as e:
            logger.error(f"Error checking if email '{email}' is taken: {str(e)}")
            raise

    def get_by_role(self, role: str, skip: int = 0, limit: Optional[int] = None) -> List[User]:
        """
        Get users by role with pagination

        Args:
            role: User role to filter by
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of user instances
        """
        try:
            query = self.db.query(User).filter(User.role == role).offset(skip)
            if limit:
                query = query.limit(limit)
            users = query.all()
            logger.debug(f"Found {len(users)} users with role '{role}'")
            return users
        except Exception as e:
            logger.error(f"Error getting users by role '{role}': {str(e)}")
            raise