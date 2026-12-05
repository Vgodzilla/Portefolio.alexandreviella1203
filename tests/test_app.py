"""Suite de tests automatisés : pages publiques, médias, sécurité admin, CMS et contact."""

from __future__ import annotations

import html as html_lib
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.media_utils import parse_video_url
from app.storage import load_portfolio, save_portfolio


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Isole les fichiers de données et définit un mot de passe admin de test."""
    data_dir = tmp_path / "data"
    backups_dir = data_dir / "backups"
    uploads_dir = tmp_path / "uploads"
    data_dir.mkdir(parents=True)
    backups_dir.mkdir(parents=True)
    uploads_dir.mkdir(parents=True)

    monkeypatch.setattr("app.config.DATA_DIR", data_dir)
    monkeypatch.setattr("app.config.BACKUPS_DIR", backups_dir)
    monkeypatch.setattr("app.config.PORTFOLIO_FILE", data_dir / "portfolio.json")
    monkeypatch.setattr("app.config.MESSAGES_FILE", data_dir / "messages.json")
    monkeypatch.setattr("app.config.AUTH_FILE", data_dir / "admin_auth.json")
    monkeypatch.setattr("app.config.UPLOADS_DIR", uploads_dir)

    monkeypatch.setattr("app.storage.BACKUPS_DIR", backups_dir)
    monkeypatch.setattr("app.storage.PORTFOLIO_FILE", data_dir / "portfolio.json")
    monkeypatch.setattr("app.storage.MESSAGES_FILE", data_dir / "messages.json")
    monkeypatch.setattr("app.security.AUTH_FILE", data_dir / "admin_auth.json")
    monkeypatch.setattr("app.main.UPLOADS_DIR", uploads_dir)

    monkeypatch.setenv("ADMIN_PASSWORD", "test-secret-password-2026")
    monkeypatch.setenv("SESSION_SECRET", "unit-test-session-secret-key-123456")
    yield


def test_public_pages_and_demo_assets():
    client = TestClient(app)

    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.json() == {"status": "ok"}

    res_home = client.get("/")
    assert res_home.status_code == 200
    html = res_home.text
    # Vérifie les sections principales actives et la suppression de Recherche & publications
    for section_id in (
        'id="accueil"',
        'id="apropos"',
        'id="projets"',
        'id="cartographie"',
        'id="multimedia"',
        'id="competences"',
        'id="experiences"',
        'id="contact"',
        'id="sidebarCollapseBtn"',
    ):
        assert section_id in html
    assert 'id="recherche"' not in html
    assert 'class="about-editorial"' not in html
    assert "MÉTHODOLOGIE DE TRAVAIL" not in html
    assert "Savoir-faire territoriaux" not in html

    # Vérifie une page projet individuelle et les assets générés
    data = load_portfolio()
    slug = data.projects[0].slug
    res_proj = client.get(f"/projets/{slug}")
    assert res_proj.status_code == 200
    assert data.projects[0].title in html_lib.unescape(res_proj.text)

    for asset in (
        "/static/demo/portrait-demo.png",
        "/static/demo/carte-submersion-hd.png",
        "/static/demo/carte-interactive-littoral.html",
        "/static/demo/cv-exemple.pdf",
        "/static/demo/memoire-littoral-exemple.pdf",
    ):
        r = client.get(asset)
        assert r.status_code == 200


def test_video_url_parser_valid_and_invalid():
    yt = parse_video_url("https://www.youtube.com/watch?v=aqz-KE-bpKQ")
    assert yt.valid is True
    assert yt.provider == "YouTube"
    assert "youtube-nocookie.com/embed/aqz-KE-bpKQ" in yt.embed_url

    yt_short = parse_video_url("https://youtu.be/aqz-KE-bpKQ")
    assert yt_short.valid is True

    vm = parse_video_url("https://vimeo.com/76979871")
    assert vm.valid is True
    assert vm.provider == "Vimeo"
    assert "player.vimeo.com/video/76979871" in vm.embed_url

    bad = parse_video_url("not-a-valid-url")
    assert bad.valid is False
    assert "invalide" in bad.error_message.lower()

    bad_yt = parse_video_url("https://www.youtube.com/watch?v=short")
    assert bad_yt.valid is False
    assert bad_yt.error_message


def test_contact_form_validation_and_persistence():
    client = TestClient(app)

    bad_res = client.post(
        "/api/contact",
        json={"name": "A", "email": "invalid", "subject": "Hi", "message": "court"},
    )
    assert bad_res.status_code == 422

    ok_res = client.post(
        "/api/contact",
        json={
            "name": "Camille Durand",
            "email": "camille@exemple.org",
            "organization": "Agence Littorale",
            "subject": "Collaboration SIG",
            "message": "Bonjour, nous souhaitons échanger à propos de vos cartes interactives.",
        },
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["ok"] is True


def test_admin_security_and_cms_crud_flow():
    client = TestClient(app)

    # Accès non authentifié refusé
    assert client.get("/admin", follow_redirects=False).status_code == 302
    assert client.get("/api/admin/portfolio").status_code == 401
    assert client.get("/api/admin/messages").status_code == 401

    # Mauvais mot de passe
    bad_login = client.post("/api/admin/login", json={"password": "wrong-password"})
    assert bad_login.status_code == 401

    # Connexion valide
    ok_login = client.post("/api/admin/login", json={"password": "test-secret-password-2026"})
    assert ok_login.status_code == 200

    # Lecture et ajout d'un projet via l'API CMS
    portfolio = client.get("/api/admin/portfolio").json()
    portfolio["profile"]["full_name"] = "Alex Martin"
    portfolio["projects"].insert(
        0,
        {
            "id": "prj-custom-1",
            "slug": "etude-port-test",
            "title": "Étude portuaire test",
            "subtitle": "Sous-titre test",
            "project_nature": "Diagnostic",
            "category": "Urbanisme",
            "categories": ["Urbanisme"],
            "period": "2026",
            "territory": "Port test",
            "scale": "1/5000",
            "cover_image": "/static/demo/cover-littoral.png",
            "summary": "Résumé de test",
            "keywords": ["Port", "SIG"],
            "featured": True,
            "order": 1,
            "is_demo": False,
            "blocks": [],
            "maps": [],
            "photos": [],
            "documents": [],
            "external_links": [],
            "linked_video_urls": [],
            "interactive_map_url": "",
        },
    )

    save_res = client.put("/api/admin/portfolio", json=portfolio)
    assert save_res.status_code == 200

    # Vérifie que la nouvelle page projet et l'accueil reflètent le changement
    home = client.get("/")
    assert "Alex Martin" in home.text
    assert "Étude portuaire test" in home.text
    assert client.get("/projets/etude-port-test").status_code == 200

    # Upload sécurisé : extension valide acceptée, script exécutable refusé
    up_ok = client.post(
        "/api/admin/upload",
        data={"kind": "image"},
        files={"file": ("carte.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert up_ok.status_code == 200
    assert up_ok.json()["url"].startswith("/static/uploads/")

    up_bad = client.post(
        "/api/admin/upload",
        data={"kind": "image"},
        files={"file": ("evil.js", b"alert(1)", "application/javascript")},
    )
    assert up_bad.status_code == 400


def test_static_export_for_github_pages(tmp_path: Path):
    from app.static_export import build_static_site

    out = tmp_path / "docs"
    result = build_static_site(out)
    assert result["ok"] is True
    assert (out / ".nojekyll").exists()
    assert (out / "index.html").exists()
    assert (out / "static" / "css" / "design-system.css").exists()

    index_html = (out / "index.html").read_text(encoding="utf-8")
    assert 'data-static-mode="true"' in index_html
    assert '"/static/' not in index_html
    assert '"static/css/design-system.css"' in index_html

    data = load_portfolio()
    first_slug = data.projects[0].slug
    proj_file = out / "projets" / first_slug / "index.html"
    assert proj_file.exists()
    proj_html = proj_file.read_text(encoding="utf-8")
    assert '"../../static/css/design-system.css"' in proj_html

