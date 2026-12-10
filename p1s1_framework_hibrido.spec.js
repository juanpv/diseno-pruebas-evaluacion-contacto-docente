// Parte 1 · Sección 1: mini-framework híbrido sobre Jasmine.
// Agrega a Jasmine: espías personalizados, pruebas de integración automáticas y datos generados según el tipo.
// Ejecutar: npx jasmine p1s1_framework_hibrido.spec.js

// ---------------- Sistema bajo prueba: el checkout de la tienda del Autónomo 2 ----------------
const subtotal = (items) => items.reduce((suma, i) => suma + i.precio * i.cantidad, 0); // suma precio × cantidad
const conIva = (valor) => valor * 1.15;                                // agrega el IVA del 15 %
const redondear = (valor) => Math.round(valor * 100) / 100;            // deja 2 decimales
const ENVIO = { estandar: 3, express: 8, retiro: 0 };                  // costo de envío en USD (Autónomo 2)
function descuento(valor, cupon) {                                     // regla de cupones del Autónomo 2
  if (cupon === 'porcentaje') return valor * 0.10;                     // 10 % del subtotal
  if (cupon === 'fijo') return Math.min(7, valor);                     // USD 7, sin dejar el total negativo
  return 0;                                                            // sin cupón o envío gratis: no descuenta del subtotal
}
function totalPedido(items, envio = 'estandar', cupon = 'ninguno') {   // total = (subtotal − descuento) con IVA + envío
  const base = subtotal(items) - descuento(subtotal(items), cupon);    // subtotal con el cupón aplicado
  const costoEnvio = cupon === 'envio_gratis' ? 0 : ENVIO[envio];      // el cupón de envío gratis anula el envío
  return redondear(conIva(base) + costoEnvio);                         // el IVA no se cobra sobre el envío
}
function procesarPedido(items, notificar) {                            // calcula el total y avisa al cliente
  const total = redondear(conIva(subtotal(items)));                    // integra los tres módulos
  notificar(`Total a pagar: ${total}`);                                // dependencia externa (correo, SMS…)
  return total;                                                        // devuelve el total
}
// Stryker disable all : desde aquí es el framework y sus pruebas; Stryker solo muta el checkout de arriba

// ---------------- 1. Espía personalizado ----------------
function espia(implementacion = () => undefined) {                     // crea un doble de prueba
  let actual = implementacion;                                         // comportamiento que se ejecuta al llamar al espía
  const llamadas = [];                                                 // historial: una entrada por cada llamada
  function doble(...args) {                                            // la función que recibe el código bajo prueba
    const registro = { args, resultado: undefined, error: null };      // lo que se anota de esta llamada
    llamadas.push(registro);                                           // se guarda antes de ejecutar (aunque falle)
    try {
      registro.resultado = actual(...args);                            // ejecuta el comportamiento configurado
      return registro.resultado;                                       // y devuelve lo mismo que devolvería
    } catch (e) {
      registro.error = e;                                              // anota el error para poder verificarlo
      throw e;                                                         // y lo vuelve a lanzar, como el original
    }
  }
  doble.llamadas = llamadas;                                           // acceso directo al historial completo
  doble.veces = () => llamadas.length;                                 // cuántas veces se llamó
  doble.llamadaCon = (...esperados) =>                                 // ¿alguna llamada tuvo exactamente estos argumentos?
    llamadas.some((l) => JSON.stringify(l.args) === JSON.stringify(esperados));
  doble.ultima = () => llamadas[llamadas.length - 1];                  // la última llamada (o undefined)
  doble.devolver = (valor) => { actual = () => valor; return doble; }; // cambia la respuesta (stub) y permite encadenar
  doble.lanzar = (mensaje) => { actual = () => { throw new Error(mensaje); }; return doble; }; // simula una falla
  doble.reiniciar = () => { llamadas.length = 0; return doble; };      // borra el historial
  return doble;                                                        // el espía se usa como una función normal
}

