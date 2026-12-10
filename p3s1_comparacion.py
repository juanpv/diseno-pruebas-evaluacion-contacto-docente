# Parte 3 · Sección 1: comparación codeless vs. tradicional con estadística.
# Selenium IDE (codeless) vs. Jasmine (implementación propia) vs. Selenium WebDriver.
# Ejecutar: python p3s1_comparacion.py   (antes: grabar p3s1_selenium_ide.side y ejecutar p3s1_defectos.py)
import ast                                          # leer la estructura del código Python
import csv                                          # tiempos medidos en Selenium IDE
import json                                         # guardar el resultado para el dashboard
import re
import sys
from datetime import datetime

import numpy as np
from scipy import stats                             # pruebas de hipótesis y correlación

sys.stdout.reconfigure(encoding="utf-8")
HERRAMIENTAS = ["Selenium IDE", "Jasmine", "Selenium WebDriver"]
CASOS = [f"CP{i}" for i in range(1, 7)]

# ---------------- Supuestos (se explican en el informe) ----------------
MIN_POR_LINEA = 1.5           # minutos para escribir y depurar una línea de prueba en código (supuesto; ver sensibilidad)
DIAGNOSTICO_MIN = 3           # minutos para descubrir por qué se rompió una prueba tras un cambio de interfaz
CAMBIOS_UI_POR_MES = 1        # cambios de interfaz como el simulado en p3s1_defectos.py, por mes
TARIFA_USD_HORA = 8           # costo de una hora de un tester junior
EJECUCIONES_MES = 20          # regresiones por mes (una por día laborable)
MIN_MANUAL_CASO = 2           # minutos para ejecutar un caso a mano
DEFECTOS_6_MESES = 10         # defectos que se introducirían en 6 meses (tantos como los sembrados)
HORAS_POR_DEFECTO_EVITADO = 4 # horas que cuesta un defecto que llega a producción frente a uno detectado antes
TOKENS_UI = ["calcular", "Calcular total", "Estándar (USD 3)", "Express (USD 8)", "Retiro en tienda (USD 0)"]  # lo que cambia


def lineas_utiles(texto):
    return [l for l in texto.splitlines() if l.strip() and not l.strip().startswith(("//", "#"))]


