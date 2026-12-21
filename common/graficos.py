"""Gráficos compartidos: Plotly para la app (interactivos) y matplotlib para el informe PDF.

Con matplotlib uso Figure() en vez de pyplot: no deja figuras abiertas en memoria y es seguro
cuando el PDF se genera en otro hilo (download_button con función).
"""
from matplotlib.figure import Figure
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from mplsoccer import Pitch, VerticalPitch

from common.ui import COLOR_ACENTO, COLOR_PRINCIPAL, PALETA

COLORES_RESULTADO = {"Victoria": "#17a398", "Empate": "#f2a541", "Derrota": "#e4572e"}
# Mismo color para cada posición en la app y en el PDF
COLOR_POS = {"Delantero": PALETA[0], "Centrocampista": PALETA[1], "Defensa": PALETA[2], "Portero": PALETA[3]}
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _coma(valor: float, decimales: int = 2) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


def _estilo(fig: go.Figure, alto: int = 420) -> go.Figure:
    fig.update_layout(height=alto, margin=dict(l=10, r=10, t=50, b=10), template="plotly_white",
                      font=dict(family="sans-serif", size=13), legend_title_text="",
                      title_font=dict(size=16, color=COLOR_PRINCIPAL))
    return fig


# ---------- Equipos (SQLite) ----------
def barras_goles_xg(equipos: pd.DataFrame) -> go.Figure:
    d = equipos.sort_values("goles", ascending=True)
    fig = go.Figure()
    fig.add_bar(y=d["equipo"], x=d["goles"], name="Goles", orientation="h", marker_color=COLOR_PRINCIPAL)
    fig.add_bar(y=d["equipo"], x=d["xg"], name="xG (goles esperados)", orientation="h", marker_color=COLOR_ACENTO)
    fig.update_layout(barmode="group", title="Goles frente a goles esperados (xG) por equipo",
                      xaxis_title="Goles", yaxis_title="")
    return _estilo(fig, 620)


def barras_goles_xg_mpl(equipos: pd.DataFrame):
    d = equipos.sort_values("goles")
    fig = Figure(figsize=(8, 6.5)); ax = fig.add_subplot()
    y = range(len(d))
    ax.barh([i + 0.2 for i in y], d["goles"], height=0.4, color=COLOR_PRINCIPAL, label="Goles")
    ax.barh([i - 0.2 for i in y], d["xg"], height=0.4, color=COLOR_ACENTO, label="xG")
    ax.set_yticks(list(y), d["equipo"])
    ax.set_title("Goles frente a xG por equipo · LaLiga 2020/21", color=COLOR_PRINCIPAL)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


