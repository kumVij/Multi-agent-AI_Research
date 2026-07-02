# main.py
import uvicorn
from config.settings import settings
from config.logging_config import setup_logging

setup_logging()

if __name__ == "__main__":
    uvicorn.run(
        "api.app:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True
    )