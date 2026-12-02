import os


os.environ["AUTH_SECRET_KEY"] = (
    "test-only-signing-key-never-use-outside-tests-123456"
)

from app.core.config import get_settings


get_settings.cache_clear()
