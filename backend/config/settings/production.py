from .base import *  # noqa: F403

if SECRET_KEY == "development-only-change-me":  # noqa: F405
    raise RuntimeError("TMS_SECRET_KEY must be configured in production")

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
