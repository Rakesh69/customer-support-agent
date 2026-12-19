from __future__ import annotations

import os

_TEST_DB = "customer_support_test"
_ADMIN_URL = os.environ.get(
    "TEST_DATABASE_ADMIN_URL",
    "postgresql://postgres:postgres@localhost:5436/postgres",
)
_TEST_URL = _ADMIN_URL.rsplit("/", 1)[0] + f"/{_TEST_DB}"

os.environ.update(
    {
        "ENVIRONMENT": "test",
        "DATABASE_URL": _TEST_URL,
        "LLM_PROVIDER": "demo",
        "EMBEDDING_PROVIDER": "demo",
        "EMBEDDING_DIMENSIONS": "384",
        "JWT_SECRET": "test-secret-test-secret-test-secret",
        "ALLOW_REGISTRATION": "true",
        "MIN_SIMILARITY": "0.2",
        "HELP_RATE_LIMIT": "60",
    }
)
