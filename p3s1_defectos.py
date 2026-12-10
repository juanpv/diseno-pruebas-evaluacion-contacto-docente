# Parte 3 · Sección 1: mide con datos reales los defectos que detecta cada herramienta.
# Siembra defectos en la página (una versión por defecto), publica cada versión en un puerto propio y ejecuta
# los mismos 6 casos con Selenium IDE (archivo .side), Jasmine y Selenium WebDriver. También simula un cambio de
# interfaz (sin defecto) para ver qué pruebas se rompen y cuánto mantenimiento piden.
# Ejecutar: python p3s1_defectos.py   (requiere Chrome)
# selenium-side-runner no funciona si la ruta del proyecto tiene espacios (inicia Jest con una ruta sin comillas).
# En ese caso se instala aparte (npm i selenium-side-runner en una carpeta sin espacios) y se indica con SIDE_RUNNER_DIR.
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from selenium import webdriver

import p3s1_webdriver

sys.stdout.reconfigure(encoding="utf-8")
SIDE = "p3s1_selenium_ide.side"                     # proyecto grabado en Selenium IDE (Firefox)
SIDE_RUNNER_DIR = os.environ.get("SIDE_RUNNER_DIR")  # carpeta sin espacios donde está instalado el runner oficial

# Defectos sembrados: (id, descripción, archivo, texto original, texto con el defecto)
MUTANTES = [
    ("M01", "IVA del 12 % en lugar del 15 %", "checkout.js", "const IVA = 0.15", "const IVA = 0.12"),
    ("M02", "envío express de USD 7 en lugar de 8", "checkout.js", "express: 8", "express: 7"),
    ("M03", "cupón porcentaje del 15 % en lugar del 10 %", "checkout.js", "subtotal * 0.10", "subtotal * 0.15"),
    ("M04", "el cupón de envío gratis no anula el envío", "checkout.js", "costoEnvio = 0;", ";"),
    ("M05", "falta el aviso «Cupón no aplicable»", "checkout.js", "mensaje = 'Cupón no aplicable'", "mensaje = ''"),
    ("M06", "acepta cantidad 0", "checkout.js", "cantidad >= 1", "cantidad >= 0"),
    ("M07", "total sin formato de 2 decimales en pantalla", "checkout.js", "r.total.toFixed(2)", "String(r.total)"),
    ("M08", "trunca el total en lugar de redondear", "checkout.js", "Math.round(((", "Math.floor((("),
    ("M09", "la pantalla no muestra el mensaje", "checkout.js", "document.getElementById('mensaje').textContent = r.mensaje;", ""),
    ("M10", "el cupón fijo no se limita al subtotal", "checkout.js", "Math.min(7, subtotal)", "7"),
]
# Cambio de interfaz sin defecto (lo normal en 6 meses de un proyecto): el botón cambia de id y de texto,
# y las opciones de envío cambian de etiqueta. La lógica no cambia.
CAMBIO_UI = [
    ("checkout.html", 'id="calcular">Calcular total', 'id="pagar">Pagar'),
    ("checkout.js", "getElementById('calcular')", "getElementById('pagar')"),
    ("checkout.html", "Estándar (USD 3)", "Estándar · USD 3"),
    ("checkout.html", "Express (USD 8)", "Express · USD 8"),
    ("checkout.html", "Retiro en tienda (USD 0)", "Retiro en tienda · USD 0"),
]


def version(cambios, carpeta):
    """Copia web/ a una carpeta temporal y aplica los cambios (archivo, original, nuevo)."""
    destino = os.path.join(carpeta, "web")
    shutil.copytree("web", destino)
    for archivo, viejo, nuevo in cambios:
        ruta = os.path.join(destino, archivo)
        texto = open(ruta, encoding="utf-8").read()
        assert texto.count(viejo) == 1, f"{viejo!r} no aparece una sola vez en {archivo}"
        open(ruta, "w", encoding="utf-8").write(texto.replace(viejo, nuevo))
    return carpeta


def con_jasmine(carpeta):
    codigo = ("const J=require('jasmine');const j=new J();j.loadConfig({spec_dir:'.',spec_files:['p3s1_jasmine.spec.js']});"
              "j.exitOnCompletion=false;j.env.clearReporters();const r={};"
              "j.env.addReporter({specDone:s=>r[s.description]=s.status==='passed'});"
              "j.execute().then(()=>console.log(JSON.stringify(r)))")
    env = {**os.environ, "CHECKOUT_JS": os.path.join(carpeta, "web", "checkout.js")}
    salida = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, encoding="utf-8", env=env)
    return json.loads(salida.stdout.strip().splitlines()[-1])


