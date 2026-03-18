"""Pytest configuration and fixtures."""

import os

# Set test environment
os.environ["ENVIRONMENT"] = "development"
os.environ["REDIS_URL"] = "redis://localhost:6379"
os.environ["DATABASE_URL"] = "postgresql://localhost:5432/hc_test"
os.environ["GOOGLE_API_KEY"] = "test-key"
os.environ["OPENAI_API_KEY"] = "test-key"
os.environ["STOREFRONT_ACCESS_TOKEN"] = "test-token"
os.environ["ADMIN_API_KEY"] = "test-key"
