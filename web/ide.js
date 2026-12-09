// code_graph IDE: editor + visão ao vivo. Toda a estrutura vem do servidor (análise estática);
// aqui só desenhamos. Nenhuma biblioteca externa: funciona offline.
"use strict";
const $ = s => document.querySelector(s);
const estado = { nivel: "modulos", aberto: null, buffers: {}, salvos: {}, pedido: 0, timer: null };
window.__ide = estado;

async function api(rota, dados) {
  const r = dados === undefined ? await fetch(rota)
    : await fetch(rota, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(dados) });
  return r.json();
}

function status(t) { $("#estado").textContent = t; }

async function carregarProjeto() {
  const p = await api("/api/projeto");
  $("#raiz").textContent = p.raiz;
  const ul = $("#arquivos"); ul.innerHTML = "";
  for (const a of p.arquivos) {
    const li = document.createElement("li");
    li.textContent = a; li.tabIndex = 0; li.dataset.caminho = a;
    li.onclick = () => abrir(a);
    li.onkeydown = e => { if (e.key === "Enter") abrir(a); };
    ul.appendChild(li);
  }
  if (p.arquivos.length && !estado.aberto) await abrir(p.arquivos.includes("main.py") ? "main.py" : p.arquivos[0]);
  else analisar();
}

async function abrir(caminho) {
  if (!(caminho in estado.buffers)) {
    const r = await api("/api/arquivo?caminho=" + encodeURIComponent(caminho));
    estado.buffers[caminho] = r.texto ?? ""; estado.salvos[caminho] = r.texto ?? "";
  }
  estado.aberto = caminho;
  $("#codigo").value = estado.buffers[caminho];
  $("#aberto").textContent = caminho;
  document.querySelectorAll("#arquivos li").forEach(li => li.setAttribute("aria-current", li.dataset.caminho === caminho));
  numerar(); marcarSujo(); analisar();
}

function numerar() {
  const n = $("#codigo").value.split("\n").length;
  $("#numeros").textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
}
function marcarSujo() { $("#sujo").hidden = estado.buffers[estado.aberto] === estado.salvos[estado.aberto]; }

// Ao digitar: espera 300 ms sem teclas ("debounce") e reanalisa. O arquivo NÃO precisa estar salvo.
$("#codigo").addEventListener("input", () => {
  estado.buffers[estado.aberto] = $("#codigo").value;
  numerar(); marcarSujo();
  clearTimeout(estado.timer); estado.timer = setTimeout(analisar, 300);
});
$("#codigo").addEventListener("scroll", () => { $("#numeros").scrollTop = $("#codigo").scrollTop; });
$("#codigo").addEventListener("keydown", e => {
  if (e.key === "Tab" && !e.shiftKey && !e.ctrlKey) {            // Tab insere 4 espaços; Esc + Tab sai do editor
    if (estado.escapou) { estado.escapou = false; return; }
    e.preventDefault();
    const t = e.target, i = t.selectionStart;
    t.setRangeText("    ", i, t.selectionEnd, "end"); t.dispatchEvent(new Event("input"));
  }
  estado.escapou = e.key === "Escape";
});

async function analisar() {
  const meu = ++estado.pedido;                    // descarta respostas antigas que cheguem atrasadas
  status("analisando…");
  const pendentes = {};
  for (const [c, t] of Object.entries(estado.buffers)) if (t !== estado.salvos[c]) pendentes[c] = t;
  const dados = { nivel: estado.nivel, buffers: pendentes };
  if (estado.nivel !== "modulos") Object.assign(dados, { caminho: estado.aberto, texto: estado.buffers[estado.aberto], funcao: $("#funcao").value || null });
  const r = await api("/api/analisar", dados);
  if (meu !== estado.pedido) return;
  desenhar(r);
  const n = Object.keys(r.erros || {}).length;
  status(n ? `${n} arquivo(s) com erro de sintaxe` : `${r.nos.length} nós · ${r.arestas.length} arestas`);
}

