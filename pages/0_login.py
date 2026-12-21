"""Vista de acceso (login)."""
import streamlit as st

from common.auth import PAGINA_LOGIN, esta_autenticado, iniciar_sesion, ir_tras_login, pasar_por_app

pasar_por_app(PAGINA_LOGIN)
if esta_autenticado():  # si ya hay sesión, el login no tiene sentido
    ir_tras_login()

izq, centro, der = st.columns([1, 1.3, 1])
with centro:
    st.markdown("<div style='text-align:center;font-size:3rem'>⚽</div>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;margin-top:0'>Scouting LaLiga 20/21</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#5f6b7a'>Accede para analizar jugadores, equipos y partidos</p>",
                unsafe_allow_html=True)
    with st.form("login", clear_on_submit=False):
        usuario = st.text_input("Usuario", placeholder="admin")
        clave = st.text_input("Contraseña", type="password", placeholder="•••••")
        entrar = st.form_submit_button("Iniciar sesión", type="primary", width="stretch")
    if entrar:
        if not usuario or not clave:
            st.warning("Escribe el usuario y la contraseña.")
        else:
            ok, mensaje = iniciar_sesion(usuario, clave)
            if ok:
                st.success("Acceso correcto. Cargando la aplicación…")
                ir_tras_login()
            else:
                st.error(mensaje)
    if st.session_state.get("destino"):
        st.info("Inicia sesión para ver la página que has pedido.")
    st.caption("🔒 La contraseña se comprueba contra un hash bcrypt guardado en .env / secrets; "
               "nunca se almacena en claro. Al recargar la página (F5) la sesión se cierra por seguridad.")
