"""
Base repository class implementing Repository Pattern
Provides common CRUD operations for all repositories
"""

from typing import Generic, TypeVar, List, Optional, Type, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import Base
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Generic type for model
ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Base repository class providing common database operations
    Implements Repository Pattern for data access abstraction
    """

    def __init__(self, model: Type[ModelType], db: Session):
        """
        Initialize repository with model class and database session

        Args:
            model: SQLAlchemy model class
            db: Database session
        """
        self.model = model
        self.db = db

    def create(self, **kwargs) -> ModelType:
        """
        Create a new record

        Args:
            **kwargs: Model attributes

        Returns:
            Created model instance

        Raises:
            IntegrityError: If unique constraint violated
            SQLAlchemyError: For other database errors
        """
        try:
            instance = self.model(**kwargs)
            self.db.add(instance)
            self.db.commit()
            self.db.refresh(instance)
            logger.info(f"Created {self.model.__name__} with id {instance.id}")
            return instance
        except IntegrityError as e:
            self.db.rollback()
            logger.error(f"Integrity error creating {self.model.__name__}: {str(e)}")
            raise
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Database error creating {self.model.__name__}: {str(e)}")
            raise

    def get_by_id(self, id: int) -> Optional[ModelType]:
        """
        Get record by ID

        Args:
            id: Record ID

        Returns:
            Model instance or None if not found
        """
        try:
            instance = self.db.query(self.model).filter(self.model.id == id).first()
            if instance:
                logger.debug(f"Found {self.model.__name__} with id {id}")
            else:
                logger.debug(f"No {self.model.__name__} found with id {id}")
            return instance
        except SQLAlchemyError as e:
            logger.error(f"Database error getting {self.model.__name__} by id {id}: {str(e)}")
            raise

    def get_all(self, skip: int = 0, limit: Optional[int] = None) -> List[ModelType]:
        """
        Get all records with pagination

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of model instances
        """
        try:
            query = self.db.query(self.model).offset(skip)
            if limit:
                query = query.limit(limit)
            instances = query.all()
            logger.debug(f"Found {len(instances)} {self.model.__name__} records")
            return instances
        except SQLAlchemyError as e:
            logger.error(f"Database error getting all {self.model.__name__}: {str(e)}")
            raise

    def update(self, id: int, **kwargs) -> Optional[ModelType]:
        """
        Update record by ID

        Args:
            id: Record ID
            **kwargs: Updated attributes

        Returns:
            Updated model instance or None if not found

        Raises:
            IntegrityError: If unique constraint violated
            SQLAlchemyError: For other database errors
        """
        try:
            instance = self.get_by_id(id)
            if not instance:
                logger.warning(f"No {self.model.__name__} found with id {id} for update")
                return None

            for key, value in kwargs.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)

            self.db.commit()
            self.db.refresh(instance)
            logger.info(f"Updated {self.model.__name__} with id {id}")
            return instance
        except IntegrityError as e:
            self.db.rollback()
            logger.error(f"Integrity error updating {self.model.__name__} with id {id}: {str(e)}")
            raise
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Database error updating {self.model.__name__} with id {id}: {str(e)}")
            raise

    def delete(self, id: int) -> bool:
        """
        Delete record by ID

        Args:
            id: Record ID

        Returns:
            True if deleted, False if not found

        Raises:
            SQLAlchemyError: For database errors
        """
        try:
            instance = self.get_by_id(id)
            if not instance:
                logger.warning(f"No {self.model.__name__} found with id {id} for deletion")
                return False

            self.db.delete(instance)
            self.db.commit()
            logger.info(f"Deleted {self.model.__name__} with id {id}")
            return True
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Database error deleting {self.model.__name__} with id {id}: {str(e)}")
            raise

    def exists(self, **filters) -> bool:
        """
        Check if record exists with given filters

        Args:
            **filters: Filter criteria

        Returns:
            True if record exists, False otherwise
        """
        try:
            query = self.db.query(self.model)
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)
            exists = query.first() is not None
            logger.debug(f"Existence check for {self.model.__name__} with filters {filters}: {exists}")
            return exists
        except SQLAlchemyError as e:
            logger.error(f"Database error checking existence of {self.model.__name__}: {str(e)}")
            raise

    def count(self, **filters) -> int:
        """
        Count records with given filters

        Args:
            **filters: Filter criteria

        Returns:
            Number of matching records
        """
        try:
            query = self.db.query(self.model)
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)
            count = query.count()
            logger.debug(f"Count for {self.model.__name__} with filters {filters}: {count}")
            return count
        except SQLAlchemyError as e:
            logger.error(f"Database error counting {self.model.__name__}: {str(e)}")
            raise

    def filter_by(self, **filters) -> List[ModelType]:
        """
        Filter records by given criteria

        Args:
            **filters: Filter criteria

        Returns:
            List of matching model instances
        """
        try:
            query = self.db.query(self.model)
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)
            instances = query.all()
            logger.debug(f"Filtered {len(instances)} {self.model.__name__} records with filters {filters}")
            return instances
        except SQLAlchemyError as e:
            logger.error(f"Database error filtering {self.model.__name__}: {str(e)}")
            raise