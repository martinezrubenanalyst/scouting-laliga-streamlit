"""Crea la base de datos SQLite (data/laliga.db) a partir del CSV de FBref.

Lo ejecuto una sola vez: python data/build_db.py
La app solo lee la base de datos ya creada.
"""
import sqlite3
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).parent
CSV = CARPETA / "fbref_laliga21.csv"
DB = CARPETA / "laliga.db"

# Nombres de FBref -> nombres que usa la API de StatsBomb (para poder cruzar fuentes)
EQUIPOS_STATSBOMB = {
    "Alavés": "Deportivo Alavés",
    "Betis": "Real Betis",
    "Levante": "Levante UD",
    "Valladolid": "Real Valladolid",
}

POSICIONES = {"GK": "Portero", "DF": "Defensa", "MF": "Centrocampista", "FW": "Delantero"}


def limpiar(df: pd.DataFrame) -> pd.DataFrame:
    """Deja solo las columnas útiles, con nombres claros y en español."""
    df = df.copy()
    df["jugador"] = df["Player"].str.split("\\").str[0].str.strip()
    df["nacionalidad"] = df["Nation"].fillna("").str.split().str[-1]
    df["posicion_codigo"] = df["Pos"].str[:2]
    df["posicion"] = df["posicion_codigo"].map(POSICIONES)
    df["equipo_statsbomb"] = df["Squad"].replace(EQUIPOS_STATSBOMB)
    salida = pd.DataFrame({
        "jugador": df["jugador"],
        "equipo": df["Squad"],
        "equipo_statsbomb": df["equipo_statsbomb"],
        "nacionalidad": df["nacionalidad"],
        "posicion": df["posicion"],
        "posicion_detalle": df["Pos"],
        "edad": df["Age"],
        "partidos": df["MP"],
        "titularidades": df["Starts"],
        "minutos": df["Min"],
        "goles": df["Gls"],
        "asistencias": df["Ast"],
        "penaltis": df["PK"],
        "amarillas": df["CrdY"],
        "rojas": df["CrdR"],
        "xg": df["xG"],
        "npxg": df["npxG"],
        "xa": df["xA"],
        "goles_90": df["Gls.1"],
        "asistencias_90": df["Ast.1"],
        "xg_90": df["xG.1"],
        "xa_90": df["xA.1"],
    })
    return salida


def main() -> None:
    jugadores = limpiar(pd.read_csv(CSV))
    with sqlite3.connect(DB) as con:
        jugadores.to_sql("jugadores", con, if_exists="replace", index=False)
        con.execute("DROP VIEW IF EXISTS equipos")
        con.execute("""
            CREATE VIEW equipos AS
            SELECT equipo,
                   equipo_statsbomb,
                   COUNT(*)                      AS jugadores_usados,
                   SUM(goles)                    AS goles,
                   SUM(asistencias)              AS asistencias,
                   ROUND(SUM(xg), 1)             AS xg,
                   ROUND(SUM(xa), 1)             AS xa,
                   ROUND(SUM(goles) - SUM(xg), 1) AS goles_menos_xg,
                   SUM(amarillas)                AS amarillas,
                   SUM(rojas)                    AS rojas,
                   ROUND(AVG(edad), 1)           AS edad_media
            FROM jugadores
            GROUP BY equipo, equipo_statsbomb
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_equipo ON jugadores(equipo)")
    print(f"Base de datos creada en {DB} con {len(jugadores)} jugadores.")


if __name__ == "__main__":
    main()
