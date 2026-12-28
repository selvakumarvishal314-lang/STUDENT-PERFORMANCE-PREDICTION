// ======================================================
// AI STUDENT INTELLIGENCE DASHBOARD
// Complete app.js replacement - Part 1
// ======================================================

const GAUGE_CIRCUMFERENCE = 2 * Math.PI * 74;

// ---------- INPUT FORMATS ----------

const SLIDER_FORMATS = {
  attendance_rate: v => `${v}%`,
  study_hours_per_week: v => `${v} hrs`,
  previous_gpa: v => Number(v).toFixed(2),
  midterm_score: v => `${v}`,
  assignment_completion: v => `${v}%`,
  sleep_hours: v => `${v} hrs`,
  extracurricular_hours: v => `${v} hrs`,
  absences: v => `${v}`,
  weekly_practice_tests: v => `${v} tests`,
  project_completion_rate: v => `${v}%`
};

// ---------- PRESET PROFILES ----------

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
    weekly_practice_tests: 8,
    project_completion_rate: 95,
    class_participation: "High",
    parental_education: "Masters",
    internet_access: "Yes",
    tutoring: "Yes",
    school_type: "Private"
  },

  average: {
    attendance_rate: 82,
    study_hours_per_week: 12,
    previous_gpa: 2.85,
    midterm_score: 70,
    assignment_completion: 78,
    sleep_hours: 7,
    extracurricular_hours: 5,
    absences: 6,
    weekly_practice_tests: 4,
    project_completion_rate: 75,
    class_participation: "Medium",
    parental_education: "Bachelors",
    internet_access: "Yes",
    tutoring: "No",
    school_type: "Public"
  },

  risk: {
    attendance_rate: 58,
    study_hours_per_week: 5,
    previous_gpa: 1.9,
    midterm_score: 44,
    assignment_completion: 48,
    sleep_hours: 5,
    extracurricular_hours: 11,
    absences: 15,
    weekly_practice_tests: 1,
    project_completion_rate: 40,
    class_participation: "Low",
    parental_education: "High School",
    internet_access: "No",
    tutoring: "No",
    school_type: "Public"
  }
};

// ---------- PERFORMANCE BAND COLORS ----------

const BAND_COLORS = {
  "At Risk": "#dc2626",
  Average: "#d97706",
  Good: "#2563eb",
  Excellent: "#16a34a"
};

const BAND_ORDER = ["At Risk", "Average", "Good", "Excellent"];

function bandBadgeClass(band) {
  if (band === "Excellent") return "badge-excellent";
  if (band === "Good") return "badge-good";
  if (band === "Average") return "badge-average";
  return "badge-risk";
}

// ---------- HTML ESCAPE ----------

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ---------- THEME SWITCHER ----------

function applyTheme(theme) {
  const safeTheme = theme === "dark" ? "dark" : "light";

  document.documentElement.dataset.theme = safeTheme;

  const icon = document.getElementById("theme-icon");
  const label = document.getElementById("theme-label");
  const button = document.getElementById("theme-toggle");
  const themeName = document.getElementById("current-theme-name");

  if (icon) {
    icon.textContent = safeTheme === "dark" ? "☀️" : "🌙";
  }

  if (label) {
    label.textContent = safeTheme === "dark" ? "Light Mode" : "Dark Mode";
  }

  if (button) {
    button.setAttribute(
      "aria-label",
      safeTheme === "dark" ? "Switch to light mode" : "Switch to dark mode"
    );
  }

  if (themeName) {
    themeName.textContent =
      safeTheme === "dark" ? "Dark Mode" : "Light Mode";
  }
}

function saveTheme(theme) {
  applyTheme(theme);

  try {
    localStorage.setItem("student-dashboard-theme", theme);
  } catch (error) {
    console.warn("Could not save theme preference.");
  }
}

