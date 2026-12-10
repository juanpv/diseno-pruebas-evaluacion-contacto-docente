// Parte 1 · Sección 3: métricas avanzadas de calidad de las pruebas.
// Complejidad ciclomática por prueba, pruebas inestables (flaky), tiempo de ejecución y relación cobertura/defectos.
// Ejecutar: node p1s3_metricas.js   (antes: npm run cobertura y npm run mutacion)
const fs = require('fs'); // leer y escribir archivos
const Jasmine = require('jasmine'); // ejecutar Jasmine desde código

const ARCHIVOS = ['p1s1_framework_hibrido.spec.js', 'p1s2_busqueda_avanzada.spec.js', 'p1s3_flaky_demo.spec.js']; // pruebas a medir
const REPETICIONES = 5; // veces que se ejecuta cada suite para detectar inestabilidad

// ---------------- 1. Complejidad ciclomática por prueba ----------------
function limpiar(codigo) { // quita comentarios y textos para no contar palabras que están dentro de ellos
  return codigo
    .replace(/\/\/.*$/gm, '') // comentarios de una línea
    .replace(/\/\*[\s\S]*?\*\//g, '') // comentarios de bloque
    .replace(/`(?:\\.|[^`\\])*`|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"/g, '""') // textos entre comillas
    .replace(/\/(?![*/])(?:\\.|\[[^\]]*\]|[^/\\\n])+\/[gimsuy]*/g, '/r/'); // expresiones regulares
}
const DECISIONES = [ // puntos de decisión de McCabe que se cuentan dentro de cada prueba
  /\bif\b/g, /\bfor\b/g, /\bwhile\b/g, /\bcase\b/g, /\bcatch\b/g, // estructuras de control
  /&&/g, /\|\|/g, /\?\?/g, /\?(?![.?])/g, // operadores lógicos y ternario
  /\.(?:forEach|every|some|filter|map|reduce)\(/g, // ciclos implícitos (callbacks que recorren datos)
];
function complejidadPorPrueba(archivo) {
  const texto = fs.readFileSync(archivo, 'utf-8'); // contenido original (para leer los nombres)
  const resultado = [];
  const patron = /\bit\(\s*(['"`])((?:\\.|(?!\1).)*)\1\s*,/g; // encuentra cada it('nombre', ...
  let m;
  while ((m = patron.exec(texto))) {
    let i = texto.indexOf('{', patron.lastIndex); // inicio del cuerpo de la prueba
    let nivel = 0; const desde = i; // cuenta llaves para hallar dónde termina el cuerpo
    for (; i < texto.length; i++) {
      if (texto[i] === '{') nivel++;
      else if (texto[i] === '}' && --nivel === 0) break; // llave de cierre del cuerpo
    }
    const cuerpo = limpiar(texto.slice(desde, i + 1)); // solo el código de esta prueba
    const decisiones = DECISIONES.reduce((n, re) => n + (cuerpo.match(re) || []).length, 0);
    resultado.push({ archivo, prueba: m[2], ciclomatica: 1 + decisiones }); // V(G) = decisiones + 1
  }
  return resultado; // lista de { archivo, prueba, ciclomatica }
}

