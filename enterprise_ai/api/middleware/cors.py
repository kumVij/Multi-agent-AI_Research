# api/middleware/cors.py
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from config.settings import settings

def setup_cors(app: FastAPI) -> None:
    if settings.cors_origins == "*":
        origins = ["*"]
    else:
        origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
        
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
