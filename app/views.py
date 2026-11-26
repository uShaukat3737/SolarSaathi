from base64 import b64encode
from collections import Counter
from html import escape

from app.analysis import Analysis

PROFILE_FIELDS = (
    ("city", "City", "text", "Islamabad"),
    ("capacity", "System capacity (kW)", "number", "5"),
    ("panels", "Panel count", "number", "Optional"),
    ("latitude", "Latitude", "number", "33.7"),
    ("longitude", "Longitude", "number", "73.1"),
    ("tilt", "Panel tilt (°)", "number", "Site latitude"),
    ("azimuth", "Panel azimuth (°)", "number", "180° south"),
    ("tariff", "Tariff (PKR/kWh)", "number", "Required for CSV"),
    ("cleaning_cost", "Cleaning quote (PKR)", "number", "Optional"),
)

DETECTION_LABELS = {
    "bird_drop": "bird droppings",
    "cracked": "cracking",
    "dusty": "dust/dirt",
}
CLASSIFIER_DETECTION_LABELS = {
    "Bird droppings": {"bird_drop"},
    "Clean": set(),
    "Dusty": {"dusty"},
    "Physical damage": {"cracked"},
}


def profile_inputs(fields: dict[str, str]) -> str:
    return "".join(
        f'<label>{title}<input name="{name}" type="{kind}" {"step=any" if kind == "number" else ""} '
        f'value="{escape(fields[name])}" placeholder="{placeholder}" maxlength="100"></label>'
        for name, title, kind, placeholder in PROFILE_FIELDS
    )


def language_input(fields: dict[str, str]) -> str:
    language = fields.get("language", "en")
    return (
        '<label for="report-language">Report language'
        '<select id="report-language" name="language">'
        f'<option value="en" {"selected" if language == "en" else ""}>English</option>'
        f'<option value="ur" {"selected" if language == "ur" else ""}>اردو (Urdu)</option>'
        '</select></label>'
    )


def output_table(analysis: Analysis) -> str:
    if not analysis.days:
        return ""
    outages = set(analysis.assessment.outage_days)
    rows = "".join(
        f"<tr><th scope='row'>{row.day.isoformat()}</th><td>{row.actual_kwh:.2f}</td>"
        f"<td>{row.expected_kwh:.2f}</td><td>{'Zero output' if row.day in outages else '—'}</td></tr>"
        for row in analysis.days
    )
    return f"""
    <section class="card output" aria-labelledby="output-title">
      <h2 id="output-title">Inverter output</h2>
      <canvas id="output-chart" aria-label="Line chart of actual and expected daily energy" role="img" hidden></canvas>
      <div class="table-scroll"><table id="output-table">
        <thead><tr><th scope="col">Date</th><th scope="col">Actual kWh</th><th scope="col">Expected kWh</th><th scope="col">Status</th></tr></thead>
        <tbody>{rows}</tbody>
      </table></div>
    </section>"""


def _defect_name(class_name: str) -> str:
    return DETECTION_LABELS.get(class_name, class_name.replace("_", " "))


def _label_name(label: str | None, language: str) -> str | None:
    if language == "ur":
        return {"Clean": "صاف", "Dusty": "گرد آلود", "Bird droppings": "پرندوں کی بیٹ", "Physical damage": "جسمانی نقصان"}.get(label, label)
    return label


def _detector_disagreement(analysis: Analysis) -> tuple[str, tuple[str, ...]] | None:
    detection = analysis.detection
    label = analysis.report.label
    if detection is None or label not in CLASSIFIER_DETECTION_LABELS:
        return None

    expected = CLASSIFIER_DETECTION_LABELS[label]
    mismatched = tuple(dict.fromkeys(
        item.class_name for item in detection.defects if item.class_name not in expected
    ))
    return (label, mismatched) if mismatched else None


