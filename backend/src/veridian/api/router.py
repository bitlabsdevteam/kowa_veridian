"""Central API router with /v1 prefix."""
from fastapi import APIRouter

from veridian.api.documents import router as documents_router

api_router = APIRouter(prefix="/v1")
api_router.include_router(documents_router)
