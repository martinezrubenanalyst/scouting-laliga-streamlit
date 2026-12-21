"""Vista 3 · Partidos y equipos: detalle de un partido (API) + comparativa de temporada (SQLite)."""
import pandas as pd
import streamlit as st

from common import graficos as g
from common.auth import exigir_login
from common.pdf_generator import generar_informe
from common.ui import barra_acciones, cabecera, etiqueta_fuente, kpis
from controllers import partidos_controller as pc

exigir_login("pages/3_partidos.py")
usuario = st.session_state.usuario
cabecera("Partidos y equipos",
         "Elige un partido del Barça 2020/21: tiros y alineaciones desde la API, y comparativa de temporada desde SQLite.")

# ---------- Fuente 1: API (lista de partidos) ----------
try:
    partidos = pc.lista_partidos()
except pc.ErrorAPI as e:
    st.error(str(e))
    st.stop()

c1, c2, c3 = st.columns([1.1, 1.5, 2])
st.session_state.setdefault("f_cond", "Todos")
st.session_state.setdefault("f_res", "Todos")
condicion = c1.segmented_control("Condición", ["Todos", "Local", "Visitante"], key="f_cond")
resultado = c2.segmented_control("Resultado", ["Todos", "Victoria", "Empate", "Derrota"], key="f_res")
filtrados = pc.filtrar(partidos, condicion, resultado)
if filtrados.empty:
    st.info("Ningún partido cumple esos filtros.")
    st.stop()
etiquetas = {f"{r.fecha:%d/%m/%Y} · {r.marcador}": r.match_id for r in filtrados.itertuples()}
opciones = list(etiquetas)[::-1]  # del más reciente al más antiguo
if st.session_state.get("f_partido") not in etiquetas:
    st.session_state["f_partido"] = opciones[0]  # asignar (no borrar) para que el desplegable se actualice
eleccion = c3.selectbox("Partido", opciones, key="f_partido")
p = filtrados[filtrados["match_id"] == etiquetas[eleccion]].iloc[0]

# ---------- Detalle: API (tiros, alineaciones) + SQLite (temporada de los dos equipos) ----------
try:
    d = pc.detalle(p)
except pc.ErrorAPI as e:
    st.error(str(e))
    st.stop()
tiros, lineups, comp = d["tiros"], d["alineaciones"], d["comparativa"]

tarjetas = [("Resultado", f"{p['goles_local']} - {p['goles_visitante']}"),
            (f"xG {p['local']}", f"{d['xg_local']:.2f}".replace(".", ",")),
            (f"xG {p['visitante']}", f"{d['xg_visitante']:.2f}".replace(".", ","))]
if pd.notna(p["estadio"]):
    tarjetas.append(("Estadio", p["estadio"]))
if pd.notna(p["arbitro"]):  # StatsBomb no trae el árbitro de algunos partidos: entonces no enseño la tarjeta
    tarjetas.append(("Árbitro", p["arbitro"]))
kpis(tarjetas)
st.write("")


def informe_pdf() -> bytes:
    """Se ejecuta al pulsar «Exportar a PDF», con el partido y los filtros que se ven en pantalla."""
    filtros = {"Partido": p["marcador"], "Fecha": f"{p['fecha']:%d/%m/%Y}",
               "Condición": condicion or "Todos", "Resultado": resultado or "Todos"}
    tabla_tiros = tiros[["minuto", "equipo", "jugador", "parte_cuerpo", "xg", "resultado_tiro"]].sort_values("minuto") \
        if not tiros.empty else pd.DataFrame()
    secciones = [
        {"titulo": "Mapa de tiros (API StatsBomb)", "figura": g.mapa_tiros_partido(tiros, p["local"], p["visitante"])},
        {"titulo": "xG acumulado durante el partido (API StatsBomb)", "figura": g.linea_xg_mpl(tiros, p["local"], p["visitante"]),
         "ancho_cm": 15},
        {"titulo": "Todos los tiros del partido (API StatsBomb)", "tabla": tabla_tiros, "max_filas": 45},
        {"titulo": "Comparativa de temporada (SQLite · FBref)",
         "tabla": comp[["equipo", "goles", "xg", "goles_menos_xg", "asistencias", "xa", "amarillas", "rojas", "edad_media"]],
         "figura": g.barras_comparativa_mpl(comp), "ancho_cm": 13},
        {"titulo": "Titulares (API StatsBomb)", "max_filas": 22,
         "tabla": lineups[lineups["titular"]][["equipo", "dorsal", "jugador", "posicion"]]},
    ]
    return generar_informe(f"Informe del partido: {p['marcador']}", usuario, filtros, secciones)


