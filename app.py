"""Punto de entrada de la app «Scouting LaLiga 20/21».

Ejecutar en local:  streamlit run app.py
Usuario: admin · Contraseña: admin
"""
import streamlit as st

from common.auth import PAGINA_LOGIN, esta_autenticado, init_session, mantener_token
from common.menu import PAGINAS, menu_lateral
from common.ui import aplicar_estilos

st.set_page_config(page_title="Scouting LaLiga 20/21", page_icon="⚽", layout="wide",
                   initial_sidebar_state="auto")
aplicar_estilos()
init_session()

autenticado = esta_autenticado()
# Registro siempre todas las páginas (con el menú automático oculto). Así una URL directa como
# /jugadores no da «Page not found»: la página comprueba la sesión y, si no hay, manda al login.
login = st.Page(PAGINA_LOGIN, title="Acceso", icon=":material/lock:", url_path="acceso", default=not autenticado)
privadas = [st.Page(ruta, title=titulo, icon=icono, default=(autenticado and i == 0))
            for i, (ruta, titulo, icono) in enumerate(PAGINAS)]
navegacion = st.navigation([login, *privadas], position="hidden")

if autenticado:
    mantener_token()
    menu_lateral()

# Streamlit borra el valor de un widget cuando su página no se dibuja. Al reasignar aquí los
# filtros en cada ejecución pasan a ser estado «del usuario» y se mantienen al cambiar de página.
FILTROS = ("f_equipos", "f_pos", "f_min", "f_edad", "f_jugador", "f_npartidos", "f_cond", "f_res", "f_partido")
for clave in FILTROS:
    if clave in st.session_state:
        st.session_state[clave] = st.session_state[clave]

st.session_state["_via_app"] = True  # las páginas comprueban esta marca (ver common/auth.pasar_por_app)

navegacion.run()
