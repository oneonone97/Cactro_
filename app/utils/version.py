"""
API version management utilities
Provides versioning constants and utilities for the Event Booking System
"""

from enum import Enum
from typing import Dict, Any


class APIVersion(Enum):
    """
    Supported API versions
    """
    V1 = "v1"

    @property
    def prefix(self) -> str:
        """
        Get the URL prefix for this API version
        """
        return f"/api/{self.value}"


# Current API version
CURRENT_API_VERSION = APIVersion.V1

# Supported API versions
SUPPORTED_VERSIONS = [APIVersion.V1]

# API version information
API_VERSION_INFO: Dict[str, Dict[str, Any]] = {
    "v1": {
        "version": "1.0.0",
        "release_date": "2024-01-11",
        "description": "Initial stable API version with full Event Booking functionality",
        "changes": [
            "User registration and authentication",
            "Event creation, update, and management",
            "Ticket booking and cancellation",
            "Role-based access control (Organizer/Customer)",
            "Background email notifications",
            "Background event update notifications"
        ]
    }
}


def get_api_version_info(version: APIVersion = CURRENT_API_VERSION) -> Dict[str, Any]:
    """
    Get information about a specific API version

    Args:
        version: API version to get info for

    Returns:
        Dictionary containing version information
    """
    return API_VERSION_INFO.get(version.value, {})


def is_version_supported(version: str) -> bool:
    """
    Check if an API version is supported

    Args:
        version: Version string (e.g., "v1")

    Returns:
        True if version is supported, False otherwise
    """
    try:
        api_version = APIVersion(version)
        return api_version in SUPPORTED_VERSIONS
    except ValueError:
        return False


def get_version_from_path(path: str) -> str:
    """
    Extract API version from request path

    Args:
        path: Request path (e.g., "/api/v1/events")

    Returns:
        Version string or "unversioned" if not found
    """
    if path.startswith("/api/"):
        parts = path.split("/")
        if len(parts) >= 3 and parts[2].startswith("v"):
            return parts[2]
    return "unversioned"


def build_versioned_url(path: str, version: APIVersion = CURRENT_API_VERSION) -> str:
    """
    Build a versioned URL from a path

    Args:
        path: Base path (e.g., "/events")
        version: API version to use

    Returns:
        Versioned URL (e.g., "/api/v1/events")
    """
    if path.startswith("/api/"):
        # Path already has API prefix, replace version
        parts = path.split("/")
        if len(parts) >= 3 and parts[2].startswith("v"):
            parts[2] = version.value
            return "/".join(parts)
        else:
            # Insert version after /api/
            return f"/api/{version.value}{path[4:]}"  # Remove existing /api/
    else:
        # Path doesn't have API prefix, add it
        return f"{version.prefix}{path}"


def get_deprecation_header(version: APIVersion = CURRENT_API_VERSION) -> Dict[str, str]:
    """
    Get deprecation headers for older API versions

    Args:
        version: API version

    Returns:
        Dictionary with deprecation headers or empty dict
    """
    if version != CURRENT_API_VERSION:
        return {
            "Deprecation": "true",
            "Link": f'<{build_versioned_url("/", CURRENT_API_VERSION)}>; rel="successor-version"',
            "Warning": f'299 - "API version {version.value} is deprecated. Please use {CURRENT_API_VERSION.value}."'
        }
    return {}