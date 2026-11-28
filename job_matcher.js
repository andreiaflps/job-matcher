const sessions = new WeakMap();
const labels = {
  atendido: ["yes", "Atendido", "✓"],
  parcial: ["partial", "Parcial", "◐"],
  sem_evidencia: ["missing", "A completar", "○"],
};
const filters = ["Todos", "Obrigatório", "Desejável"];
const choices = [
  "Tenho experiência prática",
  "Estudei ou usei em projeto pessoal",
  "Não tenho experiência",
  "Revisar depois",
];
const escape = (value) => String(value).replace(/[&<>"']/g, (character) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]
);
const kind = (item) => filters[item.tipo === "desejavel" ? 2 : 1];
const statusPill = (status) => {
  const [color, label, icon] = labels[status];
  return `<span class="pill ${color}"><span aria-hidden="true">${icon}</span> ${label}</span>`;
};

function scoreCard(cargo, score, totals) {
  const circumference = 2 * Math.PI * 52;
  const headline = score === 100 ? "Seu currículo atende aos requisitos"
    : score >= 75 ? "Seu currículo cobre a maioria dos requisitos"
    : score >= 45 ? "Seu currículo cobre cerca de metade dos requisitos"
    : "Seu currículo cobre parte dos requisitos";
  return `
    <p class="eyebrow">${escape(cargo)}</p>
    <div class="score-summary">
      <svg viewBox="0 0 120 120" width="112" height="112" aria-hidden="true">
        <circle class="score-track" cx="60" cy="60" r="52"/>
        <circle class="score-arc" cx="60" cy="60" r="52" stroke-dasharray="${circumference}" stroke-dashoffset="${circumference * (1 - score / 100)}" transform="rotate(-90 60 60)" ${score === 0 ? "hidden" : ""}/>
        <text x="60" y="60" text-anchor="middle" dominant-baseline="central">${score}</text>
      </svg>
      <div><h2 tabindex="-1">${headline}</h2><p class="muted">Aderência de ${score} de 100</p></div>
    </div>
    <div class="score-bar" aria-hidden="true">${totals.map((total) => `<span style="flex: ${total}"></span>`).join("")}</div>
    <ul class="score-legend">${Object.keys(labels).map((status, index) =>
      `<li>${statusPill(status)}<strong>${totals[index]}</strong></li>`).join("")}</ul>`;
}

const resumeHeadings = {
  resumo: /^(resumo( profissional)?|perfil( profissional)?|professional summary|summary|professional profile|profile)$/i,
  skills: /^(compet[eê]ncias( t[eé]cnicas)?|habilidades( t[eé]cnicas)?|qualifica[cç][oõ]es|technical skills|core skills|skills)$/i,
  experience: /^(experi[eê]ncia(s)?( profissional| profissionais)?|hist[oó]rico profissional|professional experience|work experience|earlier experience|experience|employment history)$/i,
  other: /^(forma[cç][aã]o( acad[eê]mica)?|escolaridade|education|certifica[cç][oõ]es( e (cursos|treinamentos))?|certifications( and training)?|cursos( complementares)?|treinamentos|training|idiomas|languages|projetos|projects|objetivo( profissional)?|career objective)$/i,
};

function resumeParagraphs(text, experience) {
  const lines = text.trim().split(/\r\n?|\n/).map((line) => line.trim());
  const sectionOf = (line) => Object.keys(resumeHeadings).find((key) =>
    resumeHeadings[key].test(line.replace(/:$/, "")));
  const english = lines.some((line) => /^(professional summary|technical skills|professional experience|work experience|employment history|education):?$/i.test(line));
  const firstSection = lines.findIndex(sectionOf);
  const summary = lines.findIndex((line) => sectionOf(line) === "resumo");
  const nextSection = lines.findIndex((line, index) => index > summary && sectionOf(line));
  const insertAt = summary >= 0
    ? (nextSection < 0 ? lines.length : nextSection)
    : (firstSection >= 0 ? firstSection : 1);
  const paragraphs = [];
  const addSummary = () => {
    if (summary < 0) paragraphs.push([english ? "Professional Summary" : "Resumo profissional", "Heading1"]);
    for (const detail of experience) paragraphs.push([detail, "ListParagraph", true]);
  };
  let currentSection;
  if (sectionOf(lines[0]) || lines[0].length > 90) {
    paragraphs.push([english ? "Resume" : "Currículo", "Title"]);
  }
  lines.forEach((line, index) => {
    if (index === insertAt) addSummary();
    if (!line) return;
    const section = sectionOf(line);
    if (section) {
      currentSection = section;
      paragraphs.push([line.replace(/:$/, ""), "Heading1"]);
    } else if (index === 0 && !paragraphs.length) {
      paragraphs.push([line, "Title"]);
    } else if (/^(?:[•●▪◦*–—-]|\d+[.)])\s+/.test(line)) {
      paragraphs.push([line.replace(/^(?:[•●▪◦*–—-]|\d+[.)])\s+/, ""), "ListParagraph", true]);
    } else if (currentSection === "experience" && line.length <= 120 && /\s[|–—]\s/.test(line)) {
      paragraphs.push([line, "Heading2"]);
    } else {
      paragraphs.push([line, "Normal"]);
    }
  });
  if (insertAt === lines.length) addSummary();
  return paragraphs;
}

