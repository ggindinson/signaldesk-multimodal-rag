import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

test("static app exposes the multimodal RAG workflow", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");

  assert.match(html, /SignalDesk/i);
  assert.match(html, /Portfolio PoC/i);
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
