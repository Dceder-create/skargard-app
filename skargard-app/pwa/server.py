"""
Backend – FastAPI
Servar PWA-filerna + REST API för chat, vind och hamnsökning.
Kör lokalt: uvicorn server:app --reload
"""

import os
import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import agent tools (same as before)
from tools.smhi import get_wind, format_wind_summary
from tools.dockspot import search_harbours, check_availability
from core.agent import run_agent

app = FastAPI(title="Skärgårdsassistenten API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API routes (must come before static mount) ───────────────────────────────

class ChatRequest(BaseModel):
    message: str
    history: list = []

@app.post("/api/chat")
async def chat(req: ChatRequest):
    try:
        reply, updated_history = run_agent(req.message, req.history)
        return {"reply": reply, "history": updated_history}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/api/wind")
async def wind(location: str = "stockholm", lat: float = None, lon: float = None):
    data = get_wind(location=location, lat=lat, lon=lon)
    return data

@app.get("/api/harbours")
async def harbours(query: str):
    return search_harbours(query)

@app.get("/api/harbour")
async def harbour(url: str):
    return check_availability(url)

@app.get("/api/health")
async def health():
    return {"status": "ok"}

# ── Serve PWA static files ───────────────────────────────────────────────────
PUBLIC = Path(__file__).parent / "public"

if PUBLIC.exists():
    # Serve all static assets
    app.mount("/icons", StaticFiles(directory=str(PUBLIC / "icons")), name="icons")

    @app.get("/manifest.json")
    async def manifest():
        return FileResponse(PUBLIC / "manifest.json", media_type="application/manifest+json")

    @app.get("/sw.js")
    async def service_worker():
        return FileResponse(PUBLIC / "sw.js", media_type="application/javascript")

    @app.get("/style.css")
    async def css():
        return FileResponse(PUBLIC / "style.css", media_type="text/css")

    @app.get("/app.js")
    async def js():
        return FileResponse(PUBLIC / "app.js", media_type="application/javascript")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        return FileResponse(PUBLIC / "index.html", media_type="text/html")
