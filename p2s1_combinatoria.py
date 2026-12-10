# Parte 2 · Sección 1: orquestación de pruebas combinatorias.
# Genera casos por pares (pairwise), los prioriza por riesgo y aprende de ejecuciones previas con un modelo.
# Ejecutar: python p2s1_combinatoria.py
import itertools                                    # combinaciones y producto cartesiano
import json                                         # guardar el resultado para el dashboard
import random                                       # azar con semilla (resultados reproducibles)
import sys                                          # salida en UTF-8 aunque la consola no lo sea

from sklearn.ensemble import RandomForestClassifier # modelo de predicción de fallas
from sklearn.model_selection import cross_val_score # validación cruzada del modelo

sys.stdout.reconfigure(encoding="utf-8")            # evita errores con tildes y símbolos al redirigir la salida
SEMILLA = 2026                                      # misma semilla = mismos casos y mismo modelo

# ---------------- Factores del sistema: el checkout de la tienda del Autónomo 2 ----------------
FACTORES = {                                        # factor → valores posibles (6 factores, 3 con 5 niveles)
    "pago": ["credito", "debito", "paypal", "transferencia", "contra_entrega"],
    "navegador": ["chrome", "firefox", "edge", "safari", "opera"],
    "sistema": ["windows", "macos", "linux", "android", "ios"],
    "cupon": ["ninguno", "porcentaje", "fijo", "envio_gratis"],
    "envio": ["estandar", "express", "retiro"],
    "cliente": ["invitado", "registrado"],
}
NOMBRES = list(FACTORES)                            # orden fijo de los factores


# ---------------- 1. Generación automática de casos por pares (algoritmo voraz propio) ----------------
def pares_de(caso):
    """Todos los pares (factor_a, valor_a, factor_b, valor_b) que cubre un caso."""
    return {(a, caso[a], b, caso[b]) for a, b in itertools.combinations(NOMBRES, 2)}


def ganancia(caso, f, v, pendientes):
    """Cuántos pares pendientes cubriría el valor v del factor f junto con los factores ya elegidos."""
    return sum(((a, caso[a], f, v) if NOMBRES.index(a) < NOMBRES.index(f) else (f, v, a, caso[a])) in pendientes
               for a in caso)


def generar_pairwise(candidatos=40):
    """Agrega casos hasta cubrir todos los pares; cada caso nuevo es el mejor de varios candidatos."""
    rnd = random.Random(SEMILLA)
    pendientes = {(a, va, b, vb) for a, b in itertools.combinations(NOMBRES, 2)
                  for va in FACTORES[a] for vb in FACTORES[b]}  # todos los pares que hay que cubrir
    casos = []
    while pendientes:                               # mientras quede algún par sin cubrir
        mejor, mejor_g = None, -1
        a, va, b, vb = rnd.choice(sorted(pendientes))  # cada caso nuevo parte de un par todavía pendiente
        for _ in range(candidatos):                 # prueba varios candidatos y se queda con el mejor
            caso = {a: va, b: vb}
            for f in rnd.sample(NOMBRES, len(NOMBRES)):  # completa los demás factores en orden aleatorio
                if f not in caso:                   # elige el valor que cubre más pares pendientes (desempate al azar)
                    caso[f] = max(FACTORES[f], key=lambda v: (ganancia(caso, f, v, pendientes), rnd.random()))
            g = len(pares_de(caso) & pendientes)    # pares nuevos que aporta el candidato completo
            if g > mejor_g:
                mejor, mejor_g = caso, g
        casos.append({f: mejor[f] for f in NOMBRES})
        pendientes -= pares_de(mejor)               # ya están cubiertos
    return [{"id": f"CP-{i + 1:02d}", **c} for i, c in enumerate(casos)]


