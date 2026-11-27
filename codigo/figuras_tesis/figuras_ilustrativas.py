"""
figuras_ilustrativas.py
=======================
Genera, a partir de los datos ya guardados, las figuras que ilustran en el
cuerpo de la tesis los resultados de los Capítulos 8 y 9. No corre ningún
experimento: lee los CSV y la base de Optuna de cada carpeta de resultados.

Figuras:
  fig_hiperparametros_E1.png        estudio de sintonización original (20 pruebas)
  fig_bordes_estrategias.png        cobertura con borde reflectivo y bloqueante
  fig_ruido_retardo.png             robustez ante ruido y retardo de la pose
  fig_generalizacion_agentes.png    de 2 a 10 agentes
  fig_capas.png                     aporte de cada capa de protección
  fig_evaluacion_fisica_*.png       trayectorias medidas y pareo con la simulación
  fig_obstaculos_moviles_sim.png    costo e intervención con obstáculos móviles
  fig_episodio_instantanea.png      instantánea de un episodio de la política de referencia
  fig_perfil_radial.png             cobertura según la distancia a la pared más cercana

Mismo estilo que regenerar_figuras_tesis.py: cobertura en porcentaje, punto
decimal, sin títulos de trabajo y tamaño igual al impreso.

Salida: figuras_tesis/*.png en la raíz del repositorio.
Requiere descomprimir antes los datos de datos_crudos/ dentro de codigo/.
"""
from __future__ import annotations

import csv
import importlib.util
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]  # carpeta codigo/ del repositorio
WEBOTS = RAIZ / "primerafase_webots"
EXP = WEBOTS / "experimentos"
SALIDA = Path(__file__).resolve().parents[2] / "figuras_tesis"
SALIDA.mkdir(exist_ok=True)

SERIE_A, SERIE_B, SERIE_C, GRIS = "#2A78D6", "#EB6834", "#1BAF7A", "#6B6B6B"
ANCHO_TEXTO = 6.0  # pulgadas
DPI = 300

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5, "legend.fontsize": 8, "axes.spines.top": False,
    "axes.spines.right": False, "axes.formatter.use_locale": False,
})


def tam(fraccion_texto: float, razon: float):
    """Tamaño de figura igual al impreso: ancho = fracción del texto."""
    ancho = fraccion_texto * ANCHO_TEXTO
    return (ancho, ancho / razon)


