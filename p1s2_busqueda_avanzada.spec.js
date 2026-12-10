// Parte 1 · Sección 2: la búsqueda binaria del Autónomo 1 con pruebas basadas en propiedades,
// de contrato y de mutación.
// Ejecutar: npx jasmine p1s2_busqueda_avanzada.spec.js   ·   mutación: npx stryker run
const fc = require('fast-check'); // librería de pruebas basadas en propiedades

function busquedaBinaria(lista, valor) { // pega aquí tu función del Autónomo 1
  // TODO: tu implementación comentada línea a línea
  throw new Error('Pega tu búsqueda binaria del Autónomo 1');
}
// Stryker disable all : desde aquí son pruebas; Stryker solo muta la función de arriba

// ---------------- Contrato: precondiciones y postcondiciones ----------------
function conContrato(lista, valor) { // envuelve la función y verifica el contrato
  // TODO: comprueba las precondiciones (¿qué debe cumplir la entrada?), llama a busquedaBinaria
  //       y comprueba la postcondición (¿qué debe cumplir el resultado?). Lanza un Error si no se cumple.
  return busquedaBinaria(lista, valor);
}

const listaOrdenada = fc.array(fc.integer({ min: -50, max: 50 })).map((l) => l.sort((a, b) => a - b)); // generador

describe('Búsqueda binaria · pruebas basadas en propiedades', () => {
  it('si devuelve una posición, en esa posición está el valor', () => {
    fc.assert(fc.property(listaOrdenada, fc.integer({ min: -50, max: 50 }), (l, v) => {
      const r = busquedaBinaria(l, v); // se ejecuta con cientos de listas generadas
      return r === -1 || l[r] === v; // propiedad que siempre debe cumplirse
    }));
  });
  // TODO: agrega otras propiedades
});

describe('Búsqueda binaria · pruebas de contrato', () => {
  // TODO: pruebas que verifiquen que conContrato acepta entradas válidas y rechaza las inválidas
});

module.exports = { busquedaBinaria };
