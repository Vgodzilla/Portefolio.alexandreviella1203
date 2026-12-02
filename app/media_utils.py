"""Utilitaires médias : validation et intégration d'URL vidéo (YouTube, Vimeo, etc.) et uploads."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass
class ParsedVideo:
    valid: bool
    provider: str
    embed_url: str
    original_url: str
    auto_thumbnail: str
    error_message: str = ""


_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_VIMEO_ID_RE = re.compile(r"^\d{6,12}$")
_DAILYMOTION_ID_RE = re.compile(r"^[A-Za-z0-9]{5,12}$")


def parse_video_url(raw_url: str) -> ParsedVideo:
    """Analyse une URL vidéo et génère l'URL d'intégration sécurisée ou un message explicatif."""
    url = (raw_url or "").strip()
    if not url:
        return ParsedVideo(
            valid=False,
            provider="none",
            embed_url="",
            original_url="",
            auto_thumbnail="",
            error_message="Aucune URL vidéo renseignée.",
        )

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ParsedVideo(
            valid=False,
            provider="invalid",
            embed_url="",
            original_url=url,
            auto_thumbnail="",
            error_message="URL invalide : le lien doit commencer par http:// ou https:// et pointer vers une plateforme reconnue (YouTube, Vimeo, Dailymotion ou lecteur embed).",
        )

    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]

    # YouTube
    if host in ("youtube.com", "m.youtube.com", "youtu.be", "youtube-nocookie.com"):
        video_id = ""
        if host == "youtu.be":
            video_id = parsed.path.strip("/").split("/")[0]
        elif parsed.path.startswith("/watch"):
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith(("/embed/", "/shorts/", "/live/")):
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2:
                video_id = parts[1]

        if _YOUTUBE_ID_RE.match(video_id):
            return ParsedVideo(
                valid=True,
                provider="YouTube",
                embed_url=f"https://www.youtube-nocookie.com/embed/{video_id}?rel=0",
                original_url=url,
                auto_thumbnail=f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            )
        return ParsedVideo(
            valid=False,
            provider="YouTube",
            embed_url="",
            original_url=url,
            auto_thumbnail="",
            error_message="Lien YouTube reconnu mais identifiant de vidéo introuvable ou incomplet (ex. attendu : https://www.youtube.com/watch?v=XXXXXXXXXXX).",
        )

    # Vimeo
    if host in ("vimeo.com", "player.vimeo.com"):
        parts = [p for p in parsed.path.split("/") if p]
        video_id = ""
        if host == "player.vimeo.com" and len(parts) >= 2 and parts[0] == "video":
            video_id = parts[1]
        elif parts:
            # Gère vimeo.com/123456789 ou vimeo.com/channels/.../123456789
            for part in reversed(parts):
                if _VIMEO_ID_RE.match(part):
                    video_id = part
                    break

        if _VIMEO_ID_RE.match(video_id):
            return ParsedVideo(
                valid=True,
                provider="Vimeo",
                embed_url=f"https://player.vimeo.com/video/{video_id}?dnt=1",
                original_url=url,
                auto_thumbnail="",
            )
        return ParsedVideo(
            valid=False,
            provider="Vimeo",
            embed_url="",
            original_url=url,
            auto_thumbnail="",
            error_message="Lien Vimeo reconnu mais identifiant numérique de vidéo introuvable (ex. attendu : https://vimeo.com/123456789).",
        )

    # Dailymotion
    if host in ("dailymotion.com", "dai.ly"):
        parts = [p for p in parsed.path.split("/") if p]
        video_id = ""
        if host == "dai.ly" and parts:
            video_id = parts[0]
        elif len(parts) >= 2 and parts[0] in ("video", "embed"):
            video_id = parts[-1]
        if _DAILYMOTION_ID_RE.match(video_id):
            return ParsedVideo(
                valid=True,
                provider="Dailymotion",
                embed_url=f"https://www.dailymotion.com/embed/video/{video_id}",
                original_url=url,
                auto_thumbnail="",
            )

    # PeerTube ou URL d'intégration explicite (/videos/embed/ ou /embed/)
    if "/videos/embed/" in parsed.path or "/embed/" in parsed.path:
        return ParsedVideo(
            valid=True,
            provider="Lecteur externe",
            embed_url=url,
            original_url=url,
            auto_thumbnail="",
        )

    return ParsedVideo(
        valid=False,
        provider="unsupported",
        embed_url="",
        original_url=url,
        auto_thumbnail="",
        error_message="Plateforme vidéo non reconnue pour une intégration directe. Utilisez un lien YouTube, Vimeo, Dailymotion ou une URL /embed/ compatible.",
    )


def slugify(text: str) -> str:
    """Transforme un titre en slug URL propre."""
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", normalized.lower()).strip("-")
    return cleaned or "element"
