// code_graph · app. A estrutura vem toda do servidor (análise estática do código);
// este arquivo só desenha, guarda o estado da interface e responde ao usuário. Sem bibliotecas externas.
"use strict";
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const NS = "http://www.w3.org/2000/svg";
const W = 170, H = 34;                               // tamanho de um nó em px

const VISOES = [                                     // [id, rótulo, fase do roadmap se ainda não existe]
  ["fluxograma", "Fluxograma"], ["fisica", "Física"], ["qualidade", "Qualidade", 5], ["integracoes", "Integrações", 6],
  ["arquitetura", "Arquitetura", 7], ["dependencias", "Dependências", 8], ["paralelismo", "Paralelismo", 9],
  ["ambientes", "Ambientes", 10], ["dados", "Dados", 11]];

const est = {
  visao: "fluxograma", nivel: "modulos", funcao: null, aberto: null,
  buffers: {}, salvos: {}, simbolos: {}, pedido: 0, timer: null,
  grafo: { nos: [], arestas: [] }, sel: null, ocultos: new Set(),
  passos: [], passo: -1, tocando: null, zoom: null,
  modo: localStorage.getItem("cg.modo") || "completo", revelados: new Set(), historico: [], novos: new Set(),
  paineis: JSON.parse(localStorage.getItem("cg.paineis") || "{}"),   // {nome: true se recolhido}
  expandidos: new Set(JSON.parse(localStorage.getItem("cg.arvore") || "[]")),
};
window.__codegraph = est;                             // para os testes de UI

// ---------- utilidades ----------
async function api(rota, dados) {
  const r = dados === undefined ? await fetch(rota)
    : await fetch(rota, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(dados) });
  return r.json();
}
const status = t => { $("#estado").textContent = t; };
const pendentes = () => Object.fromEntries(Object.entries(est.buffers).filter(([c, t]) => t !== est.salvos[c]));
const modDe = c => c.replace(/\.py$/, "").replace(/(^|\/)__init__$/, "").replaceAll("/", ".");
const el = (tag, attrs = {}, txt) => { const e = document.createElement(tag); Object.assign(e, attrs); if (txt != null) e.textContent = txt; return e; };

// ---------- painéis que expandem/recolhem ----------
function aplicarPaineis() {
  for (const p of $$("[data-painel]")) {
    const rec = !!est.paineis[p.dataset.painel];
    p.classList.toggle("recolhido", rec);
    p.querySelector(".dobra").setAttribute("aria-expanded", !rec);
  }
  localStorage.setItem("cg.paineis", JSON.stringify(est.paineis));
}
function alternarPainel(nome) { est.paineis[nome] = !est.paineis[nome]; aplicarPaineis(); ajustar(); }
$$(".dobra").forEach(b => b.onclick = () => alternarPainel(b.dataset.alvo));
document.addEventListener("keydown", e => {
  if (e.altKey && ["1", "2", "3", "4"].includes(e.key)) {
    e.preventDefault(); alternarPainel(["hierarquia", "editor", "inspetor", "timeline"][+e.key - 1]);
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); salvar(); }
  else if (e.key === "?" && document.activeElement !== $("#codigo")) alternarAjuda();
});
function alternarAjuda() { const p = $("#painel-ajuda"); p.hidden = !p.hidden; $("#ajuda").setAttribute("aria-expanded", !p.hidden); }
$("#ajuda").onclick = alternarAjuda;

// ---------- visões (abas) ----------
for (const [id, rot, fase] of VISOES) {
  const b = el("button", { role: "tab", className: fase ? "planejada" : "" }, rot);
  b.dataset.visao = id; b.setAttribute("aria-selected", id === est.visao);
  if (fase) b.title = `planejada · fase ${fase} do roadmap`;
  b.onclick = () => trocarVisao(id); $("#visoes").appendChild(b);
}
function trocarVisao(id) {
  est.visao = id;
  $$("[data-visao]").forEach(b => b.setAttribute("aria-selected", b.dataset.visao === id));
  const [, rot, fase] = VISOES.find(v => v[0] === id);
  $("#fisica").hidden = id !== "fisica";
  $("#reexecutar").hidden = id !== "fisica";
  // a Física tem inspetor e player próprios: some com os do app para não duplicar
  $("#p-inspetor").hidden = $("#p-timeline").hidden = id !== "fluxograma";
  if (id === "fisica") executarNaFisica();
  const eb = $("#em-breve"); eb.hidden = !fase;
  if (fase) eb.innerHTML = `<b>${rot}</b><span>Esta visão está planejada para a fase ${fase} do roadmap (docs/ROADMAP.md).</span><span>As maquetes mostram como ela vai ficar.</span>`;
  $("#granularidade").style.visibility = id === "fluxograma" ? "visible" : "hidden";
}

// primeira vez: interface enxuta (só hierarquia e viewport); o resto aparece quando a pessoa pedir
if (!localStorage.getItem("cg.paineis")) est.paineis = { editor: true, inspetor: true, timeline: true };

// ---------- Física: executa o arquivo aberto de verdade e mostra o trace real ----------
async function executarNaFisica() {
  if (!est.aberto) return;
  status("executando " + est.aberto + "…");
  const r = await api("/api/rastrear", { caminho: est.aberto, texto: est.buffers[est.aberto] });
  if (!r.id) { status("não foi possível executar: " + r.erro); return; }
  $("#fisica").src = "index.html?embutido=1&trace=" + r.id;
  status(`${r.passos} passos gravados${r.cortado ? " (cortado no limite)" : ""}${r.erro ? " · terminou com erro" : ""}`);
}