# ---------------- 2. Riesgo = impacto × probabilidad (escala 1 a 3, como en clase) ----------------
IMPACTO = {"pago": 3, "cupon": 2, "envio": 2, "cliente": 2, "navegador": 1, "sistema": 1}  # si falla esa área
PROBABILIDAD = {                                    # valor → probabilidad de falla (1 baja, 2 media, 3 alta)
    "credito": 1, "debito": 1, "paypal": 2, "transferencia": 2, "contra_entrega": 3,  # pasarelas externas y recargo
    "chrome": 1, "firefox": 1, "edge": 1, "opera": 2, "safari": 2,                      # menos probados en desarrollo
    "windows": 1, "macos": 1, "linux": 1, "android": 2, "ios": 2,                       # pantallas móviles
    "ninguno": 1, "fijo": 1, "porcentaje": 2, "envio_gratis": 3,                         # reglas de descuento
    "estandar": 1, "express": 2, "retiro": 2,                                           # casos especiales de envío
    "registrado": 1, "invitado": 2,                                                     # flujo con más pasos
}
INTERACCIONES = [  # combinaciones que la especificación del Autónomo 2 marca como especiales (no se conocen los defectos)
    ({"cupon": "envio_gratis", "envio": "retiro"}, "cupón de envío gratis sin envío que descontar: aviso «cupón no aplicable»"),
]


def riesgo(caso):
    """Riesgo del caso (1 a 9): cada valor aporta probabilidad × impacto; se promedian los dos más riesgosos,
    porque las fallas por pares nacen de la interacción de dos factores. Una interacción conocida vale 9."""
    if any(all(caso[k] == v for k, v in cond.items()) for cond, _ in INTERACCIONES):
        return 9.0, "Alto"
    valores = sorted((PROBABILIDAD[caso[f]] * IMPACTO[f] for f in NOMBRES), reverse=True)
    valor = round((valores[0] + valores[1]) / 2, 1)
    return valor, "Alto" if valor >= 6 else "Medio" if valor >= 3 else "Bajo"


# ---------------- 3. Ejecuciones previas: versiones anteriores del checkout con sus defectos ----------------
def checkout(caso, defectos=()):
    """Simula el checkout del Autónomo 2 (carrito de USD 50). «defectos» siembra errores de versiones reales."""
    sub = 50.0
    descuento = {"porcentaje": 5.0, "fijo": 7.0}.get(caso["cupon"], 0.0)
    envio = {"estandar": 3.0, "express": 8.0, "retiro": 0.0}[caso["envio"]]
    if "D5" in defectos and caso["cupon"] == "porcentaje" and caso["envio"] == "express":
        descuento = (sub + envio) * 0.10            # D5: calcula el 10 % sobre el total con envío
    aviso = ""
    if caso["cupon"] == "envio_gratis":
        if envio == 0 and "D1" not in defectos:    # D1: no avisa que el cupón no aplica
            aviso = "cupón no aplicable"
        envio = 0.0
    recargo = 2.0 if caso["pago"] == "contra_entrega" else 0.0
    if "D2" in defectos and caso["pago"] == "contra_entrega" and caso["envio"] == "express":
        recargo = 0.0                               # D2: olvida el recargo con envío express
    pide_correo = caso["cliente"] == "invitado"
    if "D4" in defectos and caso["cliente"] == "invitado" and caso["pago"] == "transferencia":
        pide_correo = False                         # D4: no pide el correo al invitado que paga por transferencia
    boton_ok = not ("D3" in defectos and caso["navegador"] == "safari" and caso["sistema"] == "ios")  # D3
    return {"total": round(sub - descuento + envio + recargo, 2), "aviso": aviso,
            "pide_correo": pide_correo, "boton_ok": boton_ok}


def falla(caso, defectos):
    """Oráculo: el caso falla si la versión con defectos no da lo mismo que la especificación."""
    return int(checkout(caso, defectos) != checkout(caso))


VERSIONES_PREVIAS = [("v1.0", {"D1", "D2", "D3", "D4"}), ("v1.1", {"D1", "D2", "D3"}), ("v1.2", {"D1", "D3"})]
VERSION_ACTUAL = ("v1.3", {"D1", "D3", "D5"})      # D5 es nuevo: no aparece en el historial


def construir_historial(por_version=80):
    """Ejecuta casos al azar contra cada versión anterior y anota si fallaron (1) o no (0)."""
    rnd = random.Random(SEMILLA + 1)
    todos = [dict(zip(NOMBRES, v)) for v in itertools.product(*FACTORES.values())]  # 3000 combinaciones
    historial = []
    for version, defectos in VERSIONES_PREVIAS:
        for caso in rnd.sample(todos, por_version):
            historial.append({**caso, "version": version, "fallo": falla(caso, defectos)})
    return historial


