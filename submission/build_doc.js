// Builds SolarSaathi_Requirements_Architecture_Security.docx. Run: node build_doc.js (needs docx; see submission/README.md)
const fs = require("fs");
const path = require("path");
const D = require(process.env.DOCX_PATH || "docx");
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, LevelFormat, BorderStyle } = D;

const FONT = "Calibri", NAVY = "0B1F3A";
const PAGE = { width: 11906, height: 16838 }; // A4
const MARGIN = 1134; // 0.79 in
const CONTENT = PAGE.width - 2 * MARGIN; // 9638 DXA

const p = (text, opts = {}) => new Paragraph({ spacing: { after: 100, line: 252 }, ...opts, children: Array.isArray(text) ? text : [new TextRun({ text, size: 21 })] });
const b = (text) => new TextRun({ text, bold: true, size: 21 });
const t = (text) => new TextRun({ text, size: 21 });
const h1 = (text) => new Paragraph({ heading: D.HeadingLevel.HEADING_1, children: [new TextRun({ text })] });
const bullet = (runs) => new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 50, line: 252 }, children: runs });

const cellBorder = { style: BorderStyle.SINGLE, size: 4, color: "C9D2DF" };
const borders = { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder };
function table(widths, header, rows) {
  const mk = (text, w, head) => new TableCell({
    width: { size: w, type: WidthType.DXA }, borders,
    shading: head ? { fill: NAVY, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ spacing: { after: 0, line: 240 }, children: [new TextRun({ text, size: 19, bold: head, color: head ? "FFFFFF" : "1F2937" })] })],
  });
  return new Table({
    width: { size: widths.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => mk(h, widths[i], true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => mk(c, widths[i], false)) }))],
  });
}
const gap = () => new Paragraph({ spacing: { after: 60 }, children: [] });

