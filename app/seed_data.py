"""Génération des données de démonstration [EXEMPLE] et des visuels/PDF/cartes locales."""

from __future__ import annotations

import math
from pathlib import Path

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

from app.config import DEMO_DIR
from app.models import (
    ExperienceItem,
    GisMapItem,
    KeyFigure,
    MethodStep,
    PortfolioData,
    ProfileConfig,
    Project,
    ProjectBlock,
    ProjectDocument,
    ProjectLink,
    ProjectMediaImage,
    PublicationItem,
    SkillCategory,
    SkillItem,
    SocialLink,
    ToolkitItem,
    VideoItem,
)


def _load_font(size: int) -> ImageFont.ImageFont:
    for candidate in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _draw_grid_and_contours(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    primary: tuple[int, int, int],
    secondary: tuple[int, int, int],
    sage: tuple[int, int, int],
    variant: int = 0,
) -> None:
    # Quadrillage cartographique léger
    step = 64
    for x in range(0, width, step):
        draw.line([(x, 0), (x, height)], fill=(28, 38, 52), width=1)
    for y in range(0, height, step):
        draw.line([(0, y), (width, y)], fill=(28, 38, 52), width=1)

    # Courbes de niveau / isochrones
    cx = int(width * (0.62 if variant % 2 == 0 else 0.38))
    cy = int(height * 0.48)
    for ring in range(1, 10):
        pts = []
        base_r = ring * (min(width, height) * 0.065)
        for deg in range(0, 365, 10):
            rad = math.radians(deg)
            wobble = (
                math.sin(rad * (3 + variant % 3) + ring * 0.5) * 18
                + math.cos(rad * 2 - ring * 0.3) * 12
            )
            r = base_r + wobble
            pts.append((cx + math.cos(rad) * r * 1.25, cy + math.sin(rad) * r * 0.85))
        color = primary if ring % 3 == 0 else (secondary if ring % 2 == 0 else sage)
        draw.line(pts, fill=color, width=2 if ring % 3 == 0 else 1)


