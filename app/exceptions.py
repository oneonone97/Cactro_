"""
Custom exception classes for the Event Booking System
Provides structured error handling throughout the application
"""

from typing import Optional, Dict, Any


class EventBookingException(Exception):
    """
    Base exception class for Event Booking System
    """

    def __init__(self, message: str, status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class AuthenticationError(EventBookingException):
    """
    Exception raised for authentication failures
    """

    def __init__(self, message: str = "Authentication failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=401, details=details)


class AuthorizationError(EventBookingException):
    """
    Exception raised for authorization failures
    """

    def __init__(self, message: str = "Access denied", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=403, details=details)


class ValidationError(EventBookingException):
    """
    Exception raised for validation failures
    """

    def __init__(self, message: str = "Validation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=400, details=details)


class NotFoundError(EventBookingException):
    """
    Exception raised when a resource is not found
    """

    def __init__(self, resource: str, resource_id: Optional[int] = None, details: Optional[Dict[str, Any]] = None):
        message = f"{resource} not found"
        if resource_id:
            message += f" with ID {resource_id}"
        super().__init__(message, status_code=404, details=details)


class ConflictError(EventBookingException):
    """
    Exception raised for conflicts (e.g., unique constraint violations)
    """

    def __init__(self, message: str = "Conflict occurred", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=409, details=details)


class BusinessLogicError(EventBookingException):
    """
    Exception raised for business logic violations
    """

    def __init__(self, message: str = "Business logic error", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=400, details=details)