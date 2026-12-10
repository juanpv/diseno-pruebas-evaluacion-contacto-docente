# Parte 3 · Sección 1 (herramienta 3: Selenium WebDriver con Python y Chrome).
# Los mismos 6 casos de Selenium IDE, escritos en código con el patrón Page Object.
# Ejecutar: python p3s1_webdriver.py   (BASE_URL permite probar una versión con defectos sembrados)
import os
import subprocess
import sys

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

sys.stdout.reconfigure(encoding="utf-8")
BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000")


class PaginaCheckout:
    """Page Object: los localizadores viven en un solo lugar; si la página cambia, se corrige aquí."""
    def __init__(self, driver):
        self.d = driver

    def abrir(self):
        self.d.get(f"{BASE_URL}/web/checkout.html")
        return self

    def llenar(self, precio, cantidad, envio, cupon):
        for campo, valor in (("precio", precio), ("cantidad", cantidad)):
            caja = self.d.find_element(By.ID, campo)
            caja.clear()
            caja.send_keys(str(valor))
        Select(self.d.find_element(By.ID, "envio")).select_by_value(envio)
        Select(self.d.find_element(By.ID, "cupon")).select_by_value(cupon)
        self.d.find_element(By.ID, "calcular").click()
        return self

    def total(self):
        return self.d.find_element(By.ID, "total").text

    def mensaje(self):
        return self.d.find_element(By.ID, "mensaje").text


def cp1(p): assert p.llenar(50, 1, "estandar", "ninguno").total() == "60.50"
def cp2(p): assert p.llenar(50, 1, "express", "porcentaje").total() == "59.75"
def cp3(p): assert p.llenar(50, 1, "retiro", "fijo").total() == "49.45"
def cp4(p): assert p.llenar(50, 1, "express", "envio_gratis").total() == "57.50"
def cp5(p):
    p.llenar(50, 1, "retiro", "envio_gratis")
    assert (p.total(), p.mensaje()) == ("57.50", "Cupón no aplicable")
def cp6(p):
    p.llenar(50, 0, "estandar", "ninguno")
    assert (p.total(), p.mensaje()) == ("—", "Datos inválidos")


CASOS = {"CP1 estandar sin cupon": cp1, "CP2 express porcentaje": cp2, "CP3 retiro fijo": cp3,
         "CP4 express envio gratis": cp4, "CP5 retiro envio gratis": cp5, "CP6 cantidad invalida": cp6}


def ejecutar(driver=None):
    """Ejecuta los 6 casos y devuelve {caso: True si pasó}."""
    propio = driver is None
    if propio:
        opciones = webdriver.ChromeOptions()
        opciones.add_argument("--headless=new")
        opciones.add_argument("--log-level=3")                       # sin los avisos internos de Chrome en la consola
        opciones.add_experimental_option("excludeSwitches", ["enable-logging"])
        driver = webdriver.Chrome(options=opciones,                   # Selenium Manager descarga el driver correcto
                                  service=Service(log_output=subprocess.DEVNULL))
    resultados = {}
    try:
        for nombre, caso in CASOS.items():
            try:
                caso(PaginaCheckout(driver).abrir())
                resultados[nombre] = True
            except (AssertionError, WebDriverException):   # un elemento que ya no existe también es una falla
                resultados[nombre] = False
    finally:
        if propio:
            driver.quit()
    return resultados


if __name__ == "__main__":
    r = ejecutar()
    for nombre, ok in r.items():
        print(f"{'✓' if ok else '✗'} {nombre}")
    print(f"{sum(r.values())} de {len(r)} casos pasan")
    sys.exit(0 if all(r.values()) else 1)
