"""Modelo de datos 2: API pública de StatsBomb Open Data (JSON servido por HTTP).

Uso LaLiga 2020/21 (competición 11, temporada 90): son los 35 partidos del FC Barcelona
que StatsBomb ha liberado, con eventos (tiros, pases, xG) y alineaciones.
"""
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
import streamlit as st

from common.config import cfg

BASE_URL = cfg("STATSBOMB_BASE_URL", "https://raw.githubusercontent.com/statsbomb/open-data/master/data")
COMPETICION, TEMPORADA = 11, 90
TIMEOUT = 30


RESULTADOS_TIRO = {"Goal": "Gol", "Saved": "Parado", "Off T": "Fuera", "Blocked": "Bloqueado", "Post": "Poste",
                   "Wayward": "Desviado", "Saved Off Target": "Parado (fuera)", "Saved to Post": "Parado al poste"}
PARTES_CUERPO = {"Left Foot": "Pie izquierdo", "Right Foot": "Pie derecho", "Head": "Cabeza", "Other": "Otra"}
POSICIONES_ES = {
    "Goalkeeper": "Portero", "Right Back": "Lateral derecho", "Left Back": "Lateral izquierdo",
    "Right Center Back": "Central derecho", "Left Center Back": "Central izquierdo", "Center Back": "Central",
    "Right Wing Back": "Carrilero derecho", "Left Wing Back": "Carrilero izquierdo",
    "Right Defensive Midfield": "Pivote derecho", "Left Defensive Midfield": "Pivote izquierdo",
    "Center Defensive Midfield": "Pivote", "Right Center Midfield": "Interior derecho",
    "Left Center Midfield": "Interior izquierdo", "Center Midfield": "Mediocentro",
    "Right Midfield": "Volante derecho", "Left Midfield": "Volante izquierdo",
    "Right Attacking Midfield": "Mediapunta derecho", "Left Attacking Midfield": "Mediapunta izquierdo",
    "Center Attacking Midfield": "Mediapunta", "Right Wing": "Extremo derecho", "Left Wing": "Extremo izquierdo",
    "Right Center Forward": "Delantero derecho", "Left Center Forward": "Delantero izquierdo",
    "Center Forward": "Delantero centro", "Secondary Striker": "Segundo delantero",
}
HILOS = 4  # descargas simultáneas cuando pido muchos partidos a la vez


class ErrorAPI(Exception):
    """Error controlado al hablar con la API (sin conexión, timeout, respuesta inválida)."""