def _photo_output_explanation(analysis: Analysis) -> str:
    if analysis.report.language == "ur":
        return _photo_output_explanation_urdu(analysis)
    detection = analysis.detection
    defects = detection.defects if detection else ()
    disagreement = _detector_disagreement(analysis)
    if defects:
        issue_counts = Counter(_defect_name(item.class_name) for item in defects)
        issue_names = list(issue_counts)
        observation = "The detector marked " + ", ".join(
            f"possible {escape(name)} ({count} {'box' if count == 1 else 'boxes'})"
            for name, count in issue_counts.items()
        ) + "."
        if detection.affected_area_pct is not None and not disagreement:
            observation += (
                f" Their bounding boxes cover approximately {detection.affected_area_pct:.1f}% "
                "of the panel area (estimated against the detected panel box)."
            )
    elif analysis.report.label and analysis.report.label != "Clean":
        observation = (
            f"The photo classifier suggests possible "
            f"{escape(analysis.report.label.lower())}; no defect box was available to show its location."
        )
        issue_names = [analysis.report.label.lower()]
    else:
        return ""

    if disagreement:
        label, mismatched = disagreement
        mismatch_names = ", ".join(
            escape(_defect_name(name)) for name in mismatched
        )
        observation = (
            f"The photo classifier suggests possible {escape(label.lower())}, but the detector marked "
            f"possible {mismatch_names}. The models disagree, so the location could not be reliably "
            "marked and no defect boxes are shown."
        )
        issue_names = [label.lower()]

    if not analysis.days and analysis.missing_weather_days:
        relationship = (
            "Weather-adjusted inverter comparisons were unavailable for the uploaded dates, so this photo "
            "alone cannot provide an output-loss estimate or show whether the visible finding affected generation."
        )
    elif not analysis.days:
        relationship = (
            "No inverter readings were uploaded, so this photo alone cannot provide an output-loss estimate "
            "or show whether the visible finding affected generation."
        )
    elif analysis.assessment.pattern == "insufficient_data":
        relationship = (
            "There are too few clear inverter/weather days to assess an output pattern, so a link to this "
            "photo finding cannot be established."
        )
    elif analysis.assessment.pattern == "no_pattern":
        relationship = (
            "The inverter readings do not show a clear output pattern, so there is not enough evidence to "
            "link this photo finding to reduced generation."
        )
    elif disagreement:
        loss_context = (
            f" An estimated PKR {analysis.loss.total_pkr:,.2f} loss is reported for the uploaded dates."
            if analysis.loss.total_pkr > 0
            else ""
        )
        relationship = (
            f"The inverter readings show {escape(analysis.report.pattern.lower())}.{loss_context} "
            "Because the photo models disagree, these results cannot establish that the visible issue "
            "caused the output pattern."
        )
    elif analysis.assessment.pattern == "possible_soiling":
        loss_context = (
            f" The estimated loss is PKR {analysis.loss.total_pkr:,.2f} over the uploaded dates."
            if analysis.loss.total_pkr > 0
            else ""
        )
        relationship = (
            "The inverter readings also show possible gradual soiling. Visible "
            f"{', '.join(escape(name) for name in issue_names)} could be a contributor."
            f"{loss_context} This comparison cannot confirm that the photo finding caused the loss."
        )
    else:
        loss_context = (
            f" An estimated PKR {analysis.loss.total_pkr:,.2f} loss is reported for the uploaded dates."
            if analysis.loss.total_pkr > 0
            else ""
        )
        relationship = (
            f"The inverter readings show {escape(analysis.report.pattern.lower())}.{loss_context} "
            "That output pattern may have another cause; this check cannot confirm the photo finding caused it."
        )

    coverage_note = (
        " Box coverage is an image-area estimate; it does not mean the same percentage of electricity was lost."
        if defects and not disagreement
        else ""
    )
    return f'<p class="photo-output-explanation">{observation} {relationship}{coverage_note}</p>'


