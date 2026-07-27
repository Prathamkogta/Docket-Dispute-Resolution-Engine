from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from routers import disputes


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Frictionless Dispute & Chargeback Resolution API",
    description="Auto-gathers evidence, fairly weighs card member vs. merchant claims, "
                "and explains every dispute decision transparently.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten for production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(disputes.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "dispute-resolution-api"}


@app.get("/health")
def health():
    return {"status": "healthy"}