function createDocx(text, experience) {
  const wordType = "application/vnd.openxmlformats-officedocument.wordprocessingml";
  const wordNamespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
  const relationshipNamespace = "http://schemas.openxmlformats.org/package/2006/relationships";
  const relationshipPrefix = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
  const paragraphs = resumeParagraphs(text, experience).map(([line, style, bullet]) => {
    const runs = line.split(/\r\n?|\n/).map((part) => {
      const safe = escape(part.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, ""));
      return `<w:t xml:space="preserve">${safe}</w:t>`;
    }).join("<w:br/>");
    const numbering = bullet ? '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' : "";
    return `<w:p><w:pPr><w:pStyle w:val="${style}"/>${numbering}</w:pPr><w:r>${runs}</w:r></w:p>`;
  }).join("");
  const files = {
    "[Content_Types].xml": `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
      <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
      <Override PartName="/word/document.xml" ContentType="${wordType}.document.main+xml"/>
      <Override PartName="/word/styles.xml" ContentType="${wordType}.styles+xml"/>
      <Override PartName="/word/numbering.xml" ContentType="${wordType}.numbering+xml"/>
    </Types>`,
    "_rels/.rels": `<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
      <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
    </Relationships>`,
    "word/document.xml": `<w:document xmlns:w="${wordNamespace}"><w:body>${paragraphs}
      <w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="900" w:right="1000" w:bottom="900" w:left="1000" w:header="450" w:footer="450" w:gutter="0"/></w:sectPr></w:body></w:document>`,
    "word/_rels/document.xml.rels": `<Relationships xmlns="${relationshipNamespace}">
      <Relationship Id="rId1" Type="${relationshipPrefix}/styles" Target="styles.xml"/>
      <Relationship Id="rId2" Type="${relationshipPrefix}/numbering" Target="numbering.xml"/>
    </Relationships>`,
    "word/styles.xml": `<w:styles xmlns:w="${wordNamespace}">
      <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/>
        <w:pPr><w:spacing w:after="100" w:line="260" w:lineRule="auto"/></w:pPr>
        <w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/></w:rPr></w:style>
      <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/>
        <w:pPr><w:keepNext/><w:spacing w:after="180"/></w:pPr><w:rPr><w:b/><w:sz w:val="44"/></w:rPr></w:style>
      <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>
        <w:pPr><w:keepNext/><w:spacing w:before="220" w:after="90"/><w:outlineLvl w:val="0"/></w:pPr>
        <w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>
      <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/>
        <w:pPr><w:keepNext/><w:spacing w:before="140" w:after="60"/><w:outlineLvl w:val="1"/></w:pPr>
        <w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>
      <w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/>
        <w:basedOn w:val="Normal"/></w:style>
    </w:styles>`,
    "word/numbering.xml": `<w:numbering xmlns:w="${wordNamespace}">
      <w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/>
        <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/>
          <w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="180"/></w:pPr>
        </w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
    </w:numbering>`,
  };
  const encoder = new TextEncoder();
  const fileParts = [];
  const directory = [];
  let offset = 0;
  let directorySize = 0;
  // DOCX is an Open Packaging Conventions ZIP archive. Store the XML parts uncompressed.
  for (const [path, xml] of Object.entries(files)) {
    const name = encoder.encode(path);
    const content = encoder.encode(xml);
    let crc = 0xffffffff;
    for (const byte of content) {
      crc ^= byte;
      for (let bit = 0; bit < 8; bit++) {
        crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
      }
    }
    crc ^= 0xffffffff;

    const local = new DataView(new ArrayBuffer(30));
    local.setUint32(0, 0x04034b50, true);
    local.setUint16(4, 20, true);
    local.setUint16(12, 33, true);
    local.setUint32(14, crc, true);
    local.setUint32(18, content.length, true);
    local.setUint32(22, content.length, true);
    local.setUint16(26, name.length, true);
    fileParts.push(local.buffer, name, content);

    const entry = new DataView(new ArrayBuffer(46));
    entry.setUint32(0, 0x02014b50, true);
    entry.setUint16(4, 20, true);
    new Uint8Array(entry.buffer, 6, 26).set(new Uint8Array(local.buffer, 4, 26));
    entry.setUint32(42, offset, true);
    directory.push(entry.buffer, name);
    directorySize += entry.byteLength + name.length;
    offset += local.byteLength + name.length + content.length;
  }
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, Object.keys(files).length, true);
  end.setUint16(10, Object.keys(files).length, true);
  end.setUint32(12, directorySize, true);
  end.setUint32(16, offset, true);
  return new Blob([...fileParts, ...directory, end.buffer], { type: wordType + ".document" });
}

