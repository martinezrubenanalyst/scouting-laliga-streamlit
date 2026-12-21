# ⚽ Scouting LaLiga 20/21

Aplicación web interactiva hecha con **Streamlit** para la tarea del Módulo 8 del Máster en Python Avanzado aplicado al Deporte. Cruza dos fuentes de datos reales de la temporada 2020/21 de LaLiga para analizar jugadores, equipos y partidos.

- **Acceso:** usuario `admin` · contraseña `admin`
- **App publicada:** https://scouting-laliga-ruben.streamlit.app
- **Código:** https://github.com/martinezrubenanalyst/scouting-laliga-streamlit

## Qué hace la app

| Requisito de la tarea | Cómo lo he resuelto |
|---|---|
| Login y control de sesión | Formulario de acceso. La contraseña se compara con un hash **bcrypt** guardado en `.env` / `secrets`. El estado vive en `st.session_state`, se recuerda al navegar y hay botón de cerrar sesión. Tras 5 fallos bloqueo ese usuario 15 s; el contador está en el servidor (`st.cache_resource`), así que recargar con F5 no lo salta. Al recargar (F5) la sesión no se pierde: uso un token firmado con HMAC que caduca a las 8 h (idea del *Login V3* del temario). Si alguien abre una página privada por URL, le llevo al login y después a la página que pedía. |
| Menú y navegación | Menú lateral propio (`common/menu.py`) con `st.navigation(position="hidden")` + `st.page_link` y tres páginas. Los filtros se guardan en `st.session_state` y `app.py` los reasigna en cada ejecución para que se mantengan al cambiar de página. |
| Dos fuentes de datos por página | 🗄️ **SQLite** (`data/laliga.db`, estadísticas FBref de 582 jugadores) y 🌐 **API de StatsBomb Open Data** (partidos, eventos y alineaciones del FC Barcelona 2020/21). Los datos se muestran en tablas. |
| Visualizaciones e interactividad | Gráficos Plotly interactivos y mapas de tiros con mplsoccer; filtros que se recuerdan entre páginas; botón **Imprimir** (con estilos `@media print` que ocultan menú y botones) y botón **Exportar a PDF** en cada página: un solo clic genera en ese momento un informe ReportLab con los filtros, tablas y gráficos que se ven. |
| Caché y publicación | `st.cache_resource` para la conexión SQLite (solo lectura) y el registro de intentos; `st.cache_data` con TTL de 1 h (SQL) y 24 h (API), `max_entries` para controlar la memoria y descarga de partidos en paralelo (4 hilos). Publicada en Streamlit Community Cloud: https://scouting-laliga-ruben.streamlit.app |

### Páginas
1. **Inicio · Resumen de la temporada**: cifras clave, máximos goleadores y goles frente a xG por equipo (SQLite); resultados y evolución de puntos del Barça (API).
2. **Scouting de jugadores**: filtros por equipo, posición, minutos y edad sobre SQLite; tabla, descarga CSV y gráfico goles frente a xG; acciones partido a partido y mapa de tiros del jugador elegido desde la API.
3. **Partidos y equipos**: elijo un partido (API) y veo el mapa de tiros, el xG acumulado y las alineaciones; lo pongo en contexto con la comparativa de temporada de los dos equipos (SQLite).

## Estructura del proyecto (patrón MVC del temario)

