// Parte 1 · Sección 2: la búsqueda binaria del Autónomo 1 con pruebas basadas en propiedades,
// de contrato y de mutación.
// Ejecutar: npx jasmine p1s2_busqueda_avanzada.spec.js   ·   mutación: npx stryker run
const fc = require('fast-check'); // librería de pruebas basadas en propiedades

function busquedaBinaria(lista, valor) { // recibe una lista ordenada y el valor que buscamos (Autónomo 1)
  let inicio = 0; // índice del primer elemento del rango donde todavía puede estar el valor
  let fin = lista.length - 1; // índice del último elemento de ese rango (-1 si la lista está vacía)
  while (inicio <= fin) { // mientras el rango tenga al menos un elemento seguimos buscando
    const medio = Math.floor((inicio + fin) / 2); // posición central del rango (redondeada hacia abajo)
    if (lista[medio] === valor) { // si el elemento central es el buscado...
      return medio; // ...devolvemos su posición y terminamos
    } else if (lista[medio] < valor) { // si el central es menor, el valor solo puede estar a la derecha
      inicio = medio + 1; // descartamos la mitad izquierda (incluido el central)
    } else { // si el central es mayor, el valor solo puede estar a la izquierda
      fin = medio - 1; // descartamos la mitad derecha (incluido el central)
    }
  }
  return -1; // el rango quedó vacío: el valor no está en la lista
}
// Stryker disable all : desde aquí son pruebas; Stryker solo muta la función de arriba

// ---------------- Contrato: precondiciones y postcondiciones ----------------
class ErrorDeContrato extends Error {} // tipo propio para distinguir una violación de contrato de otro error

function conContrato(lista, valor, buscar = busquedaBinaria) { // envuelve la función y verifica el contrato
  // Precondiciones: lo que debe cumplir quien llama a la función.
  if (!Array.isArray(lista)) throw new ErrorDeContrato('pre: la lista debe ser un arreglo');
  if (!lista.every(Number.isFinite)) throw new ErrorDeContrato('pre: la lista solo puede tener números');
  if (lista.some((x, i) => i > 0 && lista[i - 1] > x)) throw new ErrorDeContrato('pre: la lista debe estar ordenada');
  if (!Number.isFinite(valor)) throw new ErrorDeContrato('pre: el valor debe ser un número');
  const r = buscar(lista, valor); // llamada real a la implementación
  // Postcondiciones: lo que la función garantiza a cambio.
  if (!Number.isInteger(r) || r < -1 || r >= lista.length) throw new ErrorDeContrato(`post: índice fuera de rango (${r})`);
  if (r >= 0 && lista[r] !== valor) throw new ErrorDeContrato(`post: en la posición ${r} no está el valor`);
  if (r === -1 && lista.includes(valor)) throw new ErrorDeContrato('post: devolvió -1 pero el valor sí estaba');
  return r; // si todo se cumple, devuelve el mismo resultado
}

const numero = fc.integer({ min: -50, max: 50 }); // valores pequeños para que haya repetidos y coincidencias
const listaOrdenada = fc.array(numero, { maxLength: 40 }).map((l) => l.sort((a, b) => a - b)); // generador

describe('Búsqueda binaria · pruebas basadas en propiedades', () => {
  it('si devuelve una posición, en esa posición está el valor', () => {
    fc.assert(fc.property(listaOrdenada, numero, (l, v) => {
      const r = busquedaBinaria(l, v); // se ejecuta con cientos de listas generadas
      return r === -1 || l[r] === v; // propiedad que siempre debe cumplirse
    }));
  });
  it('devuelve -1 si y solo si el valor no está (oráculo: búsqueda lineal)', () => {
    fc.assert(fc.property(listaOrdenada, numero, (l, v) => (busquedaBinaria(l, v) === -1) === !l.includes(v)));
  });
  it('encuentra cualquier elemento que sí está en la lista', () => {
    fc.assert(fc.property(listaOrdenada.filter((l) => l.length > 0), fc.nat(), (l, k) => {
      const v = l[k % l.length]; // elige un elemento que con seguridad está
      return l[busquedaBinaria(l, v)] === v;
    }));
  });
  it('el resultado siempre es un índice válido o -1', () => {
    fc.assert(fc.property(listaOrdenada, numero, (l, v) => {
      const r = busquedaBinaria(l, v);
      return Number.isInteger(r) && r >= -1 && r < l.length;
    }));
  });
  it('nunca lee posiciones fuera de la lista', () => {
    fc.assert(fc.property(listaOrdenada, numero, (l, v) => {
      const leidas = []; // índices que la función consulta
      const vigilada = new Proxy(l, { get: (obj, prop) => { // Proxy: intercepta cada lectura lista[i]
        if (/^-?\d+$/.test(String(prop))) leidas.push(Number(prop)); // solo anota los accesos por índice
        return obj[prop];
      } });
      busquedaBinaria(vigilada, v);
      return leidas.every((i) => i >= 0 && i < l.length); // todas las lecturas dentro de los límites
    }));
  });
  it('no modifica la lista que recibe', () => {
    fc.assert(fc.property(listaOrdenada, numero, (l, v) => {
      const copia = [...l]; // se guarda una copia antes de buscar
      busquedaBinaria(l, v);
      return JSON.stringify(copia) === JSON.stringify(l);
    }));
  });
});

describe('Búsqueda binaria · pruebas de contrato', () => {
  it('acepta entradas válidas y respeta la postcondición en 1000 casos', () => {
    fc.assert(fc.property(listaOrdenada, numero, (l, v) => { conContrato(l, v); return true; }), { numRuns: 1000 });
  });
  it('rechaza una lista desordenada', () => {
    expect(() => conContrato([5, 1, 3], 3)).toThrowMatching((e) => e instanceof ErrorDeContrato && /ordenada/.test(e.message));
  });
  it('rechaza algo que no es un arreglo', () => {
    expect(() => conContrato('1,3,5', 3)).toThrowMatching((e) => e instanceof ErrorDeContrato);
  });
  it('rechaza valores que no son números (NaN, texto)', () => {
    expect(() => conContrato([1, 3, 5], NaN)).toThrowMatching((e) => e instanceof ErrorDeContrato);
    expect(() => conContrato([1, 'a', 5], 3)).toThrowMatching((e) => e instanceof ErrorDeContrato);
  });
  it('detecta una implementación que rompe la postcondición', () => {
    const defectuosa = (lista, valor) => lista.indexOf(valor) + 1; // error típico: posición corrida en 1
    expect(() => conContrato([1, 3, 5], 3, defectuosa)).toThrowMatching((e) => /post/.test(e.message));
  });
});

describe('Búsqueda binaria · casos límite del Autónomo 1', () => {
  const lista = [1, 3, 5, 7, 9]; // misma lista de los autónomos anteriores
  it('encuentra el medio, los extremos y devuelve -1 fuera de rango', () => {
    expect(busquedaBinaria(lista, 5)).toBe(2);
    expect(busquedaBinaria(lista, 1)).toBe(0);
    expect(busquedaBinaria(lista, 9)).toBe(4);
    expect(busquedaBinaria(lista, 0)).toBe(-1);
    expect(busquedaBinaria(lista, 10)).toBe(-1);
    expect(busquedaBinaria([], 3)).toBe(-1);
  });
});

module.exports = { busquedaBinaria, conContrato };
