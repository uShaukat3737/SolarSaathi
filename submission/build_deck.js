// Builds SolarSaathi_Presentation.pptx. Run: node build_deck.js (needs pptxgenjs; see submission/README.md)
const path = require("path");
const pptxgen = require(process.env.PPTXGENJS_PATH || "pptxgenjs");

const NAVY = "0B1F3A", AMBER = "F5A524", SKY = "E8F1FB", INK = "1F2937", MUTED = "5B6676";
const GREEN = "2E7D32", RED = "B3261E", WHITE = "FFFFFF", CARD = "F4F7FB";
const HEAD = "Cambria", BODY = "Calibri";
const W = 13.33, M = 0.6;
const ASSET = (f) => path.join(__dirname, "assets", f);
const SUN = "FF8A1F"; // sun orange, used with AMBER as the solar accent pair

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "SolarSaathi: AI maintenance reports for rooftop solar";
pres.author = "SolarSaathi";

function base(title, notes) {
  const s = pres.addSlide();
  s.background = { path: ASSET("content_bg.png") };
  s.addImage({ path: ASSET("panel_strip.png"), x: 0, y: 7.08, w: W, h: 0.42, altText: "Row of solar panels" });
  s.addImage({ path: ASSET("sun_badge.png"), x: W - M - 1.0, y: 0.2, w: 1.0, h: 1.0, altText: "Sun" });
  s.addText(title, { x: M, y: 0.35, w: W - 2 * M - 1.2, h: 0.9, fontFace: HEAD, fontSize: 34, bold: true, color: NAVY, margin: 0, isTextBox: true, valign: "middle" });
  if (notes) s.addNotes(notes);
  return s;
}
function card(s, x, y, w, h, fill, transparency) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || CARD, transparency: transparency || 0 }, line: { color: fill || CARD, transparency: transparency || 0 }, shadow: { type: "outer", color: "0B1F3A", opacity: 0.14, blur: 8, offset: 2, angle: 90 } });
}
// Numbered sun disc used as the list marker on content slides.
function disc(s, n, x, y, d) {
  s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: AMBER }, line: { color: SUN, width: 2 } });
  s.addText(String(n), { x, y, w: d, h: d, align: "center", valign: "middle", fontFace: HEAD, fontSize: 18, bold: true, color: NAVY, margin: 0, isTextBox: true });
}
function bullets(items, size) {
  return items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8, fontSize: size || 16 } }));
}
function pill(s, text, x, y, w, color) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h: 0.4, rectRadius: 0.2, fill: { color }, line: { color } });
  s.addText(text, { x, y, w, h: 0.4, align: "center", valign: "middle", fontFace: BODY, fontSize: 13, bold: true, color: WHITE, margin: 0, isTextBox: true });
}

// 1. Title / problem -------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { path: ASSET("title_bg.png") };
  s.addNotes("Pakistan's 2024-25 rooftop solar boom put panels on millions of roofs. Nobody tells owners when dust, droppings or a fault is costing them money. SolarSaathi is a maintenance assistant for exactly that gap.");
  s.addText("SolarSaathi", { x: M, y: 0.6, w: 8, h: 0.9, fontFace: HEAD, fontSize: 54, bold: true, color: AMBER, margin: 0, isTextBox: true });
  s.addText("The problem: millions of new rooftop panels, no maintenance tooling", { x: M, y: 1.6, w: 7.4, h: 1.3, fontFace: HEAD, fontSize: 30, color: WHITE, margin: 0, isTextBox: true, valign: "top" });
  s.addText(bullets([
    "Pakistan's 2024-25 rooftop-solar boom put panels on millions of roofs.",
    "Dust, bird droppings and faults silently cut output; owners only see a lower saving.",
    "No affordable way to tell if a drop is dirt, damage or weather, or what it costs in rupees.",
  ], 18), { x: M, y: 3.1, w: 7.4, h: 2.6, fontFace: BODY, color: WHITE, margin: 0, isTextBox: true, valign: "top" });
  card(s, 8.6, 0.6, 4.1, 2.9, "0B1F3A", 20);
  s.addText("Cost of doing nothing", { x: 8.9, y: 0.8, w: 3.5, h: 0.35, fontFace: BODY, fontSize: 14, bold: true, color: AMBER, margin: 0, isTextBox: true });
  s.addText("Silent", { x: 8.9, y: 1.15, w: 3.5, h: 0.8, fontFace: HEAD, fontSize: 44, bold: true, color: WHITE, margin: 0, isTextBox: true });
  s.addText("output loss that never raises an alarm. The inverter app shows kWh, not why it fell or what it costs.", { x: 8.9, y: 2.0, w: 3.5, h: 1.3, fontFace: BODY, fontSize: 14, color: SKY, margin: 0, isTextBox: true, valign: "top" });
  s.addText("Generative AI course project  |  English + Urdu reports", { x: M, y: 5.8, w: 7.4, h: 0.4, fontFace: BODY, fontSize: 14, color: AMBER, margin: 0, isTextBox: true });
}