def guardar(fig, nombre: str) -> None:
    fig.savefig(SALIDA / nombre, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print("figura →", SALIDA / nombre)


def leer_csv(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def ic95_t(x: np.ndarray) -> float:
    """Semiancho del intervalo de confianza del 95 % de la media (t de Student)."""
    return float(stats.t.ppf(0.975, len(x) - 1) * np.std(x, ddof=1) / np.sqrt(len(x)))


def comprobar(nombre: str, obtenido: float, esperado: float, tol: float) -> None:
    """Detiene el script si una cifra no coincide con la esperada."""
    if abs(obtenido - esperado) > tol:
        raise SystemExit(f"PARAR: {nombre} = {obtenido:.4f}, se esperaba {esperado}")
    print(f"  ok {nombre}: {obtenido:.4f} (esperado {esperado})")


# ---------------------------------------------------------------------------
# 1. fig_hiperparametros_E1.png (estudio de Optuna tesis_v1, 20 pruebas)
# ---------------------------------------------------------------------------
def figura_hiperparametros() -> None:
    base = RAIZ / "fase_preliminar2" / "optuna_studies" / "tesis_v1.db"
    con = sqlite3.connect(base)
    pruebas = con.execute(
        "select t.trial_id, t.number, t.state, v.value from trials t "
        "join trial_values v on v.trial_id = t.trial_id order by t.number").fetchall()
    parametros = defaultdict(dict)
    for trial_id, nombre, valor in con.execute(
            "select trial_id, param_name, param_value from trial_params"):
        parametros[trial_id][nombre] = valor
    con.close()
    assert len(pruebas) == 20, len(pruebas)
    recompensa = np.array([p[3] for p in pruebas])
    completa = np.array([p[2] == "COMPLETE" for p in pruebas])

    # La correlación de Spearman se calcula sobre las 10 pruebas completadas.
    # Con rangos promedio en los empates, que es la definición habitual, da
    # -0.76, 0.45, 0.30 y 0.28. Los dos hiperparámetros enteros tienen empates.
    paneles = (
        ("lambda_cbf", r"Peso de penalización $\lambda_{\mathrm{cbf}}$", -0.76),
        ("n_epochs", "Épocas por actualización", 0.45),
        ("n_steps_exp", "Exponente del horizonte de recolección", 0.30),
        ("lambda_entropy", r"Peso $\lambda_{\mathrm{ent}}$", 0.28),
    )
    fig, ejes = plt.subplots(2, 2, figsize=tam(1.0, 1.35), sharey=True)
    for eje, (clave, rotulo, rho_esperada) in zip(ejes.ravel(), paneles):
        x = np.array([parametros[p[0]][clave] for p in pruebas])
        rho = stats.spearmanr(x[completa], recompensa[completa]).statistic
        comprobar(f"rho de {clave} (pruebas completadas)", rho, rho_esperada, 0.006)
        eje.scatter(x[completa], recompensa[completa], s=22, color=SERIE_A,
                    edgecolor="white", linewidth=0.5, zorder=3, label="prueba completada")
        eje.scatter(x[~completa], recompensa[~completa], s=22, color=SERIE_B, marker="s",
                    edgecolor="white", linewidth=0.5, zorder=3,
                    label="prueba descartada por poda")
        eje.set_xlabel(rotulo)
        if clave in ("n_epochs", "n_steps_exp"):
            eje.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        eje.grid(alpha=0.3, linewidth=0.5)
    for eje in ejes[:, 0]:
        eje.set_ylabel("Recompensa media\nde evaluación")
    manijas, rotulos = ejes[0, 0].get_legend_handles_labels()
    fig.legend(manijas, rotulos, loc="lower center", ncol=2, frameon=False,
               bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    guardar(fig, "fig_hiperparametros_E1.png")


# ---------------------------------------------------------------------------
# 2. fig_bordes_estrategias.png (Exp E, 100 semillas, dos condiciones de borde)
# ---------------------------------------------------------------------------
def figura_bordes() -> None:
    filas = leer_csv(EXP / "expD_lineas_base" / "resultados" / "experimento_E_completo.csv")
    estrategias = (("madrl", "MADRL\n(CTDE)", 68.13, 45.16),
                   ("piramidal", "Voronoi\n+ PSO", 26.44, 26.44),
                   ("heuristica", "Vecino más\ncercano", 25.43, 25.46),
                   ("aleatoria", "Política\naleatoria", 13.94, 13.93))
    fig, eje = plt.subplots(figsize=tam(0.8, 1.7))
    for i, (clave, _rotulo, ref_reflexion, ref_bloqueante) in enumerate(estrategias):
        for j, (condicion, color, esperado) in enumerate(
                (("reflexion", SERIE_A, ref_reflexion), ("bloqueante", SERIE_B, ref_bloqueante))):
            cobertura = 100 * np.array([float(f["cobertura_aoi_final"]) for f in filas
                                        if f["estrategia"] == clave and f["condicion"] == condicion])
            assert len(cobertura) == 100, (clave, condicion, len(cobertura))
            comprobar(f"cobertura {clave}/{condicion}", cobertura.mean(), esperado, 0.006)
            caja = eje.boxplot(cobertura, positions=[i + (j - 0.5) * 0.36], widths=0.3,
                               patch_artist=True, flierprops=dict(markersize=2.5),
                               medianprops=dict(color="black", linewidth=1))
            caja["boxes"][0].set(facecolor=color, alpha=0.85, linewidth=0.8)
    eje.set_xticks(range(len(estrategias)))
    eje.set_xticklabels([e[1] for e in estrategias])
    eje.set_xlim(-0.6, len(estrategias) - 0.4)
    eje.set_ylabel("Cobertura AoI final [%]")
    eje.set_ylim(0, 80)
    eje.grid(alpha=0.3, axis="y", linewidth=0.5)
    eje.legend([plt.Rectangle((0, 0), 1, 1, facecolor=SERIE_A, alpha=0.85),
                plt.Rectangle((0, 0), 1, 1, facecolor=SERIE_B, alpha=0.85)],
               ["reflexión elástica", "borde bloqueante"], frameon=False, loc="upper right")
    guardar(fig, "fig_bordes_estrategias.png")


# ---------------------------------------------------------------------------
# 3. fig_ruido_retardo.png (barrido de ruido y retardo, 12 configuraciones × 18 semillas)
# ---------------------------------------------------------------------------
def figura_ruido_retardo() -> None:
    filas = leer_csv(WEBOTS / "controllers" / "coordinador_enjambre" / "resultados"
                     / "expH_barrido_5agentes.csv")
    assert len(filas) == 216, len(filas)
    ruidos, retardos = (0.0, 5.0, 10.0, 20.0), (0, 1, 3)
    estilos = {0: (SERIE_A, "o", "sin retardo"), 1: (SERIE_B, "s", "retardo de 100 ms"),
               3: (SERIE_C, "^", "retardo de 300 ms")}
    grupo = defaultdict(list)
    for f in filas:
        grupo[(float(f["sigma_pos_mm"]), int(f["retardo_extra"]))].append(f)
    assert all(len(grupo[(r, d)]) == 18 for r in ruidos for d in retardos)
    # Ningún atascamiento ni colisión en todo el barrido, como dice la tesis.
    assert sum(int(f["agentes_atascados"]) for f in filas) == 0
    assert sum(int(f["colisiones_015"]) for f in filas) == 0

    def distancia_minima(celda: list[dict]) -> float:
        return min(float(f[f"dist_min_pared_a{a}"]) for f in celda for a in range(5))

    comprobar("distancia mínima sin ruido ni retardo", distancia_minima(grupo[(0.0, 0)]), 0.149, 0.0006)
    comprobar("distancia mínima en el peor caso",
              min(distancia_minima(grupo[(r, d)]) for r in ruidos for d in retardos), 0.084, 0.0006)

    fig, (eje_cob, eje_dist) = plt.subplots(1, 2, figsize=tam(1.0, 2.35))
    posiciones = np.arange(len(ruidos))
    for k, d in enumerate(retardos):
        color, marcador, rotulo = estilos[d]
        cobertura = [100 * np.array([float(f["cobertura_aoi_final"]) for f in grupo[(r, d)]])
                     for r in ruidos]
        desplazamiento = (k - 1) * 0.08
        eje_cob.errorbar(posiciones + desplazamiento, [c.mean() for c in cobertura],
                         yerr=[ic95_t(c) for c in cobertura], color=color, marker=marcador,
                         markersize=4, linewidth=1.2, capsize=2.5, label=rotulo)
        eje_dist.plot(posiciones + desplazamiento,
                      [distancia_minima(grupo[(r, d)]) for r in ruidos], color=color,
                      marker=marcador, markersize=4, linewidth=1.2, label=rotulo)
    eje_dist.axhline(0.075, color=GRIS, linestyle="--", linewidth=1)
    eje_dist.text(-0.2, 0.070, "radio del chasis, 0.075 m", ha="left", va="top",
                  fontsize=7.5, color=GRIS)
    for eje in (eje_cob, eje_dist):
        eje.set_xticks(posiciones)
        eje.set_xticklabels([f"{r:g}" for r in ruidos])
        eje.set_xlabel("Ruido de posición [mm]")
        eje.grid(alpha=0.3, linewidth=0.5)
    eje_cob.set_ylabel("Cobertura AoI final [%]")
    eje_cob.set_ylim(35, 75)
    eje_dist.set_ylabel("Distancia mínima al límite [m]")
    eje_dist.set_ylim(0, 0.2)
    manijas, rotulos = eje_cob.get_legend_handles_labels()
    fig.legend(manijas, rotulos, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    guardar(fig, "fig_ruido_retardo.png")


# ---------------------------------------------------------------------------
# 4. fig_generalizacion_agentes.png (Exp I, 2 a 10 agentes, 100 semillas)
# ---------------------------------------------------------------------------
def figura_generalizacion() -> None:
    filas = leer_csv(EXP / "expI_escalabilidad" / "resultados" / "experimento_I_completo.csv")
    tamanos = (2, 3, 5, 7, 10)
    condiciones = (("reflexion", SERIE_A, "o", "reflexión elástica"),
                   ("bloqueante", SERIE_B, "s", "borde bloqueante"))
    grupo = defaultdict(list)
    for f in filas:
        grupo[(int(f["n"]), f["condicion"])].append(f)
    assert all(len(grupo[(n, c[0])]) == 100 for n in tamanos for c in condiciones)

    def columna(n: int, condicion: str, nombre: str) -> np.ndarray:
        return np.array([float(f[nombre]) for f in grupo[(n, condicion)]])

    comprobar("colisiones con 5 agentes", columna(5, "reflexion", "colisiones_015").mean(), 0.21, 0.006)
    comprobar("colisiones con 10 agentes", columna(10, "reflexion", "colisiones_015").mean(), 2.70, 0.006)

    fig, (eje_total, eje_agente, eje_col) = plt.subplots(1, 3, figsize=tam(1.0, 2.9))
    for condicion, color, marcador, rotulo in condiciones:
        total = [100 * columna(n, condicion, "cobertura_aoi_final") for n in tamanos]
        colisiones = [columna(n, condicion, "colisiones_015") for n in tamanos]
        argumentos = dict(color=color, marker=marcador, markersize=3.5, linewidth=1.2, capsize=2)
        eje_total.errorbar(tamanos, [t.mean() for t in total], yerr=[ic95_t(t) for t in total],
                           label=rotulo, **argumentos)
        eje_agente.errorbar(tamanos, [t.mean() / n for t, n in zip(total, tamanos)],
                            yerr=[ic95_t(t) / n for t, n in zip(total, tamanos)], **argumentos)
        eje_col.errorbar(tamanos, [c.mean() for c in colisiones],
                         yerr=[ic95_t(c) for c in colisiones], **argumentos)
    eje_total.set_ylabel("Cobertura AoI final [%]")
    eje_agente.set_ylabel("Cobertura por agente [%]")
    eje_col.set_ylabel("Pares en colisión por episodio")
    for eje in (eje_total, eje_agente, eje_col):
        eje.set_xticks(tamanos)
        eje.set_xlabel("Número de agentes")
        eje.set_ylim(bottom=0)
        eje.grid(alpha=0.3, linewidth=0.5)
    manijas, rotulos = eje_total.get_legend_handles_labels()
    fig.legend(manijas, rotulos, loc="lower center", ncol=2, frameon=False,
               bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    guardar(fig, "fig_generalizacion_agentes.png")


# ---------------------------------------------------------------------------
# 5. fig_capas.png (factorial de capas, entorno de entrenamiento, 18 semillas)
# ---------------------------------------------------------------------------
def figura_capas() -> None:
    filas = leer_csv(EXP / "tesis_v2_sanidad" / "resultados" / "verificacion_cbf_python.csv")
    configuraciones = (("a_sin_cbf_sin_esc", "Política\nsola", 44.26, 0.278),
                       ("b_con_cbf_sin_esc", "Con\nfiltro", 29.85, 0.000),
                       ("c_sin_cbf_con_esc", "Con recu-\nperación", 44.77, 0.278),
                       ("d_con_cbf_con_esc", "Con las\ndos capas", 57.80, 0.000))
    colores = (GRIS, SERIE_B, SERIE_C, SERIE_A)
    fig, (eje_cob, eje_col) = plt.subplots(1, 2, figsize=tam(1.0, 2.2),
                                           gridspec_kw=dict(width_ratios=(1.25, 1)))
    generador = np.random.default_rng(0)  # solo para separar los puntos en horizontal
    for i, ((clave, _rotulo, ref_cob, ref_col), color) in enumerate(zip(configuraciones, colores)):
        celda = [f for f in filas if f["condicion"] == clave]
        assert len(celda) == 18, (clave, len(celda))
        cobertura = 100 * np.array([float(f["cobertura_aoi_final"]) for f in celda])
        colisiones = np.array([float(f["colisiones_015"]) for f in celda])
        comprobar(f"cobertura {clave}", cobertura.mean(), ref_cob, 0.006)
        comprobar(f"colisiones {clave}", colisiones.mean(), ref_col, 0.0006)
        eje_cob.bar(i, cobertura.mean(), width=0.62, color=color, alpha=0.85)
        eje_cob.scatter(i + generador.uniform(-0.2, 0.2, len(cobertura)), cobertura, s=7,
                        color="black", alpha=0.55, linewidth=0, zorder=3)
        eje_col.bar(i, colisiones.mean(), width=0.62, color=color, alpha=0.85)
        eje_col.text(i, colisiones.mean() + 0.008, f"{colisiones.mean():.3f}", ha="center",
                     va="bottom", fontsize=8)
    for eje in (eje_cob, eje_col):
        eje.set_xticks(range(4))
        eje.grid(alpha=0.3, axis="y", linewidth=0.5)
    eje_cob.set_xticklabels([c[1] for c in configuraciones], fontsize=8)
    eje_col.set_xticklabels([c[1] for c in configuraciones], fontsize=7)
    eje_cob.set_ylabel("Cobertura AoI final [%]")
    eje_cob.set_ylim(0, 75)
    eje_col.set_ylabel("Colisiones por episodio")
    eje_col.set_ylim(0, 0.35)
    fig.tight_layout()
    guardar(fig, "fig_capas.png")


# ---------------------------------------------------------------------------
# 6. fig_evaluacion_fisica.png (evaluación en la plataforma, 50 episodios válidos)
# ---------------------------------------------------------------------------
def figura_evaluacion_fisica() -> None:
    carpeta = RAIZ / "REPORTE_2026-09-30_datos"
    spec = importlib.util.spec_from_file_location("pareo", carpeta / "scripts" / "pareo_final_0930.py")
    pareo = importlib.util.module_from_spec(spec)
    argumentos = sys.argv
    sys.argv = [argumentos[0]]  # el módulo lee sys.argv[1] como carpeta de datos
    spec.loader.exec_module(pareo)
    sys.argv = argumentos
    pares = pareo.cargar(pareo.S30)  # el pareo fijado de antemano, sin cambios
    assert len(pares) == 50, len(pares)
    plataforma = 100 * np.array([p["hw"] for p in pares])
    simulacion = 100 * np.array([p["sim"] for p in pares])
    comprobar("diferencia media por pares [pp]", (plataforma - simulacion).mean(), 0.77, 0.006)

    # Episodio representativo: el de cobertura más cercana a la mediana de los 50.
    elegido = pares[int(np.argmin(np.abs(plataforma - np.median(plataforma))))]
    sufijo = {"30-09a": "", "30-09b": "_02", "30-09c": "_03", "30-09d": "_04", "30-09e": "_05"}[elegido["sesion"]]
    decisiones = leer_csv(carpeta / "csv" / f"20260930_sesion-evaluacion_etapa7_decisiones{sufijo}.csv")
    trayectoria = defaultdict(list)
    for f in decisiones:
        if int(f["episodio"]) == elegido["ep"]:
            trayectoria[int(f["agente"])].append((int(f["paso"]), float(f["pose_env_x"]), float(f["pose_env_y"])))
    assert len(trayectoria) == 5, len(trayectoria)
    print(f"  episodio representativo: sesión {elegido['sesion']}, episodio {elegido['ep']}, "
          f"cobertura {100 * elegido['hw']:.2f} %, simulación {100 * elegido['sim']:.2f} %, "
          f"decisiones por agente {[len(v) for v in trayectoria.values()]}")

    colores = (SERIE_A, SERIE_B, SERIE_C, "#8E6BBF", GRIS)
    fig, eje_tray = plt.subplots(figsize=tam(0.47, 1.0))
    for agente, color in zip(sorted(trayectoria), colores):
        puntos = np.array(sorted(trayectoria[agente]))
        eje_tray.plot(puntos[:, 1], puntos[:, 2], color=color, linewidth=0.9, alpha=0.9)
        eje_tray.plot(puntos[0, 1], puntos[0, 2], marker="o", markersize=4.5, color=color,
                      markeredgecolor="white", markeredgewidth=0.6)
    eje_tray.plot([0, 3, 3, 0, 0], [0, 0, 3, 3, 0], color="black", linewidth=0.8, linestyle="--")
    eje_tray.set_xlim(-0.15, 3.15)
    eje_tray.set_ylim(-0.15, 3.15)
    eje_tray.set_aspect("equal")
    eje_tray.set_xticks((0, 1, 2, 3))
    eje_tray.set_yticks((0, 1, 2, 3))
    eje_tray.set_xlabel("$x$ [m]")
    eje_tray.set_ylabel("$y$ [m]")
    guardar(fig, "fig_evaluacion_fisica_trayectorias.png")

    fig, eje_par = plt.subplots(figsize=tam(0.47, 1.0))
    limites = (min(plataforma.min(), simulacion.min()) - 2, max(plataforma.max(), simulacion.max()) + 2)
    eje_par.plot(limites, limites, color=GRIS, linestyle="--", linewidth=1)
    eje_par.scatter(simulacion, plataforma, s=16, color=SERIE_A, edgecolor="white", linewidth=0.4, zorder=3)
    eje_par.set_xlim(limites)
    eje_par.set_ylim(limites)
    eje_par.set_xticks(range(25, 45, 5))
    eje_par.set_yticks(range(25, 45, 5))
    eje_par.set_aspect("equal")
    eje_par.set_xlabel("Cobertura AoI en simulación [%]")
    eje_par.set_ylabel("Cobertura AoI en la plataforma [%]")
    eje_par.grid(alpha=0.3, linewidth=0.5)
    guardar(fig, "fig_evaluacion_fisica_pareo.png")


# ---------------------------------------------------------------------------
# 7. fig_obstaculos_moviles_sim.png (Exp R, réplica prerregistrada, tres niveles)
# ---------------------------------------------------------------------------
def figura_obstaculos_moviles() -> None:
    filas = leer_csv(EXP / "expR_replica_obstaculos_moviles" / "resultados" / "experimento_R_completo.csv")
    datos = defaultdict(dict)
    for f in filas:
        datos[f["condicion"]][int(f["seed_ep"])] = f
    niveles = ("S1", "S2", "S3")
    semillas = sorted(datos["S1_din"])
    assert all(sorted(datos[f"{k}_{t}"]) == semillas for k in niveles for t in ("din", "ctrl"))

    def columna(celda: str, nombre: str) -> np.ndarray:
        return np.array([float(datos[celda][s][nombre]) for s in semillas])

    fig, (eje_costo, eje_int) = plt.subplots(1, 2, figsize=tam(1.0, 2.35))
    for i, (k, esperado) in enumerate(zip(niveles, (3.3, 4.6, 0.9))):
        d = 100 * (columna(f"{k}_din", "cobertura_accesible") - columna(f"{k}_ctrl", "cobertura_accesible"))
        media, ee = d.mean(), d.std(ddof=1) / np.sqrt(len(d))
        comprobar(f"costo del nivel {i + 1} [pp]", media, esperado, 0.051)
        eje_costo.errorbar([i], [media], yerr=[1.96 * ee], fmt="o", color=SERIE_A, markersize=5,
                           capsize=3, linewidth=1.2)
        for j, (tipo, color) in enumerate((("ctrl", GRIS), ("din", SERIE_B))):
            eje_int.bar(i + (j - 0.5) * 0.36, columna(f"{k}_{tipo}", "cbf_frac_interv").mean(),
                        width=0.32, color=color, alpha=0.85)
    eje_costo.axhline(0.0, color=GRIS, linewidth=0.8)
    eje_costo.set_ylabel("Diferencia de cobertura AoI [pp]")
    eje_costo.set_ylim(-1, 6.5)
    umbral = eje_int.axhline(0.5, color="black", linestyle="--", linewidth=1)
    eje_int.set_ylabel("Fracción de decisiones\ncon intervención del filtro")
    eje_int.set_ylim(0, 0.8)
    eje_int.legend([plt.Rectangle((0, 0), 1, 1, facecolor=GRIS, alpha=0.85),
                    plt.Rectangle((0, 0), 1, 1, facecolor=SERIE_B, alpha=0.85), umbral],
                   ["sin obstáculos", "obstáculos en movimiento", "umbral de 0.5"],
                   frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.14), ncol=2,
                   fontsize=7.5)
    for eje in (eje_costo, eje_int):
        eje.set_xticks(range(3))
        eje.set_xticklabels(["Nivel 1", "Nivel 2", "Nivel 3"])
        eje.set_xlim(-0.6, 2.6)
        eje.grid(alpha=0.3, axis="y", linewidth=0.5)
    fig.tight_layout()
    guardar(fig, "fig_obstaculos_moviles_sim.png")


# ---------------------------------------------------------------------------
# 8. fig_episodio_instantanea.png (episodio representativo de la política de referencia)
# ---------------------------------------------------------------------------
def figura_instantanea() -> None:
    """Quita la franja del título de trabajo de la instantánea que guardó la
    evaluación de la política de referencia; el resto de la imagen no cambia."""
    from PIL import Image
    origen = (RAIZ / "fase_preliminar2" / "modelos" / "tesis_v1" / "RESULTADO_PRIMERO"
              / "figuras" / "fig_trayectoria_episodio.png")
    imagen = Image.open(origen).convert("RGB")
    ancho, alto = imagen.size
    assert (ancho, alto) == (850, 800), (ancho, alto)
    # El título ocupa las filas 32 a 53, entre el eje y (columna 66) y la barra de color.
    imagen.paste((255, 255, 255), (66, 0, 745, 54))
    recorte = imagen.crop((0, 42, ancho, alto - 40))
    recorte.save(SALIDA / "fig_episodio_instantanea.png", dpi=(DPI, DPI))
    print("figura →", SALIDA / "fig_episodio_instantanea.png")


# ---------------------------------------------------------------------------
# 9. fig_perfil_radial.png (mapa espacial, 4 estrategias × 100 semillas)
# ---------------------------------------------------------------------------
def figura_perfil_radial() -> None:
    filas = leer_csv(EXP / "expK_mapa_espacial" / "resultados" / "expK_perfil_radial.csv")
    assert len(filas) == 32, len(filas)
    # Mismos colores por estrategia que fig_resultados_CUATRO.png.
    estrategias = (("madrl", "MADRL (CTDE)", SERIE_A, "o"),
                   ("piramidal", "Voronoi + PSO", SERIE_C, "s"),
                   ("heuristica", "Vecino más cercano", GRIS, "^"),
                   ("aleatoria", "Política aleatoria", SERIE_B, "D"))
    perfil = {}
    for clave, *_ in estrategias:
        banda = sorted((f for f in filas if f["estrategia"] == clave), key=lambda f: int(f["banda"]))
        assert len(banda) == 8, (clave, len(banda))
        perfil[clave] = {
            "centro": np.array([float(f["centro_m"]) for f in banda]),
            "media": 100 * np.array([float(f["cobertura_media"]) for f in banda]),
            "bajo": 100 * np.array([float(f["ic95_lo"]) for f in banda]),
            "alto": 100 * np.array([float(f["ic95_hi"]) for f in banda]),
        }
    # Las dos bandas más centrales, donde la tesis dice que ambas arquitecturas coinciden.
    comprobar("MADRL, banda 7", perfil["madrl"]["media"][6], 61.4, 0.05)
    comprobar("Voronoi, banda 7", perfil["piramidal"]["media"][6], 61.3, 0.05)
    comprobar("MADRL, banda 8", perfil["madrl"]["media"][7], 61.8, 0.05)
    comprobar("Voronoi, banda 8", perfil["piramidal"]["media"][7], 61.8, 0.05)

    fig, eje = plt.subplots(figsize=tam(0.8, 1.6))
    for clave, rotulo, color, marcador in estrategias:
        p = perfil[clave]
        eje.fill_between(p["centro"], p["bajo"], p["alto"], color=color, alpha=0.18, linewidth=0)
        eje.plot(p["centro"], p["media"], color=color, marker=marcador, markersize=4,
                 linewidth=1.3, label=rotulo)
    eje.axvline(0.30, color=GRIS, linestyle=":", linewidth=1)
    eje.text(0.32, 3, "banda perimetral, 0.30 m", ha="left", va="bottom", fontsize=7.5, color=GRIS)
    eje.set_xlabel("Distancia a la pared más cercana [m]")
    eje.set_ylabel("Cobertura AoI final [%]")
    eje.set_xlim(0, 1.5)
    eje.set_ylim(0, 80)
    eje.grid(alpha=0.3, linewidth=0.5)
    eje.legend(frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    guardar(fig, "fig_perfil_radial.png")


if __name__ == "__main__":
    figura_hiperparametros()
    figura_bordes()
    figura_ruido_retardo()
    figura_generalizacion()
    figura_capas()
    figura_evaluacion_fisica()
    figura_obstaculos_moviles()
    figura_instantanea()
    figura_perfil_radial()
