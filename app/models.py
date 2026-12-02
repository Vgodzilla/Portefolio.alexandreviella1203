"""Modèles Pydantic structurant l'ensemble des contenus du portfolio et du CMS."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class SocialLink(BaseModel):
    label: str
    url: str
    icon: str = "globe"  # linkedin, mail, globe, map, book, film, github


class ProfileConfig(BaseModel):
    full_name: str
    title: str
    expertise: str
    location: str = ""
    avatar_url: str = ""
    hero_image_url: str = ""
    hero_intro: str
    about_headline: str
    about_body: str
    cv_url: str = ""
    cv_label: str = "Télécharger mon CV"
    email: str = ""
    contact_intro: str = ""
    availability_badge: str = "Disponible pour stage / collaboration"
    demo_notice: str = (
        "Contenus de démonstration clairement identifiés comme exemples — "
        "modifiables intégralement depuis l'espace d'administration (/admin)."
    )
    socials: list[SocialLink] = Field(default_factory=list)


class KeyFigure(BaseModel):
    id: str
    value: str
    label: str
    detail: str = ""
    is_demo: bool = True


class SkillItem(BaseModel):
    id: str
    name: str
    level: str = ""
    description: str = ""


class SkillCategory(BaseModel):
    id: str
    name: str
    icon: str = "layers"
    accent: Literal["blue", "cyan", "sage"] = "cyan"
    description: str = ""
    skills: list[SkillItem] = Field(default_factory=list)


class ToolkitItem(BaseModel):
    id: str
    name: str
    category: str
    short_code: str


class MethodStep(BaseModel):
    step_number: str
    title: str
    description: str


class ProjectBlock(BaseModel):
    """Bloc modulaire permettant d'adapter la structure de chaque page projet."""

    id: str
    type: Literal[
        "context",
        "problem",
        "objectives",
        "methodology",
        "territory",
        "maps",
        "photos",
        "results",
        "documents",
        "links",
        "custom",
    ]
    title: str
    enabled: bool = True
    content: str = ""
    items: list[str] = Field(default_factory=list)


class ProjectDocument(BaseModel):
    title: str
    url: str
    file_type: str = "PDF"
    size_label: str = ""


class ProjectLink(BaseModel):
    label: str
    url: str


class ProjectMediaImage(BaseModel):
    url: str
    caption: str = ""


class Project(BaseModel):
    id: str
    slug: str
    title: str
    subtitle: str = ""
    project_nature: str = "Diagnostic territorial"
    category: str = "Urbanisme"
    categories: list[str] = Field(default_factory=list)
    period: str = ""
    territory: str = ""
    scale: str = ""
    cover_image: str = ""
    summary: str = ""
    keywords: list[str] = Field(default_factory=list)
    featured: bool = False
    order: int = 0
    is_demo: bool = True
    blocks: list[ProjectBlock] = Field(default_factory=list)
    maps: list[ProjectMediaImage] = Field(default_factory=list)
    photos: list[ProjectMediaImage] = Field(default_factory=list)
    documents: list[ProjectDocument] = Field(default_factory=list)
    external_links: list[ProjectLink] = Field(default_factory=list)
    linked_video_urls: list[str] = Field(default_factory=list)
    interactive_map_url: str = ""


class GisMapItem(BaseModel):
    id: str
    title: str
    description: str
    map_kind: Literal["static", "interactive"] = "static"
    format_label: str = "PNG"  # PNG, JPG, PDF, HTML, QGIS2Web, Leaflet, Mapbox, Externe
    analysis_type: str = "Cartographie thématique"
    territory: str = ""
    methodology: str = ""
    data_sources: str = ""
    preview_image: str = ""
    asset_url: str = ""
    external_url: str = ""
    year: str = ""
    order: int = 0
    is_demo: bool = True


PublicationNature = Literal[
    "Mémoire universitaire",
    "Thèse de doctorat",
    "Rapport d'étude",
    "Article scientifique",
    "Note de synthèse",
    "Étude territoriale",
    "Communication / Présentation",
]


class PublicationItem(BaseModel):
    id: str
    title: str
    nature: PublicationNature = "Mémoire universitaire"
    author: str
    year: str
    research_domain: str = ""
    abstract: str = ""
    keywords: list[str] = Field(default_factory=list)
    pdf_url: str = ""
    external_url: str = ""
    order: int = 0
    is_demo: bool = True


class VideoItem(BaseModel):
    id: str
    title: str
    description: str = ""
    video_url: str
    thumbnail_url: str = ""
    date: str = ""
    category: str = "Présentation de projet"
    order: int = 0
    is_demo: bool = True


ExperienceKind = Literal[
    "Formation universitaire",
    "Expérience professionnelle",
    "Stage",
    "Mobilité internationale",
    "Projet de recherche",
]


class ExperienceItem(BaseModel):
    id: str
    kind: ExperienceKind = "Formation universitaire"
    title: str
    organization: str
    dates: str
    location: str = ""
    description: str = ""
    missions: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    order: int = 0
    is_demo: bool = True


class PortfolioData(BaseModel):
    profile: ProfileConfig
    key_figures: list[KeyFigure] = Field(default_factory=list)
    skill_categories: list[SkillCategory] = Field(default_factory=list)
    toolkit: list[ToolkitItem] = Field(default_factory=list)
    methodology_steps: list[MethodStep] = Field(default_factory=list)
    project_categories: list[str] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    gis_maps: list[GisMapItem] = Field(default_factory=list)
    publications: list[PublicationItem] = Field(default_factory=list)
    videos: list[VideoItem] = Field(default_factory=list)
    experiences: list[ExperienceItem] = Field(default_factory=list)


class ContactMessageIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    subject: str = Field(min_length=2, max_length=200)
    organization: str = Field(default="", max_length=150)
    message: str = Field(min_length=10, max_length=4000)


class ContactMessageRecord(ContactMessageIn):
    id: str
    created_at: str
    read: bool = False
