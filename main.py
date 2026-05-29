from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.advisor import router as advisor_router

app = FastAPI(
    title="TravelSmarter AI Advisor API",
    description="Assessment demo — only the Redemption pillar is implemented.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(advisor_router, prefix="/api")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "travelsmarter-advisor"}
