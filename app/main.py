"""Application FastAPI principale : pages publiques, pages projets, API et CMS /admin sécurisé."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ValidationError

from app.config import (
    ALLOWED_DOC_EXTENSIONS,
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_MAP_HTML_EXTENSIONS,
    MAX_UPLOAD_SIZE_BYTES,
    PRODUCTION,
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    STATIC_DIR,
    TEMPLATES_DIR,
    UPLOADS_DIR,
)
from app.media_utils import parse_video_url, slugify
from app.models import ContactMessageIn, PortfolioData
from app.security import (
    check_rate_limit,
    clear_login_attempts,
    create_session_token,
    is_admin_configured,
    is_authenticated_request,
    record_failed_login,
    set_admin_password,
    verify_admin_credentials,
)
from app.storage import (
    append_message,
    delete_message,
    load_messages,
    load_portfolio,
    reset_to_demo,
    save_portfolio,
    toggle_message_read,
)

app = FastAPI(
    title="Portfolio Urbanisme, Aménagement & Recherche",
    description="Portfolio personnel interactif avec gestion de contenus intégrée.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _require_admin(request: Request) -> None:
    if not is_authenticated_request(request):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise.")


def _enrich_videos(data: PortfolioData) -> list[dict[str, Any]]:
    enriched = []
    for v in sorted(data.videos, key=lambda x: x.order):
        parsed = parse_video_url(v.video_url)
        thumb = v.thumbnail_url or parsed.auto_thumbnail or "/static/demo/cover-documentaire.png"
        enriched.append(
            {
                **v.model_dump(),
                "parsed": {
                    "valid": parsed.valid,
                    "provider": parsed.provider,
                    "embed_url": parsed.embed_url,
                    "error_message": parsed.error_message,
                },
                "resolved_thumbnail": thumb,
            }
        )
    return enriched


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/favicon.ico", include_in_schema=False)
def favicon_redirect() -> RedirectResponse:
    return RedirectResponse(url="/static/favicon.svg", status_code=302)


@app.get("/", response_class=HTMLResponse)
def home_page(request: Request) -> HTMLResponse:
    data = load_portfolio()
    projects_sorted = sorted(data.projects, key=lambda p: (p.order, p.title))
    featured_projects = [p for p in projects_sorted if p.featured] or projects_sorted[:3]
    maps_sorted = sorted(data.gis_maps, key=lambda m: (m.order, m.title))
    pubs_sorted = sorted(data.publications, key=lambda p: (p.order, -int(p.year) if p.year.isdigit() else 0))
    videos_enriched = _enrich_videos(data)
    experiences_sorted = sorted(data.experiences, key=lambda e: (e.order, e.dates))

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "portfolio": data,
            "projects": projects_sorted,
            "featured_projects": featured_projects,
            "gis_maps": maps_sorted,
            "publications": pubs_sorted,
            "videos": videos_enriched,
            "experiences": experiences_sorted,
            "is_admin": is_authenticated_request(request),
            "page_title": f"{data.profile.full_name} — {data.profile.title}",
            "page_description": data.profile.hero_intro[:160],
        },
    )


@app.get("/projets/{slug}", response_class=HTMLResponse)
def project_detail_page(request: Request, slug: str) -> HTMLResponse:
    data = load_portfolio()
    projects_sorted = sorted(data.projects, key=lambda p: (p.order, p.title))
    idx = next((i for i, p in enumerate(projects_sorted) if p.slug == slug), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Projet introuvable.")

    project = projects_sorted[idx]
    prev_project = projects_sorted[idx - 1] if idx > 0 else None
    next_project = projects_sorted[idx + 1] if idx + 1 < len(projects_sorted) else None

    parsed_videos = []
    for url in project.linked_video_urls:
        parsed = parse_video_url(url)
        parsed_videos.append(
            {
                "url": url,
                "valid": parsed.valid,
                "provider": parsed.provider,
                "embed_url": parsed.embed_url,
                "error_message": parsed.error_message,
            }
        )

    return templates.TemplateResponse(
        request=request,
        name="project_detail.html",
        context={
            "portfolio": data,
            "project": project,
            "prev_project": prev_project,
            "next_project": next_project,
            "parsed_videos": parsed_videos,
            "is_admin": is_authenticated_request(request),
            "page_title": f"{project.title} — {data.profile.full_name}",
            "page_description": (project.summary or data.profile.hero_intro)[:160],
        },
    )


@app.get("/api/portfolio")
def api_public_portfolio() -> PortfolioData:
    return load_portfolio()


@app.get("/api/video/preview")
def api_video_preview(url: str) -> dict[str, Any]:
    parsed = parse_video_url(url)
    return {
        "valid": parsed.valid,
        "provider": parsed.provider,
        "embed_url": parsed.embed_url,
        "auto_thumbnail": parsed.auto_thumbnail,
        "error_message": parsed.error_message,
    }


@app.post("/api/contact")
def api_submit_contact(payload: ContactMessageIn) -> dict[str, Any]:
    if "@" not in payload.email or "." not in payload.email.split("@")[-1]:
        raise HTTPException(status_code=422, detail="Adresse e-mail invalide.")
    record = append_message(payload)
    return {
        "ok": True,
        "id": record.id,
        "message": "Votre message a bien été enregistré. Merci pour votre prise de contact.",
    }


# ---------------- ADMIN PAGES & AUTH ----------------


@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request) -> HTMLResponse:
    if is_authenticated_request(request):
        return RedirectResponse(url="/admin", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name="admin_login.html",
        context={
            "configured": is_admin_configured(),
            "page_title": "Administration — Connexion",
        },
    )


@app.get("/admin", response_class=HTMLResponse)
def admin_studio_page(request: Request) -> HTMLResponse:
    if not is_authenticated_request(request):
        return RedirectResponse(url="/admin/login", status_code=302)
    data = load_portfolio()
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "portfolio": data,
            "page_title": "Studio CMS — Gestion du Portfolio",
        },
    )


class PasswordPayload(BaseModel):
    password: str


@app.post("/api/admin/setup")
def api_admin_setup(payload: PasswordPayload) -> JSONResponse:
    if is_admin_configured():
        raise HTTPException(status_code=403, detail="Un mot de passe administrateur est déjà configuré.")
    try:
        set_admin_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    token = create_session_token()
    resp = JSONResponse({"ok": True, "message": "Mot de passe administrateur initialisé."})
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=PRODUCTION,
    )
    return resp


@app.post("/api/admin/login")
def api_admin_login(request: Request, payload: PasswordPayload) -> JSONResponse:
    if not is_admin_configured():
        raise HTTPException(status_code=400, detail="Aucun mot de passe configuré. Veuillez initialiser l'accès.")

    client_ip = request.client.host if request.client else "unknown"
    allowed, retry_after = check_rate_limit(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Trop de tentatives. Réessayez dans {retry_after} secondes.",
        )

    if not verify_admin_credentials(payload.password):
        record_failed_login(client_ip)
        raise HTTPException(status_code=401, detail="Mot de passe incorrect.")

    clear_login_attempts(client_ip)
    token = create_session_token()
    resp = JSONResponse({"ok": True})
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=PRODUCTION,
    )
    return resp


@app.post("/api/admin/logout")
def api_admin_logout() -> JSONResponse:
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSION_COOKIE_NAME)
    return resp


# ---------------- ADMIN CMS API ----------------


@app.get("/api/admin/portfolio", dependencies=[Depends(_require_admin)])
def api_admin_get_portfolio() -> PortfolioData:
    return load_portfolio()


@app.put("/api/admin/portfolio", dependencies=[Depends(_require_admin)])
def api_admin_save_portfolio(payload: PortfolioData) -> dict[str, Any]:
    # Garantit l'unicité et la propreté des slugs projets
    seen_slugs: set[str] = set()
    for idx, proj in enumerate(payload.projects):
        base = slugify(proj.slug or proj.title)
        candidate = base
        counter = 2
        while candidate in seen_slugs:
            candidate = f"{base}-{counter}"
            counter += 1
        proj.slug = candidate
        seen_slugs.add(candidate)
        if proj.order <= 0:
            proj.order = idx + 1

    saved = save_portfolio(payload)
    return {"ok": True, "portfolio": saved.model_dump()}


@app.post("/api/admin/upload", dependencies=[Depends(_require_admin)])
async def api_admin_upload(
    file: UploadFile = File(...),
    kind: str = Form("image"),
) -> dict[str, str]:
    filename = file.filename or "fichier"
    ext = Path(filename).suffix.lower()

    if kind == "image":
        allowed = ALLOWED_IMAGE_EXTENSIONS
    elif kind == "pdf":
        allowed = ALLOWED_DOC_EXTENSIONS
    elif kind == "map_html":
        allowed = ALLOWED_MAP_HTML_EXTENSIONS | ALLOWED_IMAGE_EXTENSIONS | ALLOWED_DOC_EXTENSIONS
    else:
        allowed = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_DOC_EXTENSIONS | ALLOWED_MAP_HTML_EXTENSIONS

    if ext not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Extension non autorisée ({ext}). Formats acceptés : {', '.join(sorted(allowed))}",
        )

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="Fichier trop volumineux (max 25 Mo).")

    safe_stem = slugify(Path(filename).stem)[:48]
    unique_name = f"{safe_stem}-{uuid.uuid4().hex[:8]}{ext}"
    dest = UPLOADS_DIR / unique_name
    dest.write_bytes(content)

    return {"url": f"/static/uploads/{unique_name}", "filename": unique_name}


@app.post("/api/admin/reset-demo", dependencies=[Depends(_require_admin)])
def api_admin_reset_demo() -> dict[str, Any]:
    demo = reset_to_demo()
    return {"ok": True, "portfolio": demo.model_dump()}


@app.post("/api/admin/build-static", dependencies=[Depends(_require_admin)])
def api_admin_build_static() -> dict[str, Any]:
    from app.static_export import build_static_site

    return build_static_site()


@app.get("/api/admin/export", dependencies=[Depends(_require_admin)])
def api_admin_export() -> Response:
    data = load_portfolio()
    content = json.dumps(data.model_dump(), ensure_ascii=False, indent=2)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="portfolio-export.json"'},
    )


@app.post("/api/admin/import", dependencies=[Depends(_require_admin)])
async def api_admin_import(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    try:
        parsed = json.loads(raw.decode("utf-8"))
        validated = PortfolioData.model_validate(parsed)
    except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(status_code=400, detail=f"Fichier JSON invalide : {exc}") from exc

    saved = save_portfolio(validated)
    return {"ok": True, "portfolio": saved.model_dump()}


@app.get("/api/admin/messages", dependencies=[Depends(_require_admin)])
def api_admin_messages() -> list[dict[str, Any]]:
    return [m.model_dump() for m in load_messages()]


class MessageReadPatch(BaseModel):
    read: bool


@app.patch("/api/admin/messages/{msg_id}", dependencies=[Depends(_require_admin)])
def api_admin_patch_message(msg_id: str, payload: MessageReadPatch) -> list[dict[str, Any]]:
    return [m.model_dump() for m in toggle_message_read(msg_id, payload.read)]


@app.delete("/api/admin/messages/{msg_id}", dependencies=[Depends(_require_admin)])
def api_admin_delete_message(msg_id: str) -> list[dict[str, Any]]:
    return [m.model_dump() for m in delete_message(msg_id)]