// 2. Gap table -------------------------------------------------------------
{
  const s = base("The gap: nothing joins photo, output and rupees", "Be careful here: this compares categories of tools, not specific brands. Inverter apps show output but not weather-adjusted expectation or panel condition. Installer visits are accurate but costly and infrequent. Research fault models need thermal or lab imagery. We combine a phone photo, an output check against weather, and a rupee figure.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center", fontFace: BODY, fontSize: 14 } });
  const yes = { text: "Yes", options: { color: GREEN, bold: true, align: "center" } };
  const no = { text: "No", options: { color: RED, align: "center" } };
  const part = (t) => ({ text: t, options: { color: "8A6100", align: "center" } });
  const name = (t, hl) => ({ text: t, options: { bold: true, fontFace: BODY, color: hl ? NAVY : INK, fill: hl ? { color: "FFF1D6" } : undefined } });
  const hl = (c) => ({ text: c.text, options: Object.assign({}, c.options, { fill: { color: "FFF1D6" }, bold: true }) });
  const rows = [
    [hdr("Approach"), hdr("Panel condition from photo"), hdr("Weather-adjusted expected output"), hdr("Loss in PKR"), hdr("Sourced next steps"), hdr("Needs no extra hardware")],
    [name("Inverter vendor app"), no, part("Rarely"), no, no, yes],
    [name("Installer inspection"), yes, part("Sometimes"), part("Manual"), yes, no],
    [name("Research fault models (thermal / EL)"), part("Thermal or lab images"), no, no, no, no],
    [name("SolarSaathi", true), hl({ text: "Yes, 4 labels", options: { color: GREEN, align: "center" } }), hl(yes), hl(yes), hl(yes), hl(yes)],
  ];
  s.addTable(rows, { x: M, y: 1.5, w: W - 2 * M, colW: [2.9, 2.0, 2.2, 1.6, 1.7, 1.73], rowH: [0.8, 0.7, 0.7, 0.7, 0.7], fontFace: BODY, fontSize: 14, color: INK, border: { type: "solid", pt: 0.75, color: "D5DCE6" }, valign: "middle", margin: [0.05, 0.1, 0.05, 0.1] });
  s.addText("Comparison is by category and judged from public product behavior, not a benchmark of specific brands.", { x: M, y: 5.5, w: W - 2 * M, h: 0.4, fontFace: BODY, fontSize: 12, italic: true, color: MUTED, margin: 0, isTextBox: true });
  s.addText("Phone photos cannot see hotspots, diodes or microcracks. The output-gap check covers those.", { x: M, y: 6.1, w: W - 2 * M, h: 0.6, fontFace: BODY, fontSize: 16, bold: true, color: NAVY, margin: 0, isTextBox: true });
}

