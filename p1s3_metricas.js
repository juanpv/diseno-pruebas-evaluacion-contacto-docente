// Parte 1 · Sección 3: métricas avanzadas de calidad de las pruebas.
// Complejidad ciclomática por prueba, pruebas inestables (flaky), tiempo de ejecución y relación cobertura/defectos.
// Ejecutar: node p1s3_metricas.js   (antes: npm run cobertura y npm run mutacion)
const fs = require('fs'); // leer y escribir archivos
const Jasmine = require('jasmine'); // ejecutar Jasmine desde código

const ARCHIVOS = ['p1s1_framework_hibrido.spec.js', 'p1s2_busqueda_avanzada.spec.js']; // pruebas a medir
const REPETICIONES = 5; // veces que se ejecuta cada suite para detectar inestabilidad

// ---------------- 1. Complejidad ciclomática por prueba ----------------
function complejidadPorPrueba(archivo) {
  // TODO: separa el archivo en pruebas (cada it(...)) y cuenta sus puntos de decisión (McCabe).
  return []; // lista de { archivo, prueba, ciclomatica }
}

// ---------------- 2 y 3. Inestabilidad y tiempo de ejecución ----------------
async function ejecutarVarias() {
  const historial = {}; // nombre de la prueba → { estados: [], tiempos: [] }
  for (let i = 0; i < REPETICIONES; i++) { // repite la suite
    const j = new Jasmine(); // un ejecutor nuevo cada vez
    j.loadConfig({ spec_dir: '.', spec_files: ARCHIVOS, random: true }); // orden aleatorio
    j.exitOnCompletion = false; // no cerrar el proceso al terminar
    j.env.clearReporters(); // sin salida en consola
    j.env.addReporter({ specDone: (r) => { // se llama al terminar cada prueba
      const h = (historial[r.fullName] ??= { estados: [], tiempos: [] });
      h.estados.push(r.status); // passed / failed
      h.tiempos.push(r.duration ?? 0); // milisegundos
    } });
    await j.execute(); // ejecuta y espera
    ARCHIVOS.forEach((a) => delete require.cache[require.resolve('./' + a)]); // recarga en la siguiente vuelta
  }
  // TODO: con el historial, decide qué prueba es inestable y calcula su tiempo promedio.
  return []; // lista de { prueba, inestable, fallas, tiempo_ms }
}

// ---------------- 4. Relación cobertura / defectos detectados ----------------
function coberturaVsDefectos() {
  // TODO: lee coverage/coverage-summary.json (c8) y reports/mutation/mutation.json (Stryker)
  //       y relaciona la cobertura con los mutantes (defectos sembrados) que tus pruebas detectaron.
  return [];
}

(async () => {
  const metricas = {
    complejidad: ARCHIVOS.flatMap(complejidadPorPrueba),
    ejecucion: await ejecutarVarias(),
    cobertura_vs_defectos: coberturaVsDefectos(),
  };
  fs.writeFileSync('metricas.json', JSON.stringify(metricas, null, 2)); // lo usa el dashboard
  console.log(metricas);
  if (!metricas.complejidad.length || !metricas.ejecucion.length) { // aún faltan los TODO
    console.error('Faltan métricas por implementar');
    process.exit(1);
  }
})();
