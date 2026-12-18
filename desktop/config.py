import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"

load_dotenv(BASE_DIR / ".env")


class ConfigError(Exception):
    """Levée quand une variable de configuration manque ou est invalide."""


@dataclass(frozen=True)
class Settings:
    database_url: str
    firebase_credentials: str
    firebase_storage_bucket: str
    seuil_similarite: float


def _lire(nom: str) -> str:
    valeur = os.getenv(nom)
    if valeur is None or valeur.strip() == "":
        raise ConfigError(f"Variable manquante dans .env : {nom}")
    return valeur.strip()


def load_settings() -> Settings:
    seuil_texte = _lire("SEUIL_SIMILARITE")
    try:
        seuil = float(seuil_texte)
    except ValueError:
        raise ConfigError(
            f"SEUIL_SIMILARITE doit être un nombre (valeur reçue : {seuil_texte})"
        )

    return Settings(
        database_url=_lire("DATABASE_URL"),
        firebase_credentials=_lire("FIREBASE_CREDENTIALS"),
        firebase_storage_bucket=_lire("FIREBASE_STORAGE_BUCKET"),
        seuil_similarite=seuil,
    )


def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_DIR / "app.log", encoding="utf-8"),
        ],
    )