# ---------------- Mediciones por caso ----------------
def medir_selenium_ide():
    """Minutos medidos al grabar (CSV) y comandos de cada prueba (.side)."""
    with open("p3s1_tiempos_selenium_ide.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    if any(not r["inicio"] or not r["fin"] for r in filas):
        raise SystemExit("Faltan horas en p3s1_tiempos_selenium_ide.csv")
    hora = lambda h: datetime.strptime(h.strip(), "%H:%M:%S" if h.count(":") == 2 else "%H:%M")
    # grabación (medida con reloj) + preparación del caso y agregar/corregir verificaciones (estimadas por quien grabó)
    extra = lambda r: float(r.get("preparacion_s") or 0) + float(r.get("verificaciones_s") or 0)
    minutos = {r["caso"]: ((hora(r["fin"]) - hora(r["inicio"])).total_seconds() + extra(r)) / 60 for r in filas}
    proyecto = json.load(open("p3s1_selenium_ide.side", encoding="utf-8"))
    comandos, editar = {}, {}
    for prueba in proyecto["tests"]:
        caso = re.search(r"CP\d+", prueba["name"], re.I).group(0).upper()
        cmds = [c for c in prueba["commands"] if c["command"]]
        comandos[caso] = len(cmds)
        editar[caso] = sum(any(t in f"{c['target']} {c['value']}" for t in TOKENS_UI) for c in cmds)  # dependen de la UI
    min_por_comando = sum(minutos.values()) / sum(comandos.values())  # ritmo real medido al grabar
    return {c: {"desarrollo_min": round(minutos[c], 2), "tamano": comandos[c], "ediciones": editar[c],
                "min_por_edicion": min_por_comando} for c in CASOS}


def medir_jasmine():
    """Líneas de cada it() más su parte de las líneas compartidas; las ediciones son líneas con localizadores."""
    texto = open("p3s1_jasmine.spec.js", encoding="utf-8").read()
    bloques = {re.search(r"CP\d+", m.group(1)).group(0): m.group(0)
               for m in re.finditer(r"  it\('([^']+)'[\s\S]*?\n  \}\);", texto)}
    propias = sum(len(lineas_utiles(b)) for b in bloques.values())
    compartidas = (len(lineas_utiles(texto)) - propias) / len(CASOS)
    ediciones = sum(any(f"'{t}'" in l or f'"{t}"' in l for t in TOKENS_UI) for l in lineas_utiles(texto)) / len(CASOS)
    return {c: {"tamano": round(len(lineas_utiles(bloques[c])) + compartidas, 2), "ediciones": ediciones} for c in CASOS}


def medir_webdriver():
    """Igual que Jasmine: funciones cp1…cp6 propias; Page Object, imports y ejecución se reparten entre los 6 casos."""
    texto = open("p3s1_webdriver.py", encoding="utf-8").read()
    lineas = texto.splitlines()
    rango = lambda n: "\n".join(lineas[n.lineno - 1:n.end_lineno])
    propias = {n.name.upper(): len(lineas_utiles(rango(n))) for n in ast.parse(texto).body
               if isinstance(n, ast.FunctionDef) and re.fullmatch(r"cp\d+", n.name)}
    compartidas = (len(lineas_utiles(texto)) - sum(propias.values())) / len(CASOS)
    ediciones = sum(any(f"'{t}'" in l or f'"{t}"' in l for t in TOKENS_UI) for l in lineas_utiles(texto)) / len(CASOS)
    return {c: {"tamano": round(propias[c] + compartidas, 2), "ediciones": ediciones} for c in CASOS}


def construir_datos(min_por_linea=MIN_POR_LINEA):
    defectos = json.load(open("p3s1_defectos.json", encoding="utf-8"))
    medidas = {"Selenium IDE": medir_selenium_ide(), "Jasmine": medir_jasmine(), "Selenium WebDriver": medir_webdriver()}
    datos = {}
    for h in HERRAMIENTAS:
        rotos = set(defectos["rotos_por_cambio_ui"][h])
        filas = []
        for c in CASOS:
            m = medidas[h][c]
            desarrollo = m.get("desarrollo_min", m["tamano"] * min_por_linea)  # medido (IDE) o estimado (código)
            por_edicion = m.get("min_por_edicion", min_por_linea)
            mantenimiento = (m["ediciones"] * por_edicion + (DIAGNOSTICO_MIN if c in rotos else 0)) * CAMBIOS_UI_POR_MES
            filas.append((round(desarrollo, 2), round(mantenimiento, 2), len(defectos["detectados"][h][c])))
        datos[h] = {"desarrollo_min": [f[0] for f in filas], "mantenimiento_min_mes": [f[1] for f in filas],
                    "defectos": [f[2] for f in filas], "tamano": [medidas[h][c]["tamano"] for c in CASOS],
                    "defectos_unicos": len(defectos["detectados_total"][h]), "rotos_por_cambio_ui": len(rotos),
                    "segundos_ejecucion": defectos["segundos_ejecucion"][h]}
    return datos


def roi(datos):
    """ROI a 6 meses = (beneficio − costo) / costo.
    Costo: desarrollo de los 6 casos + 6 meses de mantenimiento. Beneficio: ejecuciones manuales que ya no se hacen
    + defectos que no llegan a producción (proporción de los defectos sembrados que la herramienta detecta)."""
    horas_costo = (sum(datos["desarrollo_min"]) + 6 * sum(datos["mantenimiento_min_mes"])) / 60
    horas_manual = 6 * EJECUCIONES_MES * len(CASOS) * MIN_MANUAL_CASO / 60
    horas_automatico = 6 * EJECUCIONES_MES * datos["segundos_ejecucion"] / 3600
    horas_defectos = DEFECTOS_6_MESES * datos["defectos_unicos"] / 10 * HORAS_POR_DEFECTO_EVITADO
    costo = horas_costo * TARIFA_USD_HORA
    beneficio = (horas_manual - horas_automatico + horas_defectos) * TARIFA_USD_HORA
    return {"costo_usd": round(costo, 2), "beneficio_usd": round(beneficio, 2), "roi": round((beneficio - costo) / costo, 2)}


if __name__ == "__main__":
    DATOS = construir_datos()
    resumen = {"supuestos": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))},
               "herramientas": {}}
    for h, d in DATOS.items():
        resumen["herramientas"][h] = {
            **d,
            **{f"media_{k}": round(float(np.mean(d[k])), 2) for k in ("desarrollo_min", "mantenimiento_min_mes", "defectos")},
            **{f"varianza_{k}": round(float(np.var(d[k], ddof=1)), 3) for k in ("desarrollo_min", "mantenimiento_min_mes", "defectos")},
            "roi_6_meses": roi(d),
        }
    for k in ("desarrollo_min", "defectos"):                        # ¿las medias de las 3 herramientas difieren?
        f, p = stats.f_oneway(*(DATOS[h][k] for h in HERRAMIENTAS))
        resumen[f"anova_{k}"] = {"F": round(float(f), 3), "p": round(float(p), 4), "significativo": bool(p < 0.05)}
    x = [v for h in HERRAMIENTAS for v in DATOS[h]["desarrollo_min"]]
    y = [v for h in HERRAMIENTAS for v in DATOS[h]["defectos"]]
    r, p = stats.pearsonr(x, y)                                     # ¿más esfuerzo por caso, más defectos detectados?
    resumen["pearson_desarrollo_defectos"] = {"r": round(float(r), 3), "p": round(float(p), 4)}
    resumen["sensibilidad_roi"] = {str(m): {h: roi(construir_datos(m)[h])["roi"] for h in HERRAMIENTAS}
                                   for m in (MIN_POR_LINEA / 2, MIN_POR_LINEA, MIN_POR_LINEA * 2)}

    print(f"{'Herramienta':20}{'desarrollo (min)':>18}{'var.':>8}{'mant. (min/mes)':>17}{'defectos/caso':>15}"
          f"{'únicos':>8}{'rotos UI':>9}{'ROI 6 m':>9}")
    for h, d in resumen["herramientas"].items():
        print(f"{h:20}{d['media_desarrollo_min']:>18}{d['varianza_desarrollo_min']:>8}{d['media_mantenimiento_min_mes']:>17}"
              f"{d['media_defectos']:>15}{str(d['defectos_unicos']) + '/10':>8}{str(d['rotos_por_cambio_ui']) + '/6':>9}"
              f"{d['roi_6_meses']['roi']:>9}")
    for k in ("desarrollo_min", "defectos"):
        a = resumen[f"anova_{k}"]
        print(f"ANOVA {k}: F = {a['F']}, p = {a['p']} → {'hay' if a['significativo'] else 'no hay'} diferencia significativa (α = 0,05)")
    pr = resumen["pearson_desarrollo_defectos"]
    print(f"Pearson desarrollo vs. defectos: r = {pr['r']}, p = {pr['p']}")
    print("Sensibilidad del ROI a los minutos por línea de código:",
          "; ".join(f"{m} min → " + ", ".join(f"{h}: {v}" for h, v in s.items()) for m, s in resumen["sensibilidad_roi"].items()))
    with open("comparacion.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