// 3. What it does + scenario ------------------------------------------------
{
  const s = base("What it does", "One sentence, then walk the scenario. Ayesha in Islamabad has a 5 kW system. Her bill savings dipped. She uploads one close-up photo and the inverter CSV. The report says possible soiling, gives a rupee loss from code, and says when cleaning breaks even.");
  card(s, M, 1.45, W - 2 * M, 1.25, NAVY);
  s.addText("A homeowner uploads one close-up panel photo and/or an inverter CSV, and gets an English or Urdu report with the visible condition, a possible output pattern, estimated monthly loss in PKR and sourced maintenance guidance.", { x: M + 0.3, y: 1.5, w: W - 2 * M - 0.6, h: 1.15, fontFace: HEAD, fontSize: 19, color: WHITE, margin: 0, isTextBox: true, valign: "middle" });
  const steps = [
    ["1  Upload", "Ayesha, Islamabad, 5 kW system, PKR 35/kWh. Her savings dipped. She uploads a dusty-panel photo and a month of inverter data."],
    ["2  Analyse", "Photo gates, classifier and detector read the panel. NASA POWER weather gives expected output; the gap is the output pattern."],
    ["3  Report", "\"Possible soiling.\" Loss in PKR from code, cleaning break-even in days, 5 cited maintenance sources, plus a PDF to share."],
  ];
  steps.forEach((st, i) => {
    const x = M + i * 4.1;
    card(s, x, 3.1, 3.9, 3.0);
    disc(s, i + 1, x + 0.25, 3.3, 0.55);
    s.addText(st[0].slice(3), { x: x + 1.0, y: 3.3, w: 2.7, h: 0.55, fontFace: HEAD, fontSize: 22, bold: true, color: NAVY, margin: 0, isTextBox: true, valign: "middle" });
    s.addText(st[1], { x: x + 0.25, y: 4.05, w: 3.4, h: 1.95, fontFace: BODY, fontSize: 16, color: INK, margin: 0, isTextBox: true, valign: "top" });
  });
}

// 4. Technique ---------------------------------------------------------------
{
  const s = base("Technique, and why it beats the alternatives", "Each part does what it is best at. Vision models describe what is visible. Physics-based code does the numbers. Retrieval grounds advice in DOE, NREL and manufacturer text. The LLM only writes the narrative and is checked by Python.");
  const rows = [
    ["Fine-tuned EfficientNetV2-S", "4 labels: Clean, Dusty, Bird droppings, Physical damage", "Beat ResNet-18 and MobileNetV2 in a fair benchmark"],
    ["YOLOv8m detector", "Panel and defect boxes, panel check before classifying", "Shows where; classifier alone cannot"],
    ["NASA POWER + NOCT yield model", "Weather-adjusted expected kWh vs inverter CSV", "Finds electrical-type shortfalls a photo cannot see"],
    ["Vector RAG over curated sources", "Local SQLite index of DOE, NREL, Canadian Solar passages", "Cited advice instead of free-form LLM claims"],
    ["Guarded hosted LLM + VLM", "Writes narrative only; Python validates and can fall back", "Readable English/Urdu without invented numbers"],
  ];
  const h = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 14 } });
  const body = rows.map((r) => [{ text: r[0], options: { bold: true, color: NAVY } }, r[1], r[2]]);
  s.addTable([[h("Technique"), h("What it does here"), h("Why it beats the alternative")], ...body], { x: M, y: 1.4, w: W - 2 * M, colW: [3.3, 4.7, 4.13], rowH: [0.5, 0.78, 0.78, 0.78, 0.78, 0.78], fontFace: BODY, fontSize: 14, color: INK, border: { type: "solid", pt: 0.75, color: "D5DCE6" }, valign: "middle", margin: [0.05, 0.1, 0.05, 0.1] });
  s.addText("Rule: every kWh and PKR figure comes from code, never from the LLM.", { x: M, y: 6.3, w: W - 2 * M, h: 0.5, fontFace: BODY, fontSize: 18, bold: true, color: NAVY, margin: 0, isTextBox: true });
}

