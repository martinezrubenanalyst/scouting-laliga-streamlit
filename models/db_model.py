"""Modelo de datos 1: base de datos SQLite con las estadísticas de FBref (LaLiga 2020/21)."""
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "laliga.db"


@st.cache_resource(show_spinner=False)
def get_connection() -> sqlite3.Connection:
    """Abre la conexión una sola vez y la reutiliza en toda la app (cache_resource)."""
    # Solo lectura: la app nunca escribe en la base, y así nadie puede modificarla desde la web
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)


@st.cache_data(ttl=3600, show_spinner="Consultando la base de datos SQLite…")
def consultar(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Ejecuta una consulta de solo lectura y guarda el resultado en caché una hora."""
    return pd.read_sql_query(sql, get_connection(), params=params)


def lista_equipos() -> list[str]:
    return consultar("SELECT DISTINCT equipo FROM jugadores ORDER BY equipo")["equipo"].tolist()


def lista_posiciones() -> list[str]:
    return consultar("SELECT DISTINCT posicion FROM jugadores WHERE posicion IS NOT NULL ORDER BY posicion")["posicion"].tolist()


def resumen_liga() -> dict:
    fila = consultar("""
        SELECT COUNT(*) AS jugadores, COUNT(DISTINCT equipo) AS equipos,
               SUM(goles) AS goles, ROUND(SUM(xg), 1) AS xg, SUM(asistencias) AS asistencias
        FROM jugadores
    """).iloc[0]
    return fila.to_dict()


def maximos_goleadores(n: int = 10) -> pd.DataFrame:
    return consultar("""
        SELECT jugador, equipo, posicion, partidos, minutos, goles, xg,
               ROUND(goles - xg, 1) AS goles_menos_xg, asistencias
        FROM jugadores ORDER BY goles DESC, xg DESC LIMIT ?
    """, (n,))


def equipos() -> pd.DataFrame:
    return consultar("SELECT * FROM equipos ORDER BY goles DESC")


def equipo(nombre_statsbomb: str) -> pd.DataFrame:
    return consultar("SELECT * FROM equipos WHERE equipo_statsbomb = ?", (nombre_statsbomb,))


def jugadores_filtrados(equipos_sel: tuple, posiciones_sel: tuple, min_minutos: int, edad: tuple) -> pd.DataFrame:
    """Filtra jugadores con parámetros (consulta parametrizada, sin riesgo de inyección SQL)."""
    marcas_eq = ",".join("?" * len(equipos_sel))
    marcas_pos = ",".join("?" * len(posiciones_sel))
    sql = f"""
        SELECT jugador, equipo, equipo_statsbomb, posicion, nacionalidad, edad, partidos, minutos,
               goles, asistencias, xg, xa, goles_90, xg_90, xa_90,
               ROUND(goles - xg, 1) AS goles_menos_xg
        FROM jugadores
        WHERE equipo IN ({marcas_eq}) AND posicion IN ({marcas_pos})
          AND minutos >= ? AND edad BETWEEN ? AND ?
        ORDER BY goles DESC, xg DESC
    """
    return consultar(sql, (*equipos_sel, *posiciones_sel, min_minutos, edad[0], edad[1]))
