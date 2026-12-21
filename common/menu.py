"""Menú lateral personalizado (sustituye al menú automático de Streamlit)."""
from datetime import datetime

import streamlit as st

from common.auth import cerrar_sesion

PAGINAS = [
    ("pages/1_inicio.py", "Inicio · Resumen de la temporada", ":material/home:"),
    ("pages/2_jugadores.py", "Scouting de jugadores", ":material/person_search:"),
    ("pages/3_partidos.py", "Partidos y equipos", ":material/sports_soccer:"),
]


def menu_lateral() -> None:
    with st.sidebar:
        st.markdown("## ⚽ Scouting LaLiga 20/21")
        st.caption("Análisis de jugadores, equipos y partidos")
        st.divider()
        st.markdown("**Navegación**")
        for ruta, titulo, icono in PAGINAS:
            st.page_link(ruta, label=titulo, icon=icono)
        st.divider()
        minutos = int((datetime.now() - st.session_state.inicio_sesion).total_seconds() // 60)
        st.markdown(f"👤 Sesión iniciada como **{st.session_state.usuario}**")
        st.caption(f"Conectado hace {minutos} min")
        if st.button("🚪 Cerrar sesión", width="stretch"):
            cerrar_sesion()
            st.rerun()
        with st.expander("Fuentes de datos y caché"):
            st.markdown("- 🗄️ **SQLite**: estadísticas FBref de LaLiga 2020/21 (582 jugadores).\n"
                        "- 🌐 **API StatsBomb Open Data**: 35 partidos del Barça 2020/21 con eventos y alineaciones.")
            st.caption("Consultas SQL en caché 1 h; llamadas a la API en caché 24 h. La caché es del "
                       "servidor: la comparten todas las sesiones.")
            if st.button("Vaciar caché de datos", width="stretch",
                         help="Fuerza a releer SQLite y la API. Afecta a todos los usuarios de la app."):
                st.cache_data.clear()
                st.toast("Caché vaciada: los datos se volverán a cargar.")
