"""Allowlisted JSON events; no request bodies, queries, cookies or exception messages."""

import json
import logging
import secrets
import traceback
from datetime import timezone, datetime
from pathlib import Path
from .db import SessionLocal
from .models import ErrorEvent

logger = logging.getLogger("codearena.events")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


def event(name, **fields):
    logger.info(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "event": name, **fields}))


def record_error(component, operation, exc, reference=None):
    reference = reference or secrets.token_hex(16)
    kind = type(exc).__name__[:80]
    frames = [f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in traceback.extract_tb(exc.__traceback__)[-12:]]
    event("error", reference=reference, component=component, operation=operation, error_type=kind, frames=frames)
    try:
        with SessionLocal() as db:
            db.add(ErrorEvent(id=reference, component=component, operation=operation[:160], error_type=kind))
            db.commit()
    except Exception:
        event("error_storage_unavailable", reference=reference)
    return reference
