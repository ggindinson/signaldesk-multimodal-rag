const STOP_WORDS = new Set([
  "a", "an", "and", "are", "at", "be", "does", "for", "from", "how",
  "i", "in", "is", "it", "of", "on", "or", "the", "this", "to", "what",
  "with",
]);

const FIELD_WEIGHTS = {
  title: 2.2,
  tags: 2.4,
  transcript: 1.8,
  ocr: 2.1,
  visual: 1.6,
};

function normalizeToken(token) {
  return token
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "")
    .replace(/(ing|ed|es|s)$/u, "");
}

function tokenize(value) {
  return String(value ?? "")
    .split(/\s+/u)
    .map(normalizeToken)
    .filter((token) => token.length > 1 && !STOP_WORDS.has(token));
}

function fieldText(segment, field) {
  const value = segment[field];
  return Array.isArray(value) ? value.join(" ") : value;
}

export function searchSegments(question, index, limit = 3) {
  const queryTokens = [...new Set(tokenize(question))];

  return index
    .map((segment) => {
      let score = 0;
      const matchedModalities = [];

      for (const [field, weight] of Object.entries(FIELD_WEIGHTS)) {
        const fieldTokens = new Set(tokenize(fieldText(segment, field)));
        const matches = queryTokens.filter((token) => fieldTokens.has(token));
        if (matches.length > 0) {
          score += matches.length * weight;
          if (["transcript", "ocr", "visual"].includes(field)) {
            matchedModalities.push(field);
          }
        }
      }

      return { ...segment, score, matchedModalities };
    })
    .filter((segment) => segment.score > 0)
    .sort((left, right) => right.score - left.score || left.seconds - right.seconds)
    .slice(0, limit);
}

export function answerQuestion(question, index) {
  const results = searchSegments(question, index);
  const strongest = results[0];

  if (!strongest || strongest.score < 4) {
    return {
      status: "insufficient_evidence",
      text: "There is not enough indexed evidence to answer that question. Add a relevant source or refine the query.",
      citations: [],
      results,
    };
  }

  return {
    status: "grounded",
    text: strongest.answer,
    citations: results.slice(0, 2).map((segment) => ({
      id: segment.id,
      source: segment.source,
      timestamp: segment.timestamp,
      title: segment.title,
      modalities: segment.matchedModalities,
    })),
    results,
  };
}
