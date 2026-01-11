"""
Configuration settings for the Event Booking System
Uses Pydantic BaseSettings for environment variable validation and management
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    Uses pydantic for validation and type conversion
    """

    # Database Configuration
    database_url: str = Field(..., env="DATABASE_URL")

    # JWT Configuration
    jwt_secret_key: str = Field(..., env="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = Field(default=24, env="JWT_EXPIRATION_HOURS")

    # Application Configuration
    app_name: str = "Event Booking System"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")

    # CORS Configuration (for development)
    cors_origins_str: str = Field("http://localhost:3000,http://localhost:8080", env="CORS_ORIGINS")

    @property
    def cors_origins(self) -> list:
        """Parse CORS origins from comma-separated string"""
        return [origin.strip() for origin in self.cors_origins_str.split(",") if origin.strip()]

    class Config:
        """
        Pydantic configuration for settings
        """
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields like cors_origins property


# Global settings instance (Singleton pattern)
settings = Settings()