def _photo_output_explanation_urdu(analysis: Analysis) -> str:
    label = _label_name(analysis.report.label, "ur") or ""
    defects = analysis.detection.defects if analysis.detection else ()
    disagreement = _detector_disagreement(analysis)
    names = ", ".join({"bird_drop": "پرندوں کی بیٹ", "cracked": "دراڑ", "dusty": "گرد و غبار"}.get(item.class_name, item.class_name) for item in defects)
    if disagreement:
        observation = f"تصویر کا ماڈل ممکنہ {label} بتاتا ہے، لیکن ڈیٹیکٹر نے ممکنہ {names} نشان زد کیا ہے۔ دونوں ماڈل متفق نہیں، اس لیے خرابی کی جگہ نہیں دکھائی گئی۔"
    elif defects:
        area = f" پینل کے رقبے کا تقریباً {analysis.detection.affected_area_pct:.1f}% باکس میں آیا ہے۔" if analysis.detection.affected_area_pct is not None else ""
        observation = f"ڈیٹیکٹر نے ممکنہ خرابی: {names} نشان زد کی۔{area}"
    elif label and label != "صاف":
        observation = f"تصویر کا ماڈل ممکنہ {label} بتاتا ہے؛ خرابی کی جگہ دکھانے کے لیے باکس دستیاب نہیں۔"
    else:
        return ""
    if not analysis.days:
        relationship = "انورٹر ریڈنگ موجود نہیں، اس لیے صرف اس تصویر سے بجلی کے نقصان کا تخمینہ نہیں لگایا جا سکتا۔"
    elif analysis.assessment.pattern == "insufficient_data":
        relationship = "واضح پیداوار کا نمونہ جانچنے کے لیے انورٹر اور موسم کے کافی دن موجود نہیں۔"
    elif analysis.assessment.pattern == "no_pattern":
        relationship = "انورٹر ریڈنگ میں واضح پیداوار کا نمونہ نہیں ملا، اس لیے تصویر کی خرابی اور کم پیداوار کے درمیان تعلق ثابت نہیں ہو سکا۔"
    elif analysis.assessment.pattern == "possible_soiling":
        relationship = f"انورٹر ریڈنگ میں آہستہ آہستہ گرد و غبار جمع ہونے کا امکان ہے۔ متوقع نقصان PKR {analysis.loss.total_pkr:,.2f} ہے؛ یہ موازنہ تصویر کی خرابی کو نقصان کی یقینی وجہ ثابت نہیں کرتا۔"
    else:
        relationship = f"انورٹر ریڈنگ میں {analysis.report.pattern} ہے۔ متوقع نقصان PKR {analysis.loss.total_pkr:,.2f} ہے؛ یہ موازنہ تصویر کی خرابی کو یقینی وجہ ثابت نہیں کرتا۔"
    return f'<p class="photo-output-explanation" lang="ur" dir="rtl">{observation} {relationship}</p>'