// ---------- granularidade: Projeto (módulos) · Arquivo (chamadas) · Função (fluxo) ----------
function trocarNivel(nivel, funcao = est.funcao) {
  est.nivel = nivel; est.funcao = nivel === "fluxo" ? funcao : null;
  $$("[data-nivel]").forEach(b => b.setAttribute("aria-checked", b.dataset.nivel === nivel));
  est.sel = null; est.zoom = null; analisar();
}
$$("[data-nivel]").forEach(b => b.onclick = () => trocarNivel(b.dataset.nivel));

// ---------- hierarquia: pastas → arquivos → classes → métodos ----------
async function carregarProjeto() {
  const p = await api("/api/projeto");
  $("#projeto-nome").textContent = "📂 " + p.raiz;
  for (const c of p.arquivos) if (!(c in est.buffers)) est.buffers[c] = est.salvos[c] = undefined;
  await atualizarSimbolos();
  if (!est.aberto && p.arquivos.length) await abrir(p.arquivos.includes("main.py") ? "main.py" : p.arquivos[0]);
}
async function atualizarSimbolos() {
  est.simbolos = await api("/api/simbolos", { buffers: pendentes() });
  desenharArvore();
}
function desenharArvore() {
  const raiz = {};                                   // monta a árvore de pastas a partir dos caminhos
  for (const c of Object.keys(est.simbolos)) {
    let n = raiz; const partes = c.split("/");
    partes.slice(0, -1).forEach((p, i) => { const k = partes.slice(0, i + 1).join("/") + "/"; n[k] ??= {}; n = n[k]; });
    n[c] = null;
  }
  const ul = $("#arvore"); ul.innerHTML = "";
  const item = (id, rotulo, tipo, filhos, acao) => {
    const li = el("li", { role: "treeitem" }); li.dataset.id = id;
    const tem = filhos && filhos.length;
    if (tem) li.setAttribute("aria-expanded", est.expandidos.has(id));
    if (est.ocultos.has(id)) li.classList.add("oculto");
    const linha = el("div", { tabIndex: 0 });
    if ((est.sel && est.sel === id) || (tipo === "arquivo" && id === est.aberto)) linha.classList.add("sel");
    const seta = el("span", { className: "seta" }, tem ? (est.expandidos.has(id) ? "▾" : "▸") : "");
    seta.onclick = ev => { ev.stopPropagation(); dobrarItem(id); };
    linha.append(seta, el("span", { className: "nome t-" + tipo }, rotulo));
    if (tipo !== "pasta") {
      const olho = el("button", { className: "olho", title: "ocultar/mostrar no grafo", ariaLabel: "ocultar " + rotulo }, est.ocultos.has(id) ? "◌" : "👁");
      olho.onclick = ev => { ev.stopPropagation(); est.ocultos.has(id) ? est.ocultos.delete(id) : est.ocultos.add(id); desenharArvore(); desenhar(); };
      linha.appendChild(olho);
    }
    if (est.simbolos[id] === null) li.classList.add("erro");
    linha.onclick = acao;
    linha.onkeydown = ev => {
      if (ev.key === "Enter") acao();
      if (ev.key === "ArrowRight" && tem && !est.expandidos.has(id)) dobrarItem(id);
      if (ev.key === "ArrowLeft" && tem && est.expandidos.has(id)) dobrarItem(id);
    };
    li.appendChild(linha);
    if (tem) { const sub = el("ul", { role: "group" }); filhos.forEach(f => sub.appendChild(f)); li.appendChild(sub); }
    return li;
  };
  const simb = (arq, s) => item(arq + "::" + s.nome, s.nome.split(".").pop(), s.tipo,
    s.filhos.map(f => simb(arq, f)), async () => { await abrir(arq, s.linha); trocarNivel("fluxo", s.tipo === "classe" ? null : s.nome); });
  const nivel = n => Object.keys(n).sort((a, b) => (b.endsWith("/") - a.endsWith("/")) || a.localeCompare(b)).map(k =>
    k.endsWith("/") ? item(k, k.slice(0, -1).split("/").pop() + "/", "pasta", nivel(n[k]), () => dobrarItem(k))
      : item(k, k.split("/").pop(), "arquivo", (est.simbolos[k] || []).map(s => simb(k, s)), () => abrir(k)));
  nivel(raiz).forEach(li => ul.appendChild(li));
}
function dobrarItem(id) {
  est.expandidos.has(id) ? est.expandidos.delete(id) : est.expandidos.add(id);
  localStorage.setItem("cg.arvore", JSON.stringify([...est.expandidos])); desenharArvore();
}
function todos(sel) { return Object.keys(est.simbolos).flatMap(c => [c, ...c.split("/").slice(0, -1).map((_, i, a) => a.slice(0, i + 1).join("/") + "/"),
  ...(est.simbolos[c] || []).flatMap(s => [c + "::" + s.nome])]); }
$("#expandir-tudo").onclick = () => { todos().forEach(i => est.expandidos.add(i)); localStorage.setItem("cg.arvore", JSON.stringify([...est.expandidos])); desenharArvore(); };
$("#recolher-tudo").onclick = () => { est.expandidos.clear(); localStorage.setItem("cg.arvore", "[]"); desenharArvore(); };

