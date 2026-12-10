# Parte 2 · Sección 1: orquestación de pruebas combinatorias.
# Genera casos por pares (pairwise), los prioriza por riesgo y aprende de ejecuciones previas con un modelo.
# Ejecutar: python p2s1_combinatoria.py
import json                                         # guardar el resultado para el dashboard

# ---------------- Factores del sistema (cámbialos por los de tu sistema) ----------------
FACTORES = {                                        # factor → valores posibles
    "pago": ["tarjeta", "efectivo", "transferencia"],
    "cliente": ["nuevo", "frecuente", "vip"],
    "envio": ["retiro", "normal", "express"],
    "cupon": ["si", "no"],
    "navegador": ["chrome", "firefox", "safari"],
}


def generar_pairwise():
    # TODO: genera casos que cubran todos los pares de valores de cada dos factores.
    raise NotImplementedError("Implementa el generador pairwise")


def riesgo(caso):
    # TODO: asigna un nivel de riesgo a cada caso (¿qué valores son más riesgosos y por qué?).
    raise NotImplementedError("Implementa el cálculo de riesgo")


HISTORIAL = [  # TODO: ejecuciones anteriores (valores de los factores y si falló: 1 o 0)
]


def priorizar(casos):
    # TODO: entrena un modelo de predicción con HISTORIAL (por ejemplo con scikit-learn) y combina su
    #       probabilidad de falla con el riesgo para ordenar los casos.
    raise NotImplementedError("Implementa la priorización con aprendizaje")


if __name__ == "__main__":
    casos = priorizar(generar_pairwise())
    for c in casos:
        print(c)
    with open("combinatoria.json", "w", encoding="utf-8") as f:
        json.dump({"casos": casos}, f, ensure_ascii=False, indent=2)
