# Parte 3 · Sección 1: comparación codeless vs. tradicional con estadística.
# Selenium IDE (codeless) vs. Jasmine (implementación propia) vs. Selenium WebDriver.
# Ejecutar: python p3s1_comparacion.py
import json                                         # guardar el resultado para el dashboard

from scipy import stats                             # pruebas de hipótesis y correlación

# ---------------- Tus mediciones: automatiza los mismos casos con cada herramienta y anota ----------------
DATOS = {  # TODO: llena cada lista con lo que midas (un valor por caso de prueba)
    "Selenium IDE": {"desarrollo_min": [], "mantenimiento_min_mes": [], "defectos": []},
    "Jasmine": {"desarrollo_min": [], "mantenimiento_min_mes": [], "defectos": []},
    "Selenium WebDriver": {"desarrollo_min": [], "mantenimiento_min_mes": [], "defectos": []},
}


def roi(datos):
    # TODO: calcula el ROI a 6 meses: (beneficio − costo) / costo. Explica tus supuestos de costo y beneficio.
    raise NotImplementedError("Implementa el ROI")


if __name__ == "__main__":
    if not DATOS["Jasmine"]["desarrollo_min"]:
        raise SystemExit("Primero registra tus mediciones en DATOS")
    resumen = {}
    # TODO: media y varianza de cada herramienta, ROI, una prueba de hipótesis (por ejemplo stats.f_oneway)
    #       y una correlación (por ejemplo stats.pearsonr). Guarda todo en «resumen».
    with open("comparacion.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
