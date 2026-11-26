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


def result_sections(analysis: Analysis, *, sample: bool) -> str:
    report = analysis.report
    source_list = "".join(
        f'<li><a href="{escape(item.source_url)}">{escape(item.title)}</a><p>{escape(item.text)}</p></li>'
        for item in report.guidance
    )
    photo = ""
    if report.label is not None and report.confidence is not None:
        photo = f'<div class="metric"><span>Photo result</span><strong>{escape(report.label)}</strong><small>{report.confidence:.1%} confidence</small></div>'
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
            defect_text = ", ".join(
                f"Possible {escape(_defect_name(item.class_name))} ({item.confidence:.1%})" for item in defects
            ) or "No defects"
            area = (
                f" Bounding-box area: approximately {analysis.detection.affected_area_pct:.1f}% of the panel."
                if analysis.detection.affected_area_pct is not None
                else " Area estimate unavailable because no panel box was detected."
            )
            overlay = ""
            if analysis.detection.overlay_jpeg:
                encoded = b64encode(analysis.detection.overlay_jpeg).decode("ascii")
                overlay = (
                    '<figure class="detection-overlay"><img '
                    f'src="data:image/jpeg;base64,{encoded}" '
                    'alt="Panel photo with a green panel outline and red possible-defect boxes">'
                    "<figcaption>Green outlines mark the detected panel; red boxes mark possible defects. "
                    "Boxes can include unaffected pixels and are not exact defect boundaries.</figcaption></figure>"
                )
            detection = (
                f'<p class="notice detector-summary">Detector: {len(defects)} possible defect(s): '
                f'{defect_text}.{area}</p>{overlay}'
            )
    loss = ""
    if analysis.loss.months:
        loss = f'<div class="metric"><span>Estimated loss over uploaded days</span><strong>PKR {report.loss_pkr:,.2f}</strong></div>'
        month_items = "".join(f'<li>{month} · {loss.gap_kwh:,.2f} kWh · PKR {loss.loss_pkr:,.2f}</li>' for month, loss in analysis.loss.months.items())
        loss += f'<ul class="month-list" aria-label="Monthly estimated loss">{month_items}</ul>'
    missing = ""
    if analysis.missing_weather_days:
        dates = ", ".join(day.isoformat() for day in analysis.missing_weather_days)
        missing = f'<p class="notice">Skipped dates with incomplete weather data: {dates}.</p>'
    outage_count = len(analysis.assessment.outage_days)
    outages = f'<p class="notice">Zero-output days excluded from fault and loss estimates: {outage_count}.</p>' if outage_count else ""
    sample_note = '<p class="notice">Sample report using simulated inverter readings and expected generation.</p>' if sample else ""
    pattern = f'<p class="pattern">{escape(report.pattern)}</p>' if analysis.days else ""
    loss_basis = (
        '<p class="loss-basis">The loss estimate compares inverter energy with weather-adjusted expected '
        'generation over the uploaded dates, then values that gap using your tariff. It is not calculated '
        "from the photo's defect-box area.</p>"
        if analysis.loss.months else ""
    )
    photo_output = _photo_output_explanation(analysis)
    return f"""
    <section id="results" class="results" aria-label="Analysis results">
      <section class="card report" aria-labelledby="report-title">
        <h2 id="report-title">Maintenance report</h2>
        {sample_note}{missing}{outages}{pattern}
        <div class="metrics">{photo}{loss}</div>
        {loss_basis}{detection}{photo_output}
        {gradcam}
        <p class="recommendation">{escape(report.recommendation)}</p>
        <h3>Maintenance sources</h3><ul class="sources">{source_list}</ul>
      </section>
      {output_table(analysis)}
    </section>"""


def render_page(fields, analysis, *, sample: bool, error: str) -> str:
    results = result_sections(analysis, sample=sample) if analysis is not None else ""
    error_notice = f'<p class="error" role="alert">{escape(error)}</p>' if error else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SolarSaathi</title><link rel="stylesheet" href="/static/dashboard.css">
  <script src="/static/dashboard.js" defer></script>
</head>
<body>
  <header class="top"><div class="wrap"><a class="brand" href="/">SolarSaathi</a></div></header>
  <main class="wrap">
    <div class="intro"><h1>Solar panel health check</h1>
    <p>Check a panel photo, compare inverter output with expected generation, and get a maintenance report.</p></div>
    {error_notice}
    <form method="post" enctype="multipart/form-data" id="analysis-form">
      <section class="card" aria-labelledby="profile-title">
        <h2 id="profile-title">System profile</h2><div class="profile-grid">{profile_inputs(fields)}</div>
      </section>
      <div class="upload-grid">
        <section class="card" aria-labelledby="photo-title">
          <h2 id="photo-title">Panel photo</h2>
          <label>Upload a close-up of one panel<input name="photo" type="file" accept="image/jpeg,image/png,image/webp"></label>
        </section>
        <section class="card" aria-labelledby="csv-title">
          <h2 id="csv-title">Inverter readings</h2>
          <label>Upload a CSV with dates and energy in kWh<input name="csv" type="file" accept=".csv,text/csv"></label>
        </section>
      </div>
      <div class="actions">
        <button type="submit" name="mode" value="analyze">Analyze system</button>
        <button type="submit" name="mode" value="sample" class="secondary">Run sample</button>
      </div>
    </form>
    {results}
  </main>
</body>
</html>"""