barra_acciones("partidos", informe_pdf, "informe_partido")

tab_partido, tab_alineaciones, tab_temporada, tab_lista = st.tabs(
    ["🌐 Tiros y xG (API)", "🌐 Alineaciones (API)", "🗄️ Comparativa de temporada (SQLite)", "🌐 Lista de partidos (API)"])

with tab_partido:
    etiqueta_fuente(f"events/{p['match_id']}.json", api=True)
    if tiros.empty:
        st.info("No hay tiros registrados en este partido.")
    else:
        col1, col2 = st.columns([1.15, 1])
        with col1:
            st.pyplot(g.mapa_tiros_partido(tiros, p["local"], p["visitante"]), width="stretch")
        with col2:
            st.plotly_chart(g.linea_xg(tiros, p["local"], p["visitante"]), width="stretch")
        st.dataframe(tiros[["minuto", "equipo", "jugador", "parte_cuerpo", "xg", "resultado_tiro"]].sort_values("minuto"),
                     hide_index=True, width="stretch", height=35 * (len(tiros) + 1) + 3, column_config={
                         "minuto": "Min", "equipo": "Equipo", "jugador": "Jugador", "parte_cuerpo": "Parte del cuerpo",
                         "xg": st.column_config.ProgressColumn("xG", format="localized", min_value=0, max_value=1),
                         "resultado_tiro": "Resultado"})

with tab_alineaciones:
    etiqueta_fuente(f"lineups/{p['match_id']}.json", api=True)
    for col, equipo in zip(st.columns(2), [p["local"], p["visitante"]]):
        with col:
            st.subheader(equipo)
            al = lineups[lineups["equipo"] == equipo].sort_values(["titular", "dorsal"], ascending=[False, True])
            st.dataframe(al[["dorsal", "jugador", "posicion", "titular"]], hide_index=True, width="stretch",
                         height=35 * (len(al) + 1) + 3,
                         column_config={"dorsal": "Dorsal", "jugador": "Jugador", "posicion": "Posición",
                                        "titular": st.column_config.CheckboxColumn("Titular")})

with tab_temporada:
    etiqueta_fuente("Vista equipos de laliga.db")
    st.caption("Datos de toda la temporada 2020/21 de los dos equipos del partido, para ponerlo en contexto.")
    st.dataframe(comp[["equipo", "jugadores_usados", "goles", "xg", "goles_menos_xg", "asistencias", "xa",
                       "amarillas", "rojas", "edad_media"]], hide_index=True, width="stretch", column_config={
        "equipo": "Equipo", "jugadores_usados": "Jugadores usados", "goles": "Goles",
        "xg": st.column_config.NumberColumn("xG", format="localized"),
        "goles_menos_xg": st.column_config.NumberColumn("Goles − xG", format="localized"), "asistencias": "Asist.",
        "xa": st.column_config.NumberColumn("xA", format="localized"), "amarillas": "🟨", "rojas": "🟥",
        "edad_media": st.column_config.NumberColumn("Edad media", format="localized")})
    st.plotly_chart(g.barras_comparativa_equipos(comp), width="stretch")

with tab_lista:
    etiqueta_fuente("matches/11/90.json", api=True)
    st.dataframe(filtrados.fillna({"arbitro": "No disponible"})[
                     ["fecha", "jornada", "local", "goles_local", "goles_visitante", "visitante", "resultado", "arbitro"]],
                 hide_index=True, width="stretch", height=35 * (len(filtrados) + 1) + 3, column_config={
                     "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"), "jornada": "Jornada",
                     "local": "Local", "goles_local": "Goles local", "goles_visitante": "Goles visitante",
                     "visitante": "Visitante", "resultado": "Resultado (Barça)", "arbitro": "Árbitro"})
