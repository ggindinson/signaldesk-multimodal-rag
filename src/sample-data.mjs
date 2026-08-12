export const segments = [
  {
    id: "video-01",
    type: "video",
    source: "EMA Crossover: From Signal to Strategy",
    timestamp: "00:18",
    seconds: 18,
    title: "Why a crossover needs context",
    transcript:
      "A moving average crossover is a signal, not a complete strategy. Market structure and confirmation decide whether the entry is useful.",
    ocr: "EMA crossover ≠ complete strategy",
    visual:
      "Presenter introduces a price chart with a fast blue average and a slow amber average.",
    tags: ["ema", "crossover", "market structure", "introduction"],
    captureReason: "scene change",
    answer:
      "The lesson treats an EMA crossover as a candidate signal and requires market context before it becomes an entry.",
  },
  {
    id: "video-02",
    type: "video",
    source: "EMA Crossover: From Signal to Strategy",
    timestamp: "08:42",
    seconds: 522,
    title: "Filtering false crossover entries",
    transcript:
      "Do not enter on the first intrabar touch. Wait for the confirmation candle to close above both averages, then reject the trade if volume is below its twenty-bar median.",
    ocr: "Confirm on candle close • Volume > 20-bar median",
    visual:
      "A green confirmation candle closes above two moving-average lines while a low-volume false signal is crossed out.",
    tags: ["false signal", "confirmation candle", "volume filter", "entry"],
    captureReason: "audio cue: notice this close",
    answer:
      "It avoids false entries by waiting for a confirmation candle to close above both averages and rejecting signals whose volume is below the 20-bar median.",
  },
  {
    id: "video-03",
    type: "video",
    source: "EMA Crossover: From Signal to Strategy",
    timestamp: "12:16",
    seconds: 736,
    title: "Crossover input settings",
    transcript:
      "For this example the fast exponential moving average is nine and the slow exponential moving average is twenty-one. Both remain configurable inputs.",
    ocr: "Fast EMA length 9 | Slow EMA length 21 | Confirmation bars 1",
    visual:
      "Pine Editor settings panel shows numeric inputs for fast EMA, slow EMA, and confirmation bars next to the chart.",
    tags: ["settings", "moving average", "ema 9", "ema 21", "Pine Script"],
    captureReason: "visual event burst",
    answer:
      "The visible example uses a 9-period fast EMA, a 21-period slow EMA, and one confirmation bar; the values are configurable inputs.",
  },
  {
    id: "video-04",
    type: "video",
    source: "EMA Crossover: From Signal to Strategy",
    timestamp: "18:05",
    seconds: 1085,
    title: "Strategy execution and risk",
    transcript:
      "The strategy submits a long entry only after confirmation and places the protective stop beneath the most recent swing low.",
    ocr: "strategy.entry('Long') | stop = recentSwingLow",
    visual:
      "Pine Script code is visible beside a chart with entry and protective-stop annotations.",
    tags: ["strategy entry", "stop loss", "risk", "Pine Script"],
    captureReason: "periodic safety frame",
    answer:
      "After confirmation, the example opens a long position and anchors the protective stop below the latest swing low.",
  },
  {
    id: "docs-01",
    type: "document",
    source: "Pine Script® Strategy Concepts",
    timestamp: "§ Orders",
    seconds: null,
    title: "Strategy order lifecycle",
    transcript:
      "Strategy order commands create orders during script calculation. Fill timing depends on the broker emulator and the selected calculation behavior.",
    ocr: "",
    visual: "Official documentation section describing strategy order creation and fills.",
    tags: ["documentation", "strategy", "orders", "broker emulator"],
    captureReason: "document chunk",
    answer:
      "Pine strategy commands create orders during calculation, while actual fill timing depends on emulator and calculation settings.",
  },
];

export const ingestionEvents = [
  { time: "00:18", label: "Scene change", detail: "New chart layout detected" },
  { time: "08:42", label: "Audio cue", detail: "“Notice this close” triggered a frame burst" },
  { time: "12:16", label: "Visual event", detail: "Settings panel opened; 3 adjacent frames captured" },
  { time: "18:05", label: "Safety frame", detail: "Periodic capture preserved code context" },
];
