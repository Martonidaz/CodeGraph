// Visualizador do code_graph (protótipo da visão Física).
// Tudo é derivado do TRACE: a tela é uma FUNÇÃO do passo atual (render(estado)).
"use strict";
(function () {
  const T = window.TRACE;
  const P = T.passos;
  const $ = (s) => document.querySelector(s);
  const NS = "http://www.w3.org/2000/svg";
  const curto = (addr) => "0x…" + addr.slice(-4);

  const estado = { i: 0, gran: "instrucao", tocando: false, vel: 1, ocultos: new Set(), timer: null };

  // ---------- navegação ----------
  function irPara(i) {
    estado.i = Math.max(0, Math.min(P.length - 1, i));
    render();
  }
  // "linha": pula para o primeiro passo da próxima/anterior linha diferente.
  function proximo() {
    if (estado.gran === "instrucao") return irPara(estado.i + 1);
    const l = P[estado.i].linha;
    let j = estado.i;
    while (j < P.length - 1 && P[j].linha === l) j++;
    irPara(j);
  }
  function anterior() {
    if (estado.gran === "instrucao") return irPara(estado.i - 1);
    let j = estado.i;
    const l = P[j].linha;
    while (j > 0 && P[j].linha === l) j--;          // sai da linha atual
    const alvo = P[j].linha;
    while (j > 0 && P[j - 1].linha === alvo) j--;    // vai ao começo da anterior
    irPara(P[estado.i].linha === P[0].linha ? 0 : j);
  }
  function tocar(liga) {
    estado.tocando = liga;
    clearInterval(estado.timer);
    if (liga) {
      if (estado.i === P.length - 1) irPara(0);
      estado.timer = setInterval(() => {
        if (estado.i >= P.length - 1) return tocar(false);
        proximo();
      }, 900 / estado.vel);
    }
    const b = $("#tocar");
    b.textContent = liga ? "⏸" : "▶";
    b.setAttribute("aria-pressed", String(liga));
    b.setAttribute("aria-label", liga ? "Pausar" : "Tocar");
  }

  // ---------- desenho ----------
  function el(tag, attrs, pai, texto) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (texto !== undefined) e.textContent = texto;
    if (pai) pai.appendChild(e);
    return e;
  }
  function seta(svg, x1, y1, x2, y2, cor, extra) {
    const mx = (x1 + x2) / 2;
    return el("path", Object.assign({ d: `M${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}`,
      stroke: cor, "stroke-width": 2, fill: "none", "marker-end": "url(#ponta)", class: "seta" }, extra || {}), svg);
  }

  function desenharMemoria(p) {
    const svg = $("#palco");
    svg.innerHTML = "";
    const cs = getComputedStyle(document.documentElement);
    const cor = (v) => cs.getPropertyValue(v).trim();
    const defs = el("defs", {}, svg);
    const m = el("marker", { id: "ponta", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" }, defs);
    el("path", { d: "M0 0L10 5L0 10z", fill: cor("--mut") }, m);
    const mostraMem = !estado.ocultos.has("memoria");
    const mostraPilha = !estado.ocultos.has("pilha");
    const pos = {};   // endereço -> {x,y} da borda esquerda, para as setas

    // heap: listas em cima, objetos simples embaixo
    let x = 330;
    const ints = new Set();
    if (mostraMem) {
      for (const [addr, itens] of Object.entries(p.heap)) {
        const larg = 40 + itens.length * 96;
        const g = el("g", { class: "caixa", "data-obj": addr }, svg);
        el("rect", { x, y: 60, width: larg, height: 120, rx: 10, fill: cor("--p"), stroke: cor("--mem"), "stroke-width": 2 }, g);
        el("text", { x: x + 14, y: 84, fill: cor("--mem"), "font-weight": 700, class: "mono" }, g, `list @ ${addr}`);
        el("text", { x: x + 14, y: 102, fill: cor("--mut"), "font-size": 11 }, g, `len ${itens.length} · ${T.objetos[addr].bytes} B`);
        itens.forEach((it, k) => {
          const sx = x + 14 + k * 96;
          const novo = p.novo === k;
          const s = el("g", { "data-slot": k, "data-aponta": it }, g);
          el("rect", { x: sx, y: 114, width: 88, height: 52, rx: 6, fill: cor("--p2"),
            stroke: novo ? cor("--v") : cor("--ln"), "stroke-dasharray": novo ? "5 4" : "" }, s);
          el("text", { x: sx + 8, y: 132, fill: cor("--mut"), "font-size": 11 }, s, `[${k}]${novo ? " novo" : ""}`);
          el("text", { x: sx + 8, y: 154, fill: novo ? cor("--v") : cor("--tx"), "font-size": 12, class: "mono" }, s, curto(it));
          ints.add(it);
          pos["slot" + addr + k] = { x: sx + 44, y: 166 };
        });
        pos[addr] = { x, y: 90 };
        x += larg + 30;
      }
      // objetos apontados (ints)
      let ix = 330;
      for (const a of ints) {
        const o = T.objetos[a];
        const g = el("g", { class: "caixa", "data-obj": a }, svg);
        el("rect", { x: ix, y: 250, width: 130, height: 56, rx: 10, fill: cor("--p"), stroke: cor("--mut") }, g);
        el("text", { x: ix + 12, y: 272, fill: cor("--tx"), class: "mono" }, g, o.rotulo);
        el("text", { x: ix + 12, y: 292, fill: cor("--mut"), "font-size": 11, class: "mono" }, g, `@ ${curto(a)} · ${o.bytes} B`);
        pos[a] = { x: ix + 65, y: 250 };
        ix += 150;
      }
      for (const [addr, itens] of Object.entries(p.heap))
        itens.forEach((it, k) => {
          const s = pos["slot" + addr + k], d = pos[it];
          el("path", { d: `M${s.x} ${s.y} L${d.x} ${d.y - 2}`, stroke: cor("--mut"), "stroke-width": 1.5,
            fill: "none", "marker-end": "url(#ponta)", class: "seta", "data-de": `${addr}[${k}]`, "data-para": it }, svg);
        });

      // frame com as variáveis
      const vars = Object.entries(p.vars);
      const g = el("g", { class: "caixa", "data-frame": "module" }, svg);
      el("rect", { x: 24, y: 60, width: 250, height: 70 + Math.max(1, vars.length) * 46, rx: 10, fill: cor("--p"), stroke: cor("--mem") }, g);
      el("text", { x: 38, y: 84, fill: cor("--mem"), class: "mono" }, g, "frame <module>");
      if (!vars.length) el("text", { x: 38, y: 116, fill: cor("--mut"), "font-size": 12 }, g, "(nenhuma variável ainda)");
      vars.forEach(([nome, addr], k) => {
        const y = 100 + k * 46;
        const r = el("g", { "data-var": nome, "data-addr": addr }, g);
        el("rect", { x: 38, y, width: 222, height: 38, rx: 6, fill: cor("--p2"), stroke: cor("--ln") }, r);
        el("text", { x: 50, y: y + 24, fill: cor("--tx"), class: "mono" }, r, nome);
        el("text", { x: 130, y: y + 24, fill: cor("--mem"), class: "mono" }, r, curto(addr));
        if (pos[addr]) seta(svg, 260, y + 19, pos[addr].x - 2, pos[addr].y - 14 + k * 14, cor("--mem"), { "data-de": nome, "data-para": addr });
      });
    }

    // pilha de avaliação
    if (mostraPilha) {
      const y0 = 360;
      const g = el("g", { class: "caixa", "data-pilha": "" }, svg);
      el("text", { x: 24, y: y0 - 10, fill: cor("--mut"), "font-size": 11, "letter-spacing": 1 }, g, "PILHA DE AVALIAÇÃO (topo embaixo)");
      el("rect", { x: 24, y: y0, width: 250, height: 20 + Math.max(1, p.pilha.length) * 38, rx: 10, fill: cor("--p"), stroke: cor("--bc") }, g);
      if (!p.pilha.length) el("text", { x: 38, y: y0 + 34, fill: cor("--mut"), "font-size": 12 }, g, "(vazia)");
      p.pilha.forEach((a, k) => {
        const y = y0 + 10 + k * 38;
        const topo = k === p.pilha.length - 1;
        const o = T.objetos[a];
        el("rect", { x: 38, y, width: 222, height: 30, rx: 6, fill: cor("--p2"), stroke: topo ? cor("--bc") : cor("--ln"), "data-item-pilha": k }, g);
        el("text", { x: 50, y: y + 20, fill: topo ? cor("--bc") : cor("--tx"), "font-size": 12, class: "mono" }, g,
          `${o.rotulo} ${o.tipo === "list" ? curto(a) : ""}`);
      });
    }
  }

  function render() {
    const p = P[estado.i];
    // código
    $("#codigo").querySelectorAll("li").forEach((li, k) => li.classList.toggle("atual", k + 1 === p.linha));
    // bytecode da linha atual
    const bc = $("#bytecode");
    bc.innerHTML = "";
    P.forEach((q, k) => {
      if (q.linha !== p.linha) return;
      const li = document.createElement("li");
      li.textContent = q.instr;
      li.dataset.passo = k;
      if (k === estado.i) li.classList.add("atual");
      else if (k < estado.i) li.classList.add("feito");
      li.addEventListener("click", () => irPara(k));
      bc.appendChild(li);
    });
    // inspetor
    $("#contador").textContent = `passo ${estado.i + 1} de ${P.length}`;
    $("#oque").textContent = p.oque;
    $("#porque").textContent = p.porque;
    $("#como").textContent = p.como;
    const pont = $("#ponteiros");
    pont.innerHTML = "";
    const vs = Object.entries(p.vars);
    if (!vs.length) pont.textContent = "nenhuma variável ainda";
    vs.forEach(([n, a]) => {
      const d = document.createElement("div");
      const iguais = vs.filter(([m, b]) => m !== n && b === a).map(([m]) => m);
      d.textContent = `${n} → ${a} (${T.objetos[a].tipo})` + (iguais.length ? ` · mesmo endereço que ${iguais.join(", ")}` : "");
      d.dataset.ponteiro = n;
      pont.appendChild(d);
    });
    // saída
    $("#saida").textContent = p.saida || "";
    // memória
    desenharMemoria(p);
    // linha do tempo
    $("#agulha").value = estado.i;
    document.querySelectorAll(".bloco").forEach((b) => b.classList.toggle("ativo", +b.dataset.ini <= estado.i && estado.i <= +b.dataset.fim));
    // níveis ocultos
    document.querySelectorAll("[data-nivel-bloco]").forEach((b) => (b.hidden = estado.ocultos.has(b.dataset.nivelBloco)));
    document.querySelectorAll("[data-faixa]").forEach((f) => (f.hidden = estado.ocultos.has(f.dataset.faixa)));
  }

  function montarFaixas() {
    const f = $("#faixas");
    const n = P.length;
    const pct = (k) => (100 * k) / n;
    const faixa = (nome, rotulo) => {
      const r = document.createElement("div"); r.className = "rot"; r.textContent = rotulo; r.dataset.faixa = nome;
      const t = document.createElement("div"); t.className = "trilho"; t.dataset.faixa = nome;
      f.append(r, t);
      return t;
    };
    const tc = faixa("codigo", "código");
    const tb = faixa("bytecode", "bytecode");
    const tm = faixa("memoria", "memória");
    const ts = faixa("saida", "SO / saída");
    let ini = 0;
    P.forEach((p, k) => {
      const b = document.createElement("div"); b.className = "bloco";
      b.style.cssText = `left:${pct(k)}%;width:calc(${pct(1)}% - 3px);background:var(--bc)`;
      b.dataset.ini = b.dataset.fim = k; tb.appendChild(b);
      if (p.mem) { const m = document.createElement("div"); m.className = "marca"; m.style.left = `calc(${pct(k)}% + ${pct(1) / 2}%)`; m.title = "memória mudou"; tm.appendChild(m); }
      if (k === n - 1 || P[k + 1].linha !== p.linha) {
        const c = document.createElement("div"); c.className = "bloco";
        c.style.cssText = `left:${pct(ini)}%;width:calc(${pct(k - ini + 1)}% - 3px);background:var(--code)`;
        c.dataset.ini = ini; c.dataset.fim = k; c.title = `linha ${p.linha}`; tc.appendChild(c);
        ini = k + 1;
      }
    });
    const s0 = P.findIndex((p) => p.saida);
    if (s0 >= 0) { const s = document.createElement("div"); s.className = "bloco"; s.style.cssText = `left:${pct(s0)}%;width:${pct(n - s0)}%;background:var(--gate)`; s.dataset.ini = s0; s.dataset.fim = n - 1; ts.appendChild(s); }
    f.querySelectorAll(".bloco").forEach((b) => b.addEventListener("click", () => irPara(+b.dataset.ini)));
  }

  function escolher(grupo, botao, attr) {
    grupo.querySelectorAll("button").forEach((b) => b.setAttribute(attr, String(b === botao)));
  }

  // ---------- montagem ----------
  $("#arquivo").textContent = "📂 " + T.arquivo;
  { const p = document.getElementById("prompt-term"); if (p) p.textContent = "$ python " + T.arquivo; }
  $("#aviso-exemplo").hidden = !T.exemplo;
  T.codigo.forEach((linha, k) => {
    const li = document.createElement("li");
    li.textContent = linha;
    li.addEventListener("click", () => irPara(P.findIndex((p) => p.linha === k + 1)));
    $("#codigo").appendChild(li);
  });
  $("#agulha").max = P.length - 1;
  montarFaixas();

  $("#agulha").addEventListener("input", (e) => irPara(+e.target.value));
  $("#proximo").addEventListener("click", proximo);
  $("#anterior").addEventListener("click", anterior);
  $("#inicio").addEventListener("click", () => irPara(0));
  $("#fim").addEventListener("click", () => irPara(P.length - 1));
  $("#tocar").addEventListener("click", () => tocar(!estado.tocando));
  $("#granularidade").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    estado.gran = b.dataset.gran; escolher($("#granularidade"), b, "aria-checked");
    document.querySelectorAll(".gran-nome").forEach((s) => (s.textContent = b.textContent));
  });
  $("#velocidade").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    estado.vel = +b.dataset.vel; escolher($("#velocidade"), b, "aria-checked");
    if (estado.tocando) tocar(true);
  });
  document.querySelectorAll("[role=tab]").forEach((aba) => aba.addEventListener("click", () => {
    escolher(aba.parentElement, aba, "aria-selected");
    const fis = aba.dataset.visao === "fisica";
    $("#visao-fisica").hidden = !fis; $("#visao-fluxograma").hidden = fis; $("#tempo").hidden = !fis;
  }));
  $("#niveis").addEventListener("change", (e) => {
    const n = e.target.dataset.nivel;
    e.target.checked ? estado.ocultos.delete(n) : estado.ocultos.add(n);
    render();
  });
  $("#tema").addEventListener("click", () => { document.documentElement.classList.toggle("claro"); render(); });
  $("#ajuda").addEventListener("click", () => {
    const p = $("#painel-ajuda"); p.hidden = !p.hidden; $("#ajuda").setAttribute("aria-expanded", String(!p.hidden));
  });
  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" && e.target.type === "range" && e.key.startsWith("Arrow")) return; // o slider já trata
    const k = e.key;
    if (k === " ") { e.preventDefault(); tocar(!estado.tocando); }
    else if (k === "ArrowRight") { e.preventDefault(); proximo(); }
    else if (k === "ArrowLeft") { e.preventDefault(); anterior(); }
    else if (k === "Home") irPara(0);
    else if (k === "End") irPara(P.length - 1);
    else if (k === "l" || k === "L") document.querySelector('[data-gran="linha"]').click();
    else if (k === "i" || k === "I") document.querySelector('[data-gran="instrucao"]').click();
    else if (k === "?") $("#ajuda").click();
  });
  window.addEventListener("resize", render);
  render();
  window.__codegraph = estado; // para os testes automatizados
  estado.irPara = irPara; estado.passos = P; // usado pelos modos de exibição (fisica_modos.js)
})();
