"""Exportateur statique complet pour GitHub Pages (dossier docs/)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import BASE_DIR, STATIC_DIR
from app.storage import load_portfolio


def _rewrite_links(html: str, depth: int) -> str:
    """Convertit les URLs absolues (/static/..., /projets/..., /#...) en chemins relatifs."""
    prefix = "../" * depth  # "" à la racine, "../../" dans projets/<slug>/

    # Styles, scripts, images, PDF, cartes : /static/... -> prefix + static/...
    html = html.replace('"/static/', f'"{prefix}static/')
    html = html.replace("'/static/", f"'{prefix}static/")
    html = html.replace('data-modal-src="/static/', f'data-modal-src="{prefix}static/')
    html = html.replace('data-modal-external="/static/', f'data-modal-external="{prefix}static/')

    # Liens ancres vers l'accueil : /#section -> #section (racine) ou ../../index.html#section
    home_anchor = "#" if depth == 0 else f"{prefix}index.html#"
    html = html.replace('href="/#', f'href="{home_anchor}')

    # Liens pages projets : /projets/<slug> -> prefix + projets/<slug>/index.html
    html = re.sub(
        r'href="/projets/([a-zA-Z0-9_-]+)"',
        rf'href="{prefix}projets/\1/index.html"',
        html,
    )

    # Remplace le lien /admin par une mention discrète pour la version statique en ligne
    html = html.replace('href="/admin"', f'href="{home_anchor}contact"')
    html = html.replace("Gérer le portfolio", "Édition via version locale")
    html = html.replace("Studio CMS (connecté)", "Édition via version locale")
    html = html.replace("Administration CMS", "Version statique GitHub Pages")

    return html


def build_static_site(output_dir: Path | None = None) -> dict[str, object]:
    """Génère le site statique complet dans docs/ prêt pour GitHub Pages."""
    from app.main import app

    out = output_dir or (BASE_DIR / "docs")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / ".nojekyll").write_text("", encoding="utf-8")

    # Copie des assets statiques (CSS, JS, démo, uploads, favicon)
    shutil.copytree(STATIC_DIR, out / "static", dirs_exist_ok=True)

    # Marque le mode statique pour main.js (fallback formulaire contact vers mailto:)
    portfolio = load_portfolio()
    client = TestClient(app)

    home_res = client.get("/")
    if home_res.status_code != 200:
        raise RuntimeError(f"Erreur rendu accueil: {home_res.status_code}")

    home_html = _rewrite_links(home_res.text, depth=0)
    # Injecte l'attribut data-static-mode et l'email pour le fallback contact sans serveur
    home_html = home_html.replace(
        "<body",
        f'<body data-static-mode="true" data-contact-email="{portfolio.profile.email}"',
        1,
    )
    (out / "index.html").write_text(home_html, encoding="utf-8")

    # Génère chaque page individuelle de projet
    projects_count = 0
    for proj in portfolio.projects:
        res = client.get(f"/projets/{proj.slug}")
        if res.status_code != 200:
            raise RuntimeError(f"Erreur rendu projet {proj.slug}: {res.status_code}")
        proj_dir = out / "projets" / proj.slug
        proj_dir.mkdir(parents=True, exist_ok=True)
        proj_html = _rewrite_links(res.text, depth=2)
        proj_html = proj_html.replace(
            "<body",
            f'<body data-static-mode="true" data-contact-email="{portfolio.profile.email}"',
            1,
        )
        (proj_dir / "index.html").write_text(proj_html, encoding="utf-8")
        projects_count += 1

    return {
        "ok": True,
        "output_dir": str(out),
        "projects_exported": projects_count,
    }
