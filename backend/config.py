import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "CarbonGuard AI"
    VERSION: str = "0.1.0"
    
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./carbonguard.db")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    # Server-side OAuth client for real Sentinel Hub / Copernicus Data Space access.
    SENTINEL_HUB_CLIENT_ID: str = os.getenv("SENTINEL_HUB_CLIENT_ID", "")
    SENTINEL_HUB_CLIENT_SECRET: str = os.getenv("SENTINEL_HUB_CLIENT_SECRET", "")
    
    SATELLITE_BUFFER_METERS: int = int(os.getenv("SATELLITE_BUFFER_METERS", "500"))
    MAX_REPLAN_CYCLES: int = int(os.getenv("MAX_REPLAN_CYCLES", "3"))
    
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

settings = Settings()
