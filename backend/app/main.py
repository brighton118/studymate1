import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai, auth, notes
from app.core.config import settings
from app.core.logging import configure_logging

configure_logging()

logger = logging.getLogger(__name__)

app = FastAPI(
    title="StudyMate API",
    version="0.5.0",
    description="Notebook-to-product AI learning companion API.",
)

cors_origins = settings.cors_origins_list
# Reflecting any origin ("*") together with credentials lets any site make
# authenticated cross-origin requests. Never combine the two.
allow_credentials = "*" not in cors_origins
if not allow_credentials:
    logger.warning(
        "CORS_ORIGINS allows all origins ('*'); disabling credentialed CORS. "
        "Set an explicit origin allowlist to send credentials."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=allow_credentials,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "studymate-backend"}


app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(notes.router, prefix="/api/v1/notes", tags=["notes"])
app.include_router(ai.router, prefix="/api/v1/notes", tags=["ai"])
