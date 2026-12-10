# Parte 2 · Sección 2: pipeline de testing integral y dashboard de resultados.
# Ejecuta cada etapa en orden, dice cuál pasó y cuál falló, y genera dashboard.html.
# Ejecutar: python p2s2_pipeline.py
import html                                         # escapar texto en el HTML
import subprocess                                   # ejecutar cada herramienta
import sys                                          # ruta del Python actual
import time                                         # medir cuánto tarda cada etapa

PY = f'"{sys.executable}"'                          # el mismo Python que ejecuta el pipeline

ETAPAS = [  # (nombre, comando) · completa el resto de etapas que pide el enunciado
    ("Análisis estático (ESLint)", 'npx eslint --no-config-lookup --rule "complexity: [warn, 5]" p1s1_framework_hibrido.spec.js p1s2_busqueda_avanzada.spec.js'),
    ("Unitarias + cobertura (Jasmine + c8)", "npx c8 --reporter=text-summary --reporter=json-summary npx jasmine --config=jasmine.json"),
    ("Mutación (Stryker)", "npx stryker run"),
    ("Combinatorias", f"{PY} p2s1_combinatoria.py"),
    # TODO: sin código: escribe un ejecutor que lea casos_sin_codigo.csv y pruebe cada fila contra tu
    #       búsqueda binaria; así alguien sin programar agrega casos solo editando la tabla.
    # TODO: predicción de confiabilidad (p3s2), comparación (p3s1) y métricas (p1s3)
]


def ejecutar():
    resultados = []
    for nombre, comando in ETAPAS:                  # una etapa tras otra
        inicio = time.time()
        r = subprocess.run(comando, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok = r.returncode == 0                      # 0 = la etapa pasó
        resultados.append({"etapa": nombre, "ok": ok, "segundos": round(time.time() - inicio, 1)})
        print(f"{'✓' if ok else '✗'} {nombre} ({resultados[-1]['segundos']} s)")
        if not ok:
            print((r.stdout + r.stderr)[-1500:])   # muestra por qué falló
    return resultados


def dashboard(resultados):
    filas = "".join(f"<tr><td>{html.escape(r['etapa'])}</td><td>{'✓' if r['ok'] else '✗'}</td><td>{r['segundos']}</td></tr>"
                    for r in resultados)
    # TODO: agrega al dashboard las métricas (metricas.json), la combinatoria, el modelo y la comparación.
    # TODO: hazlo interactivo, como pide el enunciado (por ejemplo gráficos con Chart.js, pestañas o filtros).
    with open("dashboard.html", "w", encoding="utf-8") as f:
        f.write(f"<!doctype html><meta charset='utf-8'><title>Dashboard</title><h1>Dashboard de calidad</h1>"
                f"<table border='1'><tr><th>Etapa</th><th>OK</th><th>s</th></tr>{filas}</table>")
    print("Dashboard generado: dashboard.html")


if __name__ == "__main__":
    resultados = ejecutar()
    dashboard(resultados)
    sys.exit(0 if all(r["ok"] for r in resultados) else 1)  # el pipeline falla si alguna etapa falla
