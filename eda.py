"""EDA comparando las dos fuentes: API football-data.org (clasificación + partidos) y scraping de laliga.com (goleadores)."""
import matplotlib
matplotlib.use("Agg")  # solo guarda imágenes, no abre ventanas
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path

carpeta_proyecto = Path(__file__).parent
carpeta_datos = carpeta_proyecto / "datos"
carpeta_graficos = carpeta_proyecto / "graficos"
carpeta_graficos.mkdir(exist_ok=True)

clasificacion = pd.read_csv(carpeta_datos / "clasificacion_laliga.csv", encoding="utf-8")
partidos = pd.read_csv(carpeta_datos / "partidos_laliga.csv", encoding="utf-8")
goleadores = pd.read_csv(carpeta_datos / "goleadores_laliga.csv", encoding="utf-8-sig")


def titulo(texto):
    print(f"\n{'=' * 70}\n{texto}\n{'=' * 70}")


# ---------------------------------------------------------------- 1. Calidad
titulo("1. CALIDAD DE LOS DATOS")
for nombre, df in [("clasificacion (API)", clasificacion), ("partidos (API)", partidos), ("goleadores (scraping)", goleadores)]:
    nulos = df.isna().sum()
    print(f"\n{nombre}: {df.shape[0]} filas x {df.shape[1]} columnas, {df.duplicated().sum()} duplicadas")
    print("  Columnas con nulos:", nulos[nulos > 0].to_dict() or "ninguna")

# ------------------------------------------------- 2. Unir las dos fuentes
titulo("2. ABREVIATURAS DE EQUIPO: laliga.com vs API")
siglas_api = set(clasificacion["team.tla"])
siglas_web = set(goleadores["equipo"])
print("Solo en laliga.com:", sorted(siglas_web - siglas_api))
print("Solo en la API:    ", sorted(siglas_api - siglas_web))

# laliga.com -> API (el resto de siglas coinciden)
web_a_api = {"ATM": "ATL", "BAR": "FCB", "MGA": "MAL", "RAC": "SAN"}
goleadores["tla"] = goleadores["equipo"].replace(web_a_api)
assert set(goleadores["tla"]) == siglas_api, "Hay siglas sin traducir"

# ------------------------- 3. Coherencia interna de la API: partidos vs tabla
titulo("3. ¿LA CLASIFICACIÓN CUADRA CON LOS PARTIDOS? (API vs API)")
local = partidos.rename(columns={"homeTeam.tla": "tla", "score.fullTime.home": "gf", "score.fullTime.away": "gc"})
visitante = partidos.rename(columns={"awayTeam.tla": "tla", "score.fullTime.away": "gf", "score.fullTime.home": "gc"})
por_equipo = pd.concat([local[["tla", "gf", "gc"]], visitante[["tla", "gf", "gc"]]])
por_equipo["puntos"] = (por_equipo["gf"] > por_equipo["gc"]) * 3 + (por_equipo["gf"] == por_equipo["gc"])
recalculada = por_equipo.groupby("tla").agg(pj=("gf", "size"), gf=("gf", "sum"), gc=("gc", "sum"), puntos=("puntos", "sum"))

tabla = clasificacion.set_index("team.tla")[["playedGames", "goalsFor", "goalsAgainst", "points"]]
tabla.columns = ["pj", "gf", "gc", "puntos"]
diferencias = (tabla - recalculada.loc[tabla.index]).abs().sum(axis=1)
print(f"Equipos con alguna diferencia: {(diferencias > 0).sum()} de {len(tabla)}")
if (diferencias > 0).any():
    print(pd.concat({"tabla": tabla, "partidos": recalculada}, axis=1).loc[diferencias > 0])

# ------------------------- 4. Comparación entre fuentes: goles por equipo
titulo("4. GOLES POR EQUIPO: API vs SUMA DE GOLEADORES (laliga.com)")
comparacion = clasificacion.set_index("team.tla")[["team.shortName", "position", "points", "goalsFor"]].copy()
comparacion["goles_goleadores"] = goleadores.groupby("tla")["goles_a_favor"].sum()
comparacion["diferencia"] = comparacion["goalsFor"] - comparacion["goles_goleadores"]
comparacion = comparacion.sort_values("position")
print(comparacion.to_string())
print(f"\nGoles totales API: {comparacion['goalsFor'].sum()} | suma de goleadores: {comparacion['goles_goleadores'].sum()}")
print("La diferencia son goles que laliga.com no asigna a un jugador del equipo (lo más probable: goles en propia puerta del rival).")
print(f"Equipos con MÁS goles de jugadores que goles en la API: {(comparacion['diferencia'] < 0).sum()}")

