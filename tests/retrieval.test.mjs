import test from "node:test";
import assert from "node:assert/strict";

import { answerQuestion, searchSegments } from "../src/retrieval.mjs";
import { segments } from "../src/sample-data.mjs";

test("ranks OCR and frame evidence for a chart-layout question", () => {
  const [result] = searchSegments(
    "What settings are visible for the moving average crossover?",
    segments,
  );

  assert.equal(result.id, "video-03");
  assert.match(result.matchedModalities.join(" "), /ocr|visual/);
  assert.ok(result.score > 0);
});

test("answers with timestamped citations from retrieved evidence", () => {
  const response = answerQuestion(
    "How does the lesson avoid false crossover entries?",
    segments,
  );

  assert.equal(response.status, "grounded");
  assert.match(response.text, /confirmation candle/i);
  assert.equal(response.citations[0].timestamp, "08:42");
  assert.equal(response.citations[0].source, "EMA Crossover: From Signal to Strategy");
});

test("refuses to invent an answer when the index lacks evidence", () => {
  const response = answerQuestion(
    "What tax rate applies to trading profits in Brazil?",
    segments,
  );

  assert.equal(response.status, "insufficient_evidence");
  assert.equal(response.citations.length, 0);
  assert.match(response.text, /not enough indexed evidence/i);
});