HISTORIAL = construir_historial()                   # 240 ejecuciones previas reales (3 versiones × 80 casos)


def codificar(caso):
    """One-hot: una columna 0/1 por cada valor de cada factor."""
    return [int(caso[f] == v) for f in NOMBRES for v in FACTORES[f]]


def priorizar(casos):
    """Entrena con el historial, predice la probabilidad de falla y la combina con el riesgo."""
    X = [codificar(h) for h in HISTORIAL]
    y = [h["fallo"] for h in HISTORIAL]
    modelo = RandomForestClassifier(n_estimators=300, random_state=SEMILLA)  # capta interacciones entre factores
    priorizar.auc = cross_val_score(modelo, X, y, cv=5, scoring="roc_auc").mean()  # calidad del modelo
    modelo.fit(X, y)
    probas = modelo.predict_proba([codificar(c) for c in casos])[:, 1]  # probabilidad de falla de cada caso
    for c, p in zip(casos, probas):
        c["riesgo"], c["nivel"] = riesgo(c)
        c["p_falla"] = round(float(p), 3)
        c["prioridad"] = round(0.5 * c["riesgo"] / 9 + 0.5 * c["p_falla"], 3)  # mitad riesgo, mitad aprendizaje
    return sorted(casos, key=lambda c: -c["prioridad"])


def apfd(orden, defectos):
    """APFD: qué tan pronto un orden de casos detecta los defectos (1 = de inmediato)."""
    n, m = len(orden), len(defectos)
    primeras = [next((i + 1 for i, c in enumerate(orden) if falla(c, {d})), n) for d in defectos]
    return round(1 - sum(primeras) / (n * m) + 1 / (2 * n), 3)


if __name__ == "__main__":
    generados = generar_pairwise()
    cubiertos = set().union(*(pares_de(c) for c in generados))
    total_pares = sum(len(FACTORES[a]) * len(FACTORES[b]) for a, b in itertools.combinations(NOMBRES, 2))
    casos = priorizar([dict(c) for c in generados])
    version, defectos = VERSION_ACTUAL
    for c in casos:                                 # ejecución de los casos priorizados contra la versión actual
        c["resultado"] = "FALLA" if falla(c, defectos) else "pasa"
    ordenes = {
        "Orden de generación": generados,
        "Solo riesgo": sorted(generados, key=lambda c: -riesgo(c)[0]),
        "Solo modelo (ML)": sorted(casos, key=lambda c: -c["p_falla"]),
        "Riesgo + modelo": casos,
    }
    comparacion = {k: apfd(v, sorted(defectos)) for k, v in ordenes.items()}

    print(f"Casos por pares: {len(casos)} (prueba exhaustiva: 3000) · pares cubiertos: {len(cubiertos)} de {total_pares}")
    print(f"Historial: {len(HISTORIAL)} ejecuciones de {len(VERSIONES_PREVIAS)} versiones · "
          f"modelo Random Forest, AUC (validación cruzada) = {priorizar.auc:.2f}\n")
    print(f"{'ID':6}{'pago':16}{'navegador':10}{'sistema':9}{'cupon':13}{'envio':10}{'cliente':11}"
          f"{'riesgo':8}{'p_falla':9}{'prior.':8}resultado")
    for c in casos:
        print(f"{c['id']:6}{c['pago']:16}{c['navegador']:10}{c['sistema']:9}{c['cupon']:13}{c['envio']:10}"
              f"{c['cliente']:11}{str(c['riesgo']) + ' ' + c['nivel'][0]:8}{c['p_falla']:<9}{c['prioridad']:<8}{c['resultado']}")
    print(f"\nAPFD contra {version} (defectos {', '.join(sorted(defectos))}; D5 no está en el historial):")
    for k, v in comparacion.items():
        print(f"  {k:22}{v}")
    with open("combinatoria.json", "w", encoding="utf-8") as f:
        json.dump({"casos": casos, "pares_cubiertos": len(cubiertos), "pares_totales": total_pares,
                   "historial": len(HISTORIAL), "auc": round(priorizar.auc, 3), "apfd": comparacion,
                   "version": version, "defectos": sorted(defectos)}, f, ensure_ascii=False, indent=2)
