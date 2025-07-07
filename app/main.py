from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import router, admin_router
from app.admin_api import admin_api_router

app = FastAPI()

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(admin_router)
app.include_router(admin_api_router)