def result_sections(analysis: Analysis, *, sample: bool) -> str:
    report = analysis.report
    urdu = report.language == "ur"
    source_list = "".join(
        f'<li><a href="{escape(item.source_url)}">{escape(item.title)}</a><p>{escape(item.text)}</p></li>'
        for item in report.guidance
    )
    photo = ""
    if report.label is not None and report.confidence is not None:
        photo = f'<div class="metric"><span>{"تصویر کا نتیجہ" if urdu else "Photo result"}</span><strong>{escape(_label_name(report.label, report.language) or "")}</strong><small>{report.confidence:.1%} {"اعتماد" if urdu else "confidence"}</small></div>'
    gradcam = ""
    if analysis.gradcam_png:
        encoded = b64encode(analysis.gradcam_png).decode("ascii")
        gradcam = (
            f'<figure class="gradcam"><img src="data:image/png;base64,{encoded}" '
            'alt="Grad-CAM heatmap showing image regions that influenced the classifier">'
            "<figcaption>Grad-CAM highlights image regions that influenced the classifier. "
            "It does not show the full extent of dust or damage.</figcaption></figure>"
        )
    detection = ""
    overlay = ""
    if analysis.detection is not None:
        panel = analysis.detection.panel
        defects = analysis.detection.defects
        if panel is None and not defects:
            detection = '<p class="notice">No panel or visible defect boxes were detected.</p>'
        elif disagreement := _detector_disagreement(analysis):
            label, mismatched = disagreement
            mismatch_names = ", ".join(
                escape(_defect_name(name)) for name in mismatched
            )
            detection = (
                '<p class="notice detector-summary">Location not shown: the photo classifier suggests '
                f'{escape(label.lower())}, but the detector marked possible {mismatch_names}. '
                "The models disagree, so no defect boxes are shown.</p>"
            )
        else:
            if analysis.detection.overlay_jpeg:
                encoded = b64encode(analysis.detection.overlay_jpeg).decode("ascii")
                overlay = (
                    '<figure class="detection-overlay"><img '
                    f'src="data:image/jpeg;base64,{encoded}" '
                    'alt="Panel photo with a green panel outline and red possible-defect boxes">'
                    "<figcaption>Green outlines mark the detected panel; red boxes mark possible defects. "
                    "Boxes can include unaffected pixels and are not exact defect boundaries.</figcaption></figure>"
                )
            if not defects:
                detection = (
                    '<p class="notice detector-summary">Panel found; no visible defects were detected.</p>'
                )
            else:
                defect_text = ", ".join(
                    f"Possible {escape(_defect_name(item.class_name))} ({item.confidence:.1%})" for item in defects
                )
                area = (
                    f" Bounding-box area: approximately {analysis.detection.affected_area_pct:.1f}% of the panel."
                    if analysis.detection.affected_area_pct is not None
                    else " Area estimate unavailable because no panel box was detected."
                )
                detection = (
                    f'<p class="notice detector-summary">Detector: {len(defects)} possible defect(s): '
                    f'{defect_text}.{area}</p>'
                )
    loss = ""
    if analysis.loss.months:
        loss = f'<div class="metric"><span>{"اپ لوڈ کیے گئے دنوں کا متوقع نقصان" if urdu else "Estimated loss over uploaded days"}</span><strong>PKR {report.loss_pkr:,.2f}</strong></div>'
        month_items = "".join(f'<li>{month} · {loss.gap_kwh:,.2f} kWh · PKR {loss.loss_pkr:,.2f}</li>' for month, loss in analysis.loss.months.items())
        loss += f'<ul class="month-list" aria-label="{"ماہانہ متوقع نقصان" if urdu else "Monthly estimated loss"}">{month_items}</ul>'
    missing = ""
    if analysis.missing_weather_days:
        dates = ", ".join(day.isoformat() for day in analysis.missing_weather_days)
        missing = f'<p class="notice">Skipped dates with incomplete weather data: {dates}.</p>'
    outage_count = len(analysis.assessment.outage_days)
    outages = f'<p class="notice">Zero-output days excluded from fault and loss estimates: {outage_count}.</p>' if outage_count else ""
    no_inverter_note = (
        f'<p class="notice" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}">{"انورٹر ریڈنگ اپ لوڈ نہیں کی گئی، اس لیے یہ رپورٹ صرف پینل کی تصویر کے نتائج پر مشتمل ہے۔ موسم کے مطابق رجحان اور PKR نقصان کے لیے میٹر ریڈنگ اپ لوڈ کریں۔" if urdu else "No inverter readings were uploaded, so this report contains visual panel findings only. Upload meter readings to calculate weather-adjusted trends and PKR loss."}</p>'
        if not analysis.days and not analysis.missing_weather_days and not sample else ""
    )
    sample_note = '<p class="notice">Sample report using simulated inverter readings and expected generation.</p>' if sample else ""
    demo_csv_note = (
        '<p class="notice">No inverter CSV was uploaded, so the bundled demo readings were used. '
        'Upload your own CSV for a household-specific output estimate.</p>'
        if analysis.demo_csv_used else ""
    )
    history_csv_note = (
        '<p class="notice">Saved inverter history was included; newly uploaded readings were added by date.</p>'
        if analysis.history_csv_used and not analysis.demo_csv_used else ""
    )
    rag_note = (
        f'<p class="notice rag-summary" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}">{("RAG رہنمائی: " + str(len(report.guidance)) + " منظور شدہ دیکھ بھال کے اقتباسات مقامی SQLite ویکٹر نالج بیس سے منتخب کیے گئے (" + escape(report.guidance_mode) + " mode)۔ اعداد PV اور loss code نے حساب کیے ہیں۔") if urdu else ("RAG guidance: " + str(len(report.guidance)) + " approved maintenance passage(s) selected from the local SQLite vector knowledge base (" + escape(report.guidance_mode) + " mode). Figures remain calculated by the PV and loss code.")}</p>'
    )
    pattern = f'<p class="pattern" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}">{escape(report.pattern)}</p>' if analysis.days else ""
    loss_basis = (
        f'<p class="loss-basis" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}>{"نقصان کا تخمینہ اپ لوڈ کی گئی تاریخوں میں انورٹر کی توانائی کو موسم کے مطابق متوقع پیداوار سے موازنہ کرتا ہے، پھر اس فرق کو آپ کے ٹیرف سے PKR میں تبدیل کرتا ہے۔ یہ تصویر کے خرابی والے باکس کے رقبے سے حاصل نہیں کیا جاتا۔" if urdu else "The loss estimate compares inverter energy with weather-adjusted expected generation over the uploaded dates, then values that gap using your tariff. It is not calculated from the photo's defect-box area."}</p>'
        if analysis.loss.months else ""
    )
    photo_output = _photo_output_explanation(analysis)
    narrative = ""
    if report.narrative:
        narrative_steps = "".join(f"<li>{escape(step)}</li>" for step in report.narrative.recommended_steps)
        narrative_detail = (
            f'<p><strong>{"ہم نے کیا دیکھا" if urdu else "What we found"}:</strong> {escape(report.narrative.finding)}</p>'
            f'<p><strong>{"اس کی اہمیت" if urdu else "Why it matters"}:</strong> {escape(report.narrative.why_it_matters)}</p>'
            f'<p><strong>{"اگلے اقدامات" if urdu else "Next steps"}:</strong></p><ol>{narrative_steps}</ol>'
            f'<p><strong>{"فوری نوعیت" if urdu else "Urgency"}:</strong> {escape(report.narrative.urgency)}</p>'
            f'<p><strong>{"کب ٹیکنیشن بلائیں" if urdu else "Escalation"}:</strong> {escape(report.narrative.escalation)}</p>'
        )
        narrative = (
            f'<section class="llm-narrative" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}>'
            f'<strong>{("AI کی وضاحت" if report.guidance_mode == "hosted" else "رہنمائی") if urdu else ("AI-written explanation" if report.guidance_mode == "hosted" else "Guided explanation")}</strong>'
            f'{narrative_detail}'
            f'<p>{escape(report.narrative.summary)}</p>'
            f'<p class="safety-note">{escape(report.narrative.safety_note)}</p></section>'
        )
    vlm = ""
    if analysis.vlm_observation:
        observation = analysis.vlm_observation
        observations = getattr(observation, "visible_observations", ())
        limitations = getattr(observation, "limitations", ())
        items = "".join(f"<li>{escape(item)}</li>" for item in observations)
        limits = "".join(f"<li>{escape(item)}</li>" for item in limitations)
        vlm = (
            f'<details class="ai-evidence"><summary>{"VLM تصویر کا جائزہ" if urdu else "VLM photo cross-check"}</summary>'
            f'<p>{"ممکنہ حالت" if urdu else "Possible condition"}: {escape(getattr(observation, "possible_condition", "uncertain"))}; '
            f'{"ماڈل مطابقت" if urdu else "model agreement"}: {escape(getattr(observation, "agreement", "uncertain"))}.</p>'
            f'<ul>{items}</ul><p class="safety-note">{"حدود" if urdu else "Limitations"}</p><ul>{limits}</ul></details>'
        )
    photo_visualizations = (
        f'<details class="photo-visuals"><summary>Photo visualizations</summary>{overlay}{gradcam}</details>'
        if overlay or gradcam
        else ""
    )
    return f"""
    <section id="results" class="results" aria-label="Analysis results">
      <section class="card report {"urdu-report" if urdu else ""}" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}" aria-labelledby="report-title">
        <h2 id="report-title">Maintenance report</h2>
        {sample_note}{demo_csv_note}{history_csv_note}{no_inverter_note}{missing}{outages}{pattern}{rag_note}
        <div class="metrics">{photo}{loss}</div>
        {narrative}{vlm}{loss_basis}{detection}{photo_output}{photo_visualizations}
        <p class="recommendation" lang="{"ur" if urdu else "en"}" dir="{"rtl" if urdu else "ltr"}">{escape(report.recommendation)}</p>
        <h3>{"دیکھ بھال کے ذرائع" if urdu else "Maintenance sources"}</h3><ul class="sources">{source_list}</ul>
      </section>
      {output_table(analysis)}
    </section>"""


