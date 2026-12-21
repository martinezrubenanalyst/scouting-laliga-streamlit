"""Controlador de la página de scouting: cruza la base SQLite (FBref) con la API de StatsBomb."""
import unicodedata

import pandas as pd
import streamlit as st

from models import db_model as db
from models import statsbomb_model as sb
from models.statsbomb_model import ErrorAPI  # noqa: F401  (la vista solo habla con el controlador)


def lista_equipos() -> list[str]:
    return db.lista_equipos()


def lista_posiciones() -> list[str]:
    return db.lista_posiciones()


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(texto.lower().replace("-", " ").split())


def jugadores_filtrados(equipos: list[str], posiciones: list[str], min_minutos: int, edad: tuple) -> pd.DataFrame:
    return db.jugadores_filtrados(tuple(equipos), tuple(posiciones), min_minutos, tuple(edad))


def partidos_del_equipo(equipo_statsbomb: str) -> pd.DataFrame:
    """Partidos de un equipo entre los que publica StatsBomb, del más antiguo al más reciente."""
    p = sb.partidos()
    return p[(p["local"] == equipo_statsbomb) | (p["visitante"] == equipo_statsbomb)]


def _buscar_nombre(jugador_fbref: str, alineaciones: pd.DataFrame) -> str | None:
    """Devuelve el nombre completo que usa StatsBomb para un jugador de FBref (o None)."""
    objetivo = _normalizar(jugador_fbref)
    apellido = objetivo.split()[-1]
    candidatos = []
    for f in alineaciones.drop_duplicates("nombre_completo").itertuples():
        apodo, completo = _normalizar(f.jugador), _normalizar(f.nombre_completo)
        if objetivo in (apodo, completo):
            return f.nombre_completo
        if apellido in completo.split() or apellido in apodo.split():
            candidatos.append(f.nombre_completo)
    return candidatos[0] if len(set(candidatos)) == 1 else None


@st.cache_data(ttl=24 * 3600, show_spinner="Analizando al jugador con los eventos de StatsBomb…", max_entries=50)
def analisis_api(jugador_fbref: str, equipo_statsbomb: str, partidos: pd.DataFrame) -> dict:
    """Todo lo que la página necesita de la API para un jugador, calculado una vez y guardado en caché.

    Devuelve {'nombre': nombre en StatsBomb o None, 'resumen': tabla por partido, 'tiros': tiros del jugador}.
    """
    match_ids = tuple(int(m) for m in partidos["match_id"])
    al = sb.alineaciones_varias(match_ids)
    nombre = _buscar_nombre(jugador_fbref, al[al["equipo"] == equipo_statsbomb])
    if not nombre:
        return {"nombre": None, "resumen": pd.DataFrame(), "tiros": pd.DataFrame()}

    ev = sb.eventos_varios(match_ids)
    ev = ev[ev["player.name"] == nombre]
    filas = []
    for p in partidos.itertuples():
        e = ev[ev["match_id"] == p.match_id]
        if e.empty:
            continue
        pases = e[e["type.name"] == "Pass"]
        tiros = e[e["type.name"] == "Shot"]
        filas.append({
            "fecha": p.fecha.date(),
            "partido": p.marcador,
            "acciones": len(e),
            "pases": len(pases),
            "% pase": round(100 * pases["pass.outcome.name"].isna().mean(), 1) if len(pases) else None,
            "tiros": len(tiros),
            "goles": int(tiros["shot.outcome.name"].eq("Goal").sum()),
            "xg": round(float(tiros["shot.statsbomb_xg"].sum()), 2),
            "regates": int(e["type.name"].eq("Dribble").sum()),
        })
    return {"nombre": nombre, "resumen": pd.DataFrame(filas), "tiros": sb.preparar_tiros(ev)}
