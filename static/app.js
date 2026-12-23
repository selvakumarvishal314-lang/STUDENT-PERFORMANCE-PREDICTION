const GAUGE_CIRCUMFERENCE = 2 * Math.PI * 74;

const SLIDER_FORMATS = {
  attendance_rate: (v) => `${v}%`,
  study_hours_per_week: (v) => `${v} hrs`,
  previous_gpa: (v) => Number(v).toFixed(2),
  midterm_score: (v) => `${v}`,
  assignment_completion: (v) => `${v}%`,
  sleep_hours: (v) => `${v} hrs`,
  extracurricular_hours: (v) => `${v} hrs`,
  absences: (v) => `${v}`,
};

const PRESETS = {
  excellent: {
    attendance_rate: 96,
    study_hours_per_week: 22,
    previous_gpa: 3.8,
    midterm_score: 91,
    assignment_completion: 98,
    sleep_hours: 7.5,
    extracurricular_hours: 4,
    absences: 1,
    parental_education: "Masters",
    internet_access: "Yes",
    tutoring: "Yes",
    school_type: "Private",
  },
  average: {
    attendance_rate: 82,
    study_hours_per_week: 12,
    previous_gpa: 2.85,
    midterm_score: 70,
    assignment_completion: 78,
    sleep_hours: 7.0,
    extracurricular_hours: 5,
    absences: 6,
    parental_education: "Bachelors",
    internet_access: "Yes",
    tutoring: "No",
    school_type: "Public",
  },
  risk: {
    attendance_rate: 58,
    study_hours_per_week: 5,
    previous_gpa: 1.9,
    midterm_score: 44,
    assignment_completion: 48,
    sleep_hours: 5.0,
    extracurricular_hours: 11,
    absences: 15,
    parental_education: "High School",
    internet_access: "No",
    tutoring: "No",
    school_type: "Public",
  },
};

const BAND_COLORS = {
  "At Risk": "#dc2626",
  Average: "#d97706",
  Good: "#2563eb",
  Excellent: "#16a34a",
};

const BAND_ORDER = ["At Risk", "Average", "Good", "Excellent"];

function bandBadgeClass(band) {
  if (band === "Excellent") return "badge-excellent";
  if (band === "Good") return "badge-good";
  if (band === "Average") return "badge-average";
  return "badge-risk";
}

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ---------- Tabs ----------
let insightsLoaded = false;
let datasetLoaded = false;

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-selected", "false");
    });
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));

    btn.classList.add("active");
    btn.setAttribute("aria-selected", "true");
    const target = btn.dataset.tab;
    document.getElementById(`tab-${target}`).classList.add("active");

    if (target === "insights" && !insightsLoaded) loadInsights();
    if (target === "dataset" && !datasetLoaded) loadDataset(1);
  });
});

// ---------- Predictor ----------
function syncSliderBadges() {
  Object.keys(SLIDER_FORMATS).forEach((id) => {
    const input = document.getElementById(id);
    const badge = document.getElementById(`val-${id}`);
    if (input && badge) badge.textContent = SLIDER_FORMATS[id](input.value);
  });
}

Object.keys(SLIDER_FORMATS).forEach((id) => {
  const el = document.getElementById(id);
  if (el) el.addEventListener("input", syncSliderBadges);
});

document.querySelectorAll(".chip-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const preset = PRESETS[btn.dataset.preset];
    if (!preset) return;
    Object.entries(preset).forEach(([key, val]) => {
      const el = document.getElementById(key);
      if (el) el.value = val;
    });
    syncSliderBadges();
    submitPrediction();
  });
});

function collectPayload() {
  const form = document.getElementById("predict-form");
  const fd = new FormData(form);
  const payload = {};
  for (const [key, val] of fd.entries()) {
    payload[key] = key in SLIDER_FORMATS ? Number(val) : val;
  }
  return payload;
}

