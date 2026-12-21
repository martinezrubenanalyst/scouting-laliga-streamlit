"""Lectura centralizada de configuración: primero st.secrets (Streamlit Cloud), luego .env (local)."""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def cfg(clave: str, por_defecto: str | None = None) -> str | None:
    try:
        if clave in st.secrets:
            return str(st.secrets[clave])
    except Exception:  # no hay secrets.toml en local: no es un error
        pass
    return os.getenv(clave, por_defecto)
