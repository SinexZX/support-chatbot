import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./support.db")
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")
