"""
SIGNALFRACTURE Configuration
Ultra-high complexity configuration management with environment variables, validation, and secrets.
All settings are fully typed and validated.
"""

import os
import secrets
from typing import List, Optional, Dict, Any, Union
from pathlib import Path
from pydantic import validator, Field, model_validator
from pydantic_settings import BaseSettings
from pydantic.types import SecretStr

class Settings(BaseSettings):
    """Comprehensive SIGNALFRACTURE application settings."""

    # Application metadata
    APP_NAME: str = Field(default="SIGNALFRACTURE", description="Application name")
    APP_VERSION: str = Field(default="1.0.0", description="Application version")
    DEBUG: bool = Field(default=False, description="Debug mode")
    ENVIRONMENT: str = Field(default="development", description="Environment (development/staging/production)")

    # Server configuration
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    WORKERS: int = Field(default=4, description="Number of workers")
    RELOAD: bool = Field(default=True, description="Auto-reload on code changes")

    # Database configuration
    DATABASE_URL: str = Field(
        default="postgresql://signalfracture:signalfracture_dev@localhost/signalfracture",
        description="Database connection URL"
    )
    ASYNC_DATABASE_URL: str = Field(
        default="postgresql+asyncpg://signalfracture:signalfracture_dev@localhost/signalfracture",
        description="Async database connection URL"
    )

    # Database connection pool settings
    DB_POOL_SIZE: int = Field(default=20, description="Database connection pool size")
    DB_MAX_OVERFLOW: int = Field(default=30, description="Maximum pool overflow")
    DB_POOL_TIMEOUT: int = Field(default=30, description="Pool timeout in seconds")
    DB_POOL_RECYCLE: int = Field(default=3600, description="Pool recycle time in seconds")
    DB_POOL_PRE_PING: bool = Field(default=True, description="Pre-ping connections")
    DB_ECHO: bool = Field(default=False, description="Echo SQL statements")

    # Redis configuration
    REDIS_URL: Optional[str] = Field(default="redis://localhost:6379", description="Redis connection URL")
    REDIS_MAX_CONNECTIONS: int = Field(default=20, description="Maximum Redis connections")

    # Security settings
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32), description="Application secret key")
    JWT_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32), description="JWT secret key")
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="JWT access token expiration")
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, description="JWT refresh token expiration")

    # CORS settings
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="Allowed CORS origins"
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True, description="Allow CORS credentials")
    CORS_ALLOW_METHODS: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        description="Allowed CORS methods"
    )
    CORS_ALLOW_HEADERS: List[str] = Field(
        default=["*"],
        description="Allowed CORS headers"
    )

    # API settings
    API_V1_STR: str = Field(default="/api/v1", description="API v1 prefix")
    API_DOCS_URL: str = Field(default="/docs", description="API documentation URL")
    API_REDOC_URL: str = Field(default="/redoc", description="API redoc URL")
    API_OPENAPI_URL: str = Field(default="/openapi.json", description="OpenAPI JSON URL")

    # File upload settings
    MAX_UPLOAD_SIZE: int = Field(default=10 * 1024 * 1024, description="Maximum upload size in bytes")
    UPLOAD_PATH: str = Field(default="./uploads", description="Upload directory path")
    ALLOWED_EXTENSIONS: List[str] = Field(
        default=[".json", ".sfl", ".txt", ".csv"],
        description="Allowed file extensions"
    )

    # Simulation settings
    MAX_SIMULATION_STEPS: int = Field(default=10000, description="Maximum simulation steps")
    SIMULATION_TIMEOUT: int = Field(default=3600, description="Simulation timeout in seconds")
    SIMULATION_BATCH_SIZE: int = Field(default=100, description="Simulation batch processing size")

    # Analytics settings
    ANALYTICS_CACHE_TTL: int = Field(default=300, description="Analytics cache TTL in seconds")
    ANALYTICS_SNAPSHOT_INTERVAL: int = Field(default=10, description="Analytics snapshot interval")

    # Logging settings
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )
    LOG_FILE: Optional[str] = Field(default=None, description="Log file path")
    LOG_MAX_SIZE: int = Field(default=10 * 1024 * 1024, description="Maximum log file size")
    LOG_BACKUP_COUNT: int = Field(default=5, description="Number of log backup files")

    # Performance settings
    CACHE_TTL: int = Field(default=3600, description="Default cache TTL in seconds")
    REQUEST_TIMEOUT: int = Field(default=30, description="Request timeout in seconds")
    CONNECTION_TIMEOUT: int = Field(default=10, description="Connection timeout in seconds")

    # External service URLs
    FRONTEND_URL: str = Field(default="http://localhost:3000", description="Frontend application URL")
    DSL_COMPILER_URL: str = Field(default="http://localhost:3001", description="DSL compiler service URL")

    # Monitoring settings
    PROMETHEUS_ENABLED: bool = Field(default=True, description="Enable Prometheus metrics")
    PROMETHEUS_PORT: int = Field(default=9091, description="Prometheus metrics port")
    HEALTH_CHECK_INTERVAL: int = Field(default=30, description="Health check interval in seconds")

    # SFL DSL settings
    SFL_MAX_SOURCE_SIZE: int = Field(default=1024 * 1024, description="Maximum SFL source size")
    SFL_CACHE_ENABLED: bool = Field(default=True, description="Enable SFL compilation caching")
    SFL_CACHE_SIZE: int = Field(default=1000, description="SFL cache size")

    # Feature flags
    ENABLE_ADVANCED_ANALYTICS: bool = Field(default=True, description="Enable advanced analytics")
    ENABLE_REAL_TIME_SIMULATION: bool = Field(default=True, description="Enable real-time simulation")
    ENABLE_DSL_OPTIMIZATION: bool = Field(default=True, description="Enable DSL optimization")
    ENABLE_CACHING: bool = Field(default=True, description="Enable caching")

    # Backup settings
    BACKUP_ENABLED: bool = Field(default=True, description="Enable automatic backups")
    BACKUP_INTERVAL: int = Field(default=86400, description="Backup interval in seconds")
    BACKUP_RETENTION_DAYS: int = Field(default=30, description="Backup retention in days")
    BACKUP_PATH: str = Field(default="./backups", description="Backup directory path")

    # Validation settings
    VALIDATE_REQUESTS: bool = Field(default=True, description="Validate incoming requests")
    VALIDATE_RESPONSES: bool = Field(default=True, description="Validate outgoing responses")
    STRICT_VALIDATION: bool = Field(default=False, description="Enable strict validation")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    @validator('DATABASE_URL', 'ASYNC_DATABASE_URL')
    def validate_database_url(cls, v):
        """Validate database URL format."""
        if not v.startswith(('postgresql://', 'postgresql+asyncpg://')):
            raise ValueError("Database URL must be a valid PostgreSQL URL")
        return v

    @validator('REDIS_URL')
    def validate_redis_url(cls, v):
        """Validate Redis URL format."""
        if v and not v.startswith(('redis://', 'rediss://', 'unix://')):
            raise ValueError("Redis URL must be a valid Redis URL")
        return v

    @validator('SECRET_KEY', 'JWT_SECRET_KEY')
    def validate_secret_keys(cls, v):
        """Validate secret key strength."""
        if len(v) < 32:
            raise ValueError("Secret key must be at least 32 characters long")
        return v

    @validator('CORS_ORIGINS')
    def validate_cors_origins(cls, v):
        """Validate CORS origins format."""
        for origin in v:
            if not origin.startswith(('http://', 'https://')):
                raise ValueError(f"Invalid CORS origin: {origin}")
        return v

    @validator('LOG_LEVEL')
    def validate_log_level(cls, v):
        """Validate logging level."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of: {', '.join(valid_levels)}")
        return v.upper()

    @validator('ENVIRONMENT')
    def validate_environment(cls, v):
        """Validate environment setting."""
        valid_environments = ['development', 'staging', 'production', 'testing']
        if v.lower() not in valid_environments:
            raise ValueError(f"Environment must be one of: {', '.join(valid_environments)}")
        return v.lower()

    @validator('UPLOAD_PATH', 'BACKUP_PATH')
    def validate_paths(cls, v):
        """Validate and create directory paths."""
        path = Path(v)
        path.mkdir(parents=True, exist_ok=True)
        return str(path)

    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration dictionary."""
        return {
            'url': self.DATABASE_URL,
            'async_url': self.ASYNC_DATABASE_URL,
            'pool_size': self.DB_POOL_SIZE,
            'max_overflow': self.DB_MAX_OVERFLOW,
            'pool_timeout': self.DB_POOL_TIMEOUT,
            'pool_recycle': self.DB_POOL_RECYCLE,
            'pool_pre_ping': self.DB_POOL_PRE_PING,
            'echo': self.DB_ECHO,
        }

    def get_redis_config(self) -> Dict[str, Any]:
        """Get Redis configuration dictionary."""
        return {
            'url': self.REDIS_URL,
            'max_connections': self.REDIS_MAX_CONNECTIONS,
        }

    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration dictionary."""
        return {
            'secret_key': self.SECRET_KEY,
            'jwt_secret_key': self.JWT_SECRET_KEY,
            'jwt_algorithm': self.JWT_ALGORITHM,
            'jwt_access_token_expire_minutes': self.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
            'jwt_refresh_token_expire_days': self.JWT_REFRESH_TOKEN_EXPIRE_DAYS,
        }

    def get_cors_config(self) -> Dict[str, Any]:
        """Get CORS configuration dictionary."""
        return {
            'origins': self.CORS_ORIGINS,
            'allow_credentials': self.CORS_ALLOW_CREDENTIALS,
            'allow_methods': self.CORS_ALLOW_METHODS,
            'allow_headers': self.CORS_ALLOW_HEADERS,
        }

    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration dictionary."""
        return {
            'level': self.LOG_LEVEL,
            'format': self.LOG_FORMAT,
            'file': self.LOG_FILE,
            'max_size': self.LOG_MAX_SIZE,
            'backup_count': self.LOG_BACKUP_COUNT,
        }

    def get_simulation_config(self) -> Dict[str, Any]:
        """Get simulation configuration dictionary."""
        return {
            'max_steps': self.MAX_SIMULATION_STEPS,
            'timeout': self.SIMULATION_TIMEOUT,
            'batch_size': self.SIMULATION_BATCH_SIZE,
        }

    def get_analytics_config(self) -> Dict[str, Any]:
        """Get analytics configuration dictionary."""
        return {
            'cache_ttl': self.ANALYTICS_CACHE_TTL,
            'snapshot_interval': self.ANALYTICS_SNAPSHOT_INTERVAL,
        }

    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.ENVIRONMENT == 'development'

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT == 'production'

    def is_testing(self) -> bool:
        """Check if running in testing environment."""
        return self.ENVIRONMENT == 'testing'

# Global settings instance
settings = Settings()