def _get_json(ruta: str):
    try:
        r = requests.get(f"{BASE_URL}/{ruta}", timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        raise ErrorAPI(f"No he podido conectar con la API de StatsBomb ({ruta}): {e}") from e


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando partidos desde la API de StatsBomb…")
def partidos() -> pd.DataFrame:
    """Lista de partidos de la temporada, con resultado desde el punto de vista del Barça."""
    df = pd.json_normalize(_get_json(f"matches/{COMPETICION}/{TEMPORADA}.json"))
    df = pd.DataFrame({
        "match_id": df["match_id"],
        "fecha": pd.to_datetime(df["match_date"]),
        "jornada": df["match_week"],
        "local": df["home_team.home_team_name"],
        "visitante": df["away_team.away_team_name"],
        "goles_local": df["home_score"],
        "goles_visitante": df["away_score"],
        # StatsBomb usa el nombre actual de algunos estadios; pongo el que tenían en 2020/21
        "estadio": df.get("stadium.name").replace({"Spotify Camp Nou": "Camp Nou"}),
        "arbitro": df.get("referee.name"),
    }).sort_values("fecha").reset_index(drop=True)
    barca_local = df["local"].eq("Barcelona")
    df["rival"] = df["visitante"].where(barca_local, df["local"])
    df["condicion"] = barca_local.map({True: "Local", False: "Visitante"})
    gf = df["goles_local"].where(barca_local, df["goles_visitante"])
    gc = df["goles_visitante"].where(barca_local, df["goles_local"])
    df["goles_favor"], df["goles_contra"] = gf, gc
    df["resultado"] = (gf > gc).map({True: "Victoria"}).fillna((gf == gc).map({True: "Empate", False: "Derrota"}))
    df["puntos"] = df["resultado"].map({"Victoria": 3, "Empate": 1, "Derrota": 0})
    df["puntos_acumulados"] = df["puntos"].cumsum()
    df["marcador"] = df["local"] + " " + df["goles_local"].astype(str) + "-" + df["goles_visitante"].astype(str) + " " + df["visitante"]
    return df


COLUMNAS_EVENTOS = ["minute", "second", "period", "type.name", "team.name", "player.name", "location",
                    "shot.statsbomb_xg", "shot.outcome.name", "shot.end_location", "shot.body_part.name",
                    "pass.outcome.name", "pass.recipient.name"]


def _descargar_eventos(match_id: int) -> pd.DataFrame:
    """Descarga y recorta los eventos de un partido (sin st.*, para poder usarla en hilos)."""
    ev = pd.json_normalize(_get_json(f"events/{match_id}.json"), sep=".")
    ev = ev[[c for c in COLUMNAS_EVENTOS if c in ev.columns]].copy()
    ev["match_id"] = match_id
    return ev


def _descargar_alineaciones(match_id: int) -> pd.DataFrame:
    filas = []
    for equipo in _get_json(f"lineups/{match_id}.json"):
        for j in equipo["lineup"]:
            posicion = (j.get("positions") or [{}])[0].get("position")
            filas.append({
                "equipo": equipo["team_name"],
                "dorsal": j.get("jersey_number"),
                "jugador": j.get("player_nickname") or j["player_name"],
                "nombre_completo": j["player_name"],
                "posicion": POSICIONES_ES.get(posicion, posicion) if posicion else "No jugó",
                "titular": bool(j.get("positions")) and (j["positions"][0].get("start_reason") == "Starting XI"),
            })
    df = pd.DataFrame(filas)
    df["match_id"] = match_id
    return df


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando eventos del partido desde la API…", max_entries=40)
def eventos(match_id: int) -> pd.DataFrame:
    """Eventos de un partido (solo las columnas que uso, para ahorrar memoria en la caché)."""
    return _descargar_eventos(match_id)


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando alineaciones desde la API…", max_entries=80)
def alineaciones(match_id: int) -> pd.DataFrame:
    return _descargar_alineaciones(match_id)


def _en_paralelo(funcion, match_ids: tuple[int, ...]) -> pd.DataFrame:
    with ThreadPoolExecutor(max_workers=HILOS) as ejecutor:
        partes = list(ejecutor.map(funcion, match_ids))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando varios partidos de la API en paralelo…", max_entries=4)
def eventos_varios(match_ids: tuple[int, ...]) -> pd.DataFrame:
    """Eventos de varios partidos descargados a la vez (4 hilos): sin caché baja de ~20 s a menos de 10 s."""
    return _en_paralelo(_descargar_eventos, match_ids)


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando alineaciones de la API en paralelo…", max_entries=16)
def alineaciones_varias(match_ids: tuple[int, ...]) -> pd.DataFrame:
    return _en_paralelo(_descargar_alineaciones, match_ids)


def preparar_tiros(ev: pd.DataFrame) -> pd.DataFrame:
    """Filtra los tiros de una tabla de eventos y traduce sus columnas al español."""
    t = ev[ev["type.name"] == "Shot"].copy()
    if t.empty:
        return t
    t["x"] = t["location"].str[0]
    t["y"] = t["location"].str[1]
    t["gol"] = t["shot.outcome.name"].eq("Goal")
    t["shot.outcome.name"] = t["shot.outcome.name"].replace(RESULTADOS_TIRO)
    t["shot.body_part.name"] = t["shot.body_part.name"].replace(PARTES_CUERPO)
    return t.rename(columns={"team.name": "equipo", "player.name": "jugador", "shot.statsbomb_xg": "xg",
                             "shot.outcome.name": "resultado_tiro", "minute": "minuto",
                             "shot.body_part.name": "parte_cuerpo"})


def tiros(match_id: int) -> pd.DataFrame:
    """Tiros de un partido con el nombre corto del jugador (el mismo que en las alineaciones)."""
    t = preparar_tiros(eventos(match_id))
    if not t.empty:
        apodos = alineaciones(match_id).set_index("nombre_completo")["jugador"].to_dict()
        t["jugador"] = t["jugador"].map(apodos).fillna(t["jugador"])
    return t
