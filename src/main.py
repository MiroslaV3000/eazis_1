from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import main_router

server = FastAPI()
server.include_router(main_router)

server.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