def _notification_sidebar(analysis: Analysis | None) -> str:
    alerts: list[tuple[str, str]] = []
    if analysis is None:
        alerts.append(("Ready", "Run an analysis to see photo and inverter alerts here."))
    else:
        report = analysis.report
        if report.label and report.label != "Clean":
            confidence = f" ({report.confidence:.1%} confidence)" if report.confidence is not None else ""
            alerts.append(("Photo", f"Classifier suggests {report.label.lower()}{confidence}."))

        if analysis.days:
            if analysis.assessment.pattern == "no_pattern":
                alerts.append(("Production", "No unusual output pattern was flagged."))
            else:
                alerts.append(("Production", report.pattern + "."))
            if analysis.loss.months and analysis.loss.total_pkr > 0:
                alerts.append(("Estimated loss", f"PKR {analysis.loss.total_pkr:,.2f} over the uploaded dates."))
            if analysis.assessment.outage_days:
                count = len(analysis.assessment.outage_days)
                alerts.append(("Outages", f"{count} zero-output day(s) were excluded from estimates."))
        if analysis.missing_weather_days:
            count = len(analysis.missing_weather_days)
            alerts.append(("Weather", f"Incomplete weather data was skipped for {count} date(s)."))

        if _detector_disagreement(analysis):
            alerts.append(("Photo location", "Models disagree; defect boxes are hidden."))
        if not alerts:
            alerts.append(("Status", "No active alerts in this analysis."))

    alert_items = "".join(
        f'<li class="notification-item"><strong>{escape(title)}</strong><span>{escape(message)}</span></li>'
        for title, message in alerts
    )
    return f"""
    <aside class="notification-sidebar" aria-labelledby="notifications-title">
      <section class="card" aria-labelledby="notifications-title">
        <h2 id="notifications-title">Notifications</h2>
        <h3>Latest alerts</h3>
        <ul class="notification-list">{alert_items}</ul>
      </section>
      <section class="card" aria-labelledby="routine-title">
        <h2 id="routine-title">Routine check-ups</h2>
        <p class="sidebar-description">Choose your interval and record the last check-up. The 30-day starting value is editable; follow your system’s maintenance guidance.</p>
        <form id="reminder-form" class="reminder-form">
          <label for="reminder-interval">Reminder interval (days)
            <input id="reminder-interval" name="interval_days" type="number" min="1" step="1" value="30" required>
          </label>
          <label for="last-checkup-date">Last check-up date
            <input id="last-checkup-date" name="last_completed" type="date">
          </label>
          <div class="reminder-actions">
            <button type="submit">Save schedule</button>
            <button id="mark-checkup-done" type="button" class="secondary">Mark check-up done today</button>
          </div>
        </form>
        <p id="reminder-status" class="reminder-status" aria-live="polite">
          Add the last check-up date, or mark one done today, to schedule a reminder.
        </p>
        <p class="sidebar-note">Saved in this browser. Reminders appear when you open the app; they are not sent while it is closed.</p>
      </section>
    </aside>"""


