"""Controlador de la página de partidos: filtra partidos (API) y los cruza con la temporada (SQLite)."""
import pandas as pd

from models import db_model as db
from models import statsbomb_model as sb
from models.statsbomb_model import ErrorAPI  # noqa: F401


def lista_partidos() -> pd.DataFrame:
    return sb.partidos()


def filtrar(partidos: pd.DataFrame, condicion: str | None, resultado: str | None) -> pd.DataFrame:
    filtrados = partidos
    if condicion and condicion != "Todos":
        filtrados = filtrados[filtrados["condicion"] == condicion]
    if resultado and resultado != "Todos":
        filtrados = filtrados[filtrados["resultado"] == resultado]
    return filtrados


def detalle(partido: pd.Series) -> dict:
    """Tiros, alineaciones, xG por equipo (API) y comparativa de temporada de los dos equipos (SQLite)."""
    mid = int(partido["match_id"])
    tiros = sb.tiros(mid)
    xg = tiros.groupby("equipo")["xg"].sum() if not tiros.empty else pd.Series(dtype=float)
    return {
        "tiros": tiros,
        "alineaciones": sb.alineaciones(mid),
        "xg_local": float(xg.get(partido["local"], 0.0)),
        "xg_visitante": float(xg.get(partido["visitante"], 0.0)),
        "comparativa": pd.concat([db.equipo(partido["local"]), db.equipo(partido["visitante"])]),
    }
