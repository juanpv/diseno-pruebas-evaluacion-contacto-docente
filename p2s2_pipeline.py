# Parte 2 · Sección 2: pipeline de testing integral y dashboard de resultados.
# Ejecuta cada etapa en orden, dice cuál pasó y cuál falló, y genera dashboard.html.
# Ejecutar: python p2s2_pipeline.py
import json                                         # leer los resultados de cada etapa
import os                                           # variables de entorno y archivos
import shutil                                       # ¿está instalado Chrome?
import subprocess                                   # ejecutar cada herramienta
import sys                                          # ruta del Python actual
import time                                         # medir cuánto tarda cada etapa
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")            # ✓ y ✗ se ven aunque la salida vaya a un archivo
PY = f'"{sys.executable}"'                          # el mismo Python que ejecuta el pipeline
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}   # los programas hijos también escriben en UTF-8

ARCHIVOS_JS = ("p1s1_framework_hibrido.spec.js p1s2_busqueda_avanzada.spec.js p1s3_metricas.js "
               "p2s2_sin_codigo.js p3s2_historial.js web/checkout.js")


def hay_chrome():                                   # las pruebas de interfaz necesitan Chrome y un proyecto .side
    chrome = (shutil.which("google-chrome") or shutil.which("chrome") or
              os.path.exists(r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
    if not chrome:
        return "no hay Chrome en este equipo; se usa el último p3s1_defectos.json"
    if not os.path.exists("p3s1_selenium_ide.side"):
        return "falta grabar p3s1_selenium_ide.side en Selenium IDE"
    return None


def hay_grabacion():
    if not os.path.exists("p3s1_selenium_ide.side") or not os.path.exists("p3s1_defectos.json"):
        return "falta la grabación de Selenium IDE y su medición"
    return None


ETAPAS = [  # (nombre, comando, condición: devuelve el motivo para omitir la etapa o None)
    ("Análisis estático (ESLint)",
     f'npx eslint --no-config-lookup --rule "complexity: [warn, 0]" -f json -o reports/eslint.json {ARCHIVOS_JS}', None),
    ("Unitarias + cobertura (Jasmine + c8)", "npx c8 --reporter=text-summary --reporter=json-summary npx jasmine --config=jasmine.json", None),
    ("Mutación (Stryker)", "npx stryker run", None),
    ("Combinatorias (pairwise + riesgo + ML)", f"{PY} p2s1_combinatoria.py", None),
    ("Sin código: tabla CSV", "node p2s2_sin_codigo.js", None),
    ("Sin código: Selenium IDE + defectos sembrados", f"{PY} p3s1_defectos.py", hay_chrome),
    ("Comparación de herramientas (P3·S1)", f"{PY} p3s1_comparacion.py", hay_grabacion),
    ("Historial de fallas por módulo", "node p3s2_historial.js", None),
    ("Predicción de confiabilidad (P3·S2)", f"{PY} p3s2_modelo_confiabilidad.py", None),
    ("Métricas de las pruebas (P1·S3)", "node p1s3_metricas.js", None),
]


def ejecutar():
    os.makedirs("reports", exist_ok=True)
    resultados = []
    for nombre, comando, condicion in ETAPAS:       # una etapa tras otra
        motivo = condicion() if condicion else None
        if motivo:                                  # la etapa no aplica en este equipo: se informa, no falla
            resultados.append({"etapa": nombre, "estado": "omitida", "segundos": 0, "detalle": motivo})
            print(f"– {nombre} (omitida: {motivo})")
            continue
        inicio = time.time()
        r = subprocess.run(comando, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
        ok = r.returncode == 0                      # 0 = la etapa pasó
        resultados.append({"etapa": nombre, "estado": "ok" if ok else "falla",
                           "segundos": round(time.time() - inicio, 1), "detalle": "" if ok else (r.stdout + r.stderr)[-600:]})
        print(f"{'✓' if ok else '✗'} {nombre} ({resultados[-1]['segundos']} s)")
        if not ok:
            print((r.stdout + r.stderr)[-1500:])   # muestra por qué falló
    return resultados


def leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def complejidad_eslint():
    """Complejidad ciclomática de cada función según ESLint (para el dashboard)."""
    reporte = leer("reports/eslint.json") or []
    filas = []
    for archivo in reporte:
        for m in archivo["messages"]:
            if m.get("ruleId") == "complexity":
                nombre = m["message"].split(" has a complexity")[0].replace("Function ", "").replace("Arrow function", "función flecha")
                filas.append({"archivo": os.path.basename(archivo["filePath"]), "funcion": nombre.strip("'"),
                              "linea": m["line"], "complejidad": int(m["message"].split("complexity of ")[1].split(".")[0])})
    return sorted(filas, key=lambda f: -f["complejidad"])


def dashboard(resultados):
    datos = {
        "generado": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "etapas": resultados,
        "eslint": complejidad_eslint(),
        "cobertura": (leer("coverage/coverage-summary.json") or {}).get("total"),
        "metricas": leer("metricas.json"),
        "combinatoria": leer("combinatoria.json"),
        "sin_codigo": leer("sin_codigo.json"),
        "defectos": leer("p3s1_defectos.json"),
        "comparacion": leer("comparacion.json") if not hay_grabacion() else None,
        "modelo": leer("modelo.json"),
    }
    with open("dashboard_plantilla.html", encoding="utf-8") as f:
        plantilla = f.read()
    with open("dashboard.html", "w", encoding="utf-8") as f:   # un solo archivo con los datos incluidos
        f.write(plantilla.replace("__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")))
    print("Dashboard generado: dashboard.html")


if __name__ == "__main__":
    resultados = ejecutar()
    dashboard(resultados)
    sys.exit(0 if all(r["estado"] != "falla" for r in resultados) else 1)  # el pipeline falla si alguna etapa falla