def render_page(fields, analysis, *, sample: bool, error: str, pdf_token: str | None = None) -> str:
    results = result_sections(analysis, sample=sample) if analysis is not None else ""
    error_notice = f'<p class="error" role="alert">{escape(error)}</p>' if error else ""
    return f"""<!doctype html>
<html lang="en" dir="ltr">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SolarSaathi</title><link rel="stylesheet" href="/static/dashboard.css">
  <script src="/static/dashboard.js" defer></script>
</head>
<body>
  <header class="top"><div class="wrap"><a class="brand" href="/">SolarSaathi</a></div></header>
  <main class="wrap dashboard-layout">
    <div class="dashboard-content">
      <div class="intro"><h1>Solar panel health check</h1>
      <p>Check a panel photo, compare inverter output with expected generation, and get a maintenance report.</p></div>
      {error_notice}
      <form method="post" enctype="multipart/form-data" id="analysis-form">
        <section class="card" aria-labelledby="profile-title">
          <h2 id="profile-title">System profile</h2><div class="profile-grid">{profile_inputs(fields)}{language_input(fields)}</div>
        </section>
        <div class="upload-grid">
          <section class="card" aria-labelledby="photo-title">
            <h2 id="photo-title">Panel photo</h2>
            <label>Upload a close-up of one panel<input name="photo" type="file" accept="image/jpeg,image/png,image/webp"></label>
          </section>
          <section class="card" aria-labelledby="csv-title">
            <h2 id="csv-title">Inverter readings</h2>
            <label>Upload a CSV with dates and energy in kWh<input name="csv" type="file" accept=".csv,text/csv"></label>
            <p class="field-help">Optional: upload meter readings to add output trends and loss estimates.</p>
          </section>
        </div>
        <input type="hidden" name="history_csv" id="history-csv" value="">
        <div class="actions">
          <button type="submit" name="mode" value="analyze">Analyze system</button>
          <button type="submit" name="mode" value="sample" class="secondary">Run sample</button>
        </div>
      </form>
      {results}
      {f'<p class="report-download"><a class="button secondary" href="/report.pdf?token={escape(pdf_token)}" download>Download PDF report</a></p>' if pdf_token else ""}
    </div>
    {_notification_sidebar(analysis)}
  </main>
</body>
</html>"""
