// Parte 2 · Sección 2: ejecutor de pruebas sin código.
// Lee casos_sin_codigo.csv y prueba cada fila contra la búsqueda binaria: quien no programa agrega un caso
// escribiendo una fila nueva en la tabla (descripcion;lista;valor;esperado), sin tocar código.
// Ejecutar: node p2s2_sin_codigo.js
const fs = require('fs');

// El archivo p1s2 también define pruebas de Jasmine; aquí solo se necesita la función, así que se omiten.
Object.assign(global, { describe: () => {}, it: () => {}, beforeEach: () => {}, expect: () => {} });
const { busquedaBinaria } = require('./p1s2_busqueda_avanzada.spec.js');

const [cabecera, ...filas] = fs.readFileSync('casos_sin_codigo.csv', 'utf-8').trim().split(/\r?\n/);
const columnas = cabecera.split(';');
const resultados = filas.map((linea) => {
  const caso = Object.fromEntries(linea.split(';').map((v, i) => [columnas[i], v.trim()]));
  const lista = caso.lista ? caso.lista.split(/\s+/).map(Number) : [];      // "1 3 5" → [1, 3, 5]
  const obtenido = busquedaBinaria(lista, Number(caso.valor));
  const ok = obtenido === Number(caso.esperado);
  console.log(`${ok ? '✓' : '✗'} ${caso.descripcion.padEnd(30)} [${lista.join(', ')}] buscar ${caso.valor} → ${obtenido}` +
    (ok ? '' : ` (se esperaba ${caso.esperado})`));
  return { ...caso, obtenido, ok };
});
const fallidos = resultados.filter((r) => !r.ok).length;
console.log(`\n${resultados.length - fallidos} de ${resultados.length} casos de la tabla pasan`);
fs.writeFileSync('sin_codigo.json', JSON.stringify(resultados, null, 2));
process.exit(fallidos ? 1 : 0);                    // el pipeline falla si alguna fila falla