function matchMessage(score) {
  if (score >= 96 && score <= 100) return "Excelente! Match perfeito com a vaga";
  if (score >= 92 && score <= 95) return "Parabens! Você tem grandes chances de conseguir a vaga";
  if (score >= 89 && score <= 91) return "Muito bom!";
  return "";
}

function studyLinks(topic) {
  if (/\bsap\s+activ(?:ate|ite)\b/i.test(topic)) return [
    ["Fases da metodologia SAP Activate", "https://learning.sap.com/courses/discovering-sap-activate-implementation-tools-and-methodology/describing-the-methodology-structure_d959f6fc-ebfc-4143-94b3-6b83a6339b8b"],
    ["Planejamento de uma implementação com SAP Activate", "https://learning.sap.com/courses/cloud-onboarding-for-sap-ipd/planning-your-implementation-with-sap-activate_cd1db806-f371-434b-9a04-3fbe32aa9965"],
  ];
  if (/reforma tribut[aá]ria/i.test(topic)) return [
    ["Visão geral da Reforma Tributária", "https://www.gov.br/fazenda/pt-br/acesso-a-informacao/acoes-e-programas/reforma-tributaria"],
    ["Manuais da Reforma Tributária do Consumo", "https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/manuais/reforma-tributaria-do-consumo"],
  ];
  return [
    ["Buscar documentação ou guia introdutório", `https://www.google.com/search?q=${encodeURIComponent(topic + " documentação oficial guia introdutório")}`],
    ["Buscar um exercício ou estudo de caso", `https://www.google.com/search?q=${encodeURIComponent(topic + " exercício prático estudo de caso")}`],
  ];
}

