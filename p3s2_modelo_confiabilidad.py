# Parte 3 · Sección 2: modelo predictivo de confiabilidad por módulo.
# Combina un enfoque logarítmico y uno estocástico con datos históricos, complejidad y uso de cada módulo.
# Ejecutar: python p3s2_modelo_confiabilidad.py
import json                                         # guardar el resultado para el dashboard

import numpy as np                                  # cálculo numérico
from scipy.optimize import curve_fit                # ajuste de curvas por mínimos cuadrados

# ---------------- Datos históricos por módulo ----------------
MODULOS = {  # TODO: fallas acumuladas por semana, complejidad y proporción de uso de cada módulo de tu sistema
    "modulo_1": {"fallas": [], "complejidad": 0, "uso": 0.0},
}


def modelo_estocastico(t, a, b):
    # TODO: investiga un modelo de crecimiento de confiabilidad estocástico y escribe su fórmula
    raise NotImplementedError


def modelo_logaritmico(t, p1, p2):
    # TODO: investiga un modelo de crecimiento de confiabilidad logarítmico y escribe su fórmula
    raise NotImplementedError


def predecir(nombre, datos):
    # TODO: ajusta los dos modelos con curve_fit, combínalos y ajusta la predicción con la complejidad y el uso.
    raise NotImplementedError("Implementa la predicción por módulo")


if __name__ == "__main__":
    resultados = [predecir(n, d) for n, d in MODULOS.items()]
    print(resultados)
    with open("modelo.json", "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
