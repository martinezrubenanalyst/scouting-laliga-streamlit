"""Vista 2 · Scouting de jugadores: filtros sobre SQLite + eventos del jugador desde la API."""
import streamlit as st

from common import graficos as g
from common.auth import exigir_login
from common.pdf_generator import generar_informe
from common.ui import barra_acciones, cabecera, etiqueta_fuente, kpis
from controllers import jugadores_controller as jc

exigir_login("pages/2_jugadores.py")
usuario = st.session_state.usuario
cabecera("Scouting de jugadores",
         "Filtra la base de datos de FBref y profundiza en los tiros y acciones de un jugador con la API de StatsBomb.")

# ---------- Filtros (se recuerdan en session_state al cambiar de página) ----------
todos_equipos, todas_pos = jc.lista_equipos(), jc.lista_posiciones()
st.session_state.setdefault("f_equipos", todos_equipos)
st.session_state.setdefault("f_pos", [p for p in todas_pos if p != "Portero"])
st.session_state.setdefault("f_min", 900)
st.session_state.setdefault("f_edad", (17, 40))

with st.expander("🔎 Filtros de búsqueda", expanded=True):
    c1, c2 = st.columns(2)
    equipos_sel = c1.multiselect("Equipos", todos_equipos, key="f_equipos")
    pos_sel = c2.multiselect("Posiciones", todas_pos, key="f_pos")
    c3, c4 = st.columns(2)
    min_minutos = c3.slider("Minutos jugados (mínimo)", 0, 3420, step=90, key="f_min")
    edad = c4.slider("Edad", 15, 42, key="f_edad")

if not equipos_sel or not pos_sel:
    st.warning("Elige al menos un equipo y una posición.")
    st.stop()

# ---------- Fuente 1: SQLite ----------
jug = jc.jugadores_filtrados(equipos_sel, pos_sel, min_minutos, edad)
if jug.empty:
    st.info("Ningún jugador cumple los filtros. Prueba a ampliar la edad, los equipos o a bajar los minutos mínimos.")
    st.stop()

kpis([("Jugadores encontrados", str(len(jug))), ("Goles", str(int(jug["goles"].sum()))),
      ("xG", f"{jug['xg'].sum():.1f}".replace(".", ",")),
      ("Mejor finalizador (goles − xG)", jug.loc[jug["goles_menos_xg"].idxmax(), "jugador"])])
st.write("")

# Los botones van arriba, pero los relleno al final, cuando ya sé qué jugador está elegido
zona_acciones = st.container()

tab_sql, tab_api = st.tabs(["🗄️ Ranking de jugadores (SQLite)", "🌐 Jugador en StatsBomb (API)"])

with tab_sql:
    etiqueta_fuente("Consulta parametrizada a la tabla jugadores")
    st.dataframe(jug.drop(columns=["equipo_statsbomb"]), hide_index=True, width="stretch", height=380,
                 column_config={
                     "jugador": "Jugador", "equipo": "Equipo", "posicion": "Posición", "nacionalidad": "País",
                     "edad": "Edad", "partidos": "PJ", "minutos": "Min", "goles": "Goles", "asistencias": "Asist.",
                     "xg": st.column_config.NumberColumn("xG", format="localized"),
                     "xa": st.column_config.NumberColumn("xA", format="localized"),
                     "goles_90": st.column_config.NumberColumn("Goles/90", format="localized"),
                     "xg_90": st.column_config.NumberColumn("xG/90", format="localized"),
                     "xa_90": st.column_config.NumberColumn("xA/90", format="localized"),
                     "goles_menos_xg": st.column_config.NumberColumn("Goles − xG", format="localized")})
    st.download_button("⬇️ Descargar tabla en CSV", jug.to_csv(index=False).encode("utf-8"),
                       "jugadores_filtrados.csv", "text/csv", on_click="ignore")
    st.plotly_chart(g.dispersion_goles_xg(jug), width="stretch")

