from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from .config import settings
from .db import get_db
from .security import current_user
from .services import dashboard
from .boundaries import Boundaries
from .worker import enqueue
from .account import router as account_router
from .learning import router as learning_router
from .coaching import router as coaching_router
from .operations import router as operations_router
from .assessments import router as assessment_router
from .auth import router as auth_router
from .problems import router as problems_router
from .submissions import router as submissions_router
from .contests import router as contests_router


@asynccontextmanager
async def lifespan(app):
    settings.validate()
    yield


app = FastAPI(
    title="Code Arena API",
    version="4.1.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.environment != "production" else None,
    openapi_url="/api/openapi.json" if settings.environment != "production" else None,
)


app.add_middleware(Boundaries)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Pydantic's default input field can echo passwords or source code back to clients.
    return JSONResponse(
        {"detail": [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]}, status_code=422
    )


@app.get("/api/health")
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "version": "4.1.0",
        "ai_configured": bool(settings.openai_api_key and settings.ai_model),
        "judge_configured": bool(settings.judge0_url),
        "sql_available": True,
        "languages": ["sql"] + (list(settings.language_ids) if settings.judge0_url else []),
    }


@app.get("/api/dashboard")
def home(user=Depends(current_user), db=Depends(get_db)):
    return dashboard(db, user)


# Register modular routers
app.include_router(auth_router)
app.include_router(problems_router)
app.include_router(submissions_router)
app.include_router(contests_router)
app.include_router(assessment_router)
app.include_router(learning_router)
app.include_router(coaching_router)
app.include_router(operations_router)
app.include_router(account_router)