// Matchers propios: así el espía se integra con expect() de Jasmine y los mensajes de falla son claros.
const matchersDelEspia = {
  toHaberSidoLlamadoVeces: () => ({                                    // expect(espia).toHaberSidoLlamadoVeces(n)
    compare: (doble, n) => ({
      pass: doble.veces() === n,                                       // pasa si coincide el número de llamadas
      message: `Se esperaban ${n} llamadas y hubo ${doble.veces()}`,   // mensaje cuando falla
    }),
  }),
  toHaberSidoLlamadoCon: () => ({                                      // expect(espia).toHaberSidoLlamadoCon(...args)
    compare: (doble, ...args) => ({
      pass: doble.llamadaCon(...args),                                 // pasa si alguna llamada coincide
      message: `Ninguna llamada tuvo ${JSON.stringify(args)}; hubo ${JSON.stringify(doble.llamadas.map((l) => l.args))}`,
    }),
  }),
};

// ---------------- 2. Generación automática de datos según el tipo ----------------
function azar(semilla) {                                               // generador pseudoaleatorio con semilla (mulberry32)
  let s = semilla >>> 0;                                               // estado interno de 32 bits
  return () => {                                                       // cada llamada devuelve un número en [0, 1)
    s = (s + 0x6d2b79f5) >>> 0;                                        // avanza el estado
    let t = Math.imul(s ^ (s >>> 15), 1 | s);                          // mezcla los bits
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;                      // lo lleva al rango [0, 1)
  };
}
const SEMILLA = Number(process.env.SEMILLA || 2026);                   // misma semilla = mismos datos (reproducible)
const LETRAS = 'abcdefghijklmnñopqrstuvwxyz';                          // alfabeto para generar textos
const GENERADORES = {                                                  // tipo → cómo crear un valor de ese tipo
  entero: (r) => Math.floor(r() * 201) - 100,                          // entero entre −100 y 100
  decimal: (r) => Math.round(r() * 100000) / 100,                      // precio entre 0 y 1000 con 2 decimales
  cantidad: (r) => 1 + Math.floor(r() * 10),                           // unidades de 1 a 10
  texto: (r) => Array.from({ length: 1 + Math.floor(r() * 8) }, () => LETRAS[Math.floor(r() * LETRAS.length)]).join(''),
  item: (r) => ({ precio: GENERADORES.decimal(r), cantidad: GENERADORES.cantidad(r) }), // línea del carrito
  pedido: (r) => Array.from({ length: 1 + Math.floor(r() * 5) }, () => GENERADORES.item(r)), // carrito de 1 a 5 ítems
  envio: (r) => Object.keys(ENVIO)[Math.floor(r() * 3)],               // estandar, express o retiro
  cupon: (r) => ['ninguno', 'porcentaje', 'fijo', 'envio_gratis'][Math.floor(r() * 4)], // cupones del Autónomo 2
};
function generar(tipo, cantidad = 100, semilla = SEMILLA) {            // genera «cantidad» valores del tipo
  const crear = GENERADORES[tipo];                                     // busca el generador del tipo pedido
  if (!crear) throw new Error(`Tipo no soportado: ${tipo}`);           // un tipo desconocido es un error del test
  const r = azar(semilla + tipo.length);                               // cada tipo tiene su propia secuencia
  return Array.from({ length: cantidad }, () => crear(r));             // lista de valores generados
}

// ---------------- 3. Integración automática ----------------
function integracionAutomatica(nombre, modulos, casos) {               // prueba una cadena de módulos
  describe(`Integración automática · ${nombre}`, () => {               // un grupo por cadena
    casos.forEach(([entrada, esperado], i) => {                        // un it() por cada caso [entrada, esperado]
      it(`caso ${i + 1}: espera ${esperado}`, () => {
        const salida = modulos.reduce((valor, modulo) => modulo(valor), entrada); // la salida de uno entra al siguiente
        expect(salida).toBeCloseTo(esperado, 2);                       // compara con 2 decimales
      });
    });
  });
}