function renderPrediction(data) {
  const score = Number(data.predicted_score);
  document.getElementById("pred-score").textContent = score.toFixed(1);

  const gauge = document.getElementById("gauge-fill");
  const offset = GAUGE_CIRCUMFERENCE * (1 - Math.max(0, Math.min(100, score)) / 100);
  gauge.style.strokeDasharray = GAUGE_CIRCUMFERENCE;
  gauge.style.strokeDashoffset = offset;
  gauge.style.stroke = BAND_COLORS[data.score_based_band] || "#2563eb";

  const bandEl = document.getElementById("pred-band");
  bandEl.textContent = `Band: ${data.predicted_band}`;
  bandEl.className = `badge ${bandBadgeClass(data.predicted_band)}`;

  const riskEl = document.getElementById("pred-risk");
  riskEl.textContent = data.risk_level;
  riskEl.className = `badge ${
    data.risk_level === "High Risk"
      ? "badge-danger"
      : data.risk_level === "Moderate"
      ? "badge-warn"
      : "badge-success"
  }`;

  const passEl = document.getElementById("pred-pass");
  passEl.textContent = data.pass_status;
  passEl.className = `badge ${data.pass_status === "Pass" ? "badge-info" : "badge-danger"}`;

  // Probabilities
  const probContainer = document.getElementById("prob-bars");
  const probs = data.band_probabilities || {};
  probContainer.innerHTML = BAND_ORDER.filter((b) => b in probs)
    .map(
      (band) => `
      <div class="prob-item">
        <span>${escapeHtml(band)}</span>
        <div class="prob-track">
          <div class="prob-fill" style="width:${probs[band]}%; background:${BAND_COLORS[band]}"></div>
        </div>
        <span class="prob-pct">${probs[band].toFixed(1)}%</span>
      </div>`
    )
    .join("");

  // Recommendations
  const recList = document.getElementById("rec-list");
  recList.innerHTML = (data.recommendations || [])
    .map(
      (tip) => `
      <li class="rec-item priority-${escapeHtml(tip.priority)}">
        <div class="rec-area">${escapeHtml(tip.area)}</div>
        <div>${escapeHtml(tip.advice)}</div>
      </li>`
    )
    .join("");
}

async function submitPrediction() {
  const errEl = document.getElementById("predict-error");
  const btn = document.getElementById("predict-btn");
  errEl.textContent = "";
  btn.disabled = true;

  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(collectPayload()),
    });
    const data = await res.json();
    if (!res.ok) {
      errEl.textContent = data.error || "Prediction failed.";
      return;
    }
    renderPrediction(data);
  } catch (err) {
    errEl.textContent = "Network error while contacting prediction API.";
  } finally {
    btn.disabled = false;
  }
}

document.getElementById("predict-form").addEventListener("submit", (e) => {
  e.preventDefault();
  submitPrediction();
});

// ---------- Batch Upload ----------
const batchInput = document.getElementById("batch-file");
const dropzone = document.getElementById("dropzone");
const runBatchBtn = document.getElementById("run-batch-btn");
const downloadBatchBtn = document.getElementById("download-batch-btn");
let lastBatchCsv = "";

function setSelectedFile(file) {
  if (!file) return;
  document.getElementById("dropzone-file").textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  runBatchBtn.disabled = false;
  document.getElementById("batch-error").textContent = "";
}

batchInput.addEventListener("change", () => setSelectedFile(batchInput.files[0]));

["dragover", "dragleave", "drop"].forEach((evtName) => {
  dropzone.addEventListener(evtName, (e) => {
    e.preventDefault();
    dropzone.classList.toggle("dragover", evtName === "dragover");
    if (evtName === "drop" && e.dataTransfer.files.length) {
      batchInput.files = e.dataTransfer.files;
      setSelectedFile(e.dataTransfer.files[0]);
    }
  });
});

