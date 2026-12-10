// Parte 3 · Sección 1 (herramienta 2: Jasmine, implementación propia en código).
// Los mismos 6 casos grabados en Selenium IDE, probados directamente sobre la lógica de web/checkout.js.
// Ejecutar: npx jasmine p3s1_jasmine.spec.js   (CHECKOUT_JS permite probar una versión con defectos sembrados)
const path = require('path');
const { calcular } = require(path.resolve(process.env.CHECKOUT_JS || './web/checkout.js'));

describe('P3·S1 · checkout con Jasmine', () => {
  it('CP1 estandar sin cupon', () => {
    expect(calcular(50, 1, 'estandar', 'ninguno').total).toBe(60.5);
  });
  it('CP2 express porcentaje', () => {
    expect(calcular(50, 1, 'express', 'porcentaje').total).toBe(59.75);
  });
  it('CP3 retiro fijo', () => {
    expect(calcular(50, 1, 'retiro', 'fijo').total).toBe(49.45);
  });
  it('CP4 express envio gratis', () => {
    expect(calcular(50, 1, 'express', 'envio_gratis').total).toBe(57.5);
  });
  it('CP5 retiro envio gratis', () => {
    expect(calcular(50, 1, 'retiro', 'envio_gratis')).toEqual({ total: 57.5, mensaje: 'Cupón no aplicable' });
  });
  it('CP6 cantidad invalida', () => {
    expect(calcular(50, 0, 'estandar', 'ninguno')).toEqual({ total: null, mensaje: 'Datos inválidos' });
  });
});
