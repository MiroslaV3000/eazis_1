from fastapi import APIRouter

from src.api.app_api import router as app_router


main_router = APIRouter()

main_router.include_router(app_router)