runBatchBtn.addEventListener("click", async () => {
  const errEl = document.getElementById("batch-error");
  errEl.textContent = "";
  if (!batchInput.files.length) {
    errEl.textContent = "Please choose a CSV file first.";
    return;
  }
  runBatchBtn.disabled = true;
  const fd = new FormData();
  fd.append("file", batchInput.files[0]);

  try {
    const res = await fetch("/api/predict-batch", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) {
      errEl.textContent = data.error || "Batch prediction failed.";
      return;
    }

    lastBatchCsv = data.csv_content;
    downloadBatchBtn.hidden = false;
    document.getElementById("batch-results").hidden = false;

    const s = data.summary;
    document.getElementById("batch-kpis").innerHTML = `
      <div class="kpi-card"><div class="kpi-label">Students Scored</div><div class="kpi-value">${s.total_students}</div></div>
      <div class="kpi-card"><div class="kpi-label">Avg Predicted Score</div><div class="kpi-value">${s.average_predicted_score}</div></div>
      <div class="kpi-card"><div class="kpi-label">Projected Pass Rate</div><div class="kpi-value">${s.pass_rate}%</div></div>
      <div class="kpi-card"><div class="kpi-label">High Risk Count</div><div class="kpi-value" style="color:#dc2626">${s.at_risk_count}</div></div>
    `;

    document.getElementById("batch-preview-note").textContent = data.truncated
      ? "Showing first 200 rows. Download CSV for full results."
      : `Showing all ${data.rows.length} rows.`;

    const displayCols = [
      ...(data.columns.includes("student_id") ? ["student_id"] : []),
      "attendance_rate",
      "study_hours_per_week",
      "previous_gpa",
      "midterm_score",
      "predicted_score",
      "predicted_band",
      "risk_level",
      "pass_status",
    ].filter((c) => data.columns.includes(c));

    const header = `<thead><tr>${displayCols.map((c) => `<th>${escapeHtml(c.replace(/_/g, " "))}</th>`).join("")}</tr></thead>`;
    const body = `<tbody>${data.rows
      .map(
        (row) =>
          `<tr>${displayCols
            .map((c) => {
              const val = row[c];
              if (c === "predicted_band") {
                return `<td><span class="badge ${bandBadgeClass(val)}">${escapeHtml(val)}</span></td>`;
              }
              return `<td>${escapeHtml(val)}</td>`;
            })
            .join("")}</tr>`
      )
      .join("")}</tbody>`;
    document.getElementById("batch-table").innerHTML = header + body;
  } catch (err) {
    errEl.textContent = "Error uploading CSV for batch prediction.";
  } finally {
    runBatchBtn.disabled = false;
  }
});