def _create_map_image(
    path: Path,
    title: str,
    subtitle: str,
    tag: str,
    variant: int,
    size: tuple[int, int] = (1200, 750),
) -> None:
    if path.exists():
        return
    w, h = size
    img = Image.new("RGB", (w, h), (13, 21, 34))
    draw = ImageDraw.Draw(img)

    _draw_grid_and_contours(
        draw,
        w,
        h,
        primary=(34, 211, 238),
        secondary=(59, 130, 246),
        sage=(82, 183, 136),
        variant=variant,
    )

    # Polygones d'analyse spatiale semi-stylisés
    if variant % 3 == 0:
        # Trait de côte & zones submersibles
        coast = [(0, int(h * 0.65)), (260, int(h * 0.56)), (540, int(h * 0.62)), (880, int(h * 0.44)), (w, int(h * 0.5))]
        draw.polygon(coast + [(w, h), (0, h)], fill=(18, 38, 66))
        draw.line(coast, fill=(34, 211, 238), width=4)
        coast_al = [(x, y - 34) for x, y in coast]
        draw.line(coast_al, fill=(243, 114, 127), width=2)
    elif variant % 3 == 1:
        # Trame urbaine & axes de mobilité
        for i in range(6):
            y0 = 120 + i * 92
            draw.line([(80, y0), (w - 80, y0 - 40)], fill=(38, 64, 102), width=3)
        draw.line([(120, h - 110), (w * 0.52, h * 0.45), (w - 110, 140)], fill=(34, 211, 238), width=5)
        for px, py in [(240, 560), (450, 440), (620, 340), (880, 220)]:
            draw.ellipse((px - 10, py - 10, px + 10, py + 10), fill=(18, 18, 18), outline=(34, 211, 238), width=3)
    else:
        # Îlots de chaleur / trame verte
        for rx, ry, r, col in [
            (380, 310, 110, (77, 158, 122)),
            (690, 390, 140, (37, 99, 235)),
            (860, 240, 85, (255, 164, 43)),
        ]:
            draw.ellipse((rx - r, ry - r, rx + r, ry + r), outline=col, width=3)
            draw.ellipse((rx - r // 2, ry - r // 2, rx + r // 2, ry + r // 2), outline=col, width=2)

    # Cartouche de légende en bas
    draw.rectangle([(36, h - 154), (w - 36, h - 36)], fill=(18, 22, 30), outline=(59, 130, 246), width=1)

    font_tag = _load_font(18)
    font_title = _load_font(32)
    font_sub = _load_font(20)

    draw.rounded_rectangle([(56, h - 138), (340, h - 104)], radius=16, fill=(28, 45, 72))
    draw.text((74, h - 131), tag.upper(), fill=(34, 211, 238), font=font_tag)
    draw.text((56, h - 95), title, fill=(255, 255, 255), font=font_title)
    draw.text((56, h - 58), subtitle, fill=(179, 179, 179), font=font_sub)

    # Flèche Nord & échelle
    nx, ny = w - 92, 86
    draw.ellipse((nx - 32, ny - 32, nx + 32, ny + 32), fill=(18, 22, 30), outline=(124, 124, 124), width=1)
    draw.polygon([(nx, ny - 20), (nx - 10, ny + 12), (nx, ny + 4), (nx + 10, ny + 12)], fill=(34, 211, 238))
    draw.text((nx - 6, ny - 46), "N", fill=(255, 255, 255), font=font_tag)

    # Barre d'échelle
    sx, sy = w - 260, h - 72
    draw.line([(sx, sy), (sx + 180, sy)], fill=(255, 255, 255), width=3)
    draw.line([(sx, sy - 6), (sx, sy + 6)], fill=(255, 255, 255), width=2)
    draw.line([(sx + 180, sy - 6), (sx + 180, sy + 6)], fill=(255, 255, 255), width=2)
    draw.text((sx + 52, sy - 26), "0     2 km [EXEMPLE]", fill=(179, 179, 179), font=_load_font(14))

    img.save(path, format="PNG")


def _create_portrait_placeholder(path: Path) -> None:
    if path.exists():
        return
    w, h = 640, 640
    img = Image.new("RGB", (w, h), (15, 24, 38))
    draw = ImageDraw.Draw(img)
    _draw_grid_and_contours(
        draw, w, h, primary=(34, 211, 238), secondary=(37, 99, 235), sage=(77, 158, 122), variant=2
    )
    # Silhouette éditoriale sobre
    cx = w // 2
    draw.ellipse((cx - 190, 80, cx + 190, 460), outline=(34, 211, 238), width=2)
    draw.ellipse((cx - 72, 165, cx + 72, 309), fill=(26, 39, 58), outline=(59, 130, 246), width=3)
    draw.pieslice((cx - 150, 325, cx + 150, 620), start=180, end=360, fill=(26, 39, 58), outline=(59, 130, 246), width=3)
    draw.rounded_rectangle([(155, 515), (485, 565)], radius=24, fill=(18, 22, 30), outline=(34, 211, 238), width=1)
    draw.text((190, 529), "PORTRAIT EXEMPLE", fill=(255, 255, 255), font=_load_font(22))
    img.save(path, format="PNG")


def _create_demo_pdf(path: Path, doc_title: str, subtitle: str, sections: list[tuple[str, str]]) -> None:
    if path.exists():
        return
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Bandeau sombre en tête
    pdf.set_fill_color(18, 24, 36)
    pdf.rect(0, 0, 210, 42, style="F")
    pdf.set_text_color(34, 211, 238)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_xy(15, 10)
    pdf.cell(0, 6, "DOCUMENT DE DEMONSTRATION [EXEMPLE] - PORTFOLIO URBANISME & SIG")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 17)
    pdf.set_xy(15, 18)
    pdf.multi_cell(180, 7, doc_title.encode("latin-1", "replace").decode("latin-1"))

    pdf.set_text_color(180, 190, 205)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(15, 33)
    pdf.cell(0, 5, subtitle.encode("latin-1", "replace").decode("latin-1"))

    pdf.set_y(52)
    for heading, body in sections:
        pdf.set_text_color(20, 40, 70)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, heading.encode("latin-1", "replace").decode("latin-1"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(45, 55, 70)
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 5.5, body.encode("latin-1", "replace").decode("latin-1"))
        pdf.ln(4)

    pdf.output(str(path))


def _create_interactive_map_html(path: Path, mode: str) -> None:
    if path.exists():
        return
    if mode == "littoral":
        title = "Carte interactive [EXEMPLE] — Vulnérabilité littorale & submersion"
        center = "[46.1603, -1.1511]"
        zoom = "12"
        layers_js = """
        const zones = [
          {
            name: "Secteur littoral Nord [Exemple]",
            risk: "Élevé (submersion +1,0 m)",
            color: "#f3727f",
            coords: [[46.178, -1.195], [46.182, -1.168], [46.168, -1.160], [46.164, -1.186]]
          },
          {
            name: "Marais rétro-littoral [Exemple]",
            risk: "Zone tampon écologique",
            color: "#52b788",
            coords: [[46.165, -1.155], [46.170, -1.125], [46.152, -1.120], [46.148, -1.148]]
          },
          {
            name: "Secteur portuaire & façade urbaine [Exemple]",
            risk: "Enjeu d'adaptation bâtie",
            color: "#22d3ee",
            coords: [[46.158, -1.175], [46.160, -1.152], [46.145, -1.148], [46.144, -1.170]]
          }
        ];
        zones.forEach(z => {
          L.polygon(z.coords, { color: z.color, fillColor: z.color, fillOpacity: 0.28, weight: 2 })
            .bindPopup(`<strong>${z.name}</strong><br/>Indicateur : ${z.risk}<br/><em>Données fictives de démonstration</em>`)
            .addTo(map);
        });
        """
    else:
        title = "Carte interactive [EXEMPLE] — Corridors de mobilités douces & polarités"
        center = "[47.2184, -1.5536]"
        zoom = "13"
        layers_js = """
        const corridor = [[47.235, -1.585], [47.224, -1.565], [47.216, -1.552], [47.206, -1.535], [47.198, -1.515]];
        L.polyline(corridor, { color: "#22d3ee", weight: 5, opacity: 0.9 })
          .bindPopup("<strong>Corridor structurant vélo [Exemple]</strong><br/>Liaison inter-quartiers 6,4 km")
          .addTo(map);
        const nodes = [
          { pos: [47.224, -1.565], label: "Pôle d'échange Nord [Exemple]" },
          { pos: [47.216, -1.552], label: "Centralité urbaine [Exemple]" },
          { pos: [47.206, -1.535], label: "Quartier en renouvellement [Exemple]" }
        ];
        nodes.forEach(n => {
          L.circleMarker(n.pos, { radius: 8, color: "#22d3ee", fillColor: "#121212", fillOpacity: 1, weight: 3 })
            .bindPopup(`<strong>${n.label}</strong><br/><em>Point d'analyse de démonstration</em>`)
            .addTo(map);
        });
        """

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>
    html, body, #map {{ height: 100%; margin: 0; background: #121212; font-family: system-ui, sans-serif; }}
    .map-badge {{
      position: absolute; top: 12px; left: 54px; z-index: 900;
      background: rgba(18, 18, 18, 0.9); color: #fff;
      border: 1px solid rgba(34, 211, 238, 0.4); border-radius: 999px;
      padding: 6px 14px; font-size: 12px; backdrop-filter: blur(8px);
    }}
    .map-badge span {{ color: #22d3ee; font-weight: 700; }}
  </style>
</head>
<body>
  <div class="map-badge"><span>CARTE INTERACTIVE [EXEMPLE]</span> — {title}</div>
  <div id="map"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const map = L.map('map').setView({center}, {zoom});
    L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{
      attribution: '&copy; OpenStreetMap &copy; CARTO',
      maxZoom: 19
    }}).addTo(map);
    {layers_js}
  </script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def ensure_demo_assets() -> None:
    """Crée les images, cartes interactives et PDF de démonstration locaux s'ils n'existent pas."""
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    _create_portrait_placeholder(DEMO_DIR / "portrait-demo.png")

    _create_map_image(
        DEMO_DIR / "cover-littoral.png",
        "Diagnostic littoral & recomposition [Exemple]",
        "Cartographie des aleas cotiers et enjeux fonciers — QGIS",
        "Aménagement littoral · Exemple",
        variant=0,
    )
    _create_map_image(
        DEMO_DIR / "cover-mobilite.png",
        "Planification des mobilites actives [Exemple]",
        "Accessibilite isochrone et polarites territoriales",
        "Urbanisme & Planification · Exemple",
        variant=1,
    )
    _create_map_image(
        DEMO_DIR / "cover-ilots-chaleur.png",
        "Ilots de chaleur urbains & trame verte [Exemple]",
        "Teledetection thermique et vulnerabilite climatique",
        "Environnement & Risques · Exemple",
        variant=2,
    )
    _create_map_image(
        DEMO_DIR / "cover-atlas-estuaire.png",
        "Atlas cartographique d'estuaire [Exemple]",
        "Dynamiques d'occupation du sol 1990-2025",
        "Cartographie / SIG · Exemple",
        variant=3,
    )
    _create_map_image(
        DEMO_DIR / "cover-documentaire.png",
        "Territoires en transition — Film [Exemple]",
        "Reportage de terrain et entretiens d'acteurs locaux",
        "Audiovisuel · Exemple",
        variant=4,
    )
    _create_map_image(
        DEMO_DIR / "carte-submersion-hd.png",
        "Alea submersion marine et trait de cote [Exemple]",
        "Croisement MNT LiDAR, niveaux marins extremes et bati expose",
        "Carte statique PNG · Exemple",
        variant=0,
        size=(1400, 900),
    )
    _create_map_image(
        DEMO_DIR / "carte-morphologie-hd.png",
        "Morphologie urbaine & ilots de chaleur [Exemple]",
        "Analyse multicritere densite batie / vegetation / temperature de surface",
        "Carte statique PNG · Exemple",
        variant=2,
        size=(1400, 900),
    )

    _create_interactive_map_html(DEMO_DIR / "carte-interactive-littoral.html", mode="littoral")
    _create_interactive_map_html(DEMO_DIR / "carte-interactive-mobilite.html", mode="mobilite")

    _create_demo_pdf(
        DEMO_DIR / "cv-exemple.pdf",
        "Curriculum Vitae [MODELE DE DEMONSTRATION]",
        "Remplacez ce fichier par votre veritable CV depuis /admin",
        [
            (
                "Avertissement",
                "Ce document est un fichier PDF de demonstration genere automatiquement. "
                "Importez votre veritable CV au format PDF depuis l'espace d'administration (/admin).",
            ),
            (
                "Profil cible",
                "Etudiant en Master Amenagement et Urbanisme - dynamiques territoriales, "
                "amenagement littoral, politiques publiques environnementales et SIG.",
            ),
        ],
    )
    _create_demo_pdf(
        DEMO_DIR / "memoire-littoral-exemple.pdf",
        "Memoire universitaire [EXEMPLE DE DEMONSTRATION]",
        "Recomposition spatiale des littoraux face a la montee du niveau marin",
        [
            (
                "Resume (Exemple)",
                "Ce document illustre la visionneuse PDF integree au portfolio. "
                "Il presente la structure type d'un memoire universitaire en urbanisme littoral : "
                "etat de l'art, methodologie SIG sous QGIS, analyse des documents d'urbanisme (SCoT, PLUi) "
                "et scenarios d'adaptation.",
            ),
            (
                "Methodologie spatiale (Exemple)",
                "Croisement des donnees topographiques LiDAR, des limites cadastrales et des zonages "
                "reglementaires (Loi Littoral, PPRL) afin d'identifier les secteurs prioritaires de relocalisation.",
            ),
        ],
    )
    _create_demo_pdf(
        DEMO_DIR / "rapport-diagnostic-exemple.pdf",
        "Rapport d'etude territoriale [EXEMPLE DE DEMONSTRATION]",
        "Diagnostic environnemental et trame verte et bleue intercommunale",
        [
            (
                "Contexte de l'etude (Exemple)",
                "Ce rapport de demonstration sert de modele pour vos propres rapports d'etudes, "
                "diagnostics territoriaux ou notes de synthese.",
            ),
            (
                "Preconisations principales (Exemple)",
                "1. Preserver les continuites ecologiques littorales et retro-littorales.\n"
                "2. Desimpermeabiliser les espaces publics exposes aux ruissellements.\n"
                "3. Articuler planification urbaine et gestion integree des risques.",
            ),
        ],
    )


def get_default_portfolio() -> PortfolioData:
    """Retourne un jeu complet de données de démonstration clairement identifiées [EXEMPLE]."""
    return PortfolioData(
        profile=ProfileConfig(
            full_name="Prénom Nom [Exemple]",
            title="Urbanisme · Aménagement · Cartographie & Recherche",
            expertise="Dynamiques territoriales, aménagement littoral & SIG",
            location="Littoral Atlantique / France [Exemple]",
            avatar_url="/static/demo/portrait-demo.png",
            hero_image_url="/static/demo/portrait-demo.png",
            hero_intro=(
                "Étudiant en Master Aménagement et Urbanisme, spécialisé dans les dynamiques territoriales, "
                "l'aménagement littoral et les politiques environnementales. Je m'intéresse aux transformations "
                "des territoires, aux enjeux de transition écologique et aux outils de représentation et d'analyse spatiale."
            ),
            about_headline=(
                "Articuler diagnostic territorial, analyse spatiale sous SIG et narration visuelle "
                "pour éclairer les transitions des territoires."
            ),
            about_body=(
                "Texte de présentation modifiable depuis l'espace d'administration (/admin). "
                "Ce portfolio rassemble travaux universitaires, productions cartographiques, études de terrain, "
                "publications scientifiques et réalisations audiovisuelles dans une interface sobre et immersive."
            ),
            cv_url="/static/demo/cv-exemple.pdf",
            cv_label="Télécharger mon CV",
            email="contact@exemple-portfolio.fr",
            contact_intro=(
                "Disponible pour échanger autour de projets d'urbanisme, d'études littorales, "
                "de cartographie SIG ou de collaborations de recherche. "
                "(Coordonnées d'exemple à personnaliser dans /admin.)"
            ),
            availability_badge="Portfolio évolutif · Données d'exemple modifiables",
            socials=[
                SocialLink(label="LinkedIn [Exemple]", url="https://www.linkedin.com", icon="linkedin"),
                SocialLink(label="ORCID / Recherche [Exemple]", url="https://orcid.org", icon="book"),
                SocialLink(label="E-mail", url="mailto:contact@exemple-portfolio.fr", icon="mail"),
            ],
        ),
        key_figures=[
            KeyFigure(
                id="kf-projets",
                value="05",
                label="Projets de démo",
                detail="Donnée d'exemple modifiable manuellement",
                is_demo=True,
            ),
            KeyFigure(
                id="kf-cartes",
                value="04",
                label="Cartes & SIG (démo)",
                detail="Cartes statiques et interactives d'exemple",
                is_demo=True,
            ),
            KeyFigure(
                id="kf-recherche",
                value="04",
                label="Travaux présentés",
                detail="Mémoires, rapports et notes d'exemple",
                is_demo=True,
            ),
            KeyFigure(
                id="kf-territoires",
                value="03",
                label="Territoires d'étude",
                detail="Littoral, estuaire et aire urbaine [Exemple]",
                is_demo=True,
            ),
        ],
        skill_categories=[
            SkillCategory(
                id="cat-urbanisme",
                name="Urbanisme et aménagement",
                icon="compass",
                accent="blue",
                description="Planification stratégique, lecture réglementaire et conception territoriale.",
                skills=[
                    SkillItem(id="sk-1", name="Planification territoriale", description="SCoT, PLUi, documents cadres"),
                    SkillItem(id="sk-2", name="Aménagement urbain", description="Programmation et composition urbaine"),
                    SkillItem(id="sk-3", name="Aménagement littoral", description="Loi Littoral, recomposition spatiale"),
                    SkillItem(id="sk-4", name="Politiques publiques territoriales", description="Gouvernance et action publique"),
                    SkillItem(id="sk-5", name="Diagnostic territorial", description="Enjeux socio-économiques et paysagers"),
                ],
            ),
            SkillCategory(
                id="cat-sig",
                name="SIG et cartographie",
                icon="map",
                accent="cyan",
                description="Traitement de données géographiques, analyse spatiale et sémiologie graphique.",
                skills=[
                    SkillItem(id="sk-6", name="QGIS", description="Chaînes de traitement, mise en page, exports web"),
                    SkillItem(id="sk-7", name="Cartographie thématique", description="Sémiologie graphique et lisibilité"),
                    SkillItem(id="sk-8", name="Analyse spatiale", description="Croisements multicritères, isochrones, MNT"),
                    SkillItem(id="sk-9", name="Gestion de données géographiques", description="GeoPackage, PostGIS, métadonnées IGN"),
                    SkillItem(id="sk-10", name="Production de cartes", description="Atlas, cartes statiques HD et cartes web"),
                ],
            ),
            SkillCategory(
                id="cat-env",
                name="Environnement et risques",
                icon="shield-alert",
                accent="sage",
                description="Analyse des vulnérabilités littorales, climatiques et écologiques.",
                skills=[
                    SkillItem(id="sk-11", name="Gestion des risques naturels", description="Submersion, érosion, ruissellement"),
                    SkillItem(id="sk-12", name="Vulnérabilité territoriale", description="Exposition des enjeux et résilience"),
                    SkillItem(id="sk-13", name="Adaptation climatique", description="Îlots de chaleur et solutions fondées sur la nature"),
                    SkillItem(id="sk-14", name="Gestion des espaces littoraux", description="Interfaces terre-mer et zones humides"),
                    SkillItem(id="sk-15", name="Environnement et transition écologique", description="Trame verte et bleue, sobriété foncière"),
                ],
            ),
            SkillCategory(
                id="cat-recherche",
                name="Recherche et analyse",
                icon="book-open",
                accent="blue",
                description="Méthodologie scientifique, enquêtes de terrain et rédaction analytique.",
                skills=[
                    SkillItem(id="sk-16", name="Recherche bibliographique", description="Veille scientifique et corpus académiques"),
                    SkillItem(id="sk-17", name="Analyse documentaire", description="Dépouillement de documents d'urbanisme"),
                    SkillItem(id="sk-18", name="Synthèse scientifique", description="Structuration d'état de l'art"),
                    SkillItem(id="sk-19", name="Analyse territoriale", description="Croisement qualitatif et quantitatif"),
                    SkillItem(id="sk-20", name="Rédaction de rapports", description="Mémoires, notes stratégiques et livrables"),
                ],
            ),
            SkillCategory(
                id="cat-audio",
                name="Audiovisuel et création",
                icon="film",
                accent="cyan",
                description="Valorisation sensible des territoires par l'image, le son et la vidéo.",
                skills=[
                    SkillItem(id="sk-21", name="Montage vidéo", description="Narration documentaire et capsules de terrain"),
                    SkillItem(id="sk-22", name="Production de contenus", description="Scénarisation et médiation territoriale"),
                    SkillItem(id="sk-23", name="Photographie", description="Reportage paysager et architecture"),
                    SkillItem(id="sk-24", name="Communication visuelle", description="Mise en page éditoriale et infographie"),
                ],
            ),
        ],
        toolkit=[
            ToolkitItem(id="tk-1", name="QGIS", category="SIG", short_code="QG"),
            ToolkitItem(id="tk-2", name="Leaflet / WebSIG", category="Cartographie web", short_code="LF"),
            ToolkitItem(id="tk-3", name="PostGIS / SQL", category="Données", short_code="PG"),
            ToolkitItem(id="tk-4", name="Python Spatial", category="Analyse", short_code="PY"),
            ToolkitItem(id="tk-5", name="InDesign / Mise en page", category="Édition", short_code="ID"),
            ToolkitItem(id="tk-6", name="Illustrator / SVG", category="Sémiologie", short_code="AI"),
            ToolkitItem(id="tk-7", name="DaVinci / Montage", category="Audiovisuel", short_code="DV"),
            ToolkitItem(id="tk-8", name="LaTeX / Zotero", category="Recherche", short_code="ZT"),
        ],
        methodology_steps=[
            MethodStep(
                step_number="01",
                title="Diagnostic & terrain",
                description="Collecte documentaire, arpentage photographique et lecture des jeux d'acteurs locaux.",
            ),
            MethodStep(
                step_number="02",
                title="Analyse spatiale & SIG",
                description="Structuration des bases géographiques, croisements multicritères et modélisation des aléas.",
            ),
            MethodStep(
                step_number="03",
                title="Scénarios d'aménagement",
                description="Traduction réglementaire (PLUi, Loi Littoral) et prospective territoriale durable.",
            ),
            MethodStep(
                step_number="04",
                title="Restitution visuelle",
                description="Cartes lisibles, rapports éditoriaux, capsules vidéo et interfaces cartographiques interactives.",
            ),
        ],
        project_categories=[
            "Urbanisme",
            "Aménagement littoral",
            "Cartographie / SIG",
            "Environnement",
            "Recherche scientifique",
            "Audiovisuel",
            "Projets universitaires",
            "Projets professionnels",
        ],
        projects=[
            Project(
                id="prj-littoral",
                slug="recomposition-littorale-facade-atlantique-exemple",
                title="[Exemple] Recomposition spatiale d'une commune littorale exposée à la submersion",
                subtitle="Atelier d'urbanisme prospectif et adaptation au recul du trait de côte",
                project_nature="Projet d'aménagement & diagnostic",
                category="Aménagement littoral",
                categories=["Aménagement littoral", "Urbanisme", "Cartographie / SIG", "Projets universitaires"],
                period="2025 — Semestre universitaire [Exemple]",
                territory="Façade littorale atlantique [Territoire fictif d'exemple]",
                scale="Échelle communale et intercommunale (1/10 000)",
                cover_image="/static/demo/cover-littoral.png",
                summary=(
                    "Projet universitaire d'exemple analysant la vulnérabilité du front bâti littoral et "
                    "proposant des scénarios de recomposition spatiale à horizon 2050-2100."
                ),
                keywords=["Loi Littoral", "Submersion marine", "Relocalisation", "QGIS", "PLUi"],
                featured=True,
                order=1,
                is_demo=True,
                interactive_map_url="/static/demo/carte-interactive-littoral.html",
                blocks=[
                    ProjectBlock(
                        id="b-ctx",
                        type="context",
                        title="Présentation et contexte",
                        content=(
                            "Contenu de démonstration [EXEMPLE]. Face à l'élévation du niveau marin et aux épisodes "
                            "de tempête, les communes littorales rétro-dunaire doivent articuler protection douce, "
                            "désartificialisation et recomposition urbaine."
                        ),
                    ),
                    ProjectBlock(
                        id="b-prb",
                        type="problem",
                        title="Problématique",
                        content=(
                            "Comment concilier le maintien de l'attractivité et des fonctions résidentielles d'un bourg "
                            "littoral avec la maîtrise de l'exposition aux aléas d'érosion et de submersion marine ?"
                        ),
                    ),
                    ProjectBlock(
                        id="b-obj",
                        type="objectives",
                        title="Objectifs de l'étude",
                        items=[
                            "Cartographier précisément le bâti et les réseaux situés sous la cote de référence.",
                            "Identifier des secteurs de report foncier compatibles avec le SCoT et le ZAN.",
                            "Élaborer des orientations d'aménagement et de programmation (OAP) résilientes.",
                        ],
                    ),
                    ProjectBlock(
                        id="b-mth",
                        type="methodology",
                        title="Méthodologie",
                        content=(
                            "Croisement sous QGIS des données LiDAR HD, du cadastre PCI, des enveloppes d'aléa "
                            "et d'une grille d'analyse paysagère relevée sur le terrain."
                        ),
                    ),
                    ProjectBlock(
                        id="b-ter",
                        type="territory",
                        title="Territoire d'étude",
                        content="Bande côtière urbanisée, secteur portuaire et marais rétro-littoral [Exemple].",
                    ),
                    ProjectBlock(
                        id="b-res",
                        type="results",
                        title="Résultats et conclusions",
                        content=(
                            "Production d'un atlas en trois horizons temporels (2030, 2050, 2100) et d'un phasage "
                            "opérationnel priorisant la renaturation des zones basses."
                        ),
                    ),
                ],
                maps=[
                    ProjectMediaImage(
                        url="/static/demo/carte-submersion-hd.png",
                        caption="[Exemple] Carte de croisement aléa submersion / enjeux bâtis sous QGIS",
                    )
                ],
                photos=[
                    ProjectMediaImage(
                        url="/static/demo/cover-littoral.png",
                        caption="[Exemple] Visuel cartographique d'illustration du secteur d'étude",
                    )
                ],
                documents=[
                    ProjectDocument(
                        title="Rapport de diagnostic [Exemple PDF]",
                        url="/static/demo/rapport-diagnostic-exemple.pdf",
                        file_type="PDF",
                        size_label="Exemple généré",
                    )
                ],
                external_links=[
                    ProjectLink(label="Géoportail IGN (référence)", url="https://www.geoportail.gouv.fr"),
                ],
            ),
            Project(
                id="prj-mobilite",
                slug="planification-mobilites-actives-aire-urbaine-exemple",
                title="[Exemple] Schéma directeur des mobilités actives et accessibilité des centralités",
                subtitle="Analyse isochrone et hiérarchisation d'un réseau cyclable intercommunal",
                project_nature="Étude de planification",
                category="Urbanisme",
                categories=["Urbanisme", "Cartographie / SIG", "Projets professionnels"],
                period="2025 — Étude appliquée [Exemple]",
                territory="Agglomération littorale [Territoire fictif d'exemple]",
                scale="Intercommunalité (1/25 000)",
                cover_image="/static/demo/cover-mobilite.png",
                summary=(
                    "Étude d'exemple évaluant le potentiel de report modal autour des pôles d'échanges "
                    "et modélisant les continuités cyclables sécurisées."
                ),
                keywords=["Mobilités actives", "Isochrones", "Planification", "Accessibilité", "WebSIG"],
                featured=True,
                order=2,
                is_demo=True,
                interactive_map_url="/static/demo/carte-interactive-mobilite.html",
                blocks=[
                    ProjectBlock(
                        id="b-ctx2",
                        type="context",
                        title="Présentation et contexte",
                        content=(
                            "Contenu de démonstration [EXEMPLE]. Dans le cadre d'un plan de mobilité simplifié, "
                            "l'étude vise à relier les quartiers périphériques aux gares et équipements structurants."
                        ),
                    ),
                    ProjectBlock(
                        id="b-mth2",
                        type="methodology",
                        title="Méthodologie",
                        content="Calcul d'isochrones à 10 et 15 minutes à vélo, audit des coupures urbaines et restitution Leaflet.",
                    ),
                    ProjectBlock(
                        id="b-res2",
                        type="results",
                        title="Résultats et conclusions",
                        content="Hiérarchisation de 3 corridors prioritaires et proposition d'aménagements phasés.",
                    ),
                ],
                maps=[
                    ProjectMediaImage(
                        url="/static/demo/cover-mobilite.png",
                        caption="[Exemple] Schéma des axes structurants et polarités",
                    )
                ],
                documents=[
                    ProjectDocument(
                        title="Note de synthèse mobilités [Exemple PDF]",
                        url="/static/demo/rapport-diagnostic-exemple.pdf",
                        file_type="PDF",
                        size_label="Exemple généré",
                    )
                ],
            ),
            Project(
                id="prj-icu",
                slug="vulnerabilite-ilots-chaleur-trame-verte-exemple",
                title="[Exemple] Îlots de chaleur urbains et potentiel de rafraîchissement végétal",
                subtitle="Télédétection thermique et trame verte en tissu urbain dense",
                project_nature="Étude environnementale & SIG",
                category="Environnement",
                categories=["Environnement", "Cartographie / SIG", "Recherche scientifique", "Projets universitaires"],
                period="2024 — Travail de recherche [Exemple]",
                territory="Centre-ville dense [Territoire fictif d'exemple]",
                scale="Échelle îlot et quartier (1/5 000)",
                cover_image="/static/demo/cover-ilots-chaleur.png",
                summary=(
                    "Croisement d'indices thermiques, de taux de minéralisation et d'indicateurs "
                    "socio-démographiques pour cibler la désimperméabilisation."
                ),
                keywords=["Îlots de chaleur", "Trame verte", "Adaptation climatique", "Télédétection"],
                featured=True,
                order=3,
                is_demo=True,
                blocks=[
                    ProjectBlock(
                        id="b-ctx3",
                        type="context",
                        title="Présentation et contexte",
                        content="Contenu de démonstration [EXEMPLE] consacré à la vulnérabilité thermique estivale.",
                    ),
                    ProjectBlock(
                        id="b-obj3",
                        type="objectives",
                        title="Objectifs",
                        items=[
                            "Identifier les points chauds urbains par imagerie satellite.",
                            "Croiser les anomalies thermiques avec les équipements sensibles (écoles, EHPAD).",
                        ],
                    ),
                    ProjectBlock(
                        id="b-res3",
                        type="results",
                        title="Résultats et conclusions",
                        content="Cartographie des secteurs prioritaires pour la plantation et la pleine terre.",
                    ),
                ],
                maps=[
                    ProjectMediaImage(
                        url="/static/demo/carte-morphologie-hd.png",
                        caption="[Exemple] Analyse morphologique et îlots de chaleur",
                    )
                ],
            ),
            Project(
                id="prj-atlas",
                slug="atlas-dynamiques-occupation-sol-estuaire-exemple",
                title="[Exemple] Atlas diachronique de l'occupation du sol d'un espace estuarien",
                subtitle="Évolution de l'artificialisation et des zones humides (1990-2025)",
                project_nature="Étude cartographique",
                category="Cartographie / SIG",
                categories=["Cartographie / SIG", "Environnement", "Projets universitaires"],
                period="2024 — Atlas SIG [Exemple]",
                territory="Estuaire & rétro-littoral [Territoire fictif d'exemple]",
                scale="Échelle régionale (1/50 000)",
                cover_image="/static/demo/cover-atlas-estuaire.png",
                summary=(
                    "Série de planches cartographiques comparatives mesurant la pression foncière "
                    "et le recul des prairies humides sur 35 ans."
                ),
                keywords=["Atlas", "Occupation du sol", "ZAN", "Estuaire", "Diachronie"],
                featured=False,
                order=4,
                is_demo=True,
                blocks=[
                    ProjectBlock(
                        id="b-ctx4",
                        type="context",
                        title="Présentation et contexte",
                        content="Contenu de démonstration [EXEMPLE] illustrant un travail purement cartographique et analytique.",
                    ),
                    ProjectBlock(
                        id="b-mth4",
                        type="methodology",
                        title="Méthodologie",
                        content="Harmonisation des nomenclatures Corine Land Cover / OCS GE et matrices de transition.",
                    ),
                ],
            ),
            Project(
                id="prj-doc",
                slug="capsule-documentaire-territoires-transition-exemple",
                title="[Exemple] Territoires en transition : regard documentaire sur les usages littoraux",
                subtitle="Production audiovisuelle et entretiens de terrain",
                project_nature="Production audiovisuelle",
                category="Audiovisuel",
                categories=["Audiovisuel", "Environnement", "Projets universitaires"],
                period="2024 — Documentaire court [Exemple]",
                territory="Littoral [Territoire fictif d'exemple]",
                scale="Approche sensible et micro-locale",
                cover_image="/static/demo/cover-documentaire.png",
                summary=(
                    "Film court d'exemple donnant la parole aux usagers, élus et gestionnaires d'espaces "
                    "naturels sur l'adaptation des rivages."
                ),
                keywords=["Documentaire", "Terrain", "Médiation", "Vidéo"],
                featured=False,
                order=5,
                is_demo=True,
                linked_video_urls=["https://www.youtube.com/watch?v=aqz-KE-bpKQ"],
                blocks=[
                    ProjectBlock(
                        id="b-ctx5",
                        type="context",
                        title="Présentation et contexte",
                        content="Contenu de démonstration [EXEMPLE] montrant l'intégration d'une vidéo par URL dans une page projet.",
                    ),
                ],
            ),
        ],
        gis_maps=[
            GisMapItem(
                id="map-submersion-interactive",
                title="[Exemple] Carte interactive — Vulnérabilité littorale & submersion",
                description=(
                    "Démonstrateur WebSIG Leaflet (compatible export QGIS2Web) présentant des zones "
                    "d'aléa littoral, espaces tampons et enjeux portuaires."
                ),
                map_kind="interactive",
                format_label="Leaflet / HTML",
                analysis_type="Cartographie des risques",
                territory="Littoral Atlantique [Exemple]",
                methodology="Superposition de polygones d'aléa et d'enjeux avec infobulles interactives.",
                data_sources="Fond CARTO Dark / OpenStreetMap · Couches vectorielles de démonstration",
                preview_image="/static/demo/cover-littoral.png",
                asset_url="/static/demo/carte-interactive-littoral.html",
                year="2025",
                order=1,
                is_demo=True,
            ),
            GisMapItem(
                id="map-submersion-statique",
                title="[Exemple] Planche cartographique — Aléa submersion & bâti exposé",
                description=(
                    "Exportation haute définition destinée à la lecture en grand format (échelle, "
                    "orientation, légende et superposition topographique)."
                ),
                map_kind="static",
                format_label="PNG HD",
                analysis_type="Cartographie des risques",
                territory="Commune littorale [Exemple]",
                methodology="Traitement MNT LiDAR et extraction du bâti sous QGIS 3.40.",
                data_sources="IGN BD TOPO / RGE ALTI (méthodologie type) · Visuel de démonstration",
                preview_image="/static/demo/carte-submersion-hd.png",
                asset_url="/static/demo/carte-submersion-hd.png",
                year="2025",
                order=2,
                is_demo=True,
            ),
            GisMapItem(
                id="map-mobilite-interactive",
                title="[Exemple] Carte interactive — Corridors de mobilités actives",
                description=(
                    "Carte WebSIG présentant la hiérarchisation d'un réseau cyclable structurant "
                    "et les pôles d'échanges multimodaux."
                ),
                map_kind="interactive",
                format_label="QGIS / Leaflet",
                analysis_type="Analyse spatiale",
                territory="Aire urbaine [Exemple]",
                methodology="Analyse réseau et identification des nœuds d'intermodalité.",
                data_sources="OpenStreetMap / Données synthétiques de démonstration",
                preview_image="/static/demo/cover-mobilite.png",
                asset_url="/static/demo/carte-interactive-mobilite.html",
                year="2025",
                order=3,
                is_demo=True,
            ),
            GisMapItem(
                id="map-morphologie-statique",
                title="[Exemple] Carte thématique — Morphologie urbaine & îlots de chaleur",
                description=(
                    "Représentation des contrastes thermiques intra-urbains et identification "
                    "des corridors de fraîcheur potentiels."
                ),
                map_kind="static",
                format_label="PNG HD",
                analysis_type="Cartographie thématique",
                territory="Centre-ville dense [Exemple]",
                methodology="Croisement densité bâtie, indice végétal NDVI et température de surface.",
                data_sources="Landsat / Copernicus (méthode type) · Visuel de démonstration",
                preview_image="/static/demo/carte-morphologie-hd.png",
                asset_url="/static/demo/carte-morphologie-hd.png",
                year="2024",
                order=4,
                is_demo=True,
            ),
        ],
        publications=[
            PublicationItem(
                id="pub-memoire",
                title="[Exemple] Recomposition spatiale des littoraux face à l'élévation du niveau marin : leviers fonciers et acceptabilité locale",
                nature="Mémoire universitaire",
                author="Prénom Nom [Exemple]",
                year="2025",
                research_domain="Aménagement littoral & politiques publiques",
                abstract=(
                    "Résumé de démonstration : ce mémoire explore l'articulation entre planification "
                    "stratégique (SCoT, PLUi), outils fonciers de maîtrise publique et concertation locale "
                    "dans les communes soumises au recul du trait de côte."
                ),
                keywords=["Mémoire", "Littoral", "Relocalisation", "PLUi", "Résilience"],
                pdf_url="/static/demo/memoire-littoral-exemple.pdf",
                external_url="",
                order=1,
                is_demo=True,
            ),
            PublicationItem(
                id="pub-rapport",
                title="[Exemple] Diagnostic territorial et trame verte et bleue à l'échelle intercommunale",
                nature="Rapport d'étude",
                author="Prénom Nom [Exemple]",
                year="2024",
                research_domain="Environnement & planification écologique",
                abstract=(
                    "Rapport d'atelier universitaire analysant les continuités écologiques rétro-littorales "
                    "et formulant des préconisations opérationnelles pour les documents d'urbanisme."
                ),
                keywords=["Trame verte et bleue", "ZAN", "Diagnostic", "Biodiversité"],
                pdf_url="/static/demo/rapport-diagnostic-exemple.pdf",
                external_url="",
                order=2,
                is_demo=True,
            ),
            PublicationItem(
                id="pub-note",
                title="[Exemple] Note de synthèse sur l'intégration des données LiDAR dans les PPRL",
                nature="Note de synthèse",
                author="Prénom Nom [Exemple]",
                year="2024",
                research_domain="SIG & prévention des risques naturels",
                abstract=(
                    "Note méthodologique synthétisant les apports des modèles numériques de terrain haute "
                    "résolution pour affiner la cartographie réglementaire des submersions."
                ),
                keywords=["LiDAR", "PPRL", "QGIS", "Submersion"],
                pdf_url="/static/demo/rapport-diagnostic-exemple.pdf",
                external_url="",
                order=3,
                is_demo=True,
            ),
            PublicationItem(
                id="pub-article",
                title="[Exemple] Vers une cartographie participative des vulnérabilités côtières",
                nature="Article scientifique",
                author="Prénom Nom [Exemple]",
                year="2025",
                research_domain="Géomatique & gouvernance territoriale",
                abstract=(
                    "Exemple d'entrée pour un article scientifique ou une publication en revue, "
                    "distinct d'un mémoire ou d'un rapport d'étude."
                ),
                keywords=["Cartographie participative", "WebSIG", "Gouvernance"],
                pdf_url="/static/demo/memoire-littoral-exemple.pdf",
                external_url="https://hal.science",
                order=4,
                is_demo=True,
            ),
        ],
        videos=[
            VideoItem(
                id="vid-1",
                title="[Exemple] Territoires littoraux en mutation — Capsule vidéo de démonstration",
                description=(
                    "Intégration automatique depuis une URL YouTube. Aucun fichier vidéo n'est hébergé "
                    "sur le serveur du portfolio."
                ),
                video_url="https://www.youtube.com/watch?v=aqz-KE-bpKQ",
                thumbnail_url="/static/demo/cover-documentaire.png",
                date="2025",
                category="Vidéos documentaires",
                order=1,
                is_demo=True,
            ),
            VideoItem(
                id="vid-2",
                title="[Exemple] Restitution d'atelier d'urbanisme — Modèle Vimeo",
                description=(
                    "Exemple d'intégration par URL Vimeo compatible mobile et desktop avec miniature "
                    "personnalisée."
                ),
                video_url="https://vimeo.com/76979871",
                thumbnail_url="/static/demo/cover-mobilite.png",
                date="2024",
                category="Présentations universitaires",
                order=2,
                is_demo=True,
            ),
        ],
        experiences=[
            ExperienceItem(
                id="exp-1",
                kind="Formation universitaire",
                title="[Exemple] Master Urbanisme et Aménagement du Territoire",
                organization="Université / Institut d'Urbanisme [Exemple à compléter]",
                dates="2024 — 2026",
                location="Ville universitaire [Exemple]",
                description=(
                    "Parcours orienté vers les dynamiques territoriales, l'aménagement littoral, "
                    "la transition écologique et l'analyse spatiale."
                ),
                missions=[
                    "Ateliers de projet urbain et diagnostic territorial intercommunal",
                    "Maîtrise avancée des SIG (QGIS), cartographie thématique et statistiques spatiales",
                    "Rédaction du mémoire de recherche sur la recomposition littorale",
                ],
                skills=["Urbanisme", "Aménagement littoral", "QGIS", "Politiques publiques"],
                order=1,
                is_demo=True,
            ),
            ExperienceItem(
                id="exp-2",
                kind="Stage",
                title="[Exemple] Chargé d'études junior en aménagement et SIG",
                organization="Agence d'urbanisme / Collectivité territoriale [Exemple]",
                dates="Printemps — Été 2025",
                location="Territoire littoral [Exemple]",
                description=(
                    "Contribution à l'élaboration de diagnostics territoriaux, à la mise à jour de bases SIG "
                    "et à la préparation de supports cartographiques de concertation."
                ),
                missions=[
                    "Production de cartes thématiques sous QGIS pour le suivi du foncier",
                    "Analyse de la vulnérabilité aux risques naturels dans les documents d'urbanisme",
                    "Participation aux réunions techniques avec les élus et partenaires",
                ],
                skills=["Diagnostic territorial", "Cartographie thématique", "PLUi", "Concertation"],
                order=2,
                is_demo=True,
            ),
            ExperienceItem(
                id="exp-3",
                kind="Projet de recherche",
                title="[Exemple] Enquête de terrain sur l'adaptation des espaces côtiers",
                organization="Laboratoire de recherche en géographie et aménagement [Exemple]",
                dates="2024 — 2025",
                location="Façade maritime [Exemple]",
                description=(
                    "Participation à un protocole d'observation des dynamiques littorales et d'entretiens "
                    "semi-directifs auprès des acteurs locaux."
                ),
                missions=[
                    "Revue bibliographique et synthèse scientifique",
                    "Structuration d'un jeu de données géographiques comparatives",
                    "Production d'une capsule audiovisuelle de valorisation",
                ],
                skills=["Recherche bibliographique", "Analyse documentaire", "Photographie", "Montage vidéo"],
                order=3,
                is_demo=True,
            ),
            ExperienceItem(
                id="exp-4",
                kind="Mobilité internationale",
                title="[Exemple] Semestre d'échange académique — Géographie & Environnement",
                organization="Université partenaire européenne [Exemple]",
                dates="2023 — 2024",
                location="Europe [Exemple]",
                description=(
                    "Ouverture internationale sur les politiques d'adaptation climatique côtière "
                    "et les approches comparées de planification spatiale."
                ),
                missions=[
                    "Cours spécialisés en gestion intégrée des zones côtières",
                    "Travail collectif multiculturel sur la résilience urbaine",
                ],
                skills=["Adaptation climatique", "Planification comparée", "Anglais académique"],
                order=4,
                is_demo=True,
            ),
            ExperienceItem(
                id="exp-5",
                kind="Expérience professionnelle",
                title="[Exemple] Réalisation de supports visuels et reportages territoriaux",
                organization="Missions indépendantes / Association [Exemple]",
                dates="2023 — Présent",
                location="France [Exemple]",
                description=(
                    "Captation photographique, tournage léger et montage vidéo pour valoriser des initiatives "
                    "locales d'aménagement et de préservation environnementale."
                ),
                missions=[
                    "Prise de vue photographique de paysages et projets urbains",
                    "Montage de capsules vidéo et communication visuelle",
                ],
                skills=["Photographie", "Montage vidéo", "Communication visuelle"],
                order=5,
                is_demo=True,
            ),
        ],
    )
