// Modos de exibição da visão Física: a pessoa escolhe quanto ver de cada vez.
//   enxuto      : código, memória e saída (o resto se liga quando quiser)
//   elevador    : uma camada aberta por vez; as outras viram trilhos
//   mergulho    : clica num trecho do código e desce só nele
//   progressivo : começa pelo código e revela uma camada por clique
// Tudo reaproveita os níveis do app.js (marcando/desmarcando as caixas de #niveis).
(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const est = window.__codegraph;
  const CAMADAS = [            // [nível, rótulo], na ordem em que se "desce" no computador
    ["codigo", "Código"], ["tokens", "Tokens"], ["ast", "Árvore (AST)"], ["bytecode", "Bytecode"],
    ["pilha", "Pilha de avaliação"], ["memoria", "Memória"], ["cd8", "CPU CD-8"], ["portas", "Portas e tensão"], ["saida", "Saída (SO)"]].filter(([n]) => !(window.TRACE.pilha_real === false && n === "pilha"));
  // trace real: selo com o que foi gravado e camadas que não existem nele
  const T = window.TRACE;
  if (T.real) {
    const selo = $("#aviso-real");
    selo.hidden = false;
    selo.textContent = `● trace real · ${T.passos.length} passos` + (T.cortado ? ` · cortado em ${T.max_passos}` : "") + (T.erro ? " · terminou com erro" : "");
    selo.classList.toggle("atencao", !!(T.cortado || T.erro));
  }
  if (T.pilha_real === false) {           // o CPython não expõe a pilha de avaliação ao Python
    const cx = document.querySelector('#niveis input[data-nivel="pilha"]');
    cx.checked = false; cx.dispatchEvent(new Event("change", { bubbles: true })); cx.disabled = true;
    cx.parentElement.classList.add("indisponivel");
    cx.parentElement.title = "A pilha de avaliação do CPython não é acessível pelo Python; no trace real ela não é mostrada.";
  }
  const semPilha = T.pilha_real === false;

  const modos = { atual: localStorage.getItem("cg.fisica.modo") || "enxuto", aberta: "codigo", reveladas: [] };
  window.__fisicaModos = modos;

  // liga só os níveis pedidos, usando as caixas existentes (o app.js redesenha no "change")
  let mostrar = function (niveis) {
    document.querySelectorAll("#niveis input").forEach((cx) => {
      const quer = niveis.includes(cx.dataset.nivel);
      if (cx.checked !== quer) { cx.checked = quer; cx.dispatchEvent(new Event("change", { bubbles: true })); }
    });
    // "codigo" não tem caixa no app.js: tratamos aqui
    est.ocultos[niveis.includes("codigo") ? "delete" : "add"]("codigo");
    document.querySelectorAll('[data-nivel-bloco="codigo"]').forEach((b) => (b.hidden = !niveis.includes("codigo")));
  }

  // camadas novas começam escondidas (o app.js só conhece as que tinham caixa marcada)
  ;["tokens", "ast", "cd8", "portas"].forEach((n) => est.ocultos.add(n));
  const _mostrar = mostrar;
  mostrar = function (niveis) {
    _mostrar(niveis);
    ["tokens", "ast", "cd8", "portas"].forEach((n) => {
      est.ocultos[niveis.includes(n) ? "delete" : "add"](n);
      document.querySelectorAll(`[data-nivel-bloco="${n}"]`).forEach((b) => (b.hidden = !niveis.includes(n)));
    });
  };
  document.querySelectorAll('#niveis input[data-nivel="tokens"],#niveis input[data-nivel="ast"],#niveis input[data-nivel="cd8"],#niveis input[data-nivel="portas"]').forEach((cx) =>
    cx.addEventListener("change", () => document.querySelectorAll(`[data-nivel-bloco="${cx.dataset.nivel}"]`).forEach((b) => (b.hidden = !cx.checked))));

  function destacar(nivel) {
    document.querySelectorAll(`[data-nivel-bloco="${nivel}"]`).forEach((b) => {
      b.classList.remove("camada-nova"); void b.offsetWidth; b.classList.add("camada-nova");
    });
  }

  function aplicar() {
    const m = modos.atual;
    document.documentElement.classList.remove("modo-enxuto", "modo-elevador", "modo-mergulho", "modo-progressivo");
    document.documentElement.classList.add("modo-" + m);
    document.querySelectorAll("#modos [data-modo]").forEach((b) => b.setAttribute("aria-checked", b.dataset.modo === m));
    $("#elevador").hidden = m !== "elevador";
    $("#progressivo").hidden = m !== "progressivo";
    $("#mergulho").hidden = true;
    if (m === "enxuto") mostrar(["codigo", "memoria", "saida"]);
    if (m === "elevador") { desenharElevador(); mostrar([modos.aberta]); }
    if (m === "mergulho") mostrar(["codigo", "saida"]);
    if (m === "progressivo") mostrar(["codigo", "saida", ...modos.reveladas]);
    atualizarProgressivo();
  }

  function trocar(m) { modos.atual = m; localStorage.setItem("cg.fisica.modo", m); aplicar(); }
  document.querySelectorAll("#modos [data-modo]").forEach((b) => b.addEventListener("click", () => trocar(b.dataset.modo)));

  // ----- elevador -----
  function desenharElevador() {
    const box = $("#elevador"); box.innerHTML = "";
    for (const [n, rot] of CAMADAS) {
      const b = document.createElement("button");
      b.textContent = rot; b.dataset.camada = n; b.setAttribute("aria-current", n === modos.aberta);
      b.addEventListener("click", () => { modos.aberta = n; desenharElevador(); mostrar([n]); destacar(n); });
      box.appendChild(b);
    }
  }
  document.addEventListener("keydown", (e) => {        // ↑ ↓ trocam de andar no elevador
    if (modos.atual !== "elevador" || !["ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const i = CAMADAS.findIndex((c) => c[0] === modos.aberta);
    const j = Math.max(0, Math.min(CAMADAS.length - 1, i + (e.key === "ArrowDown" ? 1 : -1)));
    modos.aberta = CAMADAS[j][0]; desenharElevador(); mostrar([modos.aberta]); destacar(modos.aberta);
  });

  // ----- progressivo -----
  const ORDEM_PROG = ["tokens", "ast", "bytecode", "pilha", "memoria", "cd8", "portas"].filter((n) => !(semPilha && n === "pilha"));
  function atualizarProgressivo() {
    const prox = ORDEM_PROG.find((n) => !modos.reveladas.includes(n));
    $("#prog-mais").disabled = !prox;
    $("#prog-mais").textContent = prox ? "+ " + CAMADAS.find((c) => c[0] === prox)[1].toLowerCase() : "tudo visível";
    $("#prog-menos").disabled = !modos.reveladas.length;
  }
  $("#prog-mais").addEventListener("click", () => {
    const prox = ORDEM_PROG.find((n) => !modos.reveladas.includes(n)); if (!prox) return;
    modos.reveladas.push(prox); mostrar(["codigo", "saida", ...modos.reveladas]); destacar(prox); atualizarProgressivo();
  });
  $("#prog-menos").addEventListener("click", () => {
    modos.reveladas.pop(); mostrar(["codigo", "saida", ...modos.reveladas]); atualizarProgressivo();
  });

  // ----- mergulho -----
  function mergulhar(linha, instr) {
    const T = window.TRACE, P = est.passos, box = $("#mergulho");
    const passos = P.map((p, i) => [p, i]).filter(([p]) => p.linha === linha);
    box.hidden = false; box.innerHTML = "";
    const trilha = document.createElement("div"); trilha.className = "trilha";
    const voltar = document.createElement("button"); voltar.textContent = "Código";
    voltar.addEventListener("click", () => { box.hidden = true; mostrar(["codigo", "saida"]); });
    trilha.append(voltar, ` › linha ${linha}: ${T.codigo[linha - 1]}`);
    if (instr != null) {
      const v2 = document.createElement("button"); v2.textContent = `linha ${linha}`;
      v2.addEventListener("click", () => mergulhar(linha));
      trilha.innerHTML = ""; trilha.append(voltar, " › ", v2, ` › ${P[instr].instr}`);
    }
    box.appendChild(trilha);
    const h = document.createElement("h3");
    if (instr == null) {
      h.textContent = `O que "${T.codigo[linha - 1]}" vira por dentro: ${passos.length} instruções`;
      box.appendChild(h);
      const ol = document.createElement("ol");
      for (const [p, i] of passos) {
        const li = document.createElement("li");
        li.innerHTML = `<span class="instr mono"></span> · <span></span>`;
        li.children[0].textContent = p.instr; li.children[1].textContent = p.oque;
        li.addEventListener("click", () => mergulhar(linha, i));
        ol.appendChild(li);
      }
      box.appendChild(ol);
      est.irPara(passos[0][1]);
    } else {
      const p = P[instr];
      h.textContent = p.instr; box.appendChild(h);
      for (const [k, txt] of [["Por quê", p.porque], ["Como", p.como]]) {
        const d = document.createElement("p"); d.innerHTML = "<b></b> "; d.firstChild.textContent = k; d.append(txt); box.appendChild(d);
      }
      const ver = document.createElement("button"); ver.className = "botao"; ver.textContent = "ver na memória ▾";
      ver.addEventListener("click", () => { box.hidden = true; mostrar(["codigo", "saida", "pilha", "memoria"]); destacar("memoria"); });
      box.appendChild(ver);
      est.irPara(instr);
    }
  }
  $("#codigo").addEventListener("click", (e) => {
    if (modos.atual !== "mergulho") return;
    const li = e.target.closest("li"); if (!li) return;
    mergulhar([...li.parentElement.children].indexOf(li) + 1);
  }, true);

  aplicar();
})();

// ----- enxuto: inspetor começa recolhido; player resumido, detalhes sob demanda -----
(function () {
  const $ = (s) => document.querySelector(s);
  const est = window.__codegraph;
  const pref = JSON.parse(localStorage.getItem("cg.fisica.ui") || '{"inspetor":false,"detalhes":false}');
  function aplicar() {
    $("#visao-fisica").classList.toggle("insp-recolhido", !pref.inspetor);
    $("#dobra-inspetor").setAttribute("aria-expanded", pref.inspetor);
    $("#tempo").classList.toggle("compacto", !pref.detalhes);
    $("#detalhes-player").setAttribute("aria-expanded", pref.detalhes);
    $("#detalhes-player").textContent = pref.detalhes ? "menos ▴" : "detalhes ▾";
    localStorage.setItem("cg.fisica.ui", JSON.stringify(pref));
  }
  $("#dobra-inspetor").addEventListener("click", () => { pref.inspetor = !pref.inspetor; aplicar(); });
  $("#detalhes-player").addEventListener("click", () => { pref.detalhes = !pref.detalhes; aplicar(); });
  // agulha resumida espelha a principal
  const mini = $("#agulha-mini"), cheia = $("#agulha");
  mini.max = cheia.max;
  const sinc = () => { mini.value = est.i; $("#contador-mini").textContent = `${est.i + 1}/${+cheia.max + 1}`; };
  mini.addEventListener("input", () => est.irPara(+mini.value));
  new MutationObserver(sinc).observe($("#contador"), { childList: true, characterData: true, subtree: true });
  sinc(); aplicar();
})();

// ----- camadas tokens, AST e CPU CD-8 da linha atual -----
(function () {
  const $ = (s) => document.querySelector(s);
  const est = window.__codegraph, T = window.TRACE;
  const esc = (t) => String(t).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const bin8 = (v) => (v & 255).toString(2).padStart(8, "0");
  let cpuIdx = {};                                  // linha → passos da CD-8 daquela linha
  if (T.cd8 && T.cd8.suportado) T.cd8.passos.forEach((p, i) => (cpuIdx[p.linha] ??= []).push(i));

  function desenhar() {
    const p = est.passos[est.i]; if (!p) return;
    const L = String(p.linha);
    const toks = (T.tokens_por_linha || {})[L];
    $("#tokens").innerHTML = toks ? toks.map(([t, x]) => `<span class="t-${t}">${esc(x)}<small>${t}</small></span>`).join("")
      : '<span>disponível no trace real</span>';
    const arv = (T.ast_por_linha || {})[L];
    $("#ast").textContent = arv ? arv.join("\n") : "disponível no trace real";
    const box = $("#cd8"), bp = $("#portas");
    const semPortas = (txt) => (bp.innerHTML = `<h4>PORTAS LÓGICAS E TENSÃO</h4>${txt}`);
    if (!T.cd8) { box.innerHTML = "<h4>CPU DIDÁTICA CD-8</h4>disponível no trace real"; semPortas("disponível no trace real (abra um arquivo seu no app)"); return; }
    if (!T.cd8.suportado) {
      box.innerHTML = `<h4>CPU DIDÁTICA CD-8</h4>Este programa não cabe na CD-8 (8 bits, só inteiros, + e −, if/while, print).<div class="nota-cd8">${esc(T.cd8.motivo)}</div>`;
      semPortas(`As portas mostram as contas da CPU CD-8, e este programa não cabe nela.<div class="nota-cd8">${esc(T.cd8.motivo)}<br>Experimente um arquivo só com inteiros, + e −, if/while e print, como exemplos/conta_cd8.py.</div>`);
      return;
    }
    const idx = cpuIdx[p.linha] || [];
    // dentro da linha, avança junto com o passo do Python (proporcional), sem nunca inventar valores
    const doMesmo = est.passos.map((q, i) => [q, i]).filter(([q]) => q.linha === p.linha);
    const pos = doMesmo.findIndex(([, i]) => i === est.i);
    const k = idx.length ? idx[Math.min(idx.length - 1, Math.floor((pos / Math.max(1, doMesmo.length)) * idx.length))] : null;
    if (k == null) { box.innerHTML = "<h4>CPU DIDÁTICA CD-8</h4>esta linha não gera instruções na CD-8"; semPortas("esta linha não gera instruções na CD-8"); return; }
    const c = T.cd8.passos[k];
    box.innerHTML = `<h4>CPU DIDÁTICA CD-8 · linha ${p.linha} · instrução ${idx.indexOf(k) + 1} de ${idx.length}</h4>
      <div class="regs">${c.reg.map((v, r) => `<div class="reg"><b>R${r}</b>${v > 127 ? v - 256 : v}<span class="bits">${bin8(v)}</span></div>`).join("")}</div>
      <div>PC <b>${c.pc}</b> · <span class="instr">${esc(c.instrucao)}</span> · Z=${c.z} N=${c.n}</div>
      <div class="nota-cd8">modelo didático: o seu código compilado para uma CPU de 8 bits feita de portas lógicas (não é a sua CPU real)</div>`;
    bp.innerHTML = portas(idx.filter((j) => j <= k).map((j) => T.cd8.passos[j].ula).filter(Boolean).pop(), c.ula);
  }
  // camada portas + tensão: as 8 colunas da ULA, bit 7 à esquerda (como se escreve um número)
  function portas(u, agora) {                       // u = última conta da ULA nesta linha até aqui
    if (!u) return '<h4>PORTAS LÓGICAS E TENSÃO</h4>esta linha não faz conta na ULA (só move valores): nenhuma porta é acionada.';
    const cols = [...u.colunas].reverse(), soma = "vai" in u.colunas[0];
    const linha = (rot, k, volts) => `<tr><th>${rot}</th>${cols.map((c) => `<td class="b${c[k]}">${volts ? (c[k] ? "3,3 V" : "0 V") : c[k]}</td>`).join("")}</tr>`;
    return `<div class="portas"><h4>⚡ PORTAS LÓGICAS E TENSÃO · ${agora ? "" : "última conta da linha · "}${u.op} ${u.a} e ${u.b} · ${u.nands} portas NAND</h4>
      <table><tr><th></th>${cols.map((_, i) => `<th>bit ${7 - i}</th>`).join("")}</tr>
      ${linha("A", "a")}${linha(u.op === "SUB" ? "¬B" : "B", "b")}${soma ? linha("vem", "vem") : ""}
      ${linha("saída", "s")}${soma ? linha("vai", "vai") : ""}${linha("tensão", "s", true)}</table>
      <div class="nota-cd8">${soma ? "cada coluna é um somador completo (15 NANDs): soma = A ⊕ B ⊕ vem; vai = A·B + vem·(A ⊕ B). O vai-um anda da direita para a esquerda." : "cada coluna é uma porta " + u.op + " independente."}
      ${u.op === "SUB" ? " Subtrair = somar o complemento de 2: B invertido (¬B) e vem = 1 na coluna 0." : ""}
      Tensão: modelo didático com 1 = 3,3 V e 0 = 0 V (chips reais usam faixas).</div></div>`;
  }
  new MutationObserver(desenhar).observe($("#contador"), { childList: true, characterData: true, subtree: true });
  desenhar();
})();
