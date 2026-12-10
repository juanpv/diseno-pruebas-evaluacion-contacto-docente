// Parte 1 · Sección 1: mini-framework híbrido sobre Jasmine.
// Agrega a Jasmine: espías personalizados, pruebas de integración automáticas y datos generados según el tipo.
// Ejecutar: npx jasmine p1s1_framework_hibrido.spec.js

// ---------------- Sistema bajo prueba: una tienda pequeña (puedes usar el tuyo) ----------------
const subtotal = (items) => items.reduce((suma, i) => suma + i.precio * i.cantidad, 0); // suma precio × cantidad
const conIva = (valor) => valor * 1.15;                                // agrega el IVA del 15 %
const redondear = (valor) => Math.round(valor * 100) / 100;            // deja 2 decimales
function procesarPedido(items, notificar) {                            // calcula el total y avisa al cliente
  const total = redondear(conIva(subtotal(items)));                    // integra los tres módulos
  notificar(`Total a pagar: ${total}`);                                // dependencia externa (correo, SMS…)
  return total;                                                        // devuelve el total
}

// ---------------- 1. Espía personalizado ----------------
function espia(implementacion = () => undefined) {                     // crea un doble de prueba
  // TODO: devuelve una función que guarde cada llamada (argumentos y resultado) y que tenga
  //       métodos propios, por ejemplo veces() y llamadaCon(...args). Comenta cada línea.
  throw new Error('Implementa el espía personalizado');
}

// ---------------- 2. Generación automática de datos según el tipo ----------------
function generar(tipo, cantidad = 100) {                               // genera «cantidad» valores del tipo
  // TODO: según el tipo ('entero', 'decimal', 'item'…) devuelve una lista de valores al azar.
  throw new Error('Implementa el generador por tipo');
}

// ---------------- 3. Integración automática ----------------
function integracionAutomatica(nombre, modulos, casos) {               // prueba una cadena de módulos
  // TODO: crea un describe() con un it() por cada caso [entrada, esperado], pasando la salida
  //       de cada módulo como entrada del siguiente.
}

// ---------------- Pruebas (agrega las tuyas) ----------------
describe('Framework híbrido', () => {
  it('el espía registra la notificación del pedido', () => {
    const notificar = espia();                                         // reemplaza el envío real
    const total = procesarPedido([{ precio: 10, cantidad: 2 }], notificar);
    expect(total).toBe(23);
    expect(notificar.veces()).toBe(1);                                 // se notificó una sola vez
  });
  it('genera 100 valores del tipo pedido', () => {
    expect(generar('decimal').length).toBe(100);
  });
  // TODO: pruebas que usen los valores generados (propiedades) y una llamada a integracionAutomatica(...)
});
