import { answerQuestion } from "./retrieval.mjs";
import { ingestionEvents, segments } from "./sample-data.mjs";

const form = document.querySelector("#question-form");
const input = document.querySelector("#question-input");
const sendButton = document.querySelector("#send-button");
const stream = document.querySelector("#chat-stream");
const evidenceContent = document.querySelector("#evidence-content");
const segmentMeta = document.querySelector("#segment-meta");
const frameTimecode = document.querySelector("#frame-timecode");
const pipelineList = document.querySelector("#pipeline-list");
const tabButtons = [...document.querySelectorAll("[data-tab]")];

let activeSegment = segments[1];
let activeTab = "transcript";

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderPipeline() {
  pipelineList.innerHTML = ingestionEvents
    .map((event) => `
      <li>
        <strong>${escapeHtml(event.time)} · ${escapeHtml(event.label)}</strong>
        ${escapeHtml(event.detail)}
      </li>
    `)
    .join("");
}

function renderEvidence() {
  const content = activeSegment[activeTab] || "No content captured for this modality.";
  evidenceContent.textContent = content;
  frameTimecode.textContent = activeSegment.timestamp;
  segmentMeta.innerHTML = `
    <span>${escapeHtml(activeSegment.captureReason)}</span>
    <span>${escapeHtml(activeSegment.type)}</span>
    <span>${escapeHtml(activeSegment.id)}</span>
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
  const citations = response.citations
    .map((citation, index) => `
      <button type="button" data-segment-id="${escapeHtml(citation.id)}">
        [${index + 1}] ${escapeHtml(citation.timestamp)} · ${escapeHtml(citation.title)}
      </button>
    `)
    .join("");
  const note = response.status === "grounded"
    ? `${response.citations.length} timestamped source${response.citations.length === 1 ? "" : "s"}`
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

async function ask(question) {
  const trimmed = question.trim();
  if (!trimmed) return;

  appendUserMessage(trimmed);
  input.value = "";
  sendButton.disabled = true;
  stream.scrollTop = stream.scrollHeight;

  await new Promise((resolve) => window.setTimeout(resolve, 280));
  const response = answerQuestion(trimmed, segments);
  appendAssistantMessage(response);

  if (response.results[0]) {
    activeSegment = response.results[0];
    activeTab = response.results[0].matchedModalities[0] || "transcript";
    renderEvidence();
  }

  sendButton.disabled = false;
  stream.scrollTop = stream.scrollHeight;
  input.focus();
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
  const segment = segments.find((item) => item.id === citation.dataset.segmentId);
  if (!segment) return;
  activeSegment = segment;
  activeTab = segment.ocr ? "ocr" : "transcript";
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