// ---------------- Pruebas ----------------
describe('Framework híbrido · espía personalizado', () => {
  beforeEach(() => jasmine.addMatchers(matchersDelEspia));             // registra los matchers propios en Jasmine
  it('el espía registra la notificación del pedido', () => {
    const notificar = espia();                                         // reemplaza el envío real
    const total = procesarPedido([{ precio: 10, cantidad: 2 }], notificar);
    expect(total).toBe(23);                                            // 20 + 15 % de IVA
    expect(notificar.veces()).toBe(1);                                 // se notificó una sola vez
    expect(notificar).toHaberSidoLlamadoCon('Total a pagar: 23');      // y con el mensaje correcto
  });
  it('el espía como stub devuelve lo que le indicamos', () => {
    const pasarela = espia().devolver({ aprobado: true });             // simula la respuesta de una pasarela de pago
    expect(pasarela(23)).toEqual({ aprobado: true });                  // responde lo configurado
    expect(pasarela).toHaberSidoLlamadoVeces(1);                       // matcher propio
  });
  it('el espía simula una falla del servicio de correo y la anota', () => {
    const notificar = espia().lanzar('Servidor de correo caído');      // la dependencia externa falla
    expect(() => procesarPedido([{ precio: 5, cantidad: 1 }], notificar)).toThrowError('Servidor de correo caído');
    expect(notificar.ultima().error.message).toBe('Servidor de correo caído'); // la falla quedó registrada
  });
});

describe('Framework híbrido · pruebas generadas por tipo', () => {
  it('genera 100 valores del tipo pedido', () => {
    expect(generar('decimal').length).toBe(100);
    expect(generar('pedido').length).toBe(100);
  });
  it('la misma semilla produce los mismos datos (reproducible)', () => {
    expect(generar('pedido', 5, 7)).toEqual(generar('pedido', 5, 7));
  });
  it('propiedad: el subtotal de cualquier pedido generado nunca es negativo', () => {
    generar('pedido').forEach((p) => expect(subtotal(p)).toBeGreaterThanOrEqual(0));
  });
  it('propiedad: el total redondeado tiene como máximo 2 decimales', () => {
    const envios = generar('envio'); const cupones = generar('cupon'); // un envío y un cupón por pedido
    generar('pedido').forEach((p, i) => {
      const t = totalPedido(p, envios[i], cupones[i]);
      expect(Math.round(t * 100) / 100).toBe(t);                       // redondear otra vez no cambia nada
    });
  });
  it('sin indicar envío ni cupón se usa envío estándar y ningún cupón', () => {
    expect(totalPedido([{ precio: 50, cantidad: 1 }])).toBe(60.5); // 57,50 con IVA + 3 de envío estándar
  });
  it('propiedad: un cupón nunca hace que el total sea mayor que sin cupón', () => {
    const envios = generar('envio'); const cupones = generar('cupon');
    generar('pedido').forEach((p, i) => {
      expect(totalPedido(p, envios[i], cupones[i])).toBeLessThanOrEqual(totalPedido(p, envios[i], 'ninguno'));
    });
  });
});

// Cadenas de módulos: subtotal → IVA → redondeo, y el checkout completo con envío y cupón.
integracionAutomatica('subtotal → IVA → redondeo', [subtotal, conIva, redondear], [
  [[{ precio: 10, cantidad: 2 }], 23],
  [[{ precio: 50, cantidad: 1 }], 57.5],
  [[{ precio: 19.99, cantidad: 3 }, { precio: 0.5, cantidad: 4 }], 71.27],
  [[], 0],
]);
integracionAutomatica('checkout con envío y cupón (Autónomo 2)', [(c) => totalPedido(c.items, c.envio, c.cupon)], [
  [{ items: [{ precio: 50, cantidad: 1 }], envio: 'estandar', cupon: 'ninguno' }, 60.5],
  [{ items: [{ precio: 50, cantidad: 1 }], envio: 'express', cupon: 'porcentaje' }, 59.75],
  [{ items: [{ precio: 50, cantidad: 1 }], envio: 'retiro', cupon: 'fijo' }, 49.45],
  [{ items: [{ precio: 50, cantidad: 1 }], envio: 'express', cupon: 'envio_gratis' }, 57.5],
]);

module.exports = { espia, generar, integracionAutomatica, totalPedido };