function initializeTheme() {
  let savedTheme = "dark";

  try {
    savedTheme =
      localStorage.getItem("student-dashboard-theme") || "dark";
  } catch (error) {
    console.warn("Theme preference storage is unavailable.");
  }

  applyTheme(savedTheme);

  const toggleButton = document.getElementById("theme-toggle");

  if (toggleButton) {
    toggleButton.addEventListener("click", () => {
      const currentTheme =
        document.documentElement.dataset.theme || "dark";

      saveTheme(currentTheme === "dark" ? "light" : "dark");
    });
  }

  document.getElementById("choose-dark-theme")
    ?.addEventListener("click", () => saveTheme("dark"));

  document.getElementById("choose-light-theme")
    ?.addEventListener("click", () => saveTheme("light"));

  document.getElementById("appearance-theme-btn")
    ?.addEventListener("click", () => {
      const currentTheme =
        document.documentElement.dataset.theme || "dark";

      saveTheme(currentTheme === "dark" ? "light" : "dark");
    });
}

// ---------- DASHBOARD TABS ----------

let insightsLoaded = false;
let datasetLoaded = false;

function openDashboardSection(sectionName) {
  const targetPanel =
    document.getElementById(`tab-${sectionName}`);

  if (!targetPanel) return;

  document.querySelectorAll(".tab-btn").forEach(button => {
    const active = button.dataset.tab === sectionName;

    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", String(active));
  });

  document.querySelectorAll(".tab-panel").forEach(panel => {
    panel.classList.toggle("active", panel === targetPanel);
  });

  if (sectionName === "insights" && !insightsLoaded) {
    loadInsights();
  }

  if (sectionName === "dataset" && !datasetLoaded) {
    loadDataset(1);
  }

  window.scrollTo({
    top: 0,
    behavior: "smooth"
  });
}

document.querySelectorAll(".tab-btn").forEach(button => {
  button.addEventListener("click", () => {
    openDashboardSection(button.dataset.tab);
  });
});

// ---------- PREDICTOR SLIDER BADGES ----------

function syncSliderBadges() {
  Object.keys(SLIDER_FORMATS).forEach(id => {
    const input = document.getElementById(id);
    const badge = document.getElementById(`val-${id}`);

    if (input && badge) {
      badge.textContent = SLIDER_FORMATS[id](input.value);
    }
  });
}

Object.keys(SLIDER_FORMATS).forEach(id => {
  const element = document.getElementById(id);

  if (element) {
    element.addEventListener("input", syncSliderBadges);
  }
});

// ---------- PRESET BUTTONS ----------

document.querySelectorAll(".chip-btn").forEach(button => {
  button.addEventListener("click", () => {
    const preset = PRESETS[button.dataset.preset];

    if (!preset) return;

    Object.entries(preset).forEach(([key, value]) => {
      const element = document.getElementById(key);

      if (element) {
        element.value = value;
      }
    });

    syncSliderBadges();
    submitPrediction();
  });
});

// ---------- COLLECT PREDICTION INPUTS ----------

function collectPayload() {
  const form = document.getElementById("predict-form");

  if (!form) {
    throw new Error("Prediction form was not found.");
  }

  const formData = new FormData(form);
  const payload = {};

  for (const [key, value] of formData.entries()) {
    payload[key] =
      key in SLIDER_FORMATS ? Number(value) : value;
  }

  return payload;
}

// ---------- DISPLAY PREDICTION ----------

