from fastapi import FastAPI
from app.api.endpoints import router
from app.utils.logger import get_logger

# Initialize logger
logger = get_logger(__name__)

app = FastAPI()
app.include_router(router)

logger.info("Application started successfully")
