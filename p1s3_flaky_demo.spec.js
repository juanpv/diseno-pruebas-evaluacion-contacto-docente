// Parte 1 · Sección 3 (demostración): una prueba inestable a propósito, para comprobar que p1s3_metricas.js la detecta.
// No está en jasmine.json: no forma parte de la suite real ni del pipeline, solo de la medición de inestabilidad.
// Causa típica de inestabilidad: dos pruebas comparten estado y el resultado depende del orden en que se ejecutan.

const carrito = []; // estado compartido entre pruebas (mala práctica que causa la inestabilidad)

describe('Demostración de prueba inestable (flaky)', () => {
  it('agrega un producto al carrito', () => {
    carrito.push({ precio: 10, cantidad: 1 }); // modifica el estado compartido y no lo limpia
    expect(carrito.length).toBeGreaterThan(0);
  });
  it('un carrito nuevo está vacío', () => {
    expect(carrito.length).toBe(0); // pasa solo si se ejecuta ANTES que la prueba anterior
  });
});