function renderPrediction(data) {
  const score = Number(data.predicted_score);

  document.getElementById("pred-score").textContent =
    score.toFixed(1);

  const gauge = document.getElementById("gauge-fill");

  const offset = GAUGE_CIRCUMFERENCE *
    (1 - Math.max(0, Math.min(100, score)) / 100);

  gauge.style.strokeDasharray = GAUGE_CIRCUMFERENCE;
  gauge.style.strokeDashoffset = offset;
  gauge.style.stroke =
    BAND_COLORS[data.score_based_band] || "#2563eb";

  const bandElement = document.getElementById("pred-band");

  bandElement.textContent = `Band: ${data.predicted_band}`;
  bandElement.className =
    `badge ${bandBadgeClass(data.predicted_band)}`;

  const riskElement = document.getElementById("pred-risk");

  riskElement.textContent = data.risk_level;
  riskElement.className =
    `badge ${data.risk_level === "High Risk"
      ? "badge-danger"
      : data.risk_level === "Moderate"
        ? "badge-warn"
        : "badge-success"
    }`;

  const passElement = document.getElementById("pred-pass");

  passElement.textContent = data.pass_status;
  passElement.className =
    `badge ${data.pass_status === "Pass"
      ? "badge-info"
      : "badge-danger"
    }`;

  const probabilityContainer =
    document.getElementById("prob-bars");

  const probabilities = data.band_probabilities || {};

  probabilityContainer.innerHTML =
    BAND_ORDER.filter(band => band in probabilities)
      .map(band => `
        <div class="prob-item">
          <span>${escapeHtml(band)}</span>

          <div class="prob-track">
            <div class="prob-fill"
              style="width:${probabilities[band]}%;
              background:${BAND_COLORS[band]}">
            </div>
          </div>

          <span class="prob-pct">
            ${Number(probabilities[band]).toFixed(1)}%
          </span>
        </div>
      `).join("");

  const recommendationList =
    document.getElementById("rec-list");

  recommendationList.innerHTML =
    (data.recommendations || [])
      .map(tip => `
        <li class="rec-item priority-${escapeHtml(tip.priority)}">
          <div class="rec-area">
            ${escapeHtml(tip.area)}
          </div>
          <div>${escapeHtml(tip.advice)}</div>
        </li>
      `).join("");
}

// ---------- SUBMIT PREDICTION ----------

async function submitPrediction() {
  const errorElement =
    document.getElementById("predict-error");

  const button =
    document.getElementById("predict-btn");

  errorElement.textContent = "";
  button.disabled = true;

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(collectPayload())
    });

    const data = await response.json();

    if (!response.ok) {
      errorElement.textContent =
        data.error || "Prediction failed.";

      return;
    }

    renderPrediction(data);

  } catch (error) {
    console.error("Prediction error:", error);

    errorElement.textContent =
      error.message || "Network error while contacting prediction API.";

  } finally {
    button.disabled = false;
  }
}

document.getElementById("predict-form")
  ?.addEventListener("submit", event => {
    event.preventDefault();
    submitPrediction();
  });

// ---------- BATCH UPLOAD ELEMENTS ----------

const batchInput = document.getElementById("batch-file");
const dropzone = document.getElementById("dropzone");
const runBatchBtn = document.getElementById("run-batch-btn");
const downloadBatchBtn =
  document.getElementById("download-batch-btn");

let lastBatchCsv = "";