# ---------------------------------------------- 5. Los goleadores (scraping)
titulo("5. GOLEADORES (laliga.com)")
print(goleadores[["goles_a_favor", "partidos_jugados", "goles_por_partido"]].describe().round(2).to_string())
print("\nTop 10:")
print(goleadores.nlargest(10, "goles_a_favor")[["nombre", "equipo", "goles_a_favor", "partidos_jugados", "goles_por_partido"]].to_string(index=False))
print(f"\nJugadores con 1 solo gol: {(goleadores['goles_a_favor'] == 1).sum()} de {len(goleadores)}")

# Dependencia del máximo goleador: % de los goles del equipo (API) que marca su pichichi
pichichi = goleadores.sort_values("goles_a_favor", ascending=False).drop_duplicates("tla").set_index("tla")
comparacion["pichichi"] = pichichi["nombre"]
comparacion["goles_pichichi"] = pichichi["goles_a_favor"]
comparacion["pct_pichichi"] = (comparacion["goles_pichichi"] / comparacion["goalsFor"] * 100).round(1)
comparacion["n_goleadores"] = goleadores.groupby("tla").size()
print("\nDependencia del máximo goleador (% de los goles del equipo según la API):")
print(comparacion.sort_values("pct_pichichi", ascending=False)[["team.shortName", "pichichi", "goles_pichichi", "goalsFor", "pct_pichichi", "n_goleadores"]].to_string())
print(f"\nCorrelación puntos ~ nº de goleadores distintos: {comparacion['points'].corr(comparacion['n_goleadores']):.2f}")
print(f"Correlación puntos ~ % del pichichi:            {comparacion['points'].corr(comparacion['pct_pichichi']):.2f}")

# ---------------------------------------------------------- 6. Los partidos
titulo("6. PARTIDOS (API)")
resultado = partidos["score.winner"].value_counts(normalize=True).mul(100).round(1)
print("Resultado (%):", resultado.to_dict())
partidos["goles"] = partidos["score.fullTime.home"] + partidos["score.fullTime.away"]
print(f"Goles por partido: media {partidos['goles'].mean():.2f}, local {partidos['score.fullTime.home'].mean():.2f}, visitante {partidos['score.fullTime.away'].mean():.2f}")
print("Partidos por jornada:", partidos["matchday"].value_counts().sort_index().to_dict())

# ---------------------------------------------------------------- Gráficos
orden = comparacion.sort_values("goalsFor")

fig, ax = plt.subplots(figsize=(9, 7))
ax.barh(orden["team.shortName"], orden["goalsFor"], color="#9db4d6", label="Goles del equipo (API)")
ax.barh(orden["team.shortName"], orden["goles_goleadores"], color="#2f5d9e", height=0.45, label="Suma de goleadores (laliga.com)")
ax.set_xlabel("Goles")
ax.set_title("Goles por equipo según cada fuente")
ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(carpeta_graficos / "01_goles_api_vs_goleadores.png", dpi=120)

fig, ax = plt.subplots(figsize=(9, 6))
ax.scatter(comparacion["goalsFor"], comparacion["points"], s=comparacion["pct_pichichi"] * 6, alpha=0.6, color="#2f5d9e")
for _, fila in comparacion.iterrows():
    ax.annotate(fila["team.shortName"], (fila["goalsFor"], fila["points"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.set_xlabel("Goles a favor (API)")
ax.set_ylabel("Puntos (API)")
ax.set_title("Goles vs puntos (tamaño = % de goles del máximo goleador)")
fig.tight_layout()
fig.savefig(carpeta_graficos / "02_goles_vs_puntos.png", dpi=120)

fig, ax = plt.subplots(figsize=(9, 6))
dependencia = comparacion.sort_values("pct_pichichi")
ax.barh(dependencia["team.shortName"] + " – " + dependencia["pichichi"], dependencia["pct_pichichi"], color="#2f5d9e")
ax.set_xlabel("% de los goles del equipo")
ax.set_title("Dependencia del máximo goleador")
fig.tight_layout()
fig.savefig(carpeta_graficos / "03_dependencia_pichichi.png", dpi=120)

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
goleadores["goles_a_favor"].value_counts().sort_index().plot.bar(ax=axes[0], color="#2f5d9e")
axes[0].set_title("Goleadores según nº de goles (laliga.com)")
axes[0].set_xlabel("Goles")
axes[0].set_ylabel("Jugadores")
partidos["goles"].value_counts().sort_index().plot.bar(ax=axes[1], color="#9db4d6")
axes[1].set_title("Partidos según goles totales (API)")
axes[1].set_xlabel("Goles en el partido")
axes[1].set_ylabel("Partidos")
fig.tight_layout()
fig.savefig(carpeta_graficos / "04_distribuciones.png", dpi=120)

print(f"\nGráficos guardados en {carpeta_graficos}")
