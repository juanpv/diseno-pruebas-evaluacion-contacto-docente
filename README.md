# Evaluación en Contacto con el Docente · Expansión y síntesis de testing avanzado

Diseño de Pruebas, Control de Calidad y Mantenimiento · UIDE · Juan Valencia

Sistema bajo prueba: el proceso de pago (checkout) de la tienda en línea del Autónomo 2, con IVA del 15 %, envío (estándar USD 3, express USD 8, retiro USD 0) y cupones.

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/juanpv/diseno-pruebas-evaluacion-contacto-docente/blob/master/Valencia_Juan_Evaluacion_Contacto_Colab.ipynb)

## Contenido

| Parte | Archivo | Qué hace |
|---|---|---|
| P1·S1 | `p1s1_framework_hibrido.spec.js` | Framework híbrido sobre Jasmine: espía propio, generación por tipo e integración automática |
| P1·S2 | `p1s2_busqueda_avanzada.spec.js` | Búsqueda binaria con propiedades (fast-check), contratos y mutación (Stryker) |
| P1·S3 | `p1s3_metricas.js` | Complejidad por prueba, pruebas inestables, tiempos y cobertura frente a defectos |
| P2·S1 | `p2s1_combinatoria.py` | Pares (pairwise), riesgo y Random Forest; comparación con APFD |
| P2·S2 | `p2s2_pipeline.py` | Pipeline de 10 etapas que genera `dashboard.html` |
| P2·S2 | `casos_sin_codigo.csv`, `p2s2_sin_codigo.js` | Casos sin código desde una tabla CSV |
| P3·S1 | `p3s1_selenium_ide.side`, `p3s1_jasmine.spec.js`, `p3s1_webdriver.py`, `p3s1_defectos.py`, `p3s1_comparacion.py` | Mismos 6 casos en Selenium IDE, Jasmine y WebDriver; 10 defectos sembrados, ANOVA, Pearson y ROI |
| P3·S2 | `p3s2_historial.js`, `p3s2_modelo_confiabilidad.py` | Historial de fallas por módulo y modelo Goel-Okumoto + Musa-Okumoto |

## Cómo ejecutarlo

```bash
npm install
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # en Linux/macOS: .venv/bin/pip
python p2s2_pipeline.py      # ejecuta todo y genera dashboard.html
```

La etapa de Selenium necesita Chrome; si no está (por ejemplo, en Colab), el pipeline la omite y usa la última medición guardada en `p3s1_defectos.json`.
