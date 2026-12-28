"""Shared configuration, feature schema, and file paths."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_PATH = DATA_DIR / "students.csv"

MODELS_DIR = BASE_DIR / "models"
SCORE_MODEL_PATH = MODELS_DIR / "score_model.joblib"
GRADE_MODEL_PATH = MODELS_DIR / "grade_model.joblib"
METRICS_PATH = MODELS_DIR / "metrics.json"

REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

NUMERIC_FEATURES = [
    "attendance_rate",
    "study_hours_per_week",
    "previous_gpa",
    "midterm_score",
    "assignment_completion",
    "sleep_hours",
    "extracurricular_hours",
    "absences",
    "weekly_practice_tests",
    "project_completion_rate",
]

CATEGORICAL_FEATURES = [
    "parental_education",
    "internet_access",
    "tutoring",
    "school_type",
    "class_participation",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

REGRESSION_TARGET = "final_score"
CLASSIFICATION_TARGET = "performance_band"

CATEGORICAL_OPTIONS = {
    "parental_education": ["High School", "Bachelors", "Masters", "PhD"],
    "internet_access": ["Yes", "No"],
    "tutoring": ["Yes", "No"],
    "school_type": ["Public", "Private"],
    "class_participation": ["Low", "Medium", "High"],
}

FEATURE_RANGES = {
    "attendance_rate": (0.0, 100.0),
    "study_hours_per_week": (0.0, 60.0),
    "previous_gpa": (0.0, 4.0),
    "midterm_score": (0.0, 100.0),
    "assignment_completion": (0.0, 100.0),
    "sleep_hours": (2.0, 14.0),
    "extracurricular_hours": (0.0, 30.0),
    "absences": (0.0, 60.0),
    "weekly_practice_tests": (0.0, 10.0),
    "project_completion_rate": (0.0, 100.0),
}

BAND_ORDER = ["At Risk", "Average", "Good", "Excellent"]
PASS_THRESHOLD = 50.0


def score_to_band(score: float) -> str:
    """Convert a numeric final score (0-100) into a performance band."""
    if score < 55:
        return "At Risk"
    if score < 70:
        return "Average"
    if score < 85:
        return "Good"
    return "Excellent"
