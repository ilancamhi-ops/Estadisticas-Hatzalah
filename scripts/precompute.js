// Ejecuta los cálculos del dashboard en Node para cada vista (Todos, por año, Solo APP) y guarda solo resultados.
// Uso: node scripts/precompute.js casos_all.json   → escribe pub/calcs.json
const fs = require('fs'); const vm = require('vm'); const path = require('path');
const REPO = path.join(__dirname, '..');
const ctx = {console}; ctx.window = ctx; ctx.self = ctx; ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(REPO, 'd3.min.js'), 'utf8'), ctx);
const todos = JSON.parse(fs.readFileSync(process.argv[2] || 'casos_all.json', 'utf8')).rows;
let casos = todos; const calcs = {}; let cache = {};
ctx.dash = {
  colors: [], calc(id, d) { calcs[id] = d; }, draw() {}, onData() {}, loader() {}, params: () => ({}), setLink() {},
  data(id) {
    if (id === 'casos') return {status: 'ok', data: casos};
    if (!(id in cache)) cache[id] = calcs[id].fn(...calcs[id].inputs.map((i) => ctx.dash.data(i).data));
    return {status: 'ok', data: cache[id]};
  },
};
ctx.document = {querySelectorAll: () => [], getElementById: () => null}; ctx.addEventListener = () => {};
const html = fs.readFileSync(path.join(REPO, 'index.html'), 'utf8');
vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1], ctx);
const anios = [...new Set(todos.map((r) => r.anio).filter(Boolean))].sort();
const vistas = {todos: () => true, app: (r) => r.fuente === 'app'};
anios.forEach((y) => { vistas['todos-' + y] = (r) => r.anio === y; });
const out = {anios, views: {}};
for (const [k, f] of Object.entries(vistas)) {
  casos = todos.filter(f); cache = {};
  const res = {};
  for (const id of Object.keys(calcs)) res[id] = ctx.dash.data(id).data;
  out.views[k] = res;
}
fs.mkdirSync('pub', {recursive: true});
fs.writeFileSync(path.join('pub', 'calcs.json'), JSON.stringify(out));
console.log(Object.keys(out.views).join(' '));
