"""Vista 1 · Inicio: resumen de la temporada (SQLite + API StatsBomb)."""
import streamlit as st

from common import graficos as g
from common.auth import exigir_login
from common.pdf_generator import generar_informe
from common.ui import barra_acciones, cabecera, etiqueta_fuente, kpis
from controllers import inicio_controller as ic

exigir_login("pages/1_inicio.py")
usuario = st.session_state.usuario
cabecera("Resumen de la temporada 2020/21",
         "Visión general de LaLiga (estadísticas FBref en SQLite) y del FC Barcelona (eventos de la API de StatsBomb).")

# ---------- Fuente 1: SQLite ----------
liga = ic.datos_liga()
resumen, goleadores, equipos = liga["resumen"], liga["goleadores"], liga["equipos"]

# ---------- Fuente 2: API ----------
partidos, error_api = ic.datos_barca()
bal = ic.balance(partidos) if partidos is not None else None

kpis([("Jugadores en la base de datos", f"{int(resumen['jugadores'])}"),
      ("Equipos", f"{int(resumen['equipos'])}"),
      ("Goles de jugadores (sin autogoles)", f"{int(resumen['goles']):,}".replace(",", ".")),
      ("xG total", f"{resumen['xg']:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")),
      ("Partidos del Barça en la API", f"{len(partidos)}" if partidos is not None else "—")])
st.write("")


def informe_pdf() -> bytes:
    """Se ejecuta al pulsar «Exportar a PDF»: no usa st.*, solo los datos ya cargados."""
    secciones = [
        {"titulo": "Máximos goleadores (SQLite · FBref)", "tabla": goleadores},
        {"titulo": "Goles frente a xG por equipo (SQLite · FBref)", "figura": g.barras_goles_xg_mpl(equipos)},
    ]
    if partidos is not None:
        secciones += [
            {"titulo": "Temporada del FC Barcelona (API StatsBomb)",
             "texto": f"{bal['Victoria']} victorias, {bal['Empate']} empates y {bal['Derrota']} derrotas "
                      f"en los {len(partidos)} partidos disponibles.",
             "figura": g.linea_puntos_mpl(partidos)},
            {"titulo": "Resultados del FC Barcelona (API StatsBomb)", "max_filas": 40,
             "tabla": partidos[["fecha", "condicion", "rival", "goles_favor", "goles_contra", "resultado"]]},
        ]
    return generar_informe("Resumen de la temporada 2020/21", usuario, {}, secciones)


barra_acciones("inicio", informe_pdf, "resumen_temporada")

tab_liga, tab_barca = st.tabs(["🗄️ LaLiga (SQLite)", "🌐 FC Barcelona (API StatsBomb)"])

with tab_liga:
    etiqueta_fuente("Base de datos local laliga.db · tablas jugadores y equipos")
    col1, col2 = st.columns([1.3, 1])
    with col1:
        st.subheader("Máximos goleadores")
        st.dataframe(goleadores, hide_index=True, width="stretch", column_config={
            "jugador": "Jugador", "equipo": "Equipo", "posicion": None, "partidos": "PJ",
            "minutos": st.column_config.NumberColumn("Minutos", format="localized"),
            "goles": st.column_config.ProgressColumn("Goles", format="%d", min_value=0, max_value=int(goleadores["goles"].max())),
            "xg": st.column_config.NumberColumn("xG", format="localized"),
            "goles_menos_xg": st.column_config.NumberColumn("Goles − xG", format="localized"),
            "asistencias": "Asist."})
    with col2:
        st.plotly_chart(g.barras_goles_xg(equipos), width="stretch")
    st.subheader("Producción ofensiva por equipo")
    st.caption("Suma de lo que marcan y generan los jugadores de cada equipo según FBref. No incluye los "
               "autogoles del rival, por eso el total de goles es algo menor que el de la clasificación oficial "
               "(el Barça marcó 85; aquí suma 80).")
    # Altura calculada para que se vean los 20 equipos sin barra de scroll (también al imprimir)
    st.dataframe(equipos[["equipo", "goles", "xg", "goles_menos_xg", "asistencias", "amarillas", "rojas", "edad_media"]],
                 hide_index=True, width="stretch", height=35 * (len(equipos) + 1) + 3, column_config={
                     "equipo": "Equipo", "goles": "Goles", "xg": st.column_config.NumberColumn("xG", format="localized"),
                     "goles_menos_xg": st.column_config.NumberColumn("Goles − xG", format="localized"),
                     "asistencias": "Asist.", "amarillas": "🟨", "rojas": "🟥",
                     "edad_media": st.column_config.NumberColumn("Edad media", format="localized")})
    st.info("💡 **Cómo leerlo:** si un equipo tiene más goles que xG, ha convertido mejor de lo que cabría "
            "esperar por la calidad de sus ocasiones (o ha tenido acierto puntual).")

with tab_barca:
    etiqueta_fuente("raw.githubusercontent.com/statsbomb/open-data · matches/11/90.json", api=True)
    if error_api:
        st.error(error_api)
    else:
        kpis([("Victorias", str(bal["Victoria"])), ("Empates", str(bal["Empate"])),
              ("Derrotas", str(bal["Derrota"])), ("Goles a favor / en contra", f"{bal['gf']} / {bal['gc']}")])
        st.plotly_chart(g.linea_puntos(partidos), width="stretch")
        st.subheader("Resultados partido a partido")
        st.dataframe(partidos[["fecha", "jornada", "condicion", "rival", "goles_favor", "goles_contra", "resultado", "estadio"]],
                     hide_index=True, width="stretch", height=35 * (len(partidos) + 1) + 3, column_config={
                         "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"), "jornada": "Jornada",
                         "condicion": "Condición", "rival": "Rival", "goles_favor": "GF", "goles_contra": "GC",
                         "resultado": "Resultado", "estadio": "Estadio"})
        st.caption("StatsBomb solo ha liberado los partidos del Barça de esta temporada (35 de 38), por eso "
                   "esta parte se centra en ese equipo y en sus rivales.")
