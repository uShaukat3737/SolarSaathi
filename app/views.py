from html import escape
from base64 import b64encode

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
        gradcam = f'<figure class="gradcam"><img src="data:image/png;base64,{encoded}" alt="Grad-CAM heatmap showing areas influencing the photo classification"><figcaption>Grad-CAM: areas influencing the classifier</figcaption></figure>'
    detection = ""
    if analysis.detection is not None:
        panel = analysis.detection.panel
        defects = analysis.detection.defects
        if panel is None and not defects:
            detection = '<p class="notice">No panel or visible defect boxes were detected.</p>'
        else:
            defect_text = ", ".join(f"{escape(item.class_name)} ({item.confidence:.1%})" for item in defects) or "none"
            area = f" Approximate affected area: {analysis.detection.affected_area_pct:.2f}%." if analysis.detection.affected_area_pct is not None else " Affected area unavailable because no panel box was detected."
            detection = f'<p class="notice">Detector: {len(defects)} possible defect(s): {defect_text}.{area} Bounding-box area is an estimate.</p>'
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
    return f"""
    <section id="results" class="results" aria-label="Analysis results">
      <section class="card report" aria-labelledby="report-title">
        <h2 id="report-title">Maintenance report</h2>
        {sample_note}{missing}{outages}{pattern}
        <div class="metrics">{photo}{loss}</div>
        {detection}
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
