"""FastAPI entrypoint for Legal Mitra – Voice-first Multilingual Legal Aid Assistant."""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.rag_engine import LegalRAGEngine
from app.translator import (
    DISCLAIMERS,
    SUPPORTED_LANGUAGES,
    UI_STRINGS_BASE,
    get_disclaimer,
    get_ui_strings,
    normalize_lang,
)
from app.tts_service import synthesize_speech_mp3

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Legal Mitra – Accessible Legal Assistance Platform",
    description="Voice-first, multilingual legal information & official legal aid guide.",
    version="2.0.0",
)

rag_engine = LegalRAGEngine()


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    lang: str = Field(default="en")


class SimplifyRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    lang: str = Field(default="en")


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1200)
    lang: str = Field(default="en")


@app.get("/api/health")
def health_check() -> dict:
    """Return service status and loaded dataset counts."""
    return {
        "status": "ok",
        "kb_documents": len(rag_engine.kb_docs),
        "glossary_terms": len(rag_engine.glossary),
        "procedure_guides": len(rag_engine.procedures),
        "legal_aid_services": len(rag_engine.directory),
        "laws_count": len(rag_engine.laws),
        "supported_languages": list(SUPPORTED_LANGUAGES.keys()),
    }


@app.get("/api/languages")
def list_languages() -> dict:
    """List supported regional languages and localized disclaimers."""
    return {
        "languages": list(SUPPORTED_LANGUAGES.values()),
    }


@app.get("/api/ui")
def get_localized_ui(lang: str = Query(default="en")) -> dict:
    """Return localized UI labels, greeting, and disclaimer for the chosen language."""
    code = normalize_lang(lang)
    return {
        "lang": code,
        "language_meta": SUPPORTED_LANGUAGES[code],
        "strings": get_ui_strings(code),
        "disclaimer": get_disclaimer(code),
    }


@app.get("/api/topics")
def get_topics(lang: str = Query(default="en")) -> dict:
    """Return quick-tap legal topics and sample voice questions."""
    code = normalize_lang(lang)
    return {
        "lang": code,
        "topics": rag_engine.get_topics(code),
    }


@app.post("/api/ask")
def ask_legal_question(payload: AskRequest) -> dict:
    """Answer a legal question using verified RAG and return simplified guidance + sources."""
    try:
        return rag_engine.ask(payload.question, payload.lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/simplify")
def simplify_legal_jargon(payload: SimplifyRequest) -> dict:
    """Identify legal jargon terms in text and return plain-language meanings."""
    try:
        return rag_engine.simplify_text(payload.text, payload.lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/glossary")
def get_glossary(
    lang: str = Query(default="en"),
    q: Optional[str] = Query(default=""),
) -> dict:
    """Return the simplified legal terms dictionary."""
    code = normalize_lang(lang)
    return {
        "lang": code,
        "terms": rag_engine.get_glossary(code, q or ""),
    }


@app.get("/api/procedures")
def get_procedures(lang: str = Query(default="en")) -> dict:
    """Return step-by-step legal procedure guides."""
    code = normalize_lang(lang)
    return {
        "lang": code,
        "procedures": rag_engine.get_procedures(code),
    }


@app.get("/api/legal-aid")
def get_legal_aid_directory(
    lang: str = Query(default="en"),
    q: Optional[str] = Query(default=""),
) -> dict:
    """Return official legal aid organizations and toll-free helplines."""
    code = normalize_lang(lang)
    return {
        "lang": code,
        "services": rag_engine.get_legal_aid_directory(code, q or ""),
        "disclaimer": get_disclaimer(code),
    }


@app.get("/api/laws")
def get_all_laws(
    lang: str = Query(default="en"),
    q: Optional[str] = Query(default=""),
    letter: Optional[str] = Query(default=""),
) -> dict:
    """Return citizen laws in alphabetical A-Z order with optional search and letter filter."""
    code = normalize_lang(lang)
    return {
        "lang": code,
        "laws": rag_engine.get_laws(code, q or "", letter or ""),
    }


@app.post("/api/tts")
def text_to_speech(payload: TTSRequest) -> Response:
    """Generate MP3 speech audio for regional languages via gTTS fallback."""
    try:
        audio_bytes = synthesize_speech_mp3(payload.text, payload.lang)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Cache-Control": "public, max-age=3600"},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Audio generation is temporarily unavailable offline.",
        ) from exc


def _get_local_ipv4() -> str:
    """Detect the host's primary LAN IPv4 address for mobile phone access over Wi-Fi."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


@app.get("/api/offline-bundle")
def get_offline_bundle() -> dict:
    """Return the complete verified dataset & localized metadata for offline phone caching."""
    return {
        "version": "2.0.0",
        "languages": list(SUPPORTED_LANGUAGES.values()),
        "ui_strings": UI_STRINGS_BASE,
        "disclaimers": DISCLAIMERS,
        "kb_docs": rag_engine.kb_docs,
        "glossary": rag_engine.glossary,
        "procedures": rag_engine.procedures,
        "directory": rag_engine.directory,
        "laws": rag_engine.laws,
    }


@app.get("/api/network-info")
def get_network_info(request: Request) -> dict:
    """Return the public share URL in cloud hosting or the LAN IP URL when running locally."""
    host = (request.headers.get("host") or "").strip()
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").split(",")[0].strip()
    ip = _get_local_ipv4()
    local_hosts = {"127.0.0.1", "localhost", "testserver", ""}
    host_only = host.split(":")[0].lower()

    if host_only not in local_hosts and not host_only.startswith(("192.168.", "10.", "172.")):
        share_url = f"{proto}://{host}"
    else:
        share_url = f"http://{ip}:8000"

    return {
        "lan_ip": ip,
        "lan_url": share_url,
    }


@app.get("/manifest.webmanifest")
def serve_manifest() -> FileResponse:
    """Serve the PWA web app manifest from root scope."""
    return FileResponse(
        str(STATIC_DIR / "manifest.webmanifest"),
        media_type="application/manifest+json",
    )


@app.get("/sw.js")
def serve_service_worker() -> FileResponse:
    """Serve the PWA Service Worker at root scope so offline caching covers the full app."""
    return FileResponse(
        str(STATIC_DIR / "sw.js"),
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
    )


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_home() -> FileResponse:
    """Serve the accessible mobile-first web UI."""
    return FileResponse(str(STATIC_DIR / "index.html"))
