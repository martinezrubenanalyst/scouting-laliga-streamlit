"""Generador de informes PDF con ReportLab (inspirado en el apartado 9.3 del temario).

Cada página de la app llama a generar_informe() con sus tablas, gráficos (figuras de
matplotlib) y los filtros que tenía aplicados, y obtiene los bytes del PDF para descargar.
"""
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

import matplotlib
import pandas as pd

matplotlib.use("Agg")
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer,  # noqa: E402
                                Table, TableStyle)

# Fuente Unicode (DejaVu) incluida en assets/fonts: Helvetica no tiene letras como ć o š
# y nombres como Modrić o Maksimović salían rotos en el PDF.
_FUENTES = Path(__file__).resolve().parent.parent / "assets" / "fonts"
pdfmetrics.registerFont(TTFont("DejaVu", str(_FUENTES / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(_FUENTES / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")

ZONA = ZoneInfo("Europe/Madrid")
AZUL = colors.HexColor("#0b3d91")
ESTILOS = getSampleStyleSheet()
TITULO = ParagraphStyle("titulo", parent=ESTILOS["Title"], fontName="DejaVu-Bold", textColor=AZUL,
                        fontSize=18, leading=22, spaceAfter=4)
SUBTITULO = ParagraphStyle("sub", parent=ESTILOS["Normal"], fontName="DejaVu",
                           textColor=colors.HexColor("#5f6b7a"), fontSize=8.5, leading=11)
H2 = ParagraphStyle("h2", parent=ESTILOS["Heading2"], fontName="DejaVu-Bold", textColor=AZUL,
                    fontSize=12, spaceBefore=10, spaceAfter=4)
TEXTO = ParagraphStyle("txt", parent=ESTILOS["Normal"], fontName="DejaVu", fontSize=9, leading=12)
CELDA = ParagraphStyle("celda", parent=ESTILOS["Normal"], fontName="DejaVu", fontSize=7.5, leading=9)


def figura_a_imagen(fig, ancho_cm: float = 17) -> Image:
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight")
    buf.seek(0)
    img = Image(buf)
    proporcion = img.imageHeight / img.imageWidth
    img.drawWidth, img.drawHeight = ancho_cm * cm, ancho_cm * cm * proporcion
    return img


NOMBRES_COLUMNAS = {
    "jugador": "Jugador", "equipo": "Equipo", "posicion": "Posición", "partidos": "PJ", "minutos": "Minutos",
    "goles": "Goles", "xg": "xG", "xa": "xA", "goles_menos_xg": "Goles − xG", "asistencias": "Asist.", "edad": "Edad",
    "fecha": "Fecha", "condicion": "Condición", "rival": "Rival", "goles_favor": "GF", "goles_contra": "GC",
    "resultado": "Resultado", "minuto": "Min", "parte_cuerpo": "Parte del cuerpo", "resultado_tiro": "Resultado",
    "amarillas": "Amarillas", "rojas": "Rojas", "edad_media": "Edad media", "dorsal": "Dorsal", "partido": "Partido",
    "acciones": "Acciones", "pases": "Pases", "tiros": "Tiros", "regates": "Regates", "% pase": "% pase",
    "goles_90": "Goles/90", "xg_90": "xG/90", "xa_90": "xA/90", "nacionalidad": "País", "jornada": "Jornada",
    "estadio": "Estadio", "titular": "Titular",
}


def _celda(v) -> str:
    """Formatea un valor para la tabla del PDF y escapa &, < y > (Paragraph interpreta XML)."""
    if isinstance(v, bool):
        texto = "Sí" if v else "No"
    elif isinstance(v, float):
        texto = "" if pd.isna(v) else f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    elif isinstance(v, (pd.Timestamp, datetime, date)):
        texto = f"{v:%d/%m/%Y}"
    else:
        texto = str(v)
    return escape(texto)


ANCHO_UTIL = A4[0] - 3.6 * cm
COLUMNAS_ANCHAS = {"Jugador": 2.6, "Equipo": 2.0, "Partido": 3.2, "Rival": 1.8, "Estadio": 2.2, "Posición": 2.3,
                   "Parte del cuerpo": 1.8, "Resultado": 1.5, "Condición": 1.5, "Minutos": 1.6, "Goles": 1.2,
                   "Goles − xG": 1.6, "Asist.": 1.2, "Fecha": 1.9, "Acciones": 1.6, "Regates": 1.5,
                   "Amarillas": 1.7, "Edad media": 1.6, "Jornada": 1.5, "xG": 1.2, "xA": 1.2, "Edad": 1.1,
                   "% pase": 1.3, "Dorsal": 1.2, "Tiros": 1.2, "Pases": 1.2, "Rojas": 1.2}


def tabla_pdf(df: pd.DataFrame, max_filas: int = 25) -> Table:
    df = df.head(max_filas).rename(columns=NOMBRES_COLUMNAS)
    # Columnas de texto más anchas que las numéricas, para que «Lionel Messi» quepa en una línea
    pesos = [COLUMNAS_ANCHAS.get(c, 1.0) for c in df.columns]
    anchos = [ANCHO_UTIL * w / sum(pesos) for w in pesos]
    datos = [[Paragraph(f"<b>{escape(str(c))}</b>", CELDA) for c in df.columns]]
    for fila in df.itertuples(index=False):
        datos.append([Paragraph(_celda(v), CELDA) for v in fila])
    t = Table(datos, repeatRows=1, colWidths=anchos)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef9")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c9d2e3")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f9fc")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def generar_informe(titulo: str, usuario: str, filtros: dict, secciones: list[dict]) -> bytes:
    """secciones: lista de dicts con 'titulo' y opcionalmente 'texto', 'tabla' (DataFrame), 'figura' (matplotlib)."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=titulo, author="Scouting LaLiga 20/21")
    historia = [Paragraph(escape(titulo), TITULO),
                Paragraph(f"Generado el {datetime.now(ZONA):%d/%m/%Y a las %H:%M} (hora de Madrid) por {escape(usuario)} · "
                          "Fuentes: SQLite (FBref LaLiga 2020/21) y API StatsBomb Open Data", SUBTITULO),
                Spacer(1, 8)]
    if filtros:
        texto = " · ".join(f"<b>{escape(str(k))}:</b> {escape(str(v))}" for k, v in filtros.items())
        historia += [Paragraph("Filtros aplicados", H2), Paragraph(texto, TEXTO)]
    for s in secciones:
        bloque = [Paragraph(escape(s["titulo"]), H2)]
        if s.get("texto"):
            bloque.append(Paragraph(s["texto"], TEXTO))
        if s.get("figura") is not None:
            bloque.append(figura_a_imagen(s["figura"], s.get("ancho_cm", 17)))
        if s.get("tabla") is not None and not s["tabla"].empty:
            max_filas = s.get("max_filas", 25)
            bloque.append(tabla_pdf(s["tabla"], max_filas))
            if len(s["tabla"]) > max_filas:
                bloque.append(Paragraph(f"<i>Se muestran {max_filas} de {len(s['tabla'])} filas; la tabla "
                                        "completa se puede descargar en CSV desde la app.</i>", SUBTITULO))
        if s.get("tabla") is None:
            historia.append(KeepTogether(bloque))
        else:
            # El título nunca se queda solo al final de una página: va junto a su primer elemento
            historia.append(KeepTogether(bloque[:2]))
            historia += bloque[2:]
    def pie(canvas, doc_):
        canvas.saveState()
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(colors.HexColor("#5f6b7a"))
        canvas.drawString(1.8 * cm, 1 * cm, "Scouting LaLiga 20/21 · Rubén Martínez Gascón")
        canvas.drawRightString(A4[0] - 1.8 * cm, 1 * cm, f"Página {doc_.page}")
        canvas.restoreState()
    doc.build(historia, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()