export default function ({ data, parentElement, setTriggerValue }) {
  const screen = parentElement.querySelector("#screen");
  const navigation = [...parentElement.querySelectorAll("[data-page]")];
  const requirements = data.requisitos;
  const priority = (item) => 2 * Number(item.tipo === "desejavel") + Number(item.status === "atendido");
  const ordered = [...requirements].sort((a, b) => priority(a) - priority(b));
  const queue = ordered.filter((item) => item.status !== "atendido");
  let state = sessions.get(parentElement);
  if (state?.id !== data.id) {
    state = {
      id: data.id, page: 0, index: 0, filter: "Todos",
      answers: queue.map(() => ({ choice: -1, text: "", done: false })),
    };
    sessions.set(parentElement, state);
  }

  const openPage = (page) => {
    state.page = page;
    render();
    screen.querySelector(page === 0 ? ".score-summary h2" : "h1")?.focus({ preventScroll: true });
    (parentElement.host ?? screen).scrollIntoView({ block: "start" });
  };

  function diagnosis() {
    const visible = ordered.filter((item) => state.filter === "Todos" || kind(item) === state.filter);
    const unanswered = state.answers.filter((answer) => !answer.done).length;
    screen.innerHTML = `
      <div class="diagnosis-grid">
      <aside class="card diagnosis-score">
        ${scoreCard(data.cargo, data.nota, data.totais)}
        <button id="review" class="primary">${unanswered ? `Responder ${unanswered} ${unanswered === 1 ? "pergunta" : "perguntas"}` : "Ir para a revisão"}</button>
        <button id="open-disc" class="primary">${data.discConcluido ? "Ver avaliação comportamental DISC" : "Fazer avaliação comportamental DISC"}</button>
      </aside>
      <section>
        <div class="requirements-header">
          <div><h2>Requisitos da vaga</h2><p class="muted">${requirements.length} requisitos · pendências obrigatórias primeiro</p></div>
          <div class="filters">${filters.map((label) =>
          `<button data-filter="${label}" aria-pressed="${label === state.filter}">${label}</button>`).join("")}</div>
        </div>
        ${visible.map((item) => {
          return `<article class="requirement">${statusPill(item.status)}<span class="kind">${kind(item)}</span>
            <h3>${escape(item.requisito)}</h3>
            <p class="muted">${escape(item.evidencia || "Nenhuma evidência identificada no currículo.")}</p>
            ${item.lacuna ? `<p class="muted">${escape(item.lacuna)}</p>` : ""}
            ${item.status !== "atendido" ? `<button class="text-button" data-question="${queue.indexOf(item)}">Responder agora ›</button>` : ""}
          </article>`;
        }).join("") || '<p class="muted">Nenhum requisito nesta categoria.</p>'}
      </section></div>`;
    screen.querySelector("#review").onclick = () => {
      state.index = Math.max(0, state.answers.findIndex((answer) => !answer.done));
      openPage(1);
    };
    screen.querySelector("#open-disc").onclick = () => {
      if (!data.discConcluido && !data.discAberto) {
        setTriggerValue("abrir_disc", true);
        return;
      }
      document.querySelector(".st-key-painel_disc_diagnostico")?.scrollIntoView({ block: "start" });
    };
    screen.querySelectorAll("[data-question]").forEach((button) => {
      button.onclick = () => { state.index = Number(button.dataset.question); openPage(1); };
    });
    screen.querySelectorAll("[data-filter]").forEach((button) => {
      button.onclick = () => {
        state.filter = button.dataset.filter;
        diagnosis();
        screen.querySelector('[aria-pressed="true"]').focus();
      };
    });
  }

  const reviewedItems = () => queue.filter((_, index) => {
    const answer = state.answers[index];
    return answer.done && (answer.choice === 0 || answer.choice === 1);
  });

  function practicalAnswers() {
    return Object.fromEntries(reviewedItems().flatMap((item) => {
      const answer = state.answers[queue.indexOf(item)];
      const text = answer.text.trim().replace(/\r\n?/g, "\n");
      return answer.choice === 0 && text ? [[item.id, text]] : [];
    }));
  }

  function updatedResume(complements = practicalAnswers()) {
    const additions = Object.values(complements);
    return additions.length
      ? `${data.textoCv}\n\nCOMPETÊNCIAS E EXPERIÊNCIAS COMPLEMENTARES\n\n${[...new Set(additions)].join("\n\n")}`
      : "";
  }

  function recalculateScore() {
    if (state.pending) return;
    state.pending = true;
    state.error = "";
    openPage(2);
    const complementos = practicalAnswers();
    setTriggerValue("reanalisar", { curriculo: updatedResume(complementos) || data.textoCv, complementos });
  }

  function review() {
    const item = queue[state.index];
    if (!item) {
      screen.innerHTML = `<section class="review-panel"><h1 tabindex="-1">Revisão guiada</h1>
        <p>Todos os requisitos estão atendidos.</p><button id="next" class="primary score-action">Recalcular score</button></section>`;
      screen.querySelector("#next").onclick = recalculateScore;
      screen.querySelector("#next").disabled = Boolean(state.pending);
      return;
    }
    const answer = state.answers[state.index];
    const last = state.index === queue.length - 1;
    screen.innerHTML = `
      <section class="review-panel">
        <div class="review-meta"><strong class="eyebrow">Pergunta ${state.index + 1} de ${queue.length}</strong><span class="muted">${kind(item)}</span></div>
        <div class="review-progress" aria-hidden="true">${queue.map((_, index) =>
          `<span class="${index <= state.index ? "active" : ""}"></span>`).join("")}</div>
        <h1 tabindex="-1">${escape(item.requisito)}</h1>
        <p class="review-question">${escape(item.pergunta || item.lacuna || "Qual experiência ou estudo você pode comprovar para este requisito?")}</p>
        <p class="note"><strong>O que já está no currículo</strong><br><span class="muted">${escape(item.evidencia || "Nenhuma evidência identificada no currículo.")}</span></p>
        <div class="options" role="radiogroup" aria-label="Sua experiência">${choices.map((choice, index) =>
          `<label><input type="radio" name="answer" value="${index}" ${index === answer.choice ? "checked" : ""}> ${choice}</label>`).join("")}</div>
        <div id="evidence" hidden><label for="context">Projeto, tecnologia e contribuição</label>
        <textarea id="context" placeholder="Descreva como foi sua experiência para acrescentá-la ao currículo e recalcular o score."></textarea></div>
        <div class="actions"><button id="back">${state.index ? "← Anterior" : "← Diagnóstico"}</button>
        <button id="next" class="primary">${last ? "Recalcular score" : "Próxima"}</button></div>
      </section>`;
    const context = screen.querySelector("#context");
    const evidence = screen.querySelector("#evidence");
    const next = screen.querySelector("#next");
    const sync = () => {
      evidence.hidden = answer.choice < 0 || answer.choice > 1;
      next.disabled = (last && state.pending) || answer.choice < 0 || (!evidence.hidden && !answer.text.trim());
    };
    const change = () => {
      answer.done = false;
      sync();
    };
    context.value = answer.text;
    context.oninput = () => { answer.text = context.value; change(); };
    screen.querySelectorAll('input[name="answer"]').forEach((input) => {
      input.onchange = () => { answer.choice = Number(input.value); change(); };
    });
    screen.querySelector("#back").onclick = () => {
      if (state.index === 0) openPage(0);
      else { state.index--; openPage(1); }
    };
    next.onclick = () => {
      answer.done = answer.choice !== 3;
      if (last) recalculateScore();
      else { state.index++; openPage(1); }
    };
    sync();
  }

  function suggestions() {
    const answersById = new Map(queue.map((item, index) => [item.id, state.answers[index]]));
    const text = updatedResume();
    const compared = !state.pending && (text || data.textoCv) === data.comparacao?.curriculo;
    const score = compared ? data.comparacao.nota : data.nota;
    const priority = { sem_evidencia: 0, parcial: 1, atendido: 2 };
    const currentStatus = (item) => (compared && data.comparacao.status_requisitos?.[item.id]) || item.status;
    const totals = Object.keys(labels).map((status) =>
      requirements.filter((item) => currentStatus(item) === status).length);
    const unanswered = queue.filter((item) => !answersById.get(item.id).done);
    const remaining = compared
      ? queue.filter((item) => answersById.get(item.id).done && currentStatus(item) !== "atendido")
      : [];
    const studyTopics = requirements.filter(({ requisito }) => {
      const title = requisito.normalize("NFD").replace(/\p{M}/gu, "").trim().toLowerCase();
      const education = /^(?:escolaridade\b|formacao academica\b|ensino (?:medio|tecnico|superior)\b)/;
      const genericExperience = /^(?:experiencia\s*:\s*)?(?:(?:necessari[oa]|requerid[oa])\s+experiencia|experiencia(?:\s+(?:profissional|previa|necessaria))?)[.!]?$/;
      return !education.test(title) && !genericExperience.test(title);
    });
    if (score >= 92) {
      studyTopics.sort((a, b) => priority[currentStatus(a)] - priority[currentStatus(b)]);
    }
    const practical = reviewedItems().find((item) => answersById.get(item.id).choice === 0);
    const evidenced = requirements.find((item) => item.status === "atendido" && item.evidencia?.trim());
    const example = practical || evidenced || reviewedItems()[0]
      || requirements.find((item) => item.evidencia?.trim()) || requirements[0];
    const response = answersById.get(example.id);
    const context = response?.done && [0, 1].includes(response.choice) ? response.text.trim() : example.evidencia?.trim();
    const topic = example.requisito;
    const before = context
      ? `Tenho familiaridade com ${topic}.`
      : `Ainda não trabalhei diretamente com ${topic}.`;
    const opening = context
      ? escape(/[.!?…]$/.test(context) ? context : `${context}.`)
      : "Em <strong>[uma experiência real relacionada]</strong>,";
    screen.innerHTML = `
      <div class="suggestions-grid">
      <aside class="card comparison" aria-label="Aderência">
        ${scoreCard(data.cargo, score, totals)}
        <div class="comparison-metrics">
          <div class="comparison-metric"><span class="metric-label">Antes</span>
            <div class="metric-value">${data.nota}<small>/100</small></div></div>
          <div class="comparison-metric comparison-metric-after"><span class="metric-label">Depois</span>
            <div id="after" class="metric-value" role="status"></div></div>
          <div class="comparison-metric"><span class="metric-label">Variação</span>
            <div id="gain" class="metric-value" role="status"></div></div>
        </div>
        <p id="match-message" class="note" role="status" hidden></p>
        <p id="feedback" role="status" hidden></p>
        ${queue.length && !unanswered.length ? '<p class="muted">Todas as perguntas da revisão foram respondidas.</p>' : ""}
        ${remaining.length ? `<details><summary>Evidências a complementar</summary><ul>${remaining.map((item) => {
          const gap = data.comparacao.lacunas_requisitos?.[item.id] || item.lacuna;
          return `<li><strong>${escape(item.requisito)}</strong>${gap ? `<p>${escape(gap)}</p>` : ""}</li>`;
        }).join("")}</ul></details>` : ""}
        <div class="comparison-actions">${unanswered.length || remaining.length ? `<button id="review-pending" class="primary">${unanswered.length
          ? `Responder ${unanswered.length} ${unanswered.length === 1 ? "pergunta" : "perguntas"}`
          : "Revisar evidências"}</button>` : ""}
        <button id="download" type="button">Baixar CV atualizado</button></div>
      </aside>
      <section class="card interview-prep"><h2>Preparação para a entrevista</h2><ul>
        ${requirements.map((item) => {
          const answer = answersById.get(item.id);
          let guidance = "Explique o que você já conhece e como pretende desenvolver essa competência.";
          if (item.status === "atendido" || (answer?.done && answer.choice === 0)) {
            guidance = "Prepare um exemplo com o contexto, sua contribuição e o resultado.";
          }
          if (answer?.done && answer.choice === 1) guidance = "Descreva o que praticou no estudo ou projeto pessoal e o que aprendeu.";
          return `<li><strong>${escape(item.requisito)}</strong>. ${guidance}</li>`;
        }).join("") || "<li>Prepare um exemplo concreto para cada competência relevante da vaga.</li>"}
      </ul></section>
      <div class="suggestions-main">
        <section>
          <h1 tabindex="-1">Exemplo prático para a entrevista</h1>
          <p class="muted">Preencha os trechos entre colchetes com fatos da sua experiência.</p>
          <article class="card interview-tip">
          <h3>${escape(topic)}</h3>
          <div class="before-after">
            <div><strong>Antes</strong><p><em>“${escape(before)}”</em></p></div>
            <div><strong>Depois</strong><p id="interview-answer"><em>“${context ? `${opening} Meu` : `${opening} meu`} papel foi <strong>[sua responsabilidade]</strong>.
                O problema era <strong>[o desafio]</strong>. Contribuí com <strong>[o que você fez ou fazia]</strong>,
                e o resultado foi <strong>[fale do resultado gerado, como agilidade no processo, persistência de informações
                ou maior integridade entre os processos]</strong>.”</em></p></div>
          </div>
          <button id="copy-example" class="text-button">⧉ Copiar exemplo</button>
          <span id="copy-status" class="muted" role="status"></span>
          </article>
        </section>
      ${score >= 98 ? `
      <section class="card"><h2>Comportamentos esperados para a vaga</h2>
        ${data.competencias?.map((item) => `<article class="behavior-skill">
          <h3>${escape(item.nome)}${item.inferida ? ' <span class="pill">Inferida da descrição</span>' : ""}</h3>
          <p>${escape(item.motivo)}</p>
          ${item.evidencia_curriculo ? `<p><strong>Experiência para explorar</strong> “${escape(item.evidencia_curriculo)}”</p>` : ""}
          <p><strong>Pergunta de preparação</strong> ${escape(item.pergunta)}</p>
        </article>`).join("") || '<p class="muted">Abra “Currículo e vaga” e clique em “Analisar com IA” para atualizar o diagnóstico com as competências da vaga.</p>'}
      </section>` : `
      <section class="card"><h2>Dicas de conteúdo e estudo</h2>
        ${score >= 92 ? "<p>Comece pelos requisitos ainda sem evidência ou parcialmente atendidos. Use os demais para reforçar o que já domina.</p>" : ""}
        ${studyTopics.map((item) => {
          const answer = answersById.get(item.id);
          const exercise = answer?.done && answer.choice === 1
            ? "Amplie seu projeto de estudo com um caso de uso da vaga e registre o que mudou."
            : "Resolva um caso prático semelhante ao da vaga e anote as decisões e os resultados.";
          return `<details><summary>${escape(item.requisito)}</summary>
            <ol><li>Comece pelos conceitos básicos de ${escape(item.requisito)}. Anote os termos e como eles se aplicam à vaga.</li>
              <li>${exercise}</li><li>Prepare uma explicação curta do que aprendeu e de como aplicaria o conteúdo.</li></ol>
            <ul>${studyLinks(item.requisito).map(([label, url]) =>
              `<li><a href="${escape(url)}" target="_blank" rel="noopener noreferrer">${escape(label)}</a></li>`).join("")}</ul></details>`;
        }).join("") || '<p class="muted">Use os requisitos da vaga para escolher os temas que quer aprofundar.</p>'}
      </section>`}</div></div>`;
    const download = screen.querySelector("#download");
    const gain = screen.querySelector("#gain");
    const after = screen.querySelector("#after");
    const match = screen.querySelector("#match-message");
    const sync = () => {
      after.classList.toggle("metric-status", !compared);
      after.textContent = state.pending ? "Reanalisando currículo…" : "Aguardando reanálise";
      gain.textContent = "—";
      gain.classList.remove("metric-increase", "metric-decrease");
      if (compared) {
        after.innerHTML = `${data.comparacao.nota}<small>/100</small>`;
        const difference = data.comparacao.nota - data.nota;
        const sign = difference > 0 ? "+" : "";
        const unit = Math.abs(difference) === 1 ? "ponto" : "pontos";
        gain.innerHTML = `${sign}${difference}<small>${unit}</small>`;
        gain.classList.toggle("metric-increase", difference > 0);
        gain.classList.toggle("metric-decrease", difference < 0);
      }
      match.textContent = matchMessage(score);
      match.hidden = !match.textContent;
      download.disabled = !text;
    };
    if (state.error) {
      const feedback = screen.querySelector("#feedback");
      feedback.textContent = state.error;
      feedback.hidden = false;
    }
    const nextReview = unanswered[0] || remaining[0];
    if (nextReview) {
      screen.querySelector("#review-pending").onclick = () => {
        state.index = queue.indexOf(nextReview);
        openPage(1);
      };
    }
    screen.querySelector("#copy-example").onclick = async () => {
      const status = screen.querySelector("#copy-status");
      try {
        await navigator.clipboard.writeText(screen.querySelector("#interview-answer").textContent.trim().replace(/\s+/g, " "));
        status.textContent = "Copiado ✓";
      } catch {
        status.textContent = "Selecione o texto para copiar.";
      }
    };
    download.onclick = () => {
      const text = updatedResume();
      if (!text) return;
      const practical = [...new Set(Object.values(practicalAnswers()))];
      const url = URL.createObjectURL(createDocx(data.textoCv, practical));
      const link = document.createElement("a");
      link.href = url;
      link.download = "curriculo-atualizado.docx";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
    sync();
  }

  function render() {
    const workflow = parentElement.host?.closest('[data-testid="stMainBlockContainer"]');
    if (workflow) workflow.dataset.jobMatcherPage = String(state.page);
    navigation.forEach((button) => {
      button.setAttribute("aria-current", Number(button.dataset.page) === state.page ? "step" : "false");
    });
    [diagnosis, review, suggestions][state.page]();
  }

  navigation.forEach((button) => { button.onclick = () => openPage(Number(button.dataset.page)); });
  if (state.response !== data.resposta) {
    state.pending = false;
    state.error = data.erro;
    state.response = data.resposta;
  }
  render();
}
