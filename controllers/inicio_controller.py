"""Controlador de la página de inicio: prepara las cifras de la liga (SQLite) y del Barça (API)."""
import pandas as pd

from models import db_model as db
from models import statsbomb_model as sb
from models.statsbomb_model import ErrorAPI  # noqa: F401


def datos_liga() -> dict:
    return {"resumen": db.resumen_liga(), "goleadores": db.maximos_goleadores(10), "equipos": db.equipos()}


def datos_barca() -> tuple[pd.DataFrame | None, str | None]:
    """Partidos del Barça desde la API. Si la API falla devuelvo el error para enseñarlo sin romper la página."""
    try:
        return sb.partidos(), None
    except sb.ErrorAPI as e:
        return None, str(e)


def balance(partidos: pd.DataFrame) -> dict:
    conteo = partidos["resultado"].value_counts()
    return {"Victoria": int(conteo.get("Victoria", 0)), "Empate": int(conteo.get("Empate", 0)),
            "Derrota": int(conteo.get("Derrota", 0)),
            "gf": int(partidos["goles_favor"].sum()), "gc": int(partidos["goles_contra"].sum())}
