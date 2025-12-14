from __future__ import annotations

class IngressError(Exception):
    """Base class for all ingress tool exceptions."""


class ConfigError(IngressError):
    """Raised when configuration is invalid or incomplete."""


class RegistryError(IngressError):
    """Raised when registry lookup/registration fails."""


class SourceError(IngressError):
    """Raised when a source fails to fetch data."""


class AuthError(IngressError):
    """Raised when authentication fails."""


class FileSystemError(IngressError):
    """Raised when filesystem writes/reads fail."""


class TransientHttpError(SourceError):
    """Raised for HTTP errors that are potentially retryable."""


class FatalHttpError(SourceError):
    """Raised for HTTP errors that should not be retried."""