```
scouting-laliga-streamlit/
├── app.py                     # Punto de entrada: login + navegación
├── .streamlit/
│   ├── config.toml            # Tema y opciones de la app
│   └── secrets.toml.example   # Plantilla de secretos para Streamlit Cloud
├── data/
│   ├── fbref_laliga21.csv     # Datos originales de FBref
│   ├── build_db.py            # Script que crea la base de datos
│   └── laliga.db              # Base de datos SQLite (tabla jugadores + vista equipos)
├── models/                    # Modelo: acceso a datos
│   ├── db_model.py            # SQLite (consultas parametrizadas y cacheadas)
│   └── statsbomb_model.py     # API de StatsBomb (requests + caché + errores controlados)
├── controllers/               # Controlador: la lógica de cada página
│   ├── inicio_controller.py   # Cifras de la liga y balance del Barça
│   ├── jugadores_controller.py# Cruce de nombres FBref ↔ StatsBomb y análisis del jugador
│   └── partidos_controller.py # Filtro de partidos y detalle (tiros, alineaciones, temporada)
├── common/                    # Utilidades compartidas
│   ├── auth.py                # Login, sesión, redirección y bloqueo por intentos
│   ├── config.py              # Lee st.secrets o .env
│   ├── graficos.py            # Plotly para la app, matplotlib/mplsoccer para el PDF
│   ├── menu.py                # Menú lateral
│   ├── pdf_generator.py       # Informes PDF con ReportLab
│   └── ui.py                  # Estilos, KPI, botones imprimir/PDF
├── assets/fonts/              # Fuente DejaVu para que el PDF escriba bien Modrić, Pjanić…
├── pages/                     # Vistas
│   ├── 0_login.py
│   ├── 1_inicio.py
│   ├── 2_jugadores.py
│   └── 3_partidos.py
├── .env                       # Usuario y hash de la contraseña (no se sube a GitHub)
├── .env.example
├── .gitignore                 # Deja fuera de GitHub .env, secrets y cachés
├── requirements.txt           # Dependencias (nombre que usa Streamlit Cloud)
├── requeriment.txt            # Copia con el nombre que pide el enunciado
└── README.md
```

## Decisiones de diseño

- **Patrón MVC del temario.** Las páginas (`pages/`) solo pintan; los controladores preparan los datos y los modelos son los únicos que hablan con SQLite o con la API. Si mañana cambio de fuente, solo toco `models/`.
- **Goles sin autogoles.** FBref reparte los goles entre jugadores, así que los totales por equipo no cuentan los autogoles del rival (el Barça suma 80 y marcó 85). Lo indico en la propia pantalla.
- **Dos fuentes reales y complementarias.** FBref da la temporada completa de los 20 equipos; StatsBomb da el detalle evento a evento (tiros con xG, pases, alineaciones). Las cruzo por equipo y por nombre del jugador, normalizando tildes porque cada fuente escribe los nombres a su manera.
- **Seguridad sencilla pero real.** Usuario `admin` y contraseña `admin` como pide la tarea, pero guardada como hash bcrypt y nunca en claro. La sesión vive en `st.session_state` y, para que F5 no la cierre, sigo el *Login V3* del temario con un token en la URL firmado con HMAC (clave `SESSION_SECRET` en `.env` / secrets) que caduca a las 8 h; cerrar sesión lo borra. El bloqueo por intentos dura solo 15 s para frenar ataques sin dejar fuera mucho rato a quien se equivoque.
- **Caché pensada para la nube gratuita.** Recorto los eventos a las 13 columnas que uso (de ~8,5 MB a ~1 MB por partido) y limito las entradas en caché para no pasarme de la memoria de Streamlit Community Cloud. El botón «Vaciar caché» del menú afecta a todos los usuarios, porque la caché es del servidor.
- **Imprimir y PDF son cosas distintas.** Imprimir saca la pestaña que se ve, sin menú ni botones. El PDF es un informe completo, con todas las tablas y gráficos de la página, generado en el momento del clic para que nunca quede desfasado respecto a los filtros.

## Cómo ejecutarla en local

Probada con **Python 3.13** (vale cualquier 3.11 o superior; pandas 3 no funciona con versiones anteriores).

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data/build_db.py          # Solo si quiero regenerar laliga.db
streamlit run app.py
```

Después abro `http://localhost:8501` y entro con `admin` / `admin`.

## Despliegue en Streamlit Community Cloud

1. Subo el repositorio a GitHub (el `.env` queda fuera gracias al `.gitignore`).
2. En [share.streamlit.io](https://share.streamlit.io) creo la app eligiendo el repositorio, la rama `main` y el archivo `app.py`. En *Advanced settings* elijo **Python 3.13**.
3. En **Settings → Secrets** pego el contenido de `.streamlit/secrets.toml.example` con el hash real.

## Fuentes de datos

- **FBref** (estadísticas de jugadores de LaLiga 2020/21), cargadas en SQLite.
- **StatsBomb Open Data** (https://github.com/statsbomb/open-data), licencia de uso libre no comercial. StatsBomb solo ha publicado los partidos del FC Barcelona de esa temporada (35 de 38), por eso la parte de la API se centra en el Barça y sus rivales.

## Autor

Rubén Martínez Gascón · Máster en Python Avanzado aplicado al Deporte (Sports Data Campus)