def con_webdriver(url, driver):
    p3s1_webdriver.BASE_URL = url
    return p3s1_webdriver.ejecutar(driver)


def con_selenium_ide(url):
    if not os.path.exists(SIDE):
        return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as salida:
        runner = (f'node "{os.path.join(SIDE_RUNNER_DIR, "node_modules", "selenium-side-runner", "dist", "bin.js")}"'
                  if SIDE_RUNNER_DIR else "npx selenium-side-runner")
        subprocess.run(f'{runner} -c "browserName=chrome goog:chromeOptions.args=[headless=new]" '
                       f'--base-url {url} -o "{salida}" "{os.path.abspath(SIDE)}"', cwd=SIDE_RUNNER_DIR or ".",
                       shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # en Windows, Chrome no escribe en esta consola
        datos = None
        for _ in range(240):                        # Jest escribe el JSON después de que el runner termina
            try:
                datos = json.load(open(glob.glob(os.path.join(salida, "*.json"))[0], encoding="utf-8"))
                break
            except (IndexError, ValueError, OSError):
                time.sleep(0.5)
        if datos is None:
            raise RuntimeError("selenium-side-runner no generó resultados")
    return {a["title"].replace("Running test ", ""): a["status"] == "passed"
            for s in datos["testResults"] for a in s["assertionResults"]}


def normalizar(resultados):
    """Usa solo el código del caso (CP1…CP6) para comparar herramientas aunque el nombre varíe un poco."""
    return {re.search(r"CP\d+", nombre, re.I).group(0).upper(): ok for nombre, ok in resultados.items()}


def probar(nombre, cambios, puerto, driver):
    """Publica la versión en un puerto y ejecuta las tres herramientas; devuelve {herramienta: {caso: pasó}}."""
    with tempfile.TemporaryDirectory() as carpeta:
        version(cambios, carpeta)
        servidor = subprocess.Popen([sys.executable, "-m", "http.server", str(puerto), "--bind", "127.0.0.1",
                                     "--directory", carpeta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        url = f"http://127.0.0.1:{puerto}"
        try:
            resultado = {}
            for herramienta, ejecutar in (("Selenium IDE", lambda: con_selenium_ide(url)),
                                          ("Jasmine", lambda: con_jasmine(carpeta)),
                                          ("Selenium WebDriver", lambda: con_webdriver(url, driver))):
                inicio = time.time()
                r = ejecutar()
                if r is not None:
                    resultado[herramienta] = {"casos": normalizar(r), "segundos": round(time.time() - inicio, 1)}
        finally:
            servidor.terminate()
    fallos = {h: sum(not ok for ok in d["casos"].values()) for h, d in resultado.items()}
    print(f"{nombre:6} " + "  ".join(f"{h}: {f} caso(s) fallan" for h, f in fallos.items()))
    return resultado


if __name__ == "__main__":
    opciones = webdriver.ChromeOptions()
    opciones.add_argument("--headless=new")
    driver = webdriver.Chrome(options=opciones)
    try:
        base = probar("base", [], 8100, driver)     # versión correcta: todo debe pasar
        mutantes = {m[0]: {"descripcion": m[1], **probar(m[0], [m[2:]], 8101 + i, driver)}
                    for i, m in enumerate(MUTANTES)}
        cambio = probar("UI v2", CAMBIO_UI, 8150, driver)
    finally:
        driver.quit()
    herramientas = list(base)
    casos = sorted(next(iter(base.values()))["casos"])
    detectados = {h: {c: [m for m, r in mutantes.items() if not r[h]["casos"][c]] for c in casos} for h in herramientas}
    resumen = {
        "herramientas": herramientas,
        "casos": casos,
        "base_pasa": {h: all(base[h]["casos"].values()) for h in herramientas},
        "segundos_ejecucion": {h: base[h]["segundos"] for h in herramientas},
        "mutantes": {m: d["descripcion"] for m, d in mutantes.items()},
        "detectados": detectados,                    # herramienta → caso → mutantes que ese caso detecta
        "detectados_total": {h: sorted({m for c in casos for m in detectados[h][c]}) for h in herramientas},
        "rotos_por_cambio_ui": {h: [c for c, ok in cambio[h]["casos"].items() if not ok] for h in herramientas},
    }
    print()
    for h in herramientas:
        print(f"{h:20} detecta {len(resumen['detectados_total'][h])}/{len(MUTANTES)} defectos · "
              f"el cambio de interfaz rompe {len(resumen['rotos_por_cambio_ui'][h])}/6 casos · "
              f"ejecución {resumen['segundos_ejecucion'][h]} s")
    with open("p3s1_defectos.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
