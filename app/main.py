from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, SessionLocal, engine
from app.routers import auth, availability, bookings, services
from app.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title='Appointment Booking Platform',
    version='1.0.0',
    description='API for doctor availability and appointment booking.',
    lifespan=lifespan
)

frontend_origins = [
    origin.strip()
    for origin in os.getenv('FRONTEND_ORIGINS', '').split(',')
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_methods=['*'],
    allow_headers=['*']
)

app.include_router(auth.router)
app.include_router(services.router)
app.include_router(availability.router)
app.include_router(bookings.router)


@app.get('/api/health')
def health():
    return {'status': 'ok'}

@app.get('/')
def home():
    return {"details": "Everything is good"}