function desenhar(r) {
  const svg = $("#grafo"), NS = "http://www.w3.org/2000/svg";
  const cores = { chama: "#6ccf7f", referencia: "#5aa9ff", dinamica: "#f2b24c", importa: "#a98bff", fluxo: "#9aa6ba" };
  svg.innerHTML = `<defs>${Object.entries(cores).map(([t, c]) =>
    `<marker id="s-${t}" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`).join("")}</defs>`;
  $("#erros").textContent = Object.entries(r.erros || {}).map(([c, m]) => `${c}: ${m}`).join("\n");
  document.querySelectorAll("#arquivos li").forEach(li => li.classList.toggle("erro", li.dataset.caminho in (r.erros || {})));
  const W = 170, H = 34, pos = {};
  let mx = 0, my = 0;
  for (const n of r.nos) { pos[n.id] = n; mx = Math.max(mx, n.x + W); my = Math.max(my, n.y + H); }
  svg.setAttribute("width", mx + 40); svg.setAttribute("height", my + 40);
  for (const a of r.arestas) {
    const o = pos[a.origem], d = pos[a.destino]; if (!o || !d) continue;
    const x1 = o.x + W / 2, y1 = o.y + H, x2 = d.x + W / 2, y2 = d.y;
    const p = document.createElementNS(NS, "path");
    const volta = y2 <= y1;                           // aresta para cima (laço/ciclo): curva pela lateral
    p.setAttribute("d", volta ? `M${o.x + W} ${o.y + H / 2} C ${o.x + W + 60} ${o.y + H / 2}, ${d.x + W + 60} ${d.y + H / 2}, ${d.x + W} ${d.y + H / 2}`
                              : `M${x1} ${y1} C ${x1} ${(y1 + y2) / 2}, ${x2} ${(y1 + y2) / 2}, ${x2} ${y2}`);
    p.setAttribute("class", "ar " + a.tipo);
    p.setAttribute("marker-end", `url(#s-${a.tipo})`);
    const tt = document.createElementNS(NS, "title"); tt.textContent = `${a.tipo}: ${a.origem} → ${a.destino}${a.detalhe ? " · " + a.detalhe : ""}`;
    p.appendChild(tt); svg.appendChild(p);
    if (a.detalhe && a.tipo !== "dinamica") {
      const t = document.createElementNS(NS, "text"); t.setAttribute("class", "rotulo-ar");
      t.setAttribute("x", (x1 + x2) / 2 + 4); t.setAttribute("y", (y1 + y2) / 2); t.textContent = a.detalhe; svg.appendChild(t);
    }
  }
  const modAtual = estado.aberto ? estado.aberto.replace(/\.py$/, "").replace(/\/__init__$/, "").replaceAll("/", ".") : "";
  for (const n of r.nos) {
    const g = document.createElementNS(NS, "g");
    const desconhecido = n.rotulo === "?";
    g.setAttribute("class", "no" + (desconhecido ? " desconhecido" : "") + (estado.nivel === "modulos" && n.id === modAtual ? " atual" : ""));
    g.dataset.id = n.id;
    const texto = n.rotulo.length > 22 ? n.rotulo.slice(0, 21) + "…" : n.rotulo;
    g.innerHTML = `<rect x="${n.x}" y="${n.y}" width="${W}" height="${H}" rx="${n.forma === "decisao" ? 14 : 7}"/><text x="${n.x + 10}" y="${n.y + 22}"></text><title></title>`;
    g.querySelector("text").textContent = texto; g.querySelector("title").textContent = n.rotulo;
    if (estado.nivel === "modulos" && !desconhecido) {      // clicar num módulo abre o arquivo dele
      const arq = $(`#arquivos li[data-caminho="${n.id.replaceAll(".", "/")}.py"]`) || $(`#arquivos li[data-caminho="${n.id.replaceAll(".", "/")}/__init__.py"]`);
      if (arq) { g.classList.add("clicavel"); g.onclick = () => abrir(arq.dataset.caminho); }
    }
    svg.appendChild(g);
  }
  $("#externos").textContent = r.externos && Object.keys(r.externos).length
    ? "bibliotecas de fora: " + [...new Set(Object.values(r.externos).flat())].sort().join(", ") : "";
}

document.querySelectorAll("[data-nivel]").forEach(b => b.onclick = () => {
  estado.nivel = b.dataset.nivel;
  document.querySelectorAll("[data-nivel]").forEach(x => x.setAttribute("aria-selected", x === b));
  analisar();
});
$("#funcao").addEventListener("input", () => { clearTimeout(estado.timer); estado.timer = setTimeout(analisar, 300); });

async function salvar() {
  const c = estado.aberto; if (!c) return;
  const r = await api("/api/salvar", { caminho: c, texto: estado.buffers[c] });
  if (r.ok) { estado.salvos[c] = estado.buffers[c]; marcarSujo(); status("salvo: " + c); }
  else status("erro ao salvar: " + r.erro);
}
$("#salvar").onclick = salvar;
document.addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key === "s") { e.preventDefault(); salvar(); } });

$("#novo").onclick = async () => {
  const nome = prompt("Nome do arquivo (ex.: pacote/novo.py):");
  if (!nome) return;
  const c = nome.endsWith(".py") ? nome : nome + ".py";
  estado.buffers[c] = ""; estado.salvos[c] = null;
  const r = await api("/api/salvar", { caminho: c, texto: "" });
  if (r.ok) { estado.salvos[c] = ""; await carregarProjeto(); await abrir(c); } else status("erro: " + r.erro);
};

carregarProjeto();