# ---------- Temporada del Barça (API) ----------
def linea_puntos(partidos: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(x=partidos["fecha"], y=partidos["puntos_acumulados"], mode="lines",
                    line=dict(color=COLOR_PRINCIPAL, width=3), name="Puntos acumulados", hoverinfo="skip")
    for res, color in COLORES_RESULTADO.items():
        d = partidos[partidos["resultado"] == res]
        fig.add_scatter(x=d["fecha"], y=d["puntos_acumulados"], mode="markers", name=res,
                        marker=dict(color=color, size=10, line=dict(color="white", width=1)),
                        customdata=d[["marcador"]], hovertemplate="%{customdata[0]}<br>%{y} puntos<extra></extra>")
    # Meses en español en el eje (Plotly los pone en inglés por defecto)
    inicios_mes = pd.date_range(partidos["fecha"].min().replace(day=1), partidos["fecha"].max(), freq="MS")
    fig.update_xaxes(tickvals=inicios_mes, ticktext=[f"{MESES[f.month - 1]} {f.year}" for f in inicios_mes])
    fig.update_layout(title="Evolución de puntos del FC Barcelona (partidos disponibles en StatsBomb)",
                      xaxis_title="", yaxis_title="Puntos acumulados")
    return _estilo(fig)


def linea_puntos_mpl(partidos: pd.DataFrame):
    fig = Figure(figsize=(8, 3.6)); ax = fig.add_subplot()
    ax.plot(partidos["fecha"], partidos["puntos_acumulados"], color=COLOR_PRINCIPAL, lw=2)
    for res, color in COLORES_RESULTADO.items():
        d = partidos[partidos["resultado"] == res]
        ax.scatter(d["fecha"], d["puntos_acumulados"], color=color, s=28, label=res, zorder=3)
    ax.set_title("Puntos acumulados del FC Barcelona · StatsBomb", color=COLOR_PRINCIPAL)
    ax.legend(frameon=False, ncol=3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()
    return fig


# ---------- Jugadores (SQLite) ----------
def dispersion_goles_xg(jug: pd.DataFrame) -> go.Figure:
    fig = px.scatter(jug, x="xg", y="goles", color="posicion", size="minutos", hover_name="jugador",
                     hover_data={"equipo": True, "minutos": True, "xg": ":.1f", "goles": True, "posicion": False},
                     color_discrete_map=COLOR_POS, size_max=22,
                     labels={"xg": "Goles esperados (xG)", "goles": "Goles", "posicion": "Posición"})
    tope = max(float(jug["xg"].max() or 1), float(jug["goles"].max() or 1)) + 1
    fig.add_shape(type="line", x0=0, y0=0, x1=tope, y1=tope, line=dict(dash="dash", color="#9aa5b1"))
    fig.add_annotation(x=tope * 0.85, y=tope * 0.92, text="Goles = xG", showarrow=False, font=dict(color="#6c757d"))
    fig.update_layout(title="Goles frente a xG (por encima de la línea: marcan más de lo esperado)")
    return _estilo(fig, 480)


def dispersion_goles_xg_mpl(jug: pd.DataFrame):
    fig = Figure(figsize=(8, 5)); ax = fig.add_subplot()
    for pos, d in jug.groupby("posicion"):
        color = COLOR_POS.get(pos, PALETA[4])
        ax.scatter(d["xg"], d["goles"], s=d["minutos"] / 40, alpha=.7, color=color, label=pos)
    tope = max(jug["xg"].max(), jug["goles"].max()) + 1
    ax.plot([0, tope], [0, tope], ls="--", color="#9aa5b1")
    # Etiqueto solo a los 6 máximos goleadores y alterno la posición del texto para que no se pisen
    desplazamientos = [(6, 6), (6, -11), (-6, 6), (-6, -11)]
    for i, (_, f) in enumerate(jug.nlargest(6, "goles").iterrows()):
        dx, dy = desplazamientos[i % 4]
        ax.annotate(f["jugador"], (f["xg"], f["goles"]), fontsize=7.5, xytext=(dx, dy), textcoords="offset points",
                    ha="left" if dx > 0 else "right",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=.8))
    ax.set_xlabel("xG")
    ax.set_ylabel("Goles")
    ax.set_title("Goles frente a xG de los jugadores filtrados", color=COLOR_PRINCIPAL)
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


# ---------- Tiros (API) ----------
def mapa_tiros_jugador(tiros: pd.DataFrame, jugador: str):
    pitch = VerticalPitch(pitch_type="statsbomb", half=True, pitch_color="#f5f7fa", line_color="#9aa5b1")
    fig = Figure(figsize=(6, 5.2), facecolor="#f5f7fa"); ax = fig.add_subplot()
    pitch.draw(ax=ax)
    no_gol, gol = tiros[~tiros["gol"]], tiros[tiros["gol"]]
    pitch.scatter(no_gol["x"], no_gol["y"], s=no_gol["xg"] * 900 + 40, ax=ax, color=COLOR_PRINCIPAL,
                  alpha=.45, edgecolors="white", label="Tiro")
    pitch.scatter(gol["x"], gol["y"], s=gol["xg"] * 900 + 60, ax=ax, marker="football", label="Gol")
    ax.set_title(f"Mapa de tiros de {jugador}\n(tamaño = xG del tiro)", fontsize=11, color=COLOR_PRINCIPAL)
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    return fig


def mapa_tiros_partido(tiros: pd.DataFrame, local: str, visitante: str):
    pitch = Pitch(pitch_type="statsbomb", pitch_color="#f5f7fa", line_color="#9aa5b1")
    fig = Figure(figsize=(9, 6), facecolor="#f5f7fa"); ax = fig.add_subplot()
    pitch.draw(ax=ax)
    for equipo, color, espejo in [(local, COLOR_PRINCIPAL, True), (visitante, COLOR_ACENTO, False)]:
        t = tiros[tiros["equipo"] == equipo]
        x = 120 - t["x"] if espejo else t["x"]
        y = 80 - t["y"] if espejo else t["y"]
        pitch.scatter(x[~t["gol"]], y[~t["gol"]], s=t.loc[~t["gol"], "xg"] * 900 + 40, ax=ax,
                      color=color, alpha=.45, edgecolors="white")
        pitch.scatter(x[t["gol"]], y[t["gol"]], s=t.loc[t["gol"], "xg"] * 900 + 60, ax=ax, marker="football")
        lado = 30 if espejo else 90
        ax.text(lado, -4, f"{equipo}: {len(t)} tiros · xG {_coma(t['xg'].sum())}", ha="center",
                color=color, fontsize=11, fontweight="bold")
    ax.set_title("Mapa de tiros (los balones son goles; tamaño = xG)", fontsize=12, color="#333333", pad=22)
    return fig


def linea_xg(tiros: pd.DataFrame, local: str, visitante: str) -> go.Figure:
    fig = go.Figure()
    for equipo, color in [(local, COLOR_PRINCIPAL), (visitante, COLOR_ACENTO)]:
        t = tiros[tiros["equipo"] == equipo].sort_values("minuto")
        minutos = [0] + t["minuto"].tolist() + [max(95, int(tiros["minuto"].max()) + 1)]
        acumulado = [0] + t["xg"].cumsum().round(2).tolist()
        acumulado.append(acumulado[-1])
        fig.add_scatter(x=minutos, y=acumulado, mode="lines", line_shape="hv", name=equipo,
                        line=dict(color=color, width=3))
        g = t[t["gol"]]
        fig.add_scatter(x=g["minuto"], y=t["xg"].cumsum()[t["gol"]], mode="markers", showlegend=False,
                        marker=dict(color=color, size=12, symbol="star"), text=g["jugador"],
                        hovertemplate="Gol de %{text} (min %{x})<extra></extra>")
    fig.update_layout(title="xG acumulado durante el partido (estrellas = goles)",
                      xaxis_title="Minuto", yaxis_title="xG acumulado")
    return _estilo(fig, 400)


def linea_xg_mpl(tiros: pd.DataFrame, local: str, visitante: str):
    """Versión matplotlib del xG acumulado, para el informe PDF."""
    fig = Figure(figsize=(8, 3.6)); ax = fig.add_subplot()
    if tiros.empty:
        ax.text(.5, .5, "Sin tiros registrados", ha="center", transform=ax.transAxes)
        return fig
    fin = max(95, int(tiros["minuto"].max()) + 1)
    for equipo, color in [(local, COLOR_PRINCIPAL), (visitante, COLOR_ACENTO)]:
        t = tiros[tiros["equipo"] == equipo].sort_values("minuto")
        acumulado = t["xg"].cumsum()
        ax.step([0] + t["minuto"].tolist() + [fin], [0] + acumulado.tolist() + [acumulado.iloc[-1] if len(t) else 0],
                where="post", color=color, lw=2, label=f"{equipo} (xG {_coma(t['xg'].sum())})")
        ax.scatter(t.loc[t["gol"], "minuto"], acumulado[t["gol"]], marker="*", s=140, color=color, zorder=3)
    ax.set_xlabel("Minuto")
    ax.set_ylabel("xG acumulado")
    ax.set_title("xG acumulado (estrellas = goles)", color=COLOR_PRINCIPAL)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def barras_comparativa_mpl(comp: pd.DataFrame):
    """Versión matplotlib de la comparativa de temporada, para el informe PDF."""
    metricas = {"goles": "Goles", "xg": "xG", "asistencias": "Asistencias", "xa": "xA"}
    fig = Figure(figsize=(7, 3.4)); ax = fig.add_subplot()
    ancho = 0.38
    for i, (fila, color) in enumerate(zip(comp.itertuples(), [COLOR_PRINCIPAL, COLOR_ACENTO])):
        valores = [getattr(fila, m) for m in metricas]
        xs = [j + (i - 0.5) * ancho for j in range(len(metricas))]
        barras = ax.bar(xs, valores, width=ancho, color=color, label=fila.equipo)
        ax.bar_label(barras, labels=[f"{v:.0f}" for v in valores], fontsize=8)
    ax.set_xticks(range(len(metricas)), list(metricas.values()))
    ax.set_title("Temporada completa de los dos equipos (FBref)", color=COLOR_PRINCIPAL)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def barras_comparativa_equipos(comp: pd.DataFrame) -> go.Figure:
    d = comp.melt(id_vars="equipo", value_vars=["goles", "xg", "asistencias", "xa"], var_name="métrica", value_name="valor")
    d["métrica"] = d["métrica"].map({"goles": "Goles", "xg": "xG", "asistencias": "Asistencias", "xa": "xA"})
    fig = px.bar(d, x="métrica", y="valor", color="equipo", barmode="group", text_auto=".0f",
                 color_discrete_sequence=[COLOR_PRINCIPAL, COLOR_ACENTO])
    fig.update_layout(title="Comparativa de temporada completa (FBref)", xaxis_title="", yaxis_title="")
    return _estilo(fig, 380)
