from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import events_router
from database import engine, SessionLocal

app = FastAPI()

app.include_router(events_router)

origins = [
    "http://localhost:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"Hello": "World"}
