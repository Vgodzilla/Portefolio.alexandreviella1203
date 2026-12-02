# Portfolio Personnel Interactif — Urbanisme, Aménagement, SIG & Recherche

Site portfolio complet propulsé par **FastAPI** (`uv`), conçu avec une direction artistique sombre inspirée du design system fourni (`#121212` / `#181818`, boutons pilules, contrôles circulaires, ombres profondes) et adaptée aux codes de l'urbanisme et de la cartographie (bleu électrique, cyan cartographique et touches de vert sauge).

## Fonctionnalités principales

- **Navigation latérale fixe (desktop) & menu tiroir (mobile)** avec 9 sections fluides.
- **Hero personnalisable**, **À propos** et **Chiffres clés** modifiables manuellement (données de démonstration clairement identifiées `[Exemple]`).
- **Bibliothèque de projets** avec recherche par mots-clés, filtres par catégories, carrousel « Projets à la une » et **pages individuelles personnalisables** (`/projets/{slug}`).
- **Cartographie & SIG** : prise en charge des cartes statiques (PNG, JPG, PDF) et des cartes interactives (HTML, exports **QGIS2Web**, **Leaflet**, Mapbox ou liens externes) avec visionneuse immersive.
- **Recherche & publications** : distinction claire entre mémoires, thèses, rapports d'études, articles scientifiques et notes de synthèse, avec **visionneuse PDF intégrée**.
- **Audiovisuel par URL** : intégration automatique YouTube, Vimeo, Dailymotion ou `/embed/` avec gestion explicite des liens invalides (aucun lecteur cassé).
- **Compétences interactives**, **Parcours chronologique** et **Formulaire de contact** validé.
- **Studio CMS intégré (`/admin`)** protégé par mot de passe (hachage PBKDF2-HMAC-SHA256 + cookie `HttpOnly` signé) : ajout/édition/suppression/réorganisation de tous les contenus, upload d'images/PDF/HTML, export/import JSON, et boîte de réception des messages.

## Lancement local

```powershell
uv sync
uv run uvicorn app.main:app --reload
```

Puis ouvrez :
- **Portfolio public** : http://127.0.0.1:8000
- **Studio CMS (`/admin`)** : http://127.0.0.1:8000/admin (au tout premier lancement sans variable `ADMIN_PASSWORD`, un assistant sécurisé vous invite à créer votre mot de passe administrateur).

## Tests automatisés

```powershell
uv run pytest -v
```

## Déploiement (VPS, Docker, Render, Railway, Fly.io...)

1. Définissez vos variables d'environnement (voir `.env.example`) :
   - `ADMIN_PASSWORD` (ou `ADMIN_PASSWORD_HASH`)
   - `SESSION_SECRET` (chaîne aléatoire longue)
   - `PRODUCTION=true` (en HTTPS)
2. Démarrez via le `Dockerfile` fourni ou directement avec :
   ```bash
   uv run --no-dev uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
3. Montez un volume persistant sur `data/` et `static/uploads/` si votre hébergeur réinitialise le disque entre deux déploiements.