function setSelectedFile(file) {
  if (!file) return;

  document.getElementById("dropzone-file").textContent =
    `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;

  runBatchBtn.disabled = false;

  document.getElementById("batch-error").textContent = "";
}

if (batchInput) {
  batchInput.addEventListener("change", () => {
    setSelectedFile(batchInput.files[0]);
  });
}

if (dropzone) {
  ["dragover", "dragleave", "drop"].forEach(eventName => {
    dropzone.addEventListener(eventName, event => {
      event.preventDefault();

      dropzone.classList.toggle(
        "dragover",
        eventName === "dragover"
      );

      if (
        eventName === "drop" &&
        event.dataTransfer.files.length
      ) {
        batchInput.files = event.dataTransfer.files;
        setSelectedFile(event.dataTransfer.files[0]);
      }
    });
  });
}
// ---------- RUN BATCH PREDICTION ----------

if (runBatchBtn) {
  runBatchBtn.addEventListener("click", async () => {
    const errorElement =
      document.getElementById("batch-error");

    errorElement.textContent = "";

    if (!batchInput.files.length) {
      errorElement.textContent =
        "Please choose a CSV file first.";
      return;
    }

    runBatchBtn.disabled = true;

    const formData = new FormData();
    formData.append("file", batchInput.files[0]);

    try {
      const response = await fetch("/api/predict-batch", {
        method: "POST",
        body: formData
      });

      const data = await response.json();

      if (!response.ok) {
        errorElement.textContent =
          data.error || "Batch prediction failed.";
        return;
      }

      lastBatchCsv = data.csv_content;

      downloadBatchBtn.hidden = false;

      document.getElementById("batch-results").hidden = false;

      const summary = data.summary;

      document.getElementById("batch-kpis").innerHTML = `
        <div class="kpi-card">
          <div class="kpi-label">Students Scored</div>
          <div class="kpi-value">${summary.total_students}</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">Avg Predicted Score</div>
          <div class="kpi-value">${summary.average_predicted_score}</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">Projected Pass Rate</div>
          <div class="kpi-value">${summary.pass_rate}%</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">High Risk Count</div>
          <div class="kpi-value" style="color:#dc2626">
            ${summary.at_risk_count}
          </div>
        </div>
      `;

      document.getElementById("batch-preview-note").textContent =
        data.truncated
          ? "Showing first 200 rows. Download CSV for full results."
          : `Showing all ${data.rows.length} rows.`;

      const displayColumns = [
        ...(data.columns.includes("student_id")
          ? ["student_id"]
          : []),

        "attendance_rate",
        "study_hours_per_week",
        "previous_gpa",
        "midterm_score",
        "class_participation",
        "weekly_practice_tests",
        "project_completion_rate",
        "predicted_score",
        "predicted_band",
        "risk_level",
        "pass_status"
      ].filter(column => data.columns.includes(column));

      const header = `
        <thead>
          <tr>
            ${displayColumns.map(column => `
              <th>${escapeHtml(column.replace(/_/g, " "))}</th>
            `).join("")}
          </tr>
        </thead>
      `;

      const body = `
        <tbody>
          ${data.rows.map(row => `
            <tr>
              ${displayColumns.map(column => {
        const value = row[column];

        if (column === "predicted_band") {
          return `
                    <td>
                      <span class="badge ${bandBadgeClass(value)}">
                        ${escapeHtml(value)}
                      </span>
                    </td>
                  `;
        }

        return `<td>${escapeHtml(value)}</td>`;
      }).join("")}
            </tr>
          `).join("")}
        </tbody>
      `;

      document.getElementById("batch-table").innerHTML =
        header + body;

    } catch (error) {
      console.error("Batch prediction error:", error);

      errorElement.textContent =
        "Error uploading CSV for batch prediction.";

    } finally {
      runBatchBtn.disabled = false;
    }
  });
}

// ---------- BATCH CSV DOWNLOAD ----------

if (downloadBatchBtn) {
  downloadBatchBtn.addEventListener("click", () => {
    if (!lastBatchCsv) return;

    const blob = new Blob(
      [lastBatchCsv],
      { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "student_predictions.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);
  });
}

// ---------- MODEL INSIGHTS ----------

const CHART_TITLES = {
  "feature_importance.png": "Top Predictive Factors",
  "actual_vs_predicted.png": "Actual vs. Predicted Scores",
  "confusion_matrix.png": "Classification Confusion Matrix",
  "correlation_heatmap.png": "Factor Correlation Heatmap",
  "score_distribution.png": "Final Score Distribution"
};

async function loadInsights() {
  try {
    const response = await fetch("/api/metrics");

    if (!response.ok) {
      throw new Error("Unable to load model metrics.");
    }

    const metrics = await response.json();

    insightsLoaded = true;

    document.getElementById("insights-kpis").innerHTML = `
      <div class="kpi-card">
        <div class="kpi-label">Dataset Size</div>
        <div class="kpi-value">
          ${metrics.dataset.rows.toLocaleString()}
        </div>
        <div class="kpi-sub">
          Mean score: ${metrics.dataset.mean_score}
        </div>
      </div>

      <div class="kpi-card">
        <div class="kpi-label">Best Regressor R²</div>
        <div class="kpi-value">
          ${metrics.regression.best_r2.toFixed(3)}
        </div>
        <div class="kpi-sub">
          ${escapeHtml(metrics.regression.best_model)}
        </div>
      </div>

      <div class="kpi-card">
        <div class="kpi-label">Best Classifier F1</div>
        <div class="kpi-value">
          ${(metrics.classification.best_f1 * 100).toFixed(1)}%
        </div>
        <div class="kpi-sub">
          ${escapeHtml(metrics.classification.best_model)}
        </div>
      </div>

      <div class="kpi-card">
        <div class="kpi-label">Dataset Pass Rate</div>
        <div class="kpi-value">
          ${metrics.dataset.pass_rate}%
        </div>
        <div class="kpi-sub">Score ≥ 50 threshold</div>
      </div>
    `;

    // Regression model comparison

    document.getElementById("reg-table").innerHTML = `
      <thead>
        <tr>
          <th>Model</th>
          <th>MAE</th>
          <th>RMSE</th>
          <th>R²</th>
          <th>CV R²</th>
        </tr>
      </thead>

      <tbody>
        ${metrics.regression.models.map(model => `
          <tr class="${model.model === metrics.regression.best_model
        ? "best-row"
        : ""
      }">
            <td>
              ${escapeHtml(model.model)}
              ${model.model === metrics.regression.best_model
        ? ' <span class="badge badge-info">Best</span>'
        : ""
      }
            </td>

            <td>${model.mae.toFixed(2)}</td>
            <td>${model.rmse.toFixed(2)}</td>
            <td>${model.r2.toFixed(4)}</td>
            <td>${model.cv_r2.toFixed(4)}</td>
          </tr>
        `).join("")}
      </tbody>
    `;

    // Classification model comparison
    // Training metrics use weighted_f1.

    document.getElementById("clf-table").innerHTML = `
      <thead>
        <tr>
          <th>Model</th>
          <th>Accuracy</th>
          <th>F1</th>
          <th>CV Accuracy</th>
        </tr>
      </thead>

      <tbody>
        ${metrics.classification.models.map(model => `
          <tr class="${model.model === metrics.classification.best_model
        ? "best-row"
        : ""
      }">
            <td>
              ${escapeHtml(model.model)}
              ${model.model === metrics.classification.best_model
        ? ' <span class="badge badge-info">Best</span>'
        : ""
      }
            </td>

            <td>${(model.accuracy * 100).toFixed(1)}%</td>

            <td>
              ${(model.weighted_f1 * 100).toFixed(3)}%
            </td>

            <td>${(model.cv_accuracy * 100).toFixed(1)}%</td>
          </tr>
        `).join("")}
      </tbody>
    `;

    // Model charts

    const chartContainer =
      document.getElementById("charts-grid");

    if (chartContainer) {
      chartContainer.innerHTML =
        (metrics.figures || []).map(file => `
          <div class="chart-card">
            <h3>
              ${escapeHtml(CHART_TITLES[file] || file)}
            </h3>

            <img
              src="/figures/${encodeURIComponent(file)}"
              alt="${escapeHtml(CHART_TITLES[file] || file)}"
              loading="lazy"
            >
          </div>
        `).join("");
    }

  } catch (error) {
    console.error("Could not load model insights:", error);
  }
}

// ---------- DATASET EXPLORER ----------

let dsPage = 1;
let dsTotalPages = 1;
let searchTimer = null;

async function loadDataset(page = 1) {
  dsPage = page;

  const search =
    document.getElementById("ds-search").value.trim();

  const band =
    document.getElementById("ds-band").value;

  const params = new URLSearchParams({
    page,
    page_size: 12,
    band,
    search
  });

  try {
    const response = await fetch(
      `/api/dataset?${params.toString()}`
    );

    if (!response.ok) {
      throw new Error("Dataset loading failed.");
    }

    const data = await response.json();

    datasetLoaded = true;
    dsTotalPages = data.total_pages;

    document.getElementById("dataset-count").textContent =
      `${data.total.toLocaleString()} matching student records`;

    document.getElementById("ds-page-info").textContent =
      `Page ${data.page} / ${data.total_pages}`;

    document.getElementById("ds-prev").disabled =
      data.page <= 1;

    document.getElementById("ds-next").disabled =
      data.page >= data.total_pages;

    const columns = data.columns;

    const header = `
      <thead>
        <tr>
          ${columns.map(column => `
            <th>${escapeHtml(column.replace(/_/g, " "))}</th>
          `).join("")}
        </tr>
      </thead>
    `;

    const body = `
      <tbody>
        ${data.rows.map(row => `
          <tr>
            ${columns.map(column => {
      if (column === "performance_band") {
        return `
                  <td>
                    <span class="badge ${bandBadgeClass(row[column])}">
                      ${escapeHtml(row[column])}
                    </span>
                  </td>
                `;
      }

      return `<td>${escapeHtml(row[column])}</td>`;
    }).join("")}
          </tr>
        `).join("")}
      </tbody>
    `;

    document.getElementById("ds-table").innerHTML =
      header + body;

  } catch (error) {
    console.error("Failed to load dataset:", error);
  }
}

document.getElementById("ds-prev")
  ?.addEventListener("click", () => {
    if (dsPage > 1) {
      loadDataset(dsPage - 1);
    }
  });

document.getElementById("ds-next")
  ?.addEventListener("click", () => {
    if (dsPage < dsTotalPages) {
      loadDataset(dsPage + 1);
    }
  });

document.getElementById("ds-band")
  ?.addEventListener("change", () => {
    loadDataset(1);
  });

document.getElementById("ds-search")
  ?.addEventListener("input", () => {
    clearTimeout(searchTimer);

    searchTimer = setTimeout(() => {
      loadDataset(1);
    }, 220);
  });
// ---------- PROFILE AND ACCOUNT ----------

const PROFILE_STORAGE_KEY = "aisi-user-profile";

const DEFAULT_PROFILE = {
  name: "Student",
  email: "",
  avatar: ""
};

function readProfile() {
  try {
    const saved = localStorage.getItem(PROFILE_STORAGE_KEY);

    return saved
      ? { ...DEFAULT_PROFILE, ...JSON.parse(saved) }
      : { ...DEFAULT_PROFILE };

  } catch (error) {
    return { ...DEFAULT_PROFILE };
  }
}

function writeProfile(profile) {
  try {
    localStorage.setItem(
      PROFILE_STORAGE_KEY,
      JSON.stringify(profile)
    );

  } catch (error) {
    console.warn("Could not save profile preferences.");
  }
}

function closeAccountMenu() {
  document.getElementById("account-menu")
    ?.removeAttribute("open");
}

function renderProfile(profile) {
  const nameInput =
    document.getElementById("profile-name");

  const emailInput =
    document.getElementById("profile-email");

  const name =
    nameInput?.value || profile.name || "Student";

  const email =
    emailInput?.value || profile.email || "";

  const headerName =
    document.getElementById("header-account-name");

  const dropdownName =
    document.getElementById("dropdown-name");

  const dropdownEmail =
    document.getElementById("dropdown-email");

  if (headerName) headerName.textContent = name;
  if (dropdownName) dropdownName.textContent = name;
  if (dropdownEmail) dropdownEmail.textContent = email;

  const headerAvatar =
    document.getElementById("header-avatar");

  const dropdownAvatar =
    document.getElementById("dropdown-avatar");

  const preview =
    document.getElementById("profile-photo-preview");

  const settingsAvatar =
    document.getElementById("settings-avatar");

  const avatar = profile.avatar || "👤";

  [headerAvatar, dropdownAvatar, preview, settingsAvatar]
    .forEach(element => {
      if (!element) return;

      if (avatar.startsWith("data:image/")) {
        element.innerHTML =
          `<img src="${avatar}" alt="Profile photo">`;
      } else {
        element.textContent = avatar;
      }
    });
}

function initializeProfile() {
  const profile = readProfile();

  const profileName =
    document.getElementById("profile-name");

  const profileEmail =
    document.getElementById("profile-email");

  if (profileName) profileName.readOnly = true;
  if (profileEmail) profileEmail.readOnly = true;

  renderProfile(profile);

  // Open profile

  document.getElementById("open-profile")
    ?.addEventListener("click", () => {
      closeAccountMenu();
      openDashboardSection("profile");
    });

  // Open account settings

  document.getElementById("open-settings")
    ?.addEventListener("click", () => {
      closeAccountMenu();
      openDashboardSection("settings");
    });

  // Open appearance settings

  document.getElementById("open-appearance")
    ?.addEventListener("click", () => {
      closeAccountMenu();
      openDashboardSection("appearance");
    });

  // Settings page shortcuts

  document.getElementById("settings-profile-btn")
    ?.addEventListener("click", () => {
      openDashboardSection("profile");
    });

  document.getElementById("settings-profile-shortcut")
    ?.addEventListener("click", () => {
      openDashboardSection("profile");
    });

  document.getElementById("settings-appearance-btn")
    ?.addEventListener("click", () => {
      openDashboardSection("appearance");
    });

  // Profile form

  const profileForm =
    document.getElementById("profile-form");

  if (profileForm) {
    profileForm.addEventListener("submit", event => {
      event.preventDefault();

      const message =
        document.getElementById("profile-message");

      if (message) {
        message.textContent =
          "Your account details are managed by your login account.";
      }
    });
  }

  // Profile photo upload

  const photoInput =
    document.getElementById("profile-photo-input");

  if (photoInput) {
    photoInput.addEventListener("change", event => {
      const file = event.target.files[0];

      if (!file) return;

      if (!file.type.startsWith("image/")) {
        alert("Please choose an image file.");
        return;
      }

      if (file.size > 2 * 1024 * 1024) {
        alert("Please choose an image smaller than 2 MB.");
        return;
      }

      const reader = new FileReader();

      reader.onload = () => {
        profile.avatar = reader.result;

        writeProfile(profile);
        renderProfile(profile);
      };

      reader.readAsDataURL(file);
    });
  }

  // Reset profile photo

  document.getElementById("reset-profile-photo")
    ?.addEventListener("click", () => {
      profile.avatar = "";

      writeProfile(profile);
      renderProfile(profile);

      if (photoInput) {
        photoInput.value = "";
      }
    });
}

// ---------- STUDENT RECORDS CSV DOWNLOAD ----------

function csvEscape(value) {
  const text = String(value ?? "");

  return `"${text.replace(/"/g, '""')}"`;
}

