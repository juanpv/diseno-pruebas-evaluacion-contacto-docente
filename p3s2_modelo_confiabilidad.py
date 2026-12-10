# Parte 3 · Sección 2: modelo predictivo de confiabilidad por módulo.
# Combina un enfoque logarítmico y uno estocástico con datos históricos, complejidad y uso de cada módulo.
# Ejecutar: python p3s2_modelo_confiabilidad.py   (antes: node p3s2_historial.js)
import json                                         # leer el historial y guardar el resultado para el dashboard
import sys
import warnings

import numpy as np                                  # cálculo numérico
from scipy.optimize import curve_fit                # ajuste de curvas por mínimos cuadrados

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore", category=RuntimeWarning)  # exp/log en valores extremos durante el ajuste

ENTRENAMIENTO = 30                                  # intervalos (pruebas) con los que se ajustan los modelos; el resto valida

# ---------------- Datos históricos por módulo ----------------
# fallas: fallas acumuladas por intervalo de prueba (p3s2_historial.js, campaña según el perfil operacional)
# complejidad: complejidad ciclomática del módulo medida con ESLint
# uso: proporción de las operaciones de la tienda que pasan por el módulo (perfil operacional supuesto)
USO = {"checkout_web": 0.45, "checkout_pedido": 0.15, "busqueda": 0.40}
with open("p3s2_historial.json", encoding="utf-8") as f:
    HISTORIAL = json.load(f)
MODULOS = {n: {"fallas": d["fallas"], "complejidad": d["complejidad"], "uso": USO[n], "defectos_reales": d["mutantes"]}
           for n, d in HISTORIAL.items()}


def modelo_estocastico(t, a, b):
    """Goel-Okumoto (1979): proceso de Poisson no homogéneo (NHPP). Las fallas llegan al azar y su media
    acumulada es m(t) = a(1 − e^(−bt)); a = defectos totales esperados, b = tasa de detección por defecto."""
    return a * (1 - np.exp(-b * t))


def modelo_logaritmico(t, p1, p2):
    """Musa-Okumoto (1984), Poisson logarítmico: m(t) = ln(1 + λ0·θ·t) / θ, con p1 = λ0 (intensidad inicial)
    y p2 = θ (cuánto baja la intensidad con cada falla corregida). No supone un número finito de defectos."""
    return np.log1p(p1 * p2 * t) / p2


def intensidad(nombre, t, params):                  # λ(t) = dm/dt: fallas esperadas por intervalo en el instante t
    if nombre == "estocastico":
        a, b = params
        return a * b * np.exp(-b * t)
    l0, th = params
    return l0 / (1 + l0 * th * t)


