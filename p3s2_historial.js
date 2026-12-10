// Parte 3 · Sección 2 (datos): historial de fallas por módulo, obtenido con una campaña de pruebas aleatorias.
// Cada defecto posible es un mutante real de Stryker (reports/mutation/mutation.json). Se ejecutan pruebas
// aleatorias según el perfil operacional (Musa): las entradas comunes salen mucho y los casos límite poco, como en el uso real.
// Las pruebas van en bloques («intervalos») y se anota en qué intervalo falla por primera vez cada versión defectuosa.
// El resultado es la curva de fallas acumuladas que necesitan los modelos de confiabilidad (p3s2_modelo_confiabilidad.py).
// También mide la complejidad ciclomática de cada módulo con ESLint.
// Ejecutar: node p3s2_historial.js   (antes: npm run mutacion)
const fs = require('fs');
const vm = require('vm');                          // ejecuta cada versión aislada y con límite de tiempo
const { ESLint } = require('eslint');

const INTERVALOS = 60;                             // intervalos de la campaña
const PRUEBAS_POR_INTERVALO = 1;                   // una prueba aleatoria por intervalo (60 por módulo)

function azar(semilla) {                           // generador pseudoaleatorio con semilla (mulberry32)
  let s = semilla >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const elegir = (r, lista) => lista[Math.floor(r() * lista.length)];
function perfil(r, opciones) {                     // elige según la frecuencia de uso: [[valor, peso], ...]
  let x = r() * opciones.reduce((s, [, p]) => s + p, 0);
  for (const [valor, peso] of opciones) if ((x -= peso) < 0) return valor;
  return opciones[opciones.length - 1][0];
}
const ENVIOS = [['estandar', 60], ['express', 25], ['retiro', 15]];                       // % de pedidos
const CUPONES = [['ninguno', 70], ['porcentaje', 12], ['fijo', 10], ['envio_gratis', 8]];  // % de pedidos
const CANTIDAD = (r) => perfil(r, [[1, 70], [2, 15], [3, 10], [5, 5]]);                    // unidades por línea
const decimal = (r, max) => Math.round(r() * max * 100) / 100;

// Módulos del sistema: archivo, función pública y cómo generar una entrada aleatoria válida o límite.
const MODULOS = {
  checkout_web: {                                  // página de la Parte 3
    archivo: 'web/checkout.js', funcion: 'calcular',
    entrada: (r) => [r() < 0.03 ? elegir(r, [0, -5]) : decimal(r, 200), r() < 0.03 ? 0 : CANTIDAD(r),
      perfil(r, ENVIOS), perfil(r, CUPONES)],         // 3 % de datos inválidos
  },
  checkout_pedido: {                               // checkout de la Parte 1 (varios ítems y valores por defecto)
    archivo: 'p1s1_framework_hibrido.spec.js', funcion: 'totalPedido',
    entrada: (r) => {
      const lineas = perfil(r, [[1, 55], [2, 25], [3, 12], [0, 3], [4, 5]]);      // carrito vacío: 3 %
      const items = Array.from({ length: lineas }, () => ({ precio: decimal(r, 100), cantidad: CANTIDAD(r) }));
      const args = [items, perfil(r, ENVIOS), perfil(r, CUPONES)];
      return args.slice(0, perfil(r, [[3, 90], [2, 7], [1, 3]]));               // a veces omite cupón o envío
    },
  },
  busqueda: {                                      // búsqueda binaria del Autónomo 1 (Parte 1)
    archivo: 'p1s2_busqueda_avanzada.spec.js', funcion: 'busquedaBinaria',
    entrada: (r) => {
      const n = perfil(r, [[20, 50], [8, 30], [2, 12], [1, 5], [0, 3]]);         // tamaño del catálogo buscado
      const lista = Array.from({ length: n }, () => Math.floor(r() * 200)).sort((a, b) => a - b);
      return [lista, r() < 0.8 && n ? elegir(r, lista) : Math.floor(r() * 220) - 10]; // 80 %: el producto existe
    },
  },
};

function cargar(codigo) {                          // ejecuta el archivo en un contexto aislado y devuelve el contexto
  const nada = () => {};                           // los describe/it de los archivos de prueba no se ejecutan aquí
  const ctx = vm.createContext({ module: { exports: {} }, require, process, console, describe: nada, it: nada,
    beforeEach: nada, expect: nada, jasmine: { addMatchers: nada } });
  vm.runInContext(codigo, ctx, { timeout: 2000 });
  return ctx;
}

function llamar(ctx, funcion, args) {              // una prueba: resultado, error o bucle infinito
  try {
    ctx.__args = JSON.parse(JSON.stringify(args)); // copia: una versión defectuosa no altera la entrada de otra
    return JSON.stringify(vm.runInContext(`module.exports.${funcion}(...__args)`, ctx, { timeout: 50 }));
  } catch (e) {
    return /timed out/.test(e.message) ? 'BUCLE' : 'ERROR';
  }
}

function aplicar(fuente, m) {                      // inserta el reemplazo del mutante en el código fuente
  const lineas = fuente.split('\n');
  const pos = ({ line, column }) => lineas.slice(0, line - 1).reduce((n, l) => n + l.length + 1, 0) + column - 1;
  return fuente.slice(0, pos(m.location.start)) + m.replacement + fuente.slice(pos(m.location.end));
}

async function complejidad(archivo, fuente) {      // suma de la complejidad ciclomática de las funciones del módulo
  const eslint = new ESLint({ overrideConfigFile: true, overrideConfig: { rules: { complexity: ['warn', 0] } } });
  const [r] = await eslint.lintText(fuente, { filePath: archivo });
  const fin = fuente.split('\n').findIndex((l) => l.includes('Stryker disable all')) + 1 || Infinity; // solo el código bajo prueba
  return r.messages.filter((m) => m.ruleId === 'complexity' && m.line < fin)
    .reduce((s, m) => s + Number(/complexity of (\d+)/.exec(m.message)[1]), 0);
}

(async () => {
  const reporte = JSON.parse(fs.readFileSync('reports/mutation/mutation.json', 'utf-8'));
  const salida = {};
  for (const [nombre, mod] of Object.entries(MODULOS)) {
    const { source, mutants } = reporte.files[mod.archivo];
    const r = azar(2026);                          // la misma campaña de pruebas para todas las versiones
    const entradas = Array.from({ length: INTERVALOS * PRUEBAS_POR_INTERVALO }, () => mod.entrada(r));
    const original = cargar(source);
    const esperados = entradas.map((e) => llamar(original, mod.funcion, e)); // oráculo: la versión correcta
    const primera = [];                            // intervalo en que se detecta cada mutante (null = nunca)
    for (const m of mutants.filter((x) => x.status !== 'Ignored')) {
      let ctx;
      try { ctx = cargar(aplicar(source, m)); } catch { primera.push(1); continue; } // ni siquiera carga
      const i = entradas.findIndex((e, k) => llamar(ctx, mod.funcion, e) !== esperados[k]);
      primera.push(i === -1 ? null : Math.floor(i / PRUEBAS_POR_INTERVALO) + 1);
    }
    const fallas = Array.from({ length: INTERVALOS }, (_, t) => primera.filter((p) => p !== null && p <= t + 1).length);
    salida[nombre] = { archivo: mod.archivo, funcion: mod.funcion, fallas, mutantes: primera.length,
      no_detectados: primera.filter((p) => p === null).length, complejidad: await complejidad(mod.archivo, source),
      pruebas_por_intervalo: PRUEBAS_POR_INTERVALO };
    console.log(`${nombre.padEnd(16)} V(G)=${String(salida[nombre].complejidad).padEnd(3)} mutantes=${String(primera.length).padEnd(3)} ` +
      `fallas acumuladas: ${fallas.join(' ')}`);
  }
  fs.writeFileSync('p3s2_historial.json', JSON.stringify(salida, null, 2));
})();
