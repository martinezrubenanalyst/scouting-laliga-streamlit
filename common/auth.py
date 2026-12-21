"""Login y control de sesión.

- La contraseña nunca se guarda en claro: comparo contra un hash bcrypt guardado en .env / secrets.
- El estado del login vive en st.session_state, así que se recuerda al navegar entre páginas.
- Tras 5 intentos fallidos bloqueo ese usuario 15 segundos para frenar ataques de fuerza bruta.
  El contador vive en el servidor (st.cache_resource), no en la sesión, para que recargar con F5
  no lo reinicie.
- Si alguien abre una página privada por URL sin sesión, guardo a dónde quería ir, le llevo al
  login y, al entrar, le devuelvo a esa página.
- Recargar con F5 no cierra la sesión (idea del «Login V3» del temario): al entrar creo un token
  firmado con HMAC y una caducidad de 8 horas, y lo guardo en la URL (?sesion=...). Si la sesión
  de Streamlit se pierde, valido el token y la recupero. Cerrar sesión borra el token.
"""
import hashlib
import hmac
import threading
import time
from datetime import datetime

import bcrypt
import streamlit as st

from common.config import cfg

# Hash bcrypt de "admin" (por si no hay .env ni secrets; así la app funciona siempre con admin/admin)
_HASH_POR_DEFECTO = "$2b$12$rfHxP03iAlWxh8APhTZiBeJXabMVb18M2qla4nmXq8e0Suq4jpPq2"
MAX_INTENTOS, BLOQUEO_SEG = 5, 15
DURACION_TOKEN = 8 * 3600  # segundos
PAGINA_LOGIN = "pages/0_login.py"
PAGINA_INICIO = "pages/1_inicio.py"


@st.cache_resource
def _registro_intentos() -> dict:
    """Registro de intentos compartido por todas las sesiones: {usuario: [fallos, bloqueado_hasta]}."""
    return {"datos": {}, "candado": threading.Lock()}


def _secreto() -> bytes:
    # SESSION_SECRET va en .env / secrets. Si faltara, derivo uno del hash para que la app no falle.
    return cfg("SESSION_SECRET", "").encode() or hashlib.sha256(cfg("ADMIN_PASSWORD_HASH", _HASH_POR_DEFECTO).encode()).digest()


def crear_token(usuario: str) -> str:
    expira = int(time.time()) + DURACION_TOKEN
    firma = hmac.new(_secreto(), f"{usuario}|{expira}".encode(), hashlib.sha256).hexdigest()[:32]
    return f"{usuario}.{expira}.{firma}"


def validar_token(token: str) -> str | None:
    """Devuelve el usuario si el token es auténtico y no ha caducado; si no, None."""
    try:
        usuario, expira, firma = token.rsplit(".", 2)
        esperada = hmac.new(_secreto(), f"{usuario}|{expira}".encode(), hashlib.sha256).hexdigest()[:32]
        if hmac.compare_digest(firma, esperada) and int(expira) > time.time():
            return usuario
    except (ValueError, AttributeError):
        pass
    return None


def init_session() -> None:
    """Crea las claves de sesión y, si la URL trae un token válido, recupera la sesión (tras F5)."""
    for clave, valor in {"autenticado": False, "usuario": None, "inicio_sesion": None,
                         "destino": None, "token": None}.items():
        st.session_state.setdefault(clave, valor)
    if not st.session_state.autenticado and "sesion" in st.query_params:
        usuario = validar_token(st.query_params["sesion"])
        if usuario:
            st.session_state.update(autenticado=True, usuario=usuario, inicio_sesion=datetime.now(),
                                    token=st.query_params["sesion"])
        else:
            del st.query_params["sesion"]  # token falso o caducado


def mantener_token() -> None:
    """Vuelve a poner el token en la URL en cada ejecución (al cambiar de página Streamlit la limpia)."""
    if st.session_state.get("autenticado") and st.session_state.get("token"):
        if st.query_params.get("sesion") != st.session_state.token:
            st.query_params["sesion"] = st.session_state.token


def esta_autenticado() -> bool:
    return bool(st.session_state.get("autenticado"))


def comprobar_credenciales(usuario: str, clave: str) -> bool:
    usuario_ok = usuario.strip() == cfg("ADMIN_USER", "admin")
    hash_guardado = cfg("ADMIN_PASSWORD_HASH", _HASH_POR_DEFECTO).encode()
    try:
        clave_ok = bcrypt.checkpw(clave.encode(), hash_guardado)
    except ValueError:
        clave_ok = False
    return usuario_ok and clave_ok


def iniciar_sesion(usuario: str, clave: str) -> tuple[bool, str]:
    registro = _registro_intentos()
    nombre = usuario.strip().lower()
    ahora = time.time()
    with registro["candado"]:
        fallos, bloqueado_hasta = registro["datos"].get(nombre, [0, 0.0])
        if ahora < bloqueado_hasta:
            return False, f"Demasiados intentos. Espera {int(bloqueado_hasta - ahora) + 1} s."
        if comprobar_credenciales(usuario, clave):
            registro["datos"].pop(nombre, None)
            st.session_state.update(autenticado=True, usuario=usuario.strip(), inicio_sesion=datetime.now(),
                                    token=crear_token(usuario.strip()))
            return True, "Acceso correcto"
        fallos += 1
        if fallos >= MAX_INTENTOS:
            registro["datos"][nombre] = [0, ahora + BLOQUEO_SEG]
            return False, f"Has agotado los intentos. Formulario bloqueado {BLOQUEO_SEG} s."
        registro["datos"][nombre] = [fallos, 0.0]
    return False, f"Usuario o contraseña incorrectos. Te quedan {MAX_INTENTOS - fallos} intentos."


def cerrar_sesion() -> None:
    st.query_params.clear()  # quito el token de la URL para que no se recupere la sesión
    for clave in list(st.session_state.keys()):
        del st.session_state[clave]
    init_session()


def pasar_por_app(pagina: str) -> None:
    """Garantiza que cada ejecución pasa por app.py (menú, estilos y st.navigation).

    Como la tarea pide una carpeta pages/, Streamlit la detecta como multipágina «antigua»: si la
    primera visita al servidor entra por una URL directa (/jugadores), ejecuta la página sin pasar
    por app.py. En ese caso app.py no ha marcado la ejecución, así que redirijo a app.py.
    """
    if not st.session_state.pop("_via_app", False):
        if pagina != PAGINA_LOGIN:
            st.session_state.destino = pagina
        st.switch_page("app.py")


def exigir_login(pagina: str) -> None:
    """Protección en cada página privada: sin sesión, recuerdo el destino y mando al login."""
    pasar_por_app(pagina)
    if not esta_autenticado():
        st.session_state.destino = pagina
        st.switch_page(PAGINA_LOGIN)


def ir_tras_login() -> None:
    """Tras entrar, vuelvo a la página que el usuario había pedido (o al inicio)."""
    destino = st.session_state.pop("destino", None) or PAGINA_INICIO
    st.switch_page(destino)
