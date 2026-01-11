"""
Security utilities for authentication and authorization
Provides password hashing, JWT token handling, and OAuth2 flow
"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
import bcrypt

from app.config import settings
from app.models.user import User
from app.schemas.user import TokenData
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Password hashing context
# Use bcrypt directly to avoid passlib compatibility issues
try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
except Exception as e:
    logger.warning(f"Passlib bcrypt context initialization failed: {str(e)}. Will use direct bcrypt.")
    pwd_context = None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash

    Args:
        plain_password: Plain text password
        hashed_password: Hashed password from database

    Returns:
        True if password matches, False otherwise
    """
    try:
        if pwd_context:
            try:
                result = pwd_context.verify(plain_password, hashed_password)
                logger.debug("Password verification completed (passlib)")
                return result
            except Exception as e:
                logger.debug(f"Passlib verification failed, trying direct bcrypt: {str(e)}")
                # Fallback to direct bcrypt if passlib fails
                result = bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
                logger.debug("Password verification completed (direct bcrypt)")
                return result
        else:
            # Use direct bcrypt
            result = bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
            logger.debug("Password verification completed (direct bcrypt)")
            return result
    except Exception as e:
        logger.error(f"Error verifying password: {str(e)}")
        return False


def get_password_hash(password: str) -> str:
    """
    Hash a password for storing in database

    Args:
        password: Plain text password

    Returns:
        Hashed password string
    """
    try:
        if pwd_context:
            hashed = pwd_context.hash(password)
        else:
            # Fallback to direct bcrypt
            salt = bcrypt.gensalt()
            hashed_bytes = bcrypt.hashpw(password.encode('utf-8'), salt)
            hashed = hashed_bytes.decode('utf-8')
        logger.debug("Password hashing completed")
        return hashed
    except Exception as e:
        logger.error(f"Error hashing password: {str(e)}")
        # Try direct bcrypt as last resort
        try:
            salt = bcrypt.gensalt()
            hashed_bytes = bcrypt.hashpw(password.encode('utf-8'), salt)
            return hashed_bytes.decode('utf-8')
        except Exception as e2:
            logger.error(f"Direct bcrypt also failed: {str(e2)}")
            raise


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token

    Args:
        data: Data to encode in token
        expires_delta: Optional expiration time delta

    Returns:
        JWT token string
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.jwt_expiration_hours)

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})

    try:
        encoded_jwt = jwt.encode(
            to_encode,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm
        )
        logger.debug("JWT token created successfully")
        return encoded_jwt
    except Exception as e:
        logger.error(f"Error creating JWT token: {str(e)}")
        raise


def verify_token(token: str) -> Optional[TokenData]:
    """
    Verify and decode JWT token

    Args:
        token: JWT token string

    Returns:
        TokenData if valid, None if invalid
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )
        username: str = payload.get("sub")
        user_id: int = payload.get("user_id")
        role: str = payload.get("role")

        if username is None:
            logger.warning("Token missing username")
            return None

        token_data = TokenData(username=username, user_id=user_id, role=role)
        logger.debug(f"Token verified for user: {username}")
        return token_data

    except JWTError as e:
        logger.warning(f"JWT verification failed: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error during token verification: {str(e)}")
        return None


def authenticate_user(user: User, password: str) -> bool:
    """
    Authenticate a user with password

    Args:
        user: User instance from database
        password: Plain text password

    Returns:
        True if authentication successful, False otherwise
    """
    if not user:
        logger.warning("Authentication failed: user not found")
        return False

    if not verify_password(password, user.hashed_password):
        logger.warning(f"Authentication failed: invalid password for user {user.username}")
        return False

    logger.info(f"User {user.username} authenticated successfully")
    return True


def create_user_token(user: User) -> str:
    """
    Create JWT token for authenticated user

    Args:
        user: User instance

    Returns:
        JWT token string
    """
    access_token = create_access_token(
        data={
            "sub": user.username,
            "user_id": user.id,
            "role": user.role.value
        }
    )
    logger.debug(f"Access token created for user {user.username}")
    return access_token