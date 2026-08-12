import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

test("static app exposes the multimodal RAG workflow", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");

  assert.match(html, /SignalDesk/i);
  assert.match(html, /Engineering Demo/i);
  assert.doesNotMatch(html, /Portfolio PoC/i);
  assert.match(html, /Shared knowledge base/i);
  assert.match(html, /Multimodal ingestion/i);
  assert.match(html, /Ask the knowledge base/i);
  assert.match(html, /src\/app\.mjs/);
});

test("app ships responsive and reduced-motion styles", async () => {
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");

  assert.match(css, /@media\s*\(max-width:/);
  assert.match(css, /prefers-reduced-motion/);
  assert.match(css, /:focus-visible/);
});

test("browser client uses the backend instead of a prepared local answer index", async () => {
  const app = await readFile(new URL("../src/app.mjs", import.meta.url), "utf8");

  assert.match(app, /fetch\("\/api\/sources"/);
  assert.match(app, /fetch\("\/api\/query"/);
  assert.doesNotMatch(app, /from "\.\/retrieval\.mjs"/);
  assert.doesNotMatch(app, /from "\.\/sample-data\.mjs"/);
});