const children = [
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "SolarSaathi: Requirements, Architecture and Security Analysis", bold: true, size: 34, font: FONT, color: NAVY })] }),
  p([t("Generative-AI course project. System: a web app that turns one close-up phone photo of a solar panel and/or an inverter CSV into a possible-condition report, a PKR loss estimate and cited maintenance guidance (English or Urdu). This note covers only generative-AI requirements and the components actually built.")]),

  h1("1. Generative-AI requirements"),
  p("The generative parts are a hosted vision-language model (VLM, photo cross-check) and a hosted language model (LLM, report narrative), both grounded by retrieval. Requirements are set so the model can write words but cannot change facts."),
  table([700, 2500, 3300, 3138], ["ID", "Requirement", "Threshold / rule", "How it is met and checked"], [
    ["R1", "Abstention on bad input", "Decline rather than guess for images under 224 px, blurry, noise-like, or with no detected panel.", "Photo-quality gates and a YOLO panel check run before the classifier; the user gets a re-upload message. Unit-tested, including a noise image."],
    ["R2", "Hedged language", "Never state a confirmed diagnosis; label outputs \"possible\".", "Fixed wording in report templates; hosted prompt forbids claiming a photo proves an electrical fault."],
    ["R3", "Hallucination tolerance: numbers", "Zero. Every kWh, PKR and percentage comes from code.", "LLM prompt forbids digits; validator rejects any digit in narrative text. Audit: 150 of 150 generated reports matched code values."],
    ["R4", "Hallucination tolerance: sources and actions", "Zero unsupported citations; action fixed by code.", "Cited IDs must be among the retrieved passages; the model's action must equal the code-approved action. Otherwise rejected."],
    ["R5", "Safety escalation", "Suspected damage or electrical issues go to a technician; never advise roof access or live-equipment work.", "Physical-damage label forces action call_technician and urgency \"now\"; weaker hosted output is rejected; unsafe phrases blocked."],
    ["R6", "Graceful degradation", "App stays useful without the hosted models.", "Any hosted failure falls back to a deterministic local report with the same sections."],
    ["R7", "Fairness and access", "Equal-quality Urdu output; usable by non-experts; limits disclosed.", "Urdu (right-to-left) report and PDF with script check on model output; plain-language steps; stated data limits below."],
    ["R8", "Privacy", "No account; uploads not persisted.", "Uploads processed in memory; PDF served from a short-lived token cache (12 reports max)."],
  ]),
  gap(),
  p([b("Fairness and bias, honestly. "), t("Training photos come from public sets that mostly show rooftop arrays and staged panels, not Pakistani homeowners' phone photos, so accuracy on real uploads is uncertain. The classifier reaches 0.838 macro F1 on the ordinary held-out split but 0.807 (damage recall 0.667) on a visual-grouped split that reduces same-panel leakage; both are reported, and the 0.85 target is not met. A rooftop-array stress test caught 1 of 20 bird-dropping images. These limits are why the app hedges and escalates instead of asserting.")]),

  h1("2. Architecture (implemented components only)"),
  p([t("Flow: "), b("inputs"), t(" (photo, CSV, NASA POWER weather) → "), b("gates"), t(" → "), b("independent models"), t(" (classifier with Grad-CAM, YOLO detector, output-gap and loss engine) → "), b("retrieval"), t(" → "), b("guarded VLM/LLM"), t(" → "), b("validator"), t(" → report and PDF. The photo models and the output-gap engine never influence each other's numbers.")]),
  // Figure 1: flow diagram (assets/architecture_flow.png, from make_diagram.py), 2400x1000 px scaled to the text width.
  new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 80, after: 40 }, children: [new ImageRun({ type: "png", data: fs.readFileSync(path.join(__dirname, "assets", "architecture_flow.png")), transformation: { width: 642, height: 268 }, altText: { title: "Architecture flow", description: "Photo and output tracks pass gates, merge into case facts computed by code, then retrieval, the hosted LLM, a validator and the final report, with a local fallback.", name: "architecture-flow" } })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 140 }, children: [new TextRun({ text: "Figure 1. End-to-end flow. Amber boxes are guardrails; the dark box is the single source of every number.", italics: true, size: 18, color: "5B6676" })] }),
  table([2300, 3500, 3838], ["Component", "Role", "Guardrail built in"], [
    ["Input gates", "Size, blur and noise checks; YOLO panel verification; CSV parser with clear errors.", "Bad inputs rejected before any model runs; 12 MB form cap."],
    ["Classifier (EfficientNetV2-S)", "Four labels: Clean, Dusty, Bird droppings, Physical damage; Grad-CAM overlay.", "Overlay is described as explanatory only and collapsed by default."],
    ["YOLOv8m detector", "Panel and possible-defect boxes; approximate box-area percentage.", "If classifier and detector labels conflict, boxes and area are hidden and the page says so."],
    ["Output-gap engine", "NASA POWER weather and NOCT cell-temperature model give expected kWh; rules flag soiling, step drop, uniform low; outages excluded; PKR loss and cleaning break-even.", "All numbers come from this code. Covers electrical faults that photos cannot show."],
    ["Vector RAG", "Local SQLite vector index of curated DOE, NREL and manufacturer passages; five retrieved per case with safety boosts.", "Only approved text can be cited; no open-web retrieval."],
    ["VLM cross-check (hosted)", "Describes visible evidence in an allowlisted JSON shape.", "Cannot set the label, loss or action; unknown values rejected."],
    ["LLM report writer (hosted)", "Writes finding, importance, steps, urgency and escalation from supplied facts and passages.", "Output validator (R3 to R6); temperature 0; 12 s timeout; 32 KB cap; fallback to local report."],
    ["Web app and PDF", "Python standard-library HTTPS server; PDF built from the same validated analysis object.", "Loopback-only, TLS, security headers, escaped output."],
  ]),

  h1("3. Security analysis"),
  p("Assets: user photos and inverter data, API keys, report integrity, and the user's safety. Threats were reviewed against the code; mitigations below are implemented."),
  table([2300, 3700, 3638], ["Threat", "Mitigation in the build", "Residual risk"], [
    ["Malicious or oversized upload", "12 MB form limit, 100-character field limit, image decoding via Pillow, minimum-dimension and noise checks.", "Decoder library bugs; keep Pillow updated."],
    ["XSS through user text or model output", "All user-controlled and model-generated text is escaped; Content-Security-Policy limits sources to self plus data images, no objects or frames.", "Low."],
    ["Cross-site request or clickjacking", "Upload requires an HTTPS loopback origin (or same-origin fetch metadata); X-Frame-Options DENY; nosniff.", "Server is demo-grade, not multi-user."],
    ["Prompt injection via photo, CSV or text", "Prompts treat all user content as untrusted evidence; VLM output limited to enums; LLM cannot change numbers, action or urgency; output validated.", "Model could still write misleading prose inside the checks; hedged wording and cited sources limit harm."],
    ["Secret leakage", "API keys read only from environment variables; keys with line breaks rejected; none in code or reports.", "Developer machine compromise."],
    ["SSRF and redirect abuse", "Hosted and weather endpoints must be HTTPS without credentials or queries; redirects disabled; size and time limits.", "Trusts configured provider."],
    ["Report-link guessing or data retention", "Short-lived random token, in-memory cache of the 12 latest reports, 404 when expired; nothing in the URL.", "Reports vanish on restart (by design)."],
    ["Data sent to third parties", "Only the photo (for the VLM) and derived facts go to the hosted provider; local mode sends nothing.", "Provider processing is outside our control; disclose to users."],
    ["Unsafe advice", "Blocked phrases, technician escalation, safety note required in every report.", "Rely on user judgment."],
    ["Poisoned or stale knowledge base", "Curated, versioned source list with URLs; no user-writable knowledge.", "Manual curation effort; sources may age."],
  ]),
  gap(),
  p([b("Conclusion. "), t("The design assumes model output is untrusted. Code owns numbers, actions and urgency; generative text is advisory and must pass validation, otherwise a deterministic report is used. Known gaps are classifier accuracy on real phone photos and reliance on a third-party model host.")]),
];

const doc = new Document({
  creator: "SolarSaathi",
  title: "SolarSaathi requirements, architecture and security analysis",
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 27, bold: true, color: NAVY }, paragraph: { spacing: { before: 200, after: 90 }, keepNext: true, outlineLevel: 0 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{ properties: { page: { size: PAGE, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } }, children }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, "SolarSaathi_Requirements_Architecture_Security.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out);
});
