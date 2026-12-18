import os


class Settings:
    APP_NAME = os.getenv("APP_NAME", "NovaCart")
    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    DATABASE_URL = os.environ["DATABASE_URL"]
    REDIS_URL = os.environ["REDIS_URL"]

    CACHE_TTL = int(os.getenv("CACHE_TTL", "60"))


settings = Settings()
