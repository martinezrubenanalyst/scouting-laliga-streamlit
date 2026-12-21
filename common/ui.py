"""Piezas de interfaz reutilizables: estilos, cabeceras, tarjetas KPI y botones de imprimir / PDF."""
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

COLOR_PRINCIPAL = "#0b3d91"
COLOR_ACENTO = "#e4572e"
PALETA = ["#0b3d91", "#e4572e", "#17a398", "#f2a541", "#6c757d", "#8e44ad"]

CSS = f"""
<style>
.block-container {{padding-top: 2rem; padding-bottom: 2rem;}}
.kpi {{background: #ffffff; border: 1px solid #e6e9ef; border-left: 5px solid {COLOR_PRINCIPAL};
       border-radius: 10px; padding: 0.8rem 1rem; box-shadow: 0 1px 2px rgba(0,0,0,.04);
       min-height: 92px; display: flex; flex-direction: column; justify-content: center;}}
.kpi .valor {{font-size: 1.7rem; font-weight: 700; color: {COLOR_PRINCIPAL}; line-height: 1.2;}}
.kpi .valor.texto {{font-size: 1.1rem; line-height: 1.3;}}
.kpi .etiqueta {{font-size: 0.85rem; color: #5f6b7a;}}
.fuente {{display:inline-block; font-size: .75rem; padding: 2px 8px; border-radius: 999px;
          background:#eef3fb; color:{COLOR_PRINCIPAL}; margin-bottom: .4rem;}}
.fuente.api {{background:#fdeee9; color:{COLOR_ACENTO};}}
/* Al imprimir oculto el menú, la cabecera de Streamlit, los filtros y todos los botones */
@page {{size: A4; margin: 1.2cm;}}
@media print {{
  [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], header, [data-testid="stHeader"],
  [data-testid="stToolbar"], [data-testid="stAppToolbar"],
  [data-testid="stDecoration"], [data-testid="stStatusWidget"], [data-testid="stButton"],
  [data-testid="stDownloadButton"], [data-testid="stExpander"], [data-testid="stButtonGroup"],
  [data-testid="stSelectbox"], [data-testid="stSlider"], [data-testid="stIFrame"],
  iframe[title="st.iframe"], iframe[title="streamlit_components.v1.html"], .no-imprimir {{display: none !important;}}
  .block-container {{padding: 0 !important; max-width: 100% !important;}}
  [data-testid="stPlotlyChart"], [data-testid="stImage"], [data-testid="stPyplot"], .kpi {{break-inside: avoid;}}
  [role="tablist"] {{display: none !important;}}
  [data-testid="stVerticalBlock"] {{gap: .5rem !important;}}
}}
</style>
"""


def aplicar_estilos() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def cabecera(titulo: str, subtitulo: str) -> None:
    st.title(titulo)
    st.caption(subtitulo)


def etiqueta_fuente(texto: str, api: bool = False) -> None:
    clase = "fuente api" if api else "fuente"
    icono = "🌐 API" if api else "🗄️ SQLite"
    st.markdown(f'<span class="{clase}">{icono} · {texto}</span>', unsafe_allow_html=True)


def kpis(valores: list[tuple[str, str]]) -> None:
    """Fila de tarjetas. Si el valor es texto (un nombre, un estadio) uso una letra más pequeña."""
    columnas = st.columns(len(valores))
    for col, (etiqueta, valor) in zip(columnas, valores):
        es_numero = str(valor).replace(",", "").replace(".", "").replace("-", "").replace("+", "").replace(" ", "").replace("%", "").replace("/", "").isdigit()
        clase = "valor" if es_numero else "valor texto"
        col.markdown(f'<div class="kpi"><div class="{clase}">{valor}</div>'
                     f'<div class="etiqueta">{etiqueta}</div></div>', unsafe_allow_html=True)


def boton_imprimir(clave: str) -> None:
    """Botón que abre el diálogo de impresión del navegador (window.print sobre la página de la app)."""
    # st.iframe sustituye a components.html (obsoleto en Streamlit 1.68); el HTML es mío, no del usuario
    st.iframe(f"""
        <style>body{{margin:0}}</style>
        <button id="imprimir-{clave}" onclick="window.parent.print()"
          style="width:100%;height:40px;padding:0 .8rem;border-radius:8px;border:1px solid #c9d2e3;
                 background:#ffffff;color:#31333F;cursor:pointer;
                 font-family:'Source Sans 3','Source Sans Pro',sans-serif;font-weight:400;font-size:14px;">🖨️ Imprimir página</button>
    """, height=40)


def barra_acciones(clave: str, generar_pdf, nombre_pdf: str) -> None:
    """Fila con los dos botones que pide la tarea: imprimir la página y exportar a PDF.

    El PDF se genera en el momento del clic (download_button con una función en data), así el
    informe siempre corresponde a los filtros que se ven en pantalla y basta un solo clic.
    Ojo: esa función corre fuera del script, por eso no puede usar st.* (las páginas le pasan
    ya calculados el usuario y los datos).
    """
    c1, c2, c3 = st.columns([1, 1, 3], vertical_alignment="center")
    with c1:
        boton_imprimir(clave)
    with c2:
        st.download_button("📄 Exportar a PDF", data=generar_pdf,
                           file_name=f"{nombre_pdf}_{datetime.now(ZoneInfo('Europe/Madrid')):%Y%m%d_%H%M}.pdf",
                           mime="application/pdf", key=f"dl-{clave}", width="stretch", on_click="ignore",
                           help="Genera un informe PDF con las tablas y gráficos de esta página")
    c3.markdown('<div class="no-imprimir" style="font-size:.85rem;color:#5f6b7a">Imprimir saca la pestaña '
                'que estás viendo; el PDF reúne las tablas y gráficos principales de la página.</div>',
                unsafe_allow_html=True)