def predecir(nombre, datos):
    """Ajusta los dos modelos con curve_fit, los combina y ajusta la predicción con la complejidad y el uso."""
    y = np.array(datos["fallas"], dtype=float)
    t = np.arange(1, len(y) + 1, dtype=float)
    te, ye = t[:ENTRENAMIENTO], y[:ENTRENAMIENTO]   # solo la primera parte del historial
    ajustes = {}
    for clave, f, p0, cotas in (
        ("estocastico", modelo_estocastico, [ye[-1] * 1.1, 0.5], ([1, 1e-4], [10 * ye[-1], 20])),
        ("logaritmico", modelo_logaritmico, [ye[0], 0.1], ([1e-3, 1e-4], [1e5, 10])),
    ):
        params, _ = curve_fit(f, te, ye, p0=p0, bounds=cotas, maxfev=20000)
        sse = float(np.sum((f(te, *params) - ye) ** 2))  # error de ajuste en el entrenamiento
        en_cota = bool(np.any(np.isclose(params, cotas[0], rtol=0.01) | np.isclose(params, cotas[1], rtol=0.01)))
        ajustes[clave] = {"params": params, "f": f, "sse": sse, "en_cota": en_cota}  # en_cota: los datos no fijan el parámetro
    pesos = {k: 1 / (v["sse"] + 1e-9) for k, v in ajustes.items()}  # el modelo que mejor ajusta pesa más
    suma = sum(pesos.values())
    pesos = {k: p / suma for k, p in pesos.items()}
    combinado = lambda tt: sum(pesos[k] * v["f"](tt, *v["params"]) for k, v in ajustes.items())

    T = float(ENTRENAMIENTO)
    lam = sum(pesos[k] * intensidad(k, T, v["params"]) for k, v in ajustes.items())  # fallas/intervalo al final
    a_go = float(ajustes["estocastico"]["params"][0])
    pred_final = float(combinado(t[-1]))            # predicción para el último intervalo observado
    return {
        "modulo": nombre,
        "complejidad": datos["complejidad"],
        "uso": datos["uso"],
        "fallas": datos["fallas"],
        "estocastico": {"a": round(a_go, 2), "b": round(float(ajustes["estocastico"]["params"][1]), 4),
                        "sse": round(ajustes["estocastico"]["sse"], 2), "peso": round(pesos["estocastico"], 3),
                        "en_cota": ajustes["estocastico"]["en_cota"]},
        "logaritmico": {"lambda0": round(float(ajustes["logaritmico"]["params"][0]), 3),
                        "theta": round(float(ajustes["logaritmico"]["params"][1]), 4),
                        "sse": round(ajustes["logaritmico"]["sse"], 2), "peso": round(pesos["logaritmico"], 3),
                        "en_cota": ajustes["logaritmico"]["en_cota"]},
        "curva_combinada": [round(float(combinado(x)), 2) for x in t],
        "residuales_go": round(max(a_go - y[ENTRENAMIENTO - 1], 0), 2),  # defectos que el modelo cree que quedan
        "intensidad": round(float(lam), 4),
        "validacion": {"predicho": round(pred_final, 2), "observado": int(y[-1]),
                       "error_pct": round(abs(pred_final - y[-1]) / y[-1] * 100, 2),
                       "defectos_reales": datos["defectos_reales"]},
    }


def ajustar_por_contexto(resultados):
    """Intensidad en operación = intensidad del modelo × uso relativo × complejidad relativa.
    Confiabilidad para el próximo intervalo: R = e^(−λ_operación) (proceso de Poisson)."""
    uso_medio = np.mean([r["uso"] for r in resultados])
    cc_media = np.mean([r["complejidad"] for r in resultados])
    for r in resultados:
        factor = (r["uso"] / uso_medio) * (r["complejidad"] / cc_media)
        r["factor_contexto"] = round(float(factor), 3)
        r["intensidad_operacion"] = round(r["intensidad"] * factor, 4)
        r["confiabilidad"] = round(float(np.exp(-r["intensidad_operacion"])), 4)
    for i, r in enumerate(sorted(resultados, key=lambda x: x["confiabilidad"])):
        r["prioridad"] = i + 1                      # 1 = el módulo que más atención necesita
    return resultados


if __name__ == "__main__":
    resultados = ajustar_por_contexto([predecir(n, d) for n, d in MODULOS.items()])
    print(f"Ajuste con los primeros {ENTRENAMIENTO} intervalos; validación con el intervalo {len(MODULOS['busqueda']['fallas'])}\n")
    print(f"{'Módulo':16}{'V(G)':>5}{'uso':>6}{'GO a':>8}{'GO b':>8}{'MO λ0':>10}{'MO θ':>8}{'peso GO':>9}"
          f"{'pred.':>7}{'obs.':>6}{'error':>8}{'λ op.':>8}{'R':>8}{'prior.':>7}")
    for r in resultados:
        e, l, v = r["estocastico"], r["logaritmico"], r["validacion"]
        print(f"{r['modulo']:16}{r['complejidad']:>5}{r['uso']:>6}{e['a']:>8}{e['b']:>8}{l['lambda0']:>10.1f}{l['theta']:>8}"
              f"{e['peso']:>9}{v['predicho']:>7}{v['observado']:>6}{str(v['error_pct']) + ' %':>8}"
              f"{r['intensidad_operacion']:>8}{r['confiabilidad']:>8}{r['prioridad']:>7}")
    for r in resultados:
        for clave in ("estocastico", "logaritmico"):
            if r[clave]["en_cota"]:
                print(f"Nota: en {r['modulo']} un parámetro del modelo {clave} quedó en su cota: casi todos los defectos "
                      f"aparecen al inicio y los datos no alcanzan para estimarlo; el peso por error de ajuste lo compensa.")
    with open("modelo.json", "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
