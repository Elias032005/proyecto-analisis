# ¿Quién marca en LaLiga? Scraping, API y EDA

Proyecto de obtención y análisis de datos de LaLiga EA Sports (temporada 2026-27, jornadas 1 a 13). Combinamos dos fuentes:

- **Web scraping** de [laliga.com](https://www.laliga.com/estadisticas/laliga-easports/goleadores): tabla de goleadores.
- **API REST** de [football-data.org](https://www.football-data.org/): clasificación y partidos finalizados.

Con los datos de las dos fuentes hacemos un análisis exploratorio (EDA).

## Equipo

| Integrante | Parte del proyecto |
|---|---|
| **Elias** | Web scraping de laliga.com (`scraping.py`) y EDA de goleadores y partidos (`EDA_Elias .ipynb`) |
| **Andrés** | Obtención de datos con la API (`api.py`) y EDA de las tres tablas (`EDA_Andres.ipynb`) |
| **Alex** | EDA de cruce de datos entre las dos fuentes (`eda_Alex.py`) |

## Estructura del repositorio

```
proyecto-analisis/
├── scraping.py              # Scraping de goleadores en laliga.com
├── api.py                   # Clasificación y partidos desde football-data.org
├── eda_Alex.py              # EDA de cruce entre API y scraping
├── EDA_Elias .ipynb         # EDA de goleadores y partidos
├── EDA_Andres.ipynb         # EDA de partidos, clasificación y goleadores
├── datos/
│   ├── goleadores_laliga.csv     # 173 jugadores × 5 columnas (scraping)
│   ├── clasificacion_laliga.csv  # 20 equipos × 15 columnas (API)
│   └── partidos_laliga.csv       # 129 partidos × 39 columnas (API)
└── graficos/                # Gráficos generados por eda_Alex.py
```

## Datasets

| Fichero | Fuente | Una fila es… | Columnas principales |
|---|---|---|---|
| `goleadores_laliga.csv` | Scraping | Un jugador con al menos 1 gol | nombre, equipo, goles_a_favor, partidos_jugados, goles_por_partido |
| `clasificacion_laliga.csv` | API | Un equipo | position, points, won, draw, lost, goalsFor, goalsAgainst, team.tla |
| `partidos_laliga.csv` | API | Un partido finalizado | matchday, homeTeam.*, awayTeam.*, score.fullTime.*, score.halfTime.* |

## Instalación

```bash
pip install requests beautifulsoup4 pandas python-dotenv matplotlib seaborn
```

Para usar la API necesitas un token gratuito de football-data.org. Guárdalo en un archivo `.env` en la raíz del proyecto (ya está en `.gitignore`):

```
FOOTBALL_DATA_TOKEN=tu_token_aqui
```

## Uso

```bash
python scraping.py   # genera datos/goleadores_laliga.csv
python api.py        # genera datos/clasificacion_laliga.csv y datos/partidos_laliga.csv
python eda_Alex.py   # imprime el análisis de cruce y guarda los gráficos en graficos/
```

Los notebooks `EDA_Elias .ipynb` y `EDA_Andres.ipynb` se ejecutan en Jupyter o Google Colab con los CSV de la carpeta `datos/`.

## Cómo se obtienen los datos

**Scraping (`scraping.py`):** recorre la tabla de goleadores página a página con `requests` y `BeautifulSoup`. Localiza los datos con selectores CSS y se detiene cuando llega a jugadores con 0 goles, porque la lista va ordenada por goles. Espera 1 segundo entre peticiones para no saturar la web.

**API (`api.py`):** hace dos peticiones, una a `/competitions/PD/standings` y otra a `/competitions/PD/matches?status=FINISHED`. Después aplana el JSON con `pd.json_normalize`.

## Análisis

- **EDA de Elias:** calidad de los datos (nulos, duplicados, tipos), limpieza de partidos (de 39 a 15 columnas), estadística descriptiva, outliers con el método IQR, correlaciones, ventaja local y forma reciente de los equipos.
- **EDA de Andrés:** limpieza y homologación de las tres tablas, feature engineering (goles por parte), outliers, estandarización Z-score frente a Min-Max, mapa de calor de correlaciones e integración en un `df_maestro` por equipo.
- **EDA de cruce de Alex:**
  - Traduce las siglas de equipo entre fuentes (por ejemplo BAR → FCB).
  - Comprueba que la clasificación cuadra con los partidos.
  - Compara los goles de la API con la suma de goleadores.
  - Analiza la dependencia de cada equipo de su máximo goleador.

## Principales conclusiones

- Las dos fuentes son coherentes:
  - La clasificación cuadra con los 129 partidos en los 20 equipos.
  - La API registra 371 goles y la suma de goleadores da 358. La diferencia de 13 se atribuye a goles en propia puerta.
- **El gol está concentrado:** 106 de los 173 goleadores (61 %) solo han marcado un gol.
- **Jugar en casa pesa:** el local gana el 44,2 % de los partidos, el visitante el 30,2 % y hay empate en el 25,6 %. Se marcan 2,88 goles por partido de media.
- **Marcar goles explica la tabla:** la correlación entre goles a favor y puntos es de 0,88.
- **Gana quien reparte el gol:** la correlación entre los puntos y el número de goleadores distintos es de 0,74.
- **Más goles tras el descanso:** 209 en las segundas partes frente a 162 en las primeras.

## Limitaciones

- Solo cubre 13 jornadas de una temporada en curso, y falta un partido aplazado (Athletic–Rayo, jornada 8).
- Los goles en propia puerta se deducen de la diferencia entre fuentes; no se han comprobado partido a partido.
- El scraping depende de las clases CSS de laliga.com, que pueden cambiar.