// ---------------- 2 y 3. Inestabilidad y tiempo de ejecución ----------------
async function ejecutarVarias() {
  const historial = {}; // nombre de la prueba → { estados: [], tiempos: [] }
  for (let i = 0; i < REPETICIONES; i++) { // repite la suite
    const j = new Jasmine(); // un ejecutor nuevo cada vez
    j.loadConfig({ spec_dir: '.', spec_files: ARCHIVOS, jsLoader: 'require', env: { random: true } }); // carga con require para poder recargar
    j.seed(String(i + 1)); // orden aleatorio con semilla conocida (reproducible)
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
  return Object.entries(historial).map(([prueba, h]) => { // resume cada prueba
    const fallas = h.estados.filter((e) => e === 'failed').length; // cuántas veces falló
    const media = h.tiempos.reduce((a, b) => a + b, 0) / h.tiempos.length; // tiempo promedio
    const desv = Math.sqrt(h.tiempos.reduce((a, t) => a + (t - media) ** 2, 0) / h.tiempos.length); // dispersión
    return {
      prueba,
      inestable: fallas > 0 && fallas < h.estados.length, // a veces pasa y a veces falla con el mismo código
      fallas: `${fallas}/${h.estados.length}`,
      tiempo_ms: Math.round(media * 10) / 10, // promedio con 1 decimal
      desviacion_ms: Math.round(desv * 10) / 10,
    };
  }).sort((a, b) => b.tiempo_ms - a.tiempo_ms); // las más lentas primero
}

// ---------------- 4. Relación cobertura / defectos detectados ----------------
function coberturaVsDefectos() {
  const leer = (ruta) => (fs.existsSync(ruta) ? JSON.parse(fs.readFileSync(ruta, 'utf-8')) : null);
  const cobertura = leer('coverage/coverage-summary.json'); // generado por: npm run cobertura (c8)
  const mutacion = leer('reports/mutation/mutation.json'); // generado por: npm run mutacion (Stryker)
  if (!cobertura || !mutacion) return []; // falta ejecutar alguna de las dos herramientas
  return Object.entries(mutacion.files).map(([archivo, datos]) => { // un registro por archivo mutado
    const cob = Object.entries(cobertura).find(([ruta]) => ruta.endsWith(archivo))?.[1]; // su cobertura en c8
    const mutantes = datos.mutants.filter((x) => x.status !== 'Ignored'); // sin los de la zona desactivada (pruebas)
    const total = mutantes.length; // defectos sembrados (mutantes)
    const detectados = mutantes.filter((x) => ['Killed', 'Timeout'].includes(x.status)).length; // los que las pruebas notaron
    return {
      archivo,
      cobertura_lineas: cob ? cob.lines.pct : null, // % de líneas ejecutadas por las pruebas
      cobertura_ramas: cob ? cob.branches.pct : null, // % de ramas ejecutadas
      mutantes: total,
      detectados,
      sobrevivientes: mutantes.filter((x) => x.status === 'Survived').map((x) => `${x.mutatorName} L${x.location.start.line}: ${x.replacement}`),
      deteccion_pct: Math.round((detectados / total) * 10000) / 100, // mutation score del archivo
    };
  });
}

(async () => {
  const metricas = {
    complejidad: ARCHIVOS.flatMap(complejidadPorPrueba),
    ejecucion: await ejecutarVarias(),
    cobertura_vs_defectos: coberturaVsDefectos(),
  };
  fs.writeFileSync('metricas.json', JSON.stringify(metricas, null, 2)); // lo usa el dashboard
  const corto = (t, n = 58) => (t.length > n ? t.slice(0, n - 1) + '…' : t); // acorta nombres largos para la consola
  console.log('\n1. Complejidad ciclomática por prueba (las 8 más complejas)');
  console.table([...metricas.complejidad].sort((a, b) => b.ciclomatica - a.ciclomatica).slice(0, 8)
    .map((c) => ({ prueba: corto(c.prueba), 'V(G)': c.ciclomatica })));
  console.log(`\n2 y 3. Inestabilidad y tiempos (${REPETICIONES} ejecuciones en orden aleatorio, las 8 más lentas y las inestables)`);
  const mostrar = metricas.ejecucion.filter((e, i) => i < 8 || e.inestable);
  console.table(mostrar.map((e) => ({ prueba: corto(e.prueba), inestable: e.inestable ? 'SÍ' : 'no', fallas: e.fallas, 'ms prom.': e.tiempo_ms, 'desv.': e.desviacion_ms })));
  console.log('\n4. Cobertura (c8) frente a defectos sembrados detectados (Stryker)');
  console.table(metricas.cobertura_vs_defectos.map((c) => ({ archivo: c.archivo, '% líneas': c.cobertura_lineas, '% ramas': c.cobertura_ramas, mutantes: c.mutantes, detectados: c.detectados, '% detección': c.deteccion_pct })));
  const inestables = metricas.ejecucion.filter((e) => e.inestable).length;
  console.log(`\nResumen: ${metricas.complejidad.length} pruebas medidas · ${inestables} inestable(s) · métricas guardadas en metricas.json`);
  if (!metricas.complejidad.length || !metricas.ejecucion.length) { // aún faltan los TODO
    console.error('Faltan métricas por implementar');
    process.exit(1);
  }
})();
