from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import analyze

from routers import upload
from routers import rewrite
from routers import cover_letter

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    upload.router,
    prefix="/api"
)

app.include_router(
    analyze.router,
    prefix="/api"
)

app.include_router(
    rewrite.router,
    prefix="/api"
)

app.include_router(cover_letter.router, prefix="/api")

@app.get("/")
def home():
    return {
        "message":"AI Job Assistant Backend Running"
    }