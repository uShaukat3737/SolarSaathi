function storeProfile(form) {
  const key = "solarsaathi.profile.v1";
  const fields = [...form.querySelectorAll(".profile-grid input")];
  try {
    const storage = window.localStorage;
    if (!document.querySelector(".results, .error")) {
      const saved = JSON.parse(storage.getItem(key) || "{}");
      for (const field of fields) {
        if (typeof saved?.[field.name] === "string") field.value = saved[field.name];
      }
    }
    form.addEventListener("submit", () => {
      try {
        storage.setItem(key, JSON.stringify(Object.fromEntries(fields.map(field => [field.name, field.value]))));
      } catch (error) {
        console.warn("SolarSaathi profile could not be saved in this browser", error.name);
      }
    });
  } catch (error) {
    console.warn("SolarSaathi profile storage is unavailable", error.name);
  }
}

function drawChart(canvas, rows) {
  const context = canvas.getContext("2d");
  if (!context || rows.length === 0) return;
  const series = [
    { name: "Actual", color: "#21644c", values: rows.map(row => Number(row.cells[1].textContent)) },
    { name: "Expected", color: "#976023", values: rows.map(row => Number(row.cells[2].textContent)) },
  ];
  const maxEnergy = Math.max(1, ...series.flatMap(line => line.values));
  const padding = { top: 37, left: 50, right: 12, bottom: 24 };
  const ticks = 4;
  const xLabelCount = 4;

  function paint() {
    const { width, height } = canvas.getBoundingClientRect();
    const scale = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    context.scale(scale, scale);
    const chartWidth = width - padding.left - padding.right;
    const chartHeight = height - padding.top - padding.bottom;
    const x = index => padding.left + index * chartWidth / Math.max(1, rows.length - 1);
    const y = energy => padding.top + (1 - energy / maxEnergy) * chartHeight;
    context.font = "12px system-ui";
    context.fillStyle = "#52645c";
    for (let index = 0; index <= ticks; index++) {
      const energy = index * maxEnergy / ticks;
      const position = y(energy);
      context.strokeStyle = "#dbe3dc";
      context.lineWidth = 1;
      context.beginPath();
      context.moveTo(padding.left, position);
      context.lineTo(width - padding.right, position);
      context.stroke();
      context.fillText(energy.toFixed(1), 5, position + 4);
    }
    const stride = Math.ceil(rows.length / xLabelCount);
    for (let index = 0; index < rows.length; index += stride) {
      const label = rows[index].cells[0].textContent.slice(5);
      context.fillText(label, Math.min(x(index), width - 40), height - 5);
    }
    series.forEach((line, index) => {
      context.fillStyle = line.color;
      context.fillText(line.name, padding.left + index * 80, 19);
      context.lineWidth = 2.5;
      context.strokeStyle = line.color;
      context.beginPath();
      line.values.forEach((energy, point) => {
        if (point === 0) context.moveTo(x(point), y(energy));
        else context.lineTo(x(point), y(energy));
      });
      context.stroke();
      if (rows.length === 1) {
        context.beginPath();
        context.arc(x(0), y(line.values[0]), 3, 0, 2 * Math.PI);
        context.fill();
      }
    });
  }

  canvas.hidden = false;
  paint();
  new ResizeObserver(paint).observe(canvas);
}

const form = document.querySelector("#analysis-form");
if (form) storeProfile(form);
const chart = document.querySelector("#output-chart");
if (chart) drawChart(chart, [...document.querySelectorAll("#output-table tbody tr")]);
