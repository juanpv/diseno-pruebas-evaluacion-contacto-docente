// Página bajo prueba de la Parte 3: el checkout de la tienda del Autónomo 2.
// La misma lógica se prueba de tres formas: Selenium IDE (sin código), Jasmine y Selenium WebDriver.
(function (raiz) {
  const IVA = 0.15;                                           // 15 % sobre el subtotal con descuento
  const ENVIO = { estandar: 3, express: 8, retiro: 0 };       // USD
  function calcular(precio, cantidad, envio, cupon) {         // devuelve { total, mensaje }
    if (!(precio > 0) || !(cantidad >= 1)) return { total: null, mensaje: 'Datos inválidos' };
    const subtotal = precio * cantidad;
    let descuento = 0;
    if (cupon === 'porcentaje') descuento = subtotal * 0.10;  // 10 %
    if (cupon === 'fijo') descuento = Math.min(7, subtotal);  // USD 7 sin pasar de cero
    let costoEnvio = ENVIO[envio];
    let mensaje = '';
    if (cupon === 'envio_gratis') {
      if (costoEnvio === 0) mensaje = 'Cupón no aplicable';   // no hay envío que descontar
      costoEnvio = 0;
    }
    const total = Math.round(((subtotal - descuento) * (1 + IVA) + costoEnvio) * 100) / 100;
    return { total, mensaje };
  }
  // Stryker disable all : desde aquí es la conexión con la página; la prueban Selenium IDE y WebDriver, no Jasmine
  if (typeof module !== 'undefined') module.exports = { calcular }; // para Jasmine (Node)
  if (typeof document === 'undefined') return;                // en Node no hay página
  document.getElementById('calcular').addEventListener('click', () => {
    const valor = (id) => document.getElementById(id).value;
    const r = calcular(Number(valor('precio')), Number(valor('cantidad')), valor('envio'), valor('cupon'));
    document.getElementById('total').textContent = r.total === null ? '—' : r.total.toFixed(2);
    document.getElementById('mensaje').textContent = r.mensaje;
  });
})(this);