with tab_api:
    etiqueta_fuente("raw.githubusercontent.com/statsbomb/open-data · events/ y lineups/", api=True)
    # ---------- Selección del jugador (dentro de su pestaña, para no perder la pestaña al cambiarlo) ----------
    # Etiqueta «Jugador (Equipo)»: distingue a quien sale dos veces por cambiar de equipo en invierno (p. ej. Kubo)
    etiquetas_jug = (jug["jugador"] + " (" + jug["equipo"] + ")").tolist()
    if st.session_state.get("f_jugador") not in etiquetas_jug:
        # Si el jugador guardado ya no cumple los filtros, asigno el primero (no basta con borrarlo:
        # el desplegable seguiría enseñando el nombre viejo)
        st.session_state["f_jugador"] = etiquetas_jug[0]
    c5, c6 = st.columns([2, 1])
    etiqueta_sel = c5.selectbox("Jugador para analizar con la API de StatsBomb", etiquetas_jug, key="f_jugador")
    fila = jug.iloc[etiquetas_jug.index(etiqueta_sel)]
    jugador_sel = fila["jugador"]

    # ---------- Fuente 2: API ----------
    error_api, api = None, {"nombre": None, "resumen": None, "tiros": None}
    partidos_eq, n_partidos = None, 0
    try:
        todos_eq = jc.partidos_del_equipo(fila["equipo_statsbomb"])
        n_max = len(todos_eq)
        if n_max > 1:
            # El máximo del slider es el número real de partidos del equipo en StatsBomb
            st.session_state.setdefault("f_npartidos", 8)
            st.session_state.f_npartidos = min(st.session_state.f_npartidos, n_max)
            n_partidos = c6.slider("Partidos más recientes a descargar", 1, n_max, key="f_npartidos",
                                   help="Cada partido son unos 3.500 eventos. Los descargo en paralelo y los guardo en caché.")
        elif n_max == 1:
            n_partidos = 1
            c6.caption(f"StatsBomb tiene 1 partido de {fila['equipo']} en 2020/21.")
        partidos_eq = todos_eq.tail(n_partidos)
        if not partidos_eq.empty:
            api = jc.analisis_api(jugador_sel, fila["equipo_statsbomb"], partidos_eq)
    except jc.ErrorAPI as e:
        error_api = str(e)
    resumen_api, tiros = api["resumen"], api["tiros"]

    if error_api:
        st.error(error_api)
    elif partidos_eq is None or partidos_eq.empty:
        st.info(f"StatsBomb no tiene partidos de {fila['equipo']} en 2020/21.")
    elif not api["nombre"]:
        st.info(f"No he encontrado a {jugador_sel} en las alineaciones de StatsBomb de los partidos de "
                f"{fila['equipo']} (puede que no jugara contra el Barça).")
    else:
        st.markdown(f"**{jugador_sel}** aparece en StatsBomb como *{api['nombre']}*. "
                    f"Analizo los {len(partidos_eq)} partidos más recientes de {fila['equipo']} disponibles en la API.")
        if resumen_api.empty:
            st.info("No registra acciones en esos partidos.")
        else:
            kpis([("Partidos con acciones", str(len(resumen_api))), ("Tiros", str(int(resumen_api["tiros"].sum()))),
                  ("Goles", str(int(resumen_api["goles"].sum()))), ("xG", f"{resumen_api['xg'].sum():.2f}".replace(".", ",")),
                  ("Pases", str(int(resumen_api["pases"].sum())))])
            st.write("")
            st.dataframe(resumen_api, hide_index=True, width="stretch", column_config={
                "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                "partido": st.column_config.TextColumn("Partido", width="large"),
                "acciones": "Acciones", "pases": "Pases",
                "% pase": st.column_config.NumberColumn("% pase", format="localized"),
                "tiros": "Tiros", "goles": "Goles",
                "xg": st.column_config.NumberColumn("xG", format="localized"), "regates": "Regates"})
            col1, col2 = st.columns([1, 1.2])
            with col1:
                if tiros is not None and not tiros.empty:
                    st.pyplot(g.mapa_tiros_jugador(tiros, jugador_sel), width="stretch")
                else:
                    st.info("Sin tiros en estos partidos.")
            with col2:
                st.markdown("**Cómo leer el mapa**")
                st.caption("Cada tiro es un balón; el tamaño crece con el xG (probabilidad de gol según StatsBomb) "
                           "y los goles van resaltados. Sirve para ver desde dónde remata el jugador y si "
                           "busca ocasiones de calidad o dispara de lejos.")


def informe_pdf() -> bytes:
    """Se ejecuta al pulsar «Exportar a PDF», con los filtros y el jugador que se ven en pantalla."""
    filtros = {"Equipos": f"{len(equipos_sel)} seleccionados" if len(equipos_sel) > 4 else ", ".join(equipos_sel),
               "Posiciones": ", ".join(pos_sel), "Minutos mínimos": min_minutos, "Edad": f"{edad[0]}-{edad[1]}",
               "Jugador analizado": jugador_sel,
               "Partidos de la API": len(partidos_eq) if partidos_eq is not None else 0}
    secciones = [
        {"titulo": "Jugadores que cumplen los filtros (SQLite · FBref)", "max_filas": 30,
         "tabla": jug[["jugador", "equipo", "posicion", "edad", "minutos", "goles", "xg", "goles_menos_xg", "asistencias", "xa"]]},
        {"titulo": "Goles frente a xG", "figura": g.dispersion_goles_xg_mpl(jug)},
    ]
    if resumen_api is not None and not resumen_api.empty:
        secciones.append({"titulo": f"{jugador_sel} en los partidos de StatsBomb (API)", "tabla": resumen_api})
        if tiros is not None and not tiros.empty:
            secciones.append({"titulo": f"Mapa de tiros de {jugador_sel} (API)", "ancho_cm": 11,
                              "figura": g.mapa_tiros_jugador(tiros, jugador_sel)})
    return generar_informe("Informe de scouting de jugadores", usuario, filtros, secciones)


with zona_acciones:
    barra_acciones("jugadores", informe_pdf, "scouting_jugadores")
