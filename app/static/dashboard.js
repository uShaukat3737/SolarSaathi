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

async function setupInverterHistory(form) {
  const key = "solarsaathi.inverter-history.v1";
  const pendingKey = "solarsaathi.inverter-history.pending.v1";
  const historyField = form.elements.namedItem("history_csv");
  const csvInput = form.elements.namedItem("csv");
  if (!historyField || !csvInput) return;

  function readHistory() {
    try {
      const value = JSON.parse(window.localStorage.getItem(key) || "null");
      return Array.isArray(value) && value.every(item => typeof item === "string") ? value : [];
    } catch (error) {
      console.warn("SolarSaathi inverter history could not be loaded", error.name);
      return [];
    }
  }

  async function initialHistory() {
    let history = readHistory();
    if (history.length) return history;
    try {
      const response = await fetch("/demo/inverter_gradual_soiling.csv", { credentials: "same-origin" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      history = [await response.text()];
      window.localStorage.setItem(key, JSON.stringify(history));
    } catch (error) {
      console.warn("SolarSaathi demo inverter history could not be loaded", error.name);
    }
    return history;
  }

  const savedPending = sessionStorage.getItem(pendingKey);
  if (savedPending) {
    if (document.querySelector(".error")) {
      try { window.localStorage.setItem(key, savedPending); } catch (error) { console.warn("SolarSaathi inverter history could not be restored", error.name); }
    }
    sessionStorage.removeItem(pendingKey);
  }
  const history = await initialHistory();
  historyField.value = JSON.stringify(history);

  form.addEventListener("submit", async event => {
    if (event.submitter?.value === "sample") return;
    event.preventDefault();
    const currentHistory = readHistory().length ? readHistory() : await initialHistory();
    const uploaded = csvInput.files[0];
    const nextHistory = uploaded ? [...currentHistory, await uploaded.text()] : currentHistory;
    try {
      sessionStorage.setItem(pendingKey, JSON.stringify(currentHistory));
      window.localStorage.setItem(key, JSON.stringify(nextHistory));
    } catch (error) {
      console.warn("SolarSaathi inverter history could not be saved", error.name);
    }
    historyField.value = JSON.stringify(nextHistory);
    HTMLFormElement.prototype.submit.call(form);
  });
}

function setupReminder() {
  const form = document.querySelector("#reminder-form");
  if (!form) return;

  const interval = form.elements.namedItem("interval_days");
  const lastCompleted = form.elements.namedItem("last_completed");
  const status = document.querySelector("#reminder-status");
  const markDone = document.querySelector("#mark-checkup-done");
  const key = "solarsaathi.reminders.v1";

  function parseDate(value) {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    if (!match) return null;
    const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
    return date.getFullYear() === Number(match[1])
      && date.getMonth() === Number(match[2]) - 1
      && date.getDate() === Number(match[3]) ? date : null;
  }

  function dateInputValue(date) {
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${date.getFullYear()}-${month}-${day}`;
  }

  function dayNumber(date) {
    return Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000;
  }

  function scheduleMessage() {
    const days = Number(interval.value);
    const lastDate = parseDate(lastCompleted.value);
    if (!Number.isSafeInteger(days) || days < 1) return "Enter a whole-number interval of at least one day.";
    if (!lastDate) return "Add the last check-up date, or mark one done today, to schedule a reminder.";

    const today = new Date();
    const todayStart = new Date(today.getFullYear(), today.getMonth(), today.getDate());
    if (dayNumber(lastDate) > dayNumber(todayStart)) return "The last check-up date cannot be in the future.";

    const due = new Date(lastDate.getFullYear(), lastDate.getMonth(), lastDate.getDate() + days);
    const remaining = dayNumber(due) - dayNumber(todayStart);
    const formatted = due.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
    if (remaining < 0) return `Routine check-up overdue since ${formatted} (${Math.abs(remaining)} days ago).`;
    if (remaining === 0) return "Routine check-up is due today.";
    return `Next routine check-up: ${formatted} (in ${remaining} days).`;
  }

  function saveReminder(event) {
    event.preventDefault();
    const days = Number(interval.value);
    const lastDate = parseDate(lastCompleted.value);
    if (!Number.isSafeInteger(days) || days < 1) {
      status.textContent = "Enter a whole-number interval of at least one day.";
      interval.focus();
      return;
    }
    if (!lastDate) {
      status.textContent = "Choose a valid last check-up date, or mark one done today.";
      lastCompleted.focus();
      return;
    }

    const today = new Date();
    const todayStart = new Date(today.getFullYear(), today.getMonth(), today.getDate());
    if (dayNumber(lastDate) > dayNumber(todayStart)) {
      status.textContent = "The last check-up date cannot be in the future.";
      lastCompleted.focus();
      return;
    }

    try {
      window.localStorage.setItem(key, JSON.stringify({
        intervalDays: days,
        lastCompletedDate: lastCompleted.value,
      }));
      status.textContent = `Reminder saved in this browser. ${scheduleMessage()}`;
    } catch (error) {
      console.warn("SolarSaathi reminder could not be saved in this browser", error.name);
      status.textContent = "Could not save the reminder in this browser. Check-up settings will not persist.";
    }
  }

  try {
    const savedValue = window.localStorage.getItem(key);
    if (savedValue) {
      const saved = JSON.parse(savedValue);
      if (!Number.isSafeInteger(saved?.intervalDays)
        || saved.intervalDays < 1
        || !parseDate(saved.lastCompletedDate)) {
        throw new TypeError("Invalid saved reminder schedule");
      }
      interval.value = String(saved.intervalDays);
      lastCompleted.value = saved.lastCompletedDate;
    }
    status.textContent = scheduleMessage();
  } catch (error) {
    console.warn("SolarSaathi reminder settings could not be loaded", error.name);
    status.textContent = "Could not load the saved reminder. Check the interval and last check-up date, then save again.";
  }

  form.addEventListener("submit", saveReminder);
  markDone.addEventListener("click", () => {
    lastCompleted.value = dateInputValue(new Date());
    form.requestSubmit();
  });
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
if (form) setupInverterHistory(form);
setupReminder();
const chart = document.querySelector("#output-chart");
if (chart) drawChart(chart, [...document.querySelectorAll("#output-table tbody tr")]);