// ---------- editor ----------
async function abrir(caminho, linha) {
  if (est.buffers[caminho] === undefined) {
    const r = await api("/api/arquivo?caminho=" + encodeURIComponent(caminho));
    est.buffers[caminho] = est.salvos[caminho] = r.texto ?? "";
  }
  const trocou = est.aberto !== caminho;
  est.aberto = caminho;
  $("#codigo").value = est.buffers[caminho]; $("#aberto").textContent = caminho;
  numerar(); marcarSujo(); desenharArvore();
  if (linha) irParaLinha(linha);
  if (trocou && est.nivel !== "modulos") est.zoom = null;
  if (trocou && est.visao === "fisica") executarNaFisica();
  analisar();
}
function irParaLinha(n) {
  const t = $("#codigo"), pos = t.value.split("\n").slice(0, n - 1).join("\n").length + (n > 1 ? 1 : 0);
  t.setSelectionRange(pos, pos); t.scrollTop = (n - 3) * 21;
}
// realce: tokenizador por expressão regular (só cor; a análise de verdade continua no servidor via ast)
const KW = new Set("False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" "));
const BI = new Set("print len range int str float list dict set tuple open sum min max abs isinstance enumerate zip map filter sorted self".split(" "));
const TOK = /(#[^\n]*)|("""[\s\S]*?(?:"""|$)|'\'\'[\s\S]*?(?:'\'\'|$)|[rbfuRBFU]{0,2}"(?:\\.|[^"\\\n])*"?|[rbfuRBFU]{0,2}'(?:\\.|[^'\\\n])*'?)|(\b\d[\d_]*(?:\.\d+)?\b)|([A-Za-z_]\w*)/g;
function escapar(t) { return t.replace(/&/g, "&amp;").replace(/</g, "&lt;"); }
function realcar() {
  const txt = $("#codigo").value; let out = "", ult = 0, antes = "", m;
  TOK.lastIndex = 0;
  while ((m = TOK.exec(txt))) {
    out += escapar(txt.slice(ult, m.index)); ult = TOK.lastIndex;
    const t = escapar(m[0]);
    const cls = m[1] ? "com" : m[2] ? "str" : m[3] ? "num"
      : KW.has(m[4]) ? "kw" : (antes === "def" || antes === "class") ? "def" : BI.has(m[4]) ? "bi" : "";
    out += cls ? `<span class="r-${cls}">${t}</span>` : t;
    if (m[4]) antes = m[4];
  }
  $("#realce").innerHTML = out + escapar(txt.slice(ult)) + "\n";
  sincronizarRolagem();
}
function sincronizarRolagem() { const c = $("#codigo"); $("#realce").scrollTop = c.scrollTop; $("#realce").scrollLeft = c.scrollLeft; }
function numerar() {
  realcar();
  const n = $("#codigo").value.split("\n").length, cob = est.cobertura?.[est.aberto];
  if (!cob) { $("#numeros").textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n"); return; }
  const ok = new Set(cob.executadas), nao = new Set(cob.nao_executadas);   // verde = rodou, vermelho = nunca rodou
  $("#numeros").innerHTML = Array.from({ length: n }, (_, i) => i + 1)
    .map(k => ok.has(k) ? `<span class="cob-ok">${k}</span>` : nao.has(k) ? `<span class="cob-nao">${k}</span>` : k).join("\n");
}
async function cobrir() {
  const c = est.aberto; if (!c) return;
  status("executando para medir a cobertura…");
  const r = await api("/api/cobertura", { caminho: c, texto: est.buffers[c] });
  if (!r.executaveis) { status("cobertura: " + (r.erro || "falhou")); return; }
  (est.cobertura ||= {})[c] = r; numerar();
  status(`cobertura: ${r.percentual}% (${r.executadas.length} de ${r.executaveis.length} linhas executáveis)` +
    (r.nao_executadas.length ? ` · nunca rodaram: ${r.nao_executadas.join(", ")}` : "") + (r.erro ? ` · parou em ${r.erro}` : ""));
}
$("#cobrir").onclick = cobrir;
async function perfilar() {
  const c = est.aberto; if (!c) return;
  status("executando com cProfile…");
  const r = await api("/api/perfil", { caminho: c, texto: est.buffers[c] });
  if (!r.funcoes) { status("perfil: " + (r.erro || "falhou")); return; }
  (est.perfil ||= {})[c] = r.funcoes;
  const top = Object.entries(r.funcoes).sort((a, b) => b[1].total_ms - a[1].total_ms).slice(0, 3);
  status("perfil (tempo total): " + (top.map(([n, v]) => `${n} ${v.total_ms} ms`).join(" · ") || "nenhuma função chamada") + ` · pico de memória ${r.pico_kb} KB` + (r.erro ? ` · parou em ${r.erro}` : ""));
  inspecionar();
}
$("#perfilar").onclick = perfilar;
// O(·) empírico: t(n) medido para vários n; reta ajustada em log-log; inclinação b ≈ expoente
async function medirOrdem() {
  const id = est.sel, caixa = $("#resultado-ordem");
  caixa.textContent = "medindo… (até ~10 s)";
  const r = await api("/api/ordem", { caminho: est.aberto, texto: est.buffers[est.aberto], funcao: id });
  est.ordemDe = id;
  if (r.erro) { caixa.textContent = "não deu para medir: " + r.erro; return; }
  const W = 240, H = 120, P = 22, lx = r.ns.map(Math.log), ly = r.ts_ms.map(Math.log);
  const [x0, x1, y0, y1] = [Math.min(...lx), Math.max(...lx), Math.min(...ly), Math.max(...ly)];
  const X = v => P + (v - x0) / ((x1 - x0) || 1) * (W - 2 * P), Y = v => H - P - (v - y0) / ((y1 - y0) || 1) * (H - 2 * P);
  const a = (ly.reduce((s, v) => s + v, 0) / ly.length) - r.b * (lx.reduce((s, v) => s + v, 0) / lx.length);
  const pts = lx.map((x, i) => `<circle cx="${X(x)}" cy="${Y(ly[i])}" r="3"/>`).join("");
  caixa.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="grafico-ordem" role="img" aria-label="tempo por tamanho em escala log-log">
    <line x1="${X(x0)}" y1="${Y(a + r.b * x0)}" x2="${X(x1)}" y2="${Y(a + r.b * x1)}" class="reta"/>${pts}
    <text x="${P}" y="${H - 4}">ln n →</text><text x="2" y="12">ln t</text></svg>
    <p><b>${r.classe}</b> · inclinação b = ${r.b} · R² = ${r.r2}</p>
    <p class="nota">n = ${r.ns.join(", ")} · ${r.aviso}</p>`;
}
$("#medir-ordem").onclick = medirOrdem;
function marcarSujo() { $("#sujo").hidden = est.buffers[est.aberto] === est.salvos[est.aberto]; }
$("#codigo").addEventListener("input", () => {             // digitou: reanalisa após 300 ms sem teclas (debounce)
  est.buffers[est.aberto] = $("#codigo").value; if (est.cobertura) delete est.cobertura[est.aberto]; if (est.perfil) delete est.perfil[est.aberto]; numerar(); marcarSujo();
  clearTimeout(est.timer); est.timer = setTimeout(() => { analisar(); atualizarSimbolos(); }, 300);
});
$("#codigo").addEventListener("scroll", () => { $("#numeros").scrollTop = $("#codigo").scrollTop; sincronizarRolagem(); });
$("#codigo").addEventListener("keydown", e => {
  if (e.key === "Tab" && !e.shiftKey && !e.ctrlKey && !est.escapou) {
    e.preventDefault(); e.target.setRangeText("    ", e.target.selectionStart, e.target.selectionEnd, "end");
    e.target.dispatchEvent(new Event("input"));
  }
  est.escapou = e.key === "Escape";
});
async function salvar() {
  const c = est.aberto; if (!c) return;
  const r = await api("/api/salvar", { caminho: c, texto: est.buffers[c] });
  if (r.ok) { est.salvos[c] = est.buffers[c]; marcarSujo(); status("salvo: " + c); } else status("erro ao salvar: " + r.erro);
}
$("#salvar").onclick = salvar;
$("#reexecutar").onclick = executarNaFisica;
$("#novo").onclick = async () => {
  const nome = prompt("Nome do arquivo (ex.: pacote/novo.py):"); if (!nome) return;
  const c = nome.endsWith(".py") ? nome : nome + ".py";
  const r = await api("/api/salvar", { caminho: c, texto: "" });
  if (r.ok) { est.buffers[c] = est.salvos[c] = ""; await carregarProjeto(); await abrir(c); } else status("erro: " + r.erro);
};

// ---------- análise ----------
async function analisar() {
  const meu = ++est.pedido;                               // ignora respostas antigas que cheguem atrasadas
  status("analisando…");
  const d = { nivel: est.nivel, buffers: pendentes() };
  if (est.nivel !== "modulos") Object.assign(d, { caminho: est.aberto, texto: est.buffers[est.aberto], funcao: est.funcao });
  const r = await api("/api/analisar", d);
  if (meu !== est.pedido) return;
  const chave = est.nivel + "|" + est.aberto + "|" + est.funcao, mudouGrafo = est.chaveGrafo !== chave;
  est.chaveGrafo = chave;
  est.grafo = r; setTimeout(() => { desenharMatriz(); desenharParadigmas(); });
  if (mudouGrafo) reiniciarProgressivo();
  est.passos = [...r.nos].sort((a, b) => a.y - b.y || a.x - b.x).map(n => n.id);
  if (est.passo >= est.passos.length) est.passo = est.passos.length - 1;
  if (est.sel && !r.nos.some(n => n.id === est.sel)) est.sel = null;
  $("#crumb").textContent = { modulos: "projeto inteiro", chamadas: est.aberto || "", fluxo: `${est.aberto} › ${est.funcao || "(nível do módulo)"}` }[est.nivel];
  desenhar(); desenharTimeline(); inspecionar();
  const ne = Object.keys(r.erros || {}).length;
  status(ne ? `${ne} arquivo(s) com erro de sintaxe` : `${r.nos.length} nós · ${r.arestas.length} arestas`);
}

// ---------- exibição progressiva (leitura 2): começa pelas raízes e revela uma camada por clique ----------
function raizes() {
  const r = est.grafo, temEntrada = new Set(r.arestas.map(a => a.destino));
  const comSaida = new Set(r.arestas.map(a => a.origem));
  let rz = r.nos.filter(n => !temEntrada.has(n.id) && comSaida.has(n.id)).map(n => n.id);
  if (est.nivel === "fluxo") rz = r.nos.filter(n => n.rotulo.endsWith("Início")).map(n => n.id);
  return rz.length ? rz : r.nos.slice(0, 1).map(n => n.id);
}
function filhosOcultos(id) {
  return [...new Set(est.grafo.arestas.filter(a => a.origem === id && !est.revelados.has(a.destino)).map(a => a.destino))];
}
function reiniciarProgressivo() { est.revelados = new Set(raizes()); est.historico = []; est.novos = new Set(); }
function revelar(ids) {
  const novos = ids.filter(i => !est.revelados.has(i)); if (!novos.length) return;
  est.historico.push(novos); novos.forEach(i => est.revelados.add(i)); est.novos = new Set(novos);
  desenhar(); desenharTimeline();
}
function proximaCamada() { revelar([...est.revelados].flatMap(filhosOcultos)); }
function recolherPasso() {
  const ult = est.historico.pop(); if (!ult) return;
  ult.forEach(i => est.revelados.delete(i)); est.novos = new Set(); desenhar(); desenharTimeline();
}
function trocarModo(m) {
  est.modo = m; localStorage.setItem("cg.modo", m);
  $$("[data-modo]").forEach(b => b.setAttribute("aria-checked", b.dataset.modo === m));
  $("#mais-camada").hidden = $("#recolher-passo").hidden = m !== "progressivo";
  reiniciarProgressivo(); est.zoom = null; desenhar(); desenharTimeline();
}
$$("[data-modo]").forEach(b => b.onclick = () => trocarModo(b.dataset.modo));
$("#mais-camada").onclick = proximaCamada; $("#recolher-passo").onclick = recolherPasso;

// ---------- desenho do grafo (com zoom e arrasto) ----------
function ocultoNo(id) {
  if (est.nivel === "modulos") return [...est.ocultos].some(o => !o.includes("::") && modDe(o) === id);
  return [...est.ocultos].some(o => o === `${est.aberto}::${id}`);
}
function desenhar() {
  const r = est.grafo, g = $("#camada"), svg = $("#grafo");
  const cores = { chama: "#6ccf7f", referencia: "#5aa9ff", dinamica: "#f2b24c", importa: "#a98bff", fluxo: "#9aa6ba", externo: "#8592a8", herda: "#e0e6f0", compoe: "#f78c6c" };
  svg.querySelector("defs")?.remove();
  svg.insertAdjacentHTML("afterbegin", `<defs>${Object.entries(cores).map(([t, c]) =>
    `<marker id="s-${t}" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`).join("")}</defs>`);
  g.innerHTML = "";
  $("#erros").textContent = Object.entries(r.erros || {}).map(([c, m]) => `${c}: ${m}`).join("\n");
  const prog = est.modo === "progressivo";
  const visiveis = r.nos.filter(n => !ocultoNo(n.id) && (!prog || est.revelados.has(n.id)));
  const pos = Object.fromEntries(visiveis.map(n => [n.id, n]));
  const mais = [];                                    // "+N": filhos ainda escondidos de cada nó visível
  if (prog) for (const n of visiveis) {
    const f = filhosOcultos(n.id).filter(i => !ocultoNo(i));
    if (f.length) {
      const m = { id: "+" + n.id, rotulo: `+ ${f.length} ${f.length > 1 ? "nós" : "nó"}`, x: n.x, y: n.y + 84, forma: "", mais: f, pai: n.id };
      mais.push(m); pos[m.id] = m;
    }
  }
  const vizinhos = new Set(est.sel ? r.arestas.flatMap(a => a.origem === est.sel || a.destino === est.sel ? [a.origem, a.destino] : []) : []);
  const arestasDesenho = [...r.arestas, ...mais.map(m => ({ origem: m.pai, destino: m.id, tipo: "fluxo", detalhe: "" }))];
  const cicloDe = {};                                     // nó → índice do ciclo (Tarjan, calculado no servidor)
  (r.ciclos || []).forEach((c, i) => c.forEach(n => cicloDe[n] = i));
  for (const a of arestasDesenho) {
    const o = pos[a.origem], d = pos[a.destino]; if (!o || !d) continue;
    if (a.tipo === "externo" && !$("#ver-externos").checked) continue;
    const x1 = o.x + W / 2, y1 = o.y + H, x2 = d.x + W / 2, y2 = d.y, volta = y2 <= y1;
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", volta ? `M${o.x + W} ${o.y + H / 2} C ${o.x + W + 70} ${o.y + H / 2}, ${d.x + W + 70} ${d.y + H / 2}, ${d.x + W} ${d.y + H / 2}`
      : `M${x1} ${y1} C ${x1} ${(y1 + y2) / 2}, ${x2} ${(y1 + y2) / 2}, ${x2} ${y2}`);
    const emCiclo = a.tipo !== "dinamica" && a.origem in cicloDe && cicloDe[a.origem] === cicloDe[a.destino];
    p.setAttribute("class", "ar " + a.tipo + (emCiclo ? " ciclo" : "") + (est.sel && !(a.origem === est.sel || a.destino === est.sel) ? " apagada" : ""));
    p.setAttribute("marker-end", `url(#s-${a.tipo})`);
    const t = document.createElementNS(NS, "title");
    t.textContent = `${a.tipo}: ${a.origem} → ${a.destino}${a.detalhe ? " · " + a.detalhe : ""}`; p.appendChild(t); g.appendChild(p);
    if (a.detalhe && a.tipo !== "dinamica") {
      const tx = document.createElementNS(NS, "text"); tx.setAttribute("class", "rotulo-ar");
      tx.setAttribute("x", (x1 + x2) / 2 + 4); tx.setAttribute("y", (y1 + y2) / 2); tx.textContent = a.detalhe; g.appendChild(tx);
    }
  }
  const atual = est.aberto ? modDe(est.aberto) : "", passoId = est.passos[est.passo];
  for (const n of [...visiveis, ...mais]) {
    const ng = document.createElementNS(NS, "g"), desc = n.rotulo === "?";
    const ext = n.id.startsWith("📦 ");
    if (ext && !$("#ver-externos").checked) continue;
    ng.setAttribute("class", ["no", desc && "desconhecido", ext && "externo", est.nivel === "modulos" && n.id === atual && "atual",
      n.mais && "mais", n.id in cicloDe && "ciclo", est.novos.has(n.id) && "novo", n.id === est.sel && "sel", n.id === passoId && "passo", est.sel && n.id !== est.sel && !vizinhos.has(n.id) && "apagado"].filter(Boolean).join(" "));
    ng.dataset.id = n.id; ng.setAttribute("tabindex", 0);
    ng.innerHTML = `<rect x="${n.x}" y="${n.y}" width="${W}" height="${H}" rx="${n.forma === "decisao" ? 14 : 7}"/><text x="${n.x + 10}" y="${n.y + 22}"></text><title></title>`;
    ng.querySelector("text").textContent = n.rotulo.length > 22 ? n.rotulo.slice(0, 21) + "…" : n.rotulo;
    ng.querySelector("title").textContent = n.rotulo;
    ng.onclick = ev => { ev.stopPropagation(); if (n.mais) return revelar(n.mais); selecionar(n.id === est.sel ? null : n.id); };
    ng.onkeydown = ev => { if (ev.key === "Enter") selecionar(n.id); };
    ng.ondblclick = () => abrirNo(n.id);
    g.appendChild(ng);
  }
  if (!est.zoom) ajustar(); else aplicarZoom();
}
function abrirNo(id) {
  if (est.nivel === "modulos") {
    const c = Object.keys(est.simbolos).find(c => modDe(c) === id); if (c) { abrir(c); trocarNivel("chamadas"); }
  } else if (est.nivel === "classes" && est.grafo.classes?.[id]) {
    const c = est.grafo.classes[id]; abrir(c.arquivo, c.linha);
  } else if (est.nivel === "chamadas" && est.simbolos[est.aberto]) {
    const todosS = est.simbolos[est.aberto].flatMap(s => [s, ...s.filhos]), s = todosS.find(s => s.nome === id);
    if (s) { irParaLinha(s.linha); if (s.tipo !== "classe") trocarNivel("fluxo", s.nome); }
  }
}
function ajustar() {
  const nos = est.grafo.nos, vp = $("#viewport").getBoundingClientRect();
  if (!nos.length || !vp.width) { est.zoom = { k: 1, x: 0, y: 0 }; return aplicarZoom(); }
  const mx = Math.max(...nos.map(n => n.x + W)) + 100, my = Math.max(...nos.map(n => n.y + H)) + 40;
  const k = Math.max(0.8, Math.min(1.3, (vp.width - 20) / mx, (vp.height - 110) / my));
  est.zoom = { k, x: Math.max(10, (vp.width - mx * k) / 2), y: 80 }; aplicarZoom();
}
function aplicarZoom() { const z = est.zoom; $("#camada").setAttribute("transform", `translate(${z.x} ${z.y}) scale(${z.k})`); }
function zoomEm(f, cx, cy) {
  const z = est.zoom || { k: 1, x: 0, y: 0 }, vp = $("#viewport").getBoundingClientRect();
  cx ??= vp.width / 2; cy ??= vp.height / 2;
  const k = Math.max(0.2, Math.min(4, z.k * f));
  est.zoom = { k, x: cx - (cx - z.x) * (k / z.k), y: cy - (cy - z.y) * (k / z.k) }; aplicarZoom();
}
$("#zoom-mais").onclick = () => zoomEm(1.2); $("#zoom-menos").onclick = () => zoomEm(1 / 1.2); $("#zoom-ajustar").onclick = ajustar;
$("#viewport").addEventListener("wheel", e => { e.preventDefault(); const r = $("#viewport").getBoundingClientRect(); zoomEm(e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX - r.left, e.clientY - r.top); }, { passive: false });
$("#viewport").addEventListener("pointerdown", e => {
  if (e.target.closest(".no,button,iframe")) return;
  const ini = { x: e.clientX, y: e.clientY, z: { ...(est.zoom || { k: 1, x: 0, y: 0 }) } }; let moveu = false;
  $("#viewport").classList.add("arrastando");
  const mover = ev => { moveu = true; est.zoom = { ...ini.z, x: ini.z.x + ev.clientX - ini.x, y: ini.z.y + ev.clientY - ini.y }; aplicarZoom(); };
  const soltar = () => { $("#viewport").classList.remove("arrastando"); removeEventListener("pointermove", mover); removeEventListener("pointerup", soltar); if (!moveu) selecionar(null); };
  addEventListener("pointermove", mover); addEventListener("pointerup", soltar);
});
new ResizeObserver(() => est.zoom && est.grafo.nos.length && ajustar()).observe($("#viewport"));

// ---------- tela cheia do viewport ----------
function telaCheia() {
  if (document.fullscreenElement) document.exitFullscreen();
  else $("#viewport").requestFullscreen?.();
}
$("#tela-cheia").onclick = telaCheia;
document.addEventListener("keydown", e => { if (e.key.toLowerCase() === "f" && !e.ctrlKey && !e.altKey && !["TEXTAREA", "INPUT"].includes(document.activeElement.tagName)) telaCheia(); });
document.addEventListener("fullscreenchange", () => { $("#tela-cheia").textContent = document.fullscreenElement ? "🗗" : "⛶"; setTimeout(ajustar, 50); });
$("#ver-externos").onchange = desenhar;

// ---------- inspetor: O quê / Por quê / Como (gerado a partir das arestas, sem IA) ----------
function selecionar(id) {
  est.sel = id;
  if (id && est.paineis.inspetor && !est.inspetorAberto) { est.inspetorAberto = true; est.paineis.inspetor = false; aplicarPaineis(); }
  desenhar(); inspecionar();
}
function inspecionar() {
  const id = est.sel, r = est.grafo;
  const lig = $("#ligacoes"); lig.innerHTML = "";
  if (!id) { $("#sel-titulo").textContent = "clique num nó"; ["#oque", "#porque", "#como"].forEach(s => $(s).textContent = "—"); return; }
  const n = r.nos.find(n => n.id === id) || { rotulo: id };
  const sai = r.arestas.filter(a => a.origem === id), entra = r.arestas.filter(a => a.destino === id);
  const nomes = l => l.length ? l.join(", ") : "nenhum";
  const rot = x => (r.nos.find(n => n.id === x) || { rotulo: x }).rotulo;
  $("#sel-titulo").textContent = n.rotulo;
  let oque, porque, como;
  if (id.startsWith("📦 ")) {
    oque = `biblioteca de fora do projeto: ${id.slice(2)}`;
    porque = `importada por ${nomes(entra.map(a => a.origem))}.`;
    como = "o Python procura o pacote em sys.path (biblioteca padrão ou site-packages do ambiente virtual). O código dela não é analisado aqui; a visão Dependências mostrará de onde ela vem.";
  } else if (n.rotulo === "?") {
    const a = entra[0];
    oque = `destino desconhecido de ${a?.origem}`;
    porque = `a expressão "${a?.detalhe}" só tem valor quando o programa roda.`;
    como = "a análise estática não executa o código, então não adivinha o destino. A visão Física mostrará o valor real no trace.";
  } else if (est.nivel === "classes") {
    const c = (r.classes || {})[id];
    oque = c ? `classe ${id.split(".").pop()} (${c.arquivo}, linha ${c.linha}) · atributos: ${c.atributos.join(", ") || "nenhum"} · métodos: ${c.metodos.join(", ") || "nenhum"}`
      : `classe de fora do projeto: ${id.slice(2)}`;
    porque = `herda de ${nomes(sai.filter(a => a.tipo === "herda").map(a => a.destino))}; tem (composição) ${nomes(sai.filter(a => a.tipo === "compoe").map(a => a.destino))}; ` +
      `é herdada por ${nomes(entra.filter(a => a.tipo === "herda").map(a => a.origem))}.`;
    como = "herança: o Python procura um atributo na classe e depois nas bases, na ordem da MRO (Classe.__mro__). Composição: o objeto guarda outro objeto num atributo (self.x = Outra()).";
  } else if (est.nivel === "modulos") {
    oque = `módulo ${id}`;
    porque = `importa ${nomes(sai.filter(a => a.tipo === "importa").map(a => a.destino))}; é importado por ${nomes(entra.map(a => a.origem))}.`;
    como = "no primeiro import, o Python executa o arquivo uma vez e guarda o módulo em sys.modules; os imports seguintes reaproveitam.";
  } else if (est.nivel === "chamadas") {
    oque = id === "<modulo>" ? "o código no nível do arquivo (fora de funções)" : (id.includes(".") ? "método " : "função ou classe ") + id;
    porque = `chama ${nomes(sai.filter(a => a.tipo === "chama").map(a => a.destino))}; é chamada por ${nomes(entra.filter(a => a.tipo === "chama").map(a => a.origem))}.`;
    como = "cada chamada cria um quadro (frame) novo na pilha com as variáveis locais; no return o quadro é descartado.";
    const pf = est.perfil?.[est.aberto]?.[id];
    if (pf) como += ` Medido com cProfile: ${pf.chamadas} chamada${pf.chamadas > 1 ? "s" : ""}, ${pf.proprio_ms} ms nas linhas dela e ${pf.total_ms} ms contando o que ela chama` +
      (pf.memoria_kb ? `; ${pf.memoria_kb} KB alocados nas linhas dela e ainda vivos no fim (tracemalloc).` : ".");
    const cx = (r.complexidade || {})[id];
    if (cx) porque += ` Complexidade ciclomática M = E − N + 2 = ${cx.E} − ${cx.N} + 2 = ${cx.M}` +
      (cx.M > 10 ? " (alta: difícil de testar; considere dividir)." : ` (${cx.M} caminho${cx.M > 1 ? "s" : ""} independente${cx.M > 1 ? "s" : ""}: no mínimo ${cx.M} teste${cx.M > 1 ? "s" : ""} para cobrir os desvios).`);
  } else {
    oque = n.rotulo.replace(/^\d+: /, "");
    porque = sai.length ? "depois: " + sai.map(a => `${rot(a.destino).replace(/^\d+: /, "")}${a.detalhe ? " (" + a.detalhe + ")" : ""}`).join(" · ") : "fim do caminho";
    como = n.forma === "decisao" ? "a condição é avaliada e o interpretador salta para um de dois endereços (POP_JUMP_IF_FALSE no bytecode)."
      : "o comando executa e o controle segue para o próximo nó.";
  }
  const ciclo = (r.ciclos || []).find(c => c.includes(id));
  if (ciclo) porque += ciclo.length > 1
    ? ` ⟳ Faz parte de um ciclo: ${ciclo.join(" → ")} → ${ciclo[0]} (componente fortemente conexo, algoritmo de Tarjan). Mexer em um obriga a entender todos.`
    : " ⟳ Depende de si mesmo (recursão ou auto-import).";
  const ehFuncao = est.nivel === "chamadas" && id !== "<modulo>" && !id.startsWith("?") && !id.includes(" ") && !n.rotulo.startsWith("?")
    && !/^[a-z_][\w]*\.[a-z_]/.test(id.split(".").slice(0, -1).join(".") + ".") ;
  $("#bloco-ordem").hidden = !ehFuncao;
  desenharParadigmas();
  if (est.ordemDe !== id) { $("#resultado-ordem").textContent = ""; est.ordemDe = null; }
  $("#oque").textContent = oque; $("#porque").textContent = porque; $("#como").textContent = como;
  for (const a of [...sai.map(a => ["→", a.destino, a]), ...entra.map(a => ["←", a.origem, a])]) {
    const li = el("li", {}, `${a[0]} ${a[2].tipo} ${rot(a[1])}${a[2].detalhe ? " · " + a[2].detalhe : ""}`);
    li.onclick = () => selecionar(a[1]); lig.appendChild(li);
  }
}

// ---------- timeline: percorre os nós em ordem de camada ----------
function desenharTimeline() {
  const n = est.passos.length, f = $("#faixas"); f.innerHTML = "";
  $("#agulha").max = Math.max(0, n - 1); $("#agulha").value = Math.max(0, est.passo);
  $("#contador").textContent = `passo ${est.passo + 1} de ${n}`;
  const porCamada = {};
  for (const [i, id] of est.passos.entries()) { const y = est.grafo.nos.find(x => x.id === id).y; (porCamada[y] ??= []).push([i, id]); }
  Object.values(porCamada).slice(0, 5).forEach((itens, c) => {
    const linha = el("div", { className: "faixa" }); linha.append(el("div", { className: "lab" }, `camada ${c}`));
    const barra = el("div", { className: "barra" });
    for (const [i, id] of itens) {
      const s = el("div", { className: "sg" + (i < est.passo ? " feito" : i === est.passo ? " agora" : ""), title: id });
      s.style.left = (100 * i / n) + "%"; s.style.width = `calc(${100 / n}% - 2px)`;
      s.onclick = () => irPasso(i); barra.appendChild(s);
    }
    linha.appendChild(barra); f.appendChild(linha);
  });
}
function irPasso(i) {
  est.passo = Math.max(-1, Math.min(est.passos.length - 1, i));
  est.sel = est.passos[est.passo] ?? null; desenhar(); inspecionar(); desenharTimeline();
}
function tocar() {
  if (est.tocando) { clearInterval(est.tocando); est.tocando = null; $("#tocar").textContent = "▶"; $("#tocar").ariaLabel = "Tocar"; return; }
  if (est.passo >= est.passos.length - 1) irPasso(-1);
  $("#tocar").textContent = "⏸"; $("#tocar").ariaLabel = "Pausar";
  est.tocando = setInterval(() => { if (est.passo >= est.passos.length - 1) tocar(); else irPasso(est.passo + 1); }, 700);
}
$("#inicio").onclick = () => irPasso(0); $("#fim").onclick = () => irPasso(est.passos.length - 1);
$("#anterior").onclick = () => irPasso(est.passo - 1); $("#proximo").onclick = () => irPasso(est.passo + 1);
$("#tocar").onclick = tocar; $("#agulha").oninput = e => irPasso(+e.target.value);

aplicarPaineis(); trocarVisao("fluxograma"); trocarModo(est.modo); carregarProjeto();

// ---------- matriz de dependências (DSM): linha importa coluna; ordenada por camada (base em cima) ----------
function desenharMatriz() {
  const caixa = $("#matriz"), d = est.grafo?.dsm, ligado = $("#ver-matriz").getAttribute("aria-pressed") === "true";
  caixa.hidden = !(ligado && d && est.nivel === "modulos");
  if (caixa.hidden) return;
  const acima = new Set(d.acima_da_diagonal.map(([a, b]) => a + "|" + b));
  const curto = n => n.split(".").slice(-1)[0];
  let h = `<table><caption>Linha <b>importa</b> coluna. Ordem: camada 0 (base) → topo. ` +
    (d.acima_da_diagonal.length ? `<span class="ruim">${d.acima_da_diagonal.length} marca(s) acima da diagonal = ciclo.</span>`
      : "Tudo abaixo da diagonal: sem ciclos, camadas limpas.") + `</caption><tr><th></th>` +
    d.ordem.map((n, j) => `<th title="${n}">${j + 1}</th>`).join("") + "</tr>";
  d.ordem.forEach((n, i) => {
    h += `<tr><th title="${n}">${i + 1}. ${curto(n)} <small>c${d.camadas[i]}</small></th>` + d.matriz[i].map((v, j) =>
      `<td class="${i === j ? "diag" : v ? (acima.has(n + "|" + d.ordem[j]) ? "um ruim" : "um") : ""}" title="${n} → ${d.ordem[j]}">${v ? "■" : ""}</td>`).join("") + "</tr>";
  });
  caixa.innerHTML = h + "</table>";
}
$("#ver-matriz").onclick = () => {
  const b = $("#ver-matriz"); b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); desenharMatriz();
};

// participação de cada paradigma no arquivo (contagem por linhas, regra em nucleo/analise/paradigmas.py)
function desenharParadigmas() {
  const p = est.grafo?.paradigmas, caixa = $("#paradigmas");
  caixa.hidden = !(p && est.nivel === "chamadas");
  if (caixa.hidden) return;
  const cor = { "orientado a objetos": "#c792ea", "funcional": "#c3e88d", "procedural": "#82aaff" };
  const it = Object.entries(p).filter(([, v]) => v.linhas);
  caixa.innerHTML = `<h3>Paradigmas neste arquivo</h3><div class="barra-par">` +
    it.map(([k, v]) => `<span style="width:${v.percentual}%;background:${cor[k]}" title="${k}: ${v.linhas} linhas"></span>`).join("") +
    `</div><p class="nota">` + it.map(([k, v]) => `<b style="color:${cor[k]}">■</b> ${k} ${v.percentual}% (${v.linhas} linhas)`).join(" · ") +
    `</p>`;
}