downloadBatchBtn.addEventListener("click", () => {
  if (!lastBatchCsv) return;
  const blob = new Blob([lastBatchCsv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "student_predictions.csv";
  a.click();
  URL.revokeObjectURL(url);
});

// ---------- Model Insights ----------
const CHART_TITLES = {
  "feature_importance.png": "Top Predictive Factors",
  "actual_vs_predicted.png": "Actual vs. Predicted Scores",
  "confusion_matrix.png": "Classification Confusion Matrix",
  "correlation_heatmap.png": "Factor Correlation Heatmap",
  "score_distribution.png": "Final Score Distribution",
};

async function loadInsights() {
  try {
    const res = await fetch("/api/metrics");
    if (!res.ok) return;
    const m = await res.json();
    insightsLoaded = true;

    document.getElementById("insights-kpis").innerHTML = `
      <div class="kpi-card"><div class="kpi-label">Dataset Size</div><div class="kpi-value">${m.dataset.rows.toLocaleString()}</div><div class="kpi-sub">Mean score: ${m.dataset.mean_score}</div></div>
      <div class="kpi-card"><div class="kpi-label">Best Regressor R²</div><div class="kpi-value">${m.regression.best_r2.toFixed(3)}</div><div class="kpi-sub">${escapeHtml(m.regression.best_model)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Best Classifier F1</div><div class="kpi-value">${(m.classification.best_f1 * 100).toFixed(1)}%</div><div class="kpi-sub">${escapeHtml(m.classification.best_model)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Dataset Pass Rate</div><div class="kpi-value">${m.dataset.pass_rate}%</div><div class="kpi-sub">Score &ge; 50 threshold</div></div>
    `;

    document.getElementById("reg-table").innerHTML = `
      <thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>R²</th><th>CV R²</th></tr></thead>
      <tbody>${m.regression.models
        .map(
          (r) => `<tr class="${r.model === m.regression.best_model ? "best-row" : ""}">
            <td>${escapeHtml(r.model)}${r.model === m.regression.best_model ? ' <span class="badge badge-info">Best</span>' : ""}</td>
            <td>${r.mae.toFixed(2)}</td>
            <td>${r.rmse.toFixed(2)}</td>
            <td>${r.r2.toFixed(4)}</td>
            <td>${r.cv_r2.toFixed(4)}</td>
          </tr>`
        )
        .join("")}</tbody>
    `;

    document.getElementById("clf-table").innerHTML = `
      <thead><tr><th>Model</th><th>Accuracy</th><th>Weighted F1</th><th>CV Acc</th></tr></thead>
      <tbody>${m.classification.models
        .map(
          (c) => `<tr class="${c.model === m.classification.best_model ? "best-row" : ""}">
            <td>${escapeHtml(c.model)}${c.model === m.classification.best_model ? ' <span class="badge badge-info">Best</span>' : ""}</td>
            <td>${(c.accuracy * 100).toFixed(1)}%</td>
            <td>${(c.weighted_f1 * 100).toFixed(1)}%</td>
            <td>${(c.cv_accuracy * 100).toFixed(1)}%</td>
          </tr>`
        )
        .join("")}</tbody>
    `;

    const order = [
      "feature_importance.png",
      "actual_vs_predicted.png",
      "confusion_matrix.png",
      "correlation_heatmap.png",
      "score_distribution.png",
    ];
    const figures = order.filter((f) => (m.figures || []).includes(f));
    document.getElementById("charts-grid").innerHTML = figures
      .map(
        (fname) => `
        <div class="card chart-card">
          <h3>${escapeHtml(CHART_TITLES[fname] || fname)}</h3>
          <img src="/figures/${encodeURIComponent(fname)}" alt="${escapeHtml(CHART_TITLES[fname] || fname)}" loading="lazy" />
        </div>`
      )
      .join("");
  } catch (err) {
    console.error("Failed to load metrics", err);
  }
}

// ---------- Dataset Explorer ----------
let dsPage = 1;
let dsTotalPages = 1;
let searchTimer = null;

async function loadDataset(page = 1) {
  dsPage = page;
  const search = document.getElementById("ds-search").value.trim();
  const band = document.getElementById("ds-band").value;
  const params = new URLSearchParams({ page, page_size: 12, band, search });

  try {
    const res = await fetch(`/api/dataset?${params.toString()}`);
    if (!res.ok) return;
    const data = await res.json();
    datasetLoaded = true;
    dsTotalPages = data.total_pages;

    document.getElementById("dataset-count").textContent = `${data.total.toLocaleString()} matching student records`;
    document.getElementById("ds-page-info").textContent = `Page ${data.page} / ${data.total_pages}`;
    document.getElementById("ds-prev").disabled = data.page <= 1;
    document.getElementById("ds-next").disabled = data.page >= data.total_pages;

    const cols = data.columns;
    const header = `<thead><tr>${cols.map((c) => `<th>${escapeHtml(c.replace(/_/g, " "))}</th>`).join("")}</tr></thead>`;
    const body = `<tbody>${data.rows
      .map(
        (row) =>
          `<tr>${cols
            .map((c) =>
              c === "performance_band"
                ? `<td><span class="badge ${bandBadgeClass(row[c])}">${escapeHtml(row[c])}</span></td>`
                : `<td>${escapeHtml(row[c])}</td>`
            )
            .join("")}</tr>`
      )
      .join("")}</tbody>`;
    document.getElementById("ds-table").innerHTML = header + body;
  } catch (err) {
    console.error("Failed to load dataset", err);
  }
}

document.getElementById("ds-prev").addEventListener("click", () => {
  if (dsPage > 1) loadDataset(dsPage - 1);
});
document.getElementById("ds-next").addEventListener("click", () => {
  if (dsPage < dsTotalPages) loadDataset(dsPage + 1);
});
document.getElementById("ds-band").addEventListener("change", () => loadDataset(1));
document.getElementById("ds-search").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => loadDataset(1), 220);
});

// Init
syncSliderBadges();
submitPrediction();