// 5. Data plan + metrics -------------------------------------------------------
{
  const s = base("Data plan and metrics", "Report both ordinary and grouped test numbers. The 0.85 target was not met on the grouped, leakage-reduced split, and we say so. Detector test split has no bird-drop examples. Faithfulness: 150 generated reports checked against code-approved values.");
  card(s, M, 1.4, 4.6, 5.3);
  s.addText("Data", { x: M + 0.25, y: 1.55, w: 4.1, h: 0.45, fontFace: HEAD, fontSize: 22, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(bullets([
    "Kaggle PV defect set: 1,574 images, 6 classes mapped to 4 labels.",
    "Perceptual-hash dedup removed 531; 556 remain, split with test priority.",
    "Roboflow panel set (6,493 images) for YOLO detection.",
    "NASA POWER hourly weather (live, cached); synthetic faults for the output check.",
    "Licence: CC BY-NC-SA 4.0 photos, fine for coursework.",
  ], 14), { x: M + 0.25, y: 2.1, w: 4.15, h: 4.5, fontFace: BODY, color: INK, margin: 0, isTextBox: true, valign: "top" });
  const stats = [
    ["0.838", "Classifier test macro F1 (ordinary split)"],
    ["0.807", "Test macro F1, visual-grouped split (honest number)"],
    ["0.667", "Physical-damage recall, grouped test"],
    ["0.954", "YOLOv8m test mAP@50 (3 of 4 classes)"],
    ["100%", "Planted output faults detected; 0% false alarms"],
    ["150/150", "Reports with figures matching code values"],
  ];
  stats.forEach((st, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 5.45 + col * 2.5, y = 1.4 + row * 2.7;
    card(s, x, y, 2.35, 2.55, i === 1 || i === 2 ? "FFF1D6" : SKY);
    s.addText(st[0], { x: x + 0.1, y: y + 0.25, w: 2.15, h: 0.9, fontFace: HEAD, fontSize: 32, bold: true, color: NAVY, margin: 0, isTextBox: true, align: "center", valign: "middle" });
    s.addText(st[1], { x: x + 0.15, y: y + 1.2, w: 2.05, h: 1.2, fontFace: BODY, fontSize: 14, color: INK, margin: 0, isTextBox: true, align: "center", valign: "top" });
  });
}

// 6. AI-specific requirements -----------------------------------------------------
{
  const s = base("AI-specific system requirements", "These are the generative-AI requirements. Abstention: the system declines instead of guessing. Hallucination tolerance is zero for numbers and safety text. Fairness here means language access, non-expert users and being honest about the data's limits.");
  const items = [
    ["Abstention", "Reject small, blurry or noise images and photos with no detected panel. State uncertainty instead of guessing.", "Quality gates; \"possible\", never \"confirmed\""],
    ["Hallucination tolerance", "Zero for numbers, sources, urgency and safety. Wording may vary; facts may not.", "Python validator; 150/150 audit"],
    ["Fairness and access", "Urdu parity for non-experts; one phone photo; no hardware. Data is mostly rooftop-array imagery, so limits are stated.", "Urdu RTL report; limits slide"],
    ["Safety and privacy", "Never tell users to climb a roof or open live equipment. Escalate suspected electrical faults. Uploads are not stored.", "Unsafe-phrase block; in-memory tokens"],
  ];
  items.forEach((it, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = M + col * 6.15, y = 1.45 + row * 2.75;
    card(s, x, y, 5.95, 2.6);
    disc(s, i + 1, x + 0.25, y + 0.15, 0.5);
    s.addText(it[0], { x: x + 0.95, y: y + 0.15, w: 4.7, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: NAVY, margin: 0, isTextBox: true, valign: "middle" });
    s.addText(it[1], { x: x + 0.25, y: y + 0.7, w: 5.4, h: 1.35, fontFace: BODY, fontSize: 15, color: INK, margin: 0, isTextBox: true, valign: "top" });
    s.addText("Enforced by: " + it[2], { x: x + 0.25, y: y + 2.1, w: 5.4, h: 0.4, fontFace: BODY, fontSize: 13, bold: true, color: "8A6100", margin: 0, isTextBox: true });
  });
}

// 7. Architecture ----------------------------------------------------------------------
{
  const s = base("Architecture: guardrails at every hand-off", "Read left to right in six steps. Two tracks run independently: the photo track and the output track. Inputs pass quality gates first. Code computes every number and merges the results into one set of case facts. Retrieval picks approved passages and the hosted LLM writes narrative only. The validator accepts the text or the app falls back to a deterministic local report. Amber boxes are guardrails.");
  const BW = 1.75, PITCH = 2.1, X = (c) => M + c * PITCH;
  const box = (x, y, w, h, t, sub, kind) => {
    const guard = kind === "guard", key = kind === "key";
    s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: key ? NAVY : guard ? "FFF1D6" : WHITE }, line: { color: key ? NAVY : guard ? AMBER : "9DB7D8", width: 1.5 } });
    s.addText([{ text: t, options: { bold: true, fontSize: 13, color: key ? AMBER : NAVY, breakLine: !!sub } }, ...(sub ? [{ text: sub, options: { fontSize: 11, color: key ? WHITE : INK } }] : [])], { x: x + 0.06, y, w: w - 0.12, h, align: "center", valign: "middle", fontFace: BODY, margin: 0, isTextBox: true });
  };
  // Arrow from (x1,y1) to (x2,y2); only horizontal or downward-vertical segments are used.
  const arrow = (x1, y1, x2, y2) => s.addShape(pres.ShapeType.line, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color: NAVY, width: 2, endArrowType: "triangle" } });
  const heads = ["1  Input", "2  Gate", "3  Analyse", "4  Case facts", "5  Write", "6  Check and deliver"];
  heads.forEach((t, c) => s.addText(t, { x: X(c) - (c === 5 ? 0.2 : 0), y: 1.3, w: BW + (c === 5 ? 0.4 : 0), h: 0.3, align: "center", fontFace: BODY, fontSize: 13, bold: true, color: SUN, margin: 0, isTextBox: true }));
  // Two lanes behind columns 1-3
  const laneW = 2 * PITCH + BW + 0.3;
  [["PHOTO TRACK", 1.7], ["OUTPUT TRACK", 3.35]].forEach(([label, y]) => {
    s.addShape(pres.ShapeType.roundRect, { x: M - 0.15, y, w: laneW, h: 1.55, rectRadius: 0.1, fill: { color: SKY }, line: { color: SKY } });
    s.addText(label, { x: M, y: y + 0.05, w: 3, h: 0.3, fontFace: BODY, fontSize: 11, bold: true, color: MUTED, margin: 0, isTextBox: true });
  });
  const PY = 2.1, OY = 3.75, BH = 1.0;
  box(X(0), PY, BW, BH, "Phone photo", "one close-up panel");
  box(X(1), PY, BW, BH, "Photo gates", "size, blur, noise, panel check", "guard");
  box(X(2), PY, BW, BH, "Classifier + YOLO", "label, boxes, Grad-CAM, VLM check");
  box(X(0), OY, BW, BH, "Inverter CSV", "+ NASA POWER weather");
  box(X(1), OY, BW, BH, "CSV parser", "clear errors, size cap", "guard");
  box(X(2), OY, BW, BH, "Output gap + PKR loss", "NOCT model, rules, tariff");
  box(X(3), 2.3, BW, 2.4, "Case facts", "photo label, output pattern, PKR loss, urgency. All figures computed by code.", "key");
  box(X(4), 2.3, BW, 0.95, "Vector RAG", "5 cited passages");
  box(X(4), 3.75, BW, 0.95, "Hosted LLM", "narrative only");
  box(X(5), 3.75, BW, 0.95, "Validator", "numbers, IDs, urgency, safety", "guard");
  box(X(5), 5.1, BW, 0.8, "Report + PDF", "English / Urdu, or local fallback");
  // Left-to-right flow
  const g = 0.04;
  [[0, PY + 0.5], [1, PY + 0.5], [0, OY + 0.5], [1, OY + 0.5]].forEach(([c, y]) => arrow(X(c) + BW + g, y, X(c + 1) - g, y));
  arrow(X(2) + BW + g, PY + 0.5, X(3) - g, PY + 0.5);
  arrow(X(2) + BW + g, OY + 0.5, X(3) - g, OY + 0.5);
  arrow(X(3) + BW + g, 2.3 + 0.475, X(4) - g, 2.3 + 0.475);
  arrow(X(3) + BW + g, 3.75 + 0.475, X(4) - g, 3.75 + 0.475);
  arrow(X(4) + BW / 2, 3.25 + g, X(4) + BW / 2, 3.75 - g);
  arrow(X(4) + BW + g, 3.75 + 0.475, X(5) - g, 3.75 + 0.475);
  arrow(X(5) + BW / 2, 4.7 + g, X(5) + BW / 2, 5.1 - g);
  // Legend (left, below the lanes)
  s.addShape(pres.ShapeType.roundRect, { x: M, y: 5.3, w: 0.3, h: 0.3, rectRadius: 0.05, fill: { color: "FFF1D6" }, line: { color: AMBER, width: 1.5 } });
  s.addText("Guardrail: rejects or abstains", { x: M + 0.4, y: 5.3, w: 3.2, h: 0.3, fontFace: BODY, fontSize: 12, color: INK, margin: 0, isTextBox: true, valign: "middle" });
  s.addShape(pres.ShapeType.roundRect, { x: M + 3.9, y: 5.3, w: 0.3, h: 0.3, rectRadius: 0.05, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("Single source of every number", { x: M + 4.3, y: 5.3, w: 3.2, h: 0.3, fontFace: BODY, fontSize: 12, color: INK, margin: 0, isTextBox: true, valign: "middle" });
  s.addText("The two tracks run independently. If the validator rejects the LLM text, or no key is set, a deterministic local report with the same figures is shown.", { x: M, y: 6.1, w: W - 2 * M, h: 0.7, fontFace: BODY, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true, valign: "top" });
}

// 8. When AI is wrong (1) ------------------------------------------------------------------
{
  const s = base("When the AI is wrong: the detector", "A real example from our testing: a bird-droppings photo. The classifier said Bird droppings at 99.99 percent, but YOLO drew six possible cracking boxes that did not match the visible deposits. We kept this as an honest false positive. The app compares the two models; if they disagree it hides boxes and area numbers rather than showing misleading locations.");
  card(s, M, 1.4, 5.9, 5.3, "FDECEA");
  pill(s, "REAL FAILURE FROM TESTING", M + 0.3, 1.6, 3.2, RED);
  s.addText(bullets([
    "Held-out bird-droppings photo: classifier said Bird droppings (99.99%).",
    "YOLO drew six \"cracked\" boxes (4.32% box area) that did not match the visible deposits.",
    "Bird-drop detection is weakly validated: no bird_drop in the test split.",
    "Rooftop stress test: bird-drop recall 1 of 20 (descriptive only).",
  ], 16), { x: M + 0.3, y: 2.2, w: 5.3, h: 4.3, fontFace: BODY, color: INK, margin: 0, isTextBox: true, valign: "top" });
  card(s, 6.9, 1.4, 5.83, 5.3, "E7F3E8");
  pill(s, "WHAT THE SYSTEM DOES", 7.2, 1.6, 2.8, GREEN);
  s.addText(bullets([
    "Classifier and detector are independent. If their labels conflict, boxes and area are hidden.",
    "The page says the models disagree and that location cannot be reliably shown.",
    "Wording stays \"possible\"; box area is not lost generation.",
    "A clean photo never overrides an output fault or a nonzero loss.",
    "Grad-CAM sits in a collapsed disclosure, labelled explanatory only.",
  ], 16), { x: 7.2, y: 2.2, w: 5.25, h: 4.3, fontFace: BODY, color: INK, margin: 0, isTextBox: true, valign: "top" });
}

// 9. When AI is wrong (2) ------------------------------------------------------------------
{
  const s = base("When the AI is wrong: the language model", "The LLM may hallucinate numbers, cite sources it was not given, soften urgency, or suggest something unsafe. Python rejects any of those and falls back to a deterministic report with the same structure. The physical-damage case proves it: weak urgency from the hosted model is replaced by technician urgency now.");
  const checks = [
    ["Digits in narrative", "Any numeral is rejected; figures are rendered by code"],
    ["Source IDs", "Must be among the retrieved passages, unique, 2 or 5"],
    ["Action and urgency", "Must equal the code-approved action; damage forces \"now\""],
    ["Unsafe text", "Blocks roof-climbing and live-equipment instructions"],
    ["Schema, language, escalation", "Valid JSON, 2-3 steps, Urdu script when asked, real escalation"],
  ];
  checks.forEach((c, i) => {
    const y = 1.45 + i * 0.88;
    card(s, M, y, 7.4, 0.78);
    s.addText(c[0], { x: M + 0.2, y, w: 2.5, h: 0.78, fontFace: BODY, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true, valign: "middle" });
    s.addText(c[1], { x: M + 2.75, y, w: 4.5, h: 0.78, fontFace: BODY, fontSize: 14, color: INK, margin: 0, isTextBox: true, valign: "middle" });
  });
  card(s, 8.4, 1.45, 4.33, 4.3, NAVY);
  s.addText("On any failure", { x: 8.7, y: 1.65, w: 3.8, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: AMBER, margin: 0, isTextBox: true });
  s.addText(bullets([
    "Response discarded and logged.",
    "Deterministic local report shown: same sections, same numbers.",
    "Hosted VLM/LLM down or no key? App still works offline.",
  ], 16), { x: 8.7, y: 2.25, w: 3.8, h: 3.3, fontFace: BODY, color: WHITE, margin: 0, isTextBox: true, valign: "top" });
  s.addImage({ path: ASSET("sun_badge.png"), x: 11.35, y: 4.45, w: 1.25, h: 1.25, altText: "Sun" });
  s.addText("Abstain on bad input: small, blurry or noise images and no-panel photos get a re-upload message, and neither model runs.", { x: M, y: 5.95, w: W - 2 * M, h: 0.8, fontFace: BODY, fontSize: 16, bold: true, color: NAVY, margin: 0, isTextBox: true, valign: "top" });
}

// 10. Limits and next -------------------------------------------------------------------------
{
  const s = base("Honest limits and next steps", "Say these plainly. Lead with performance, but do not hide the gaps. The missed 0.85 target, domain shift, and no customer interviews are all in the write-up.");
  card(s, M, 1.4, 6.0, 5.3);
  s.addText("Limits", { x: M + 0.25, y: 1.55, w: 5.5, h: 0.45, fontFace: HEAD, fontSize: 22, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(bullets([
    "Classifier 0.807 grouped macro F1 is below the 0.85 target; only 9 damage test images.",
    "Training data is not true close-up phone photos; user phone photos sometimes failed the panel gate.",
    "No customer interviews yet.",
    "No pvlib transposition; simple NOCT model.",
  ], 15), { x: M + 0.25, y: 2.1, w: 5.5, h: 4.4, fontFace: BODY, color: INK, margin: 0, isTextBox: true, valign: "top" });
  card(s, 6.9, 1.4, 5.83, 5.3, SKY);
  s.addText("Next", { x: 7.2, y: 1.55, w: 5.3, h: 0.45, fontFace: HEAD, fontSize: 22, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(bullets([
    "Collect real close-up phone photos for a four-class domain-shift test.",
    "Reviewed pixel masks for true coverage.",
    "India generation-data sanity check; customer interviews.",
    "Thermal detection and an installer dashboard.",
  ], 15), { x: 7.2, y: 2.1, w: 5.3, h: 4.4, fontFace: BODY, color: INK, margin: 0, isTextBox: true, valign: "top" });
}

// 11. Demo -----------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { path: ASSET("closing_bg.png") };
  s.addNotes("Play the 4-5 minute recorded walkthrough. See DEMO_SCRIPT.md for the shot list.");
  s.addText("Working prototype", { x: M, y: 1.0, w: 8, h: 0.9, fontFace: HEAD, fontSize: 44, bold: true, color: AMBER, margin: 0, isTextBox: true });
  s.addText("Recorded walkthrough, 4-5 minutes", { x: M, y: 2.0, w: 8, h: 0.6, fontFace: HEAD, fontSize: 26, color: WHITE, margin: 0, isTextBox: true });
  const steps = ["Upload dusty photo + July inverter CSV", "English report: PKR loss, break-even, sources", "Urdu report and PDF download", "Physical damage: technician escalation", "Failure case: bad upload abstains"];
  s.addText(steps.map((t, i) => ({ text: t, options: { bullet: { type: "number" }, breakLine: i < steps.length - 1, paraSpaceAfter: 10, fontSize: 18 } })), { x: M, y: 3.1, w: 8.5, h: 3.2, fontFace: BODY, color: WHITE, margin: 0, isTextBox: true, valign: "top" });
}

pres.writeFile({ fileName: path.join(__dirname, "SolarSaathi_Presentation.pptx") }).then((f) => console.log("wrote", f));