async function downloadStudentRecords() {
  const downloadButton =
    document.getElementById("download-dataset-btn");

  if (downloadButton) {
    downloadButton.disabled = true;
    downloadButton.textContent = "Preparing CSV...";
  }

  try {
    const search =
      document.getElementById("ds-search")?.value.trim() || "";

    const band =
      document.getElementById("ds-band")?.value || "";

    const firstParams = new URLSearchParams({
      page: 1,
      page_size: 12,
      band,
      search
    });

    const firstResponse = await fetch(
      `/api/dataset?${firstParams}`
    );

    if (!firstResponse.ok) {
      throw new Error("Unable to fetch student records.");
    }

    const firstData = await firstResponse.json();

    const columns = firstData.columns || [];

    let allRows = [...(firstData.rows || [])];

    const totalPages =
      Number(firstData.total_pages || 1);

    for (let page = 2; page <= totalPages; page++) {
      const params = new URLSearchParams({
        page,
        page_size: 12,
        band,
        search
      });

      const response = await fetch(
        `/api/dataset?${params}`
      );

      if (!response.ok) {
        throw new Error(`Unable to fetch page ${page}.`);
      }

      const data = await response.json();

      allRows = allRows.concat(data.rows || []);
    }

    const csvLines = [
      columns.map(csvEscape).join(","),

      ...allRows.map(row =>
        columns
          .map(column => csvEscape(row[column]))
          .join(",")
      )
    ];

    const blob = new Blob(
      ["\uFEFF" + csvLines.join("\r\n")],
      { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "student_records.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);

  } catch (error) {
    console.error("Student records download failed:", error);

    alert(
      "Unable to download student records. Please try again."
    );

  } finally {
    if (downloadButton) {
      downloadButton.disabled = false;
      downloadButton.textContent = "Download Records CSV";
    }
  }
}

document.getElementById("download-dataset-btn")
  ?.addEventListener("click", downloadStudentRecords);

// ---------- WHAT-IF SIMULATOR ----------

function initializeWhatIfSimulator() {
  const attendance =
    document.getElementById("sim-attendance");

  const study =
    document.getElementById("sim-study");

  const midterm =
    document.getElementById("sim-midterm");

  const runButton =
    document.getElementById("run-simulator");

  const resultBox =
    document.getElementById("simulator-result");

  const errorElement =
    document.getElementById("simulator-error");

  if (
    !attendance ||
    !study ||
    !midterm ||
    !runButton ||
    !resultBox ||
    !errorElement
  ) {
    return;
  }

  function updateSimulatorLabels() {
    document.getElementById("sim-attendance-value").textContent =
      `${attendance.value}%`;

    document.getElementById("sim-study-value").textContent =
      `${study.value} hrs`;

    document.getElementById("sim-midterm-value").textContent =
      midterm.value;
  }

  [attendance, study, midterm].forEach(input => {
    input.addEventListener(
      "input",
      updateSimulatorLabels
    );
  });

  runButton.addEventListener("click", async () => {
    errorElement.textContent = "";
    resultBox.hidden = true;

    runButton.disabled = true;
    runButton.textContent = "Comparing...";

    try {
      const currentPayload = collectPayload();

      const scenarioPayload = {
        ...currentPayload,

        attendance_rate: Number(attendance.value),
        study_hours_per_week: Number(study.value),
        midterm_score: Number(midterm.value)
      };

      const [currentResponse, scenarioResponse] =
        await Promise.all([
          fetch("/api/predict", {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(currentPayload)
          }),

          fetch("/api/predict", {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(scenarioPayload)
          })
        ]);

      const [currentData, scenarioData] =
        await Promise.all([
          currentResponse.json(),
          scenarioResponse.json()
        ]);

      if (!currentResponse.ok) {
        throw new Error(
          currentData.error ||
          "Could not get the current prediction."
        );
      }

      if (!scenarioResponse.ok) {
        throw new Error(
          scenarioData.error ||
          "Could not get the scenario prediction."
        );
      }

      const currentScore =
        Number(currentData.predicted_score);

      const newScore =
        Number(scenarioData.predicted_score);

      if (
        !Number.isFinite(currentScore) ||
        !Number.isFinite(newScore)
      ) {
        throw new Error(
          "The prediction API returned an invalid score."
        );
      }

      const difference = newScore - currentScore;

      const sign = difference > 0 ? "+" : "";

      document.getElementById("sim-current-score").textContent =
        currentScore.toFixed(1);

      document.getElementById("sim-new-score").textContent =
        newScore.toFixed(1);

      document.getElementById("sim-difference").textContent =
        `${sign}${difference.toFixed(1)}`;

      const message =
        document.getElementById("simulator-message");

      if (difference > 0.05) {
        message.textContent =
          "The model estimates a higher score for these adjusted indicators.";

      } else if (difference < -0.05) {
        message.textContent =
          "The model estimates a lower score for these adjusted indicators.";

      } else {
        message.textContent =
          "The model estimates almost no change for these adjusted indicators.";
      }

      resultBox.hidden = false;

    } catch (error) {
      errorElement.textContent =
        error.message ||
        "Unable to compare predictions. Please try again.";

    } finally {
      runButton.disabled = false;
      runButton.textContent = "Compare Prediction";
    }
  });

  updateSimulatorLabels();
}

// ---------- INITIALIZE APPLICATION ----------

initializeTheme();
syncSliderBadges();
initializeProfile();
initializeWhatIfSimulator();
