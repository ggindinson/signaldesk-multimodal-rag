const form = document.querySelector("#question-form");
const input = document.querySelector("#question-input");
const sendButton = document.querySelector("#send-button");
const stream = document.querySelector("#chat-stream");
const evidenceContent = document.querySelector("#evidence-content");
const segmentMeta = document.querySelector("#segment-meta");
const frameTimecode = document.querySelector("#frame-timecode");
const pipelineList = document.querySelector("#pipeline-list");
const sourceList = document.querySelector("#source-list");
const sourceTotal = document.querySelector("#source-total");
const segmentTotal = document.querySelector("#segment-total");
const confidenceScore = document.querySelector("#confidence-score");
const tabButtons = [...document.querySelectorAll("[data-tab]")];

const ingestionEvents = [
  { time: "00:18", label: "Scene change", detail: "New chart layout detected" },
  { time: "08:42", label: "Audio cue", detail: "“Notice this close” triggered a frame burst" },
  { time: "12:16", label: "Visual event", detail: "Settings panel opened; adjacent frames grouped" },
  { time: "18:05", label: "Safety frame", detail: "Periodic capture preserved code context" },
];

let activeSegment = {
  segment_id: "waiting",
  source_type: "multimodal",
  timestamp: "—",
  transcript: "Run a query to inspect the strongest retrieved transcript segment.",
  ocr: "Run a query to inspect OCR evidence.",
  visual: "Run a query to inspect the visual description.",
  capture_reason: "awaiting query",
};
let activeTab = "transcript";
let latestHits = [];

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function sourceIcon(type) {
  if (type === "multimodal" || type === "transcript") {
    return '<svg viewBox="0 0 24 24"><path d="m10 8 6 4-6 4z"/><rect x="3" y="5" width="18" height="14" rx="3"/></svg>';
  }
  return '<svg viewBox="0 0 24 24"><path d="M7 3h7l4 4v14H7zM14 3v5h4M10 12h5M10 16h5"/></svg>';
}

async function loadSources() {
  const [sourcesResponse, healthResponse] = await Promise.all([
    fetch("/api/sources"),
    fetch("/api/health"),
  ]);
  if (!sourcesResponse.ok || !healthResponse.ok) {
    throw new Error("The index API is not ready.");
  }
  const [sources, health] = await Promise.all([
    sourcesResponse.json(),
    healthResponse.json(),
  ]);
  sourceTotal.textContent = health.sources;
  segmentTotal.textContent = health.segments;
  sourceList.innerHTML = sources.map((source, index) => `
    <div class="source-card ${index === 0 ? "active" : ""}">
      <div class="source-icon ${source.source_type === "text" ? "docs-icon" : "video-icon"}" aria-hidden="true">
        ${sourceIcon(source.source_type)}
      </div>
      <div>
        <strong>${escapeHtml(source.source_name)}</strong>
        <span>${escapeHtml(source.source_type)} · ${source.checksum.slice(0, 8)}</span>
      </div>
      <span class="source-count">${source.segments}</span>
    </div>
  `).join("");
}

function renderPipeline() {
  pipelineList.innerHTML = ingestionEvents.map((event) => `
    <li>
      <strong>${escapeHtml(event.time)} · ${escapeHtml(event.label)}</strong>
      ${escapeHtml(event.detail)}
    </li>
  `).join("");
}

function renderEvidence() {
  const content = activeSegment[activeTab] || "No content captured for this modality.";
  evidenceContent.textContent = content;
  frameTimecode.textContent = activeSegment.timestamp || "doc";
  segmentMeta.innerHTML = `
    <span>${escapeHtml(activeSegment.capture_reason)}</span>
    <span>${escapeHtml(activeSegment.source_type)}</span>
    <span>${escapeHtml(activeSegment.segment_id)}</span>
  `;
  tabButtons.forEach((button) => {
    const selected = button.dataset.tab === activeTab;
    button.classList.toggle("active", selected);
    button.setAttribute("aria-selected", String(selected));
  });
}

function appendUserMessage(question) {
  const article = document.createElement("article");
  article.className = "message user-message";
  article.innerHTML = `<div class="message-content"><p>${escapeHtml(question)}</p></div>`;
  stream.append(article);
}

function appendAssistantMessage(response) {
  const article = document.createElement("article");
  article.className = "message assistant-message";
  const citations = response.citations.map((citation, index) => `
    <button type="button" data-segment-id="${escapeHtml(citation.segment_id)}">
      [${index + 1}] ${escapeHtml(citation.timestamp || "doc")} · ${escapeHtml(citation.source_name)}
    </button>
  `).join("");
  const note = response.status === "grounded"
    ? `${response.citations.length} verified source${response.citations.length === 1 ? "" : "s"} · API response`
    : "No source passed the evidence threshold";

  article.innerHTML = `
    <div class="assistant-avatar" aria-hidden="true">
      <svg viewBox="0 0 24 24"><path d="M12 3 14.5 9.5 21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5z"/></svg>
    </div>
    <div class="message-content">
      <p>${escapeHtml(response.text)}</p>
      ${citations ? `<div class="answer-citations">${citations}</div>` : ""}
      <span class="message-note">${escapeHtml(note)}</span>
    </div>
  `;
  stream.append(article);
}

function appendApiError(error) {
  appendAssistantMessage({
    status: "insufficient_evidence",
    text: `The API request failed safely: ${error.message}`,
    citations: [],
  });
}

async function ask(question) {
  const trimmed = question.trim();
  if (!trimmed) return;

  appendUserMessage(trimmed);
  input.value = "";
  sendButton.disabled = true;
  stream.scrollTop = stream.scrollHeight;

  try {
    const apiResponse = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: trimmed }),
    });
    if (!apiResponse.ok) throw new Error(`HTTP ${apiResponse.status}`);
    const response = await apiResponse.json();
    latestHits = response.hits;
    appendAssistantMessage(response);
    if (latestHits[0]) {
      activeSegment = latestHits[0].segment;
      activeTab = latestHits[0].matched_modalities[0] || "transcript";
      confidenceScore.textContent = latestHits[0].score.toFixed(2);
      renderEvidence();
    }
  } catch (error) {
    appendApiError(error);
  } finally {
    sendButton.disabled = false;
    stream.scrollTop = stream.scrollHeight;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  ask(input.value);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelectorAll("[data-question]").forEach((button) => {
  button.addEventListener("click", () => ask(button.dataset.question));
});

stream.addEventListener("click", (event) => {
  const citation = event.target.closest("[data-segment-id]");
  if (!citation) return;
  const hit = latestHits.find((item) => item.segment.segment_id === citation.dataset.segmentId);
  if (!hit) return;
  activeSegment = hit.segment;
  activeTab = hit.segment.ocr ? "ocr" : "transcript";
  confidenceScore.textContent = hit.score.toFixed(2);
  renderEvidence();
  document.querySelector("#evidence-heading").scrollIntoView({ behavior: "smooth", block: "start" });
});

tabButtons.forEach((button) => {
  button.addEventListener("click", () => {
    activeTab = button.dataset.tab;
    renderEvidence();
  });
});

renderPipeline();
renderEvidence();
loadSources().catch((error) => {
  sourceList.innerHTML = `<div class="source-card"><div><strong>Index unavailable</strong><span>${escapeHtml(error.message)}</span></div></div>`;
  sourceTotal.textContent = "!";
  segmentTotal.textContent = "!";
});
