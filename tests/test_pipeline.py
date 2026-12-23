"""Unit and integration tests for dataset generation, ML predictions, and Flask API."""

import io

import pandas as pd
import pytest

from app import app
from src.config import ALL_FEATURES, BAND_ORDER
from src.generate_dataset import generate_students
from src.predict import predict_dataframe, predict_single, validate_student_payload


SAMPLE_STRONG = {
    "attendance_rate": 95,
    "study_hours_per_week": 21,
    "previous_gpa": 3.8,
    "midterm_score": 90,
    "assignment_completion": 96,
    "sleep_hours": 7.5,
    "extracurricular_hours": 4,
    "absences": 1,
    "parental_education": "Masters",
    "internet_access": "Yes",
    "tutoring": "Yes",
    "school_type": "Private",
}

SAMPLE_WEAK = {
    "attendance_rate": 55,
    "study_hours_per_week": 4,
    "previous_gpa": 1.8,
    "midterm_score": 42,
    "assignment_completion": 45,
    "sleep_hours": 5.0,
    "extracurricular_hours": 11,
    "absences": 16,
    "parental_education": "High School",
    "internet_access": "No",
    "tutoring": "No",
    "school_type": "Public",
}


def test_generate_students_schema_and_ranges():
    df = generate_students(n_samples=150, seed=7)
    assert len(df) == 150
    for col in ALL_FEATURES + ["student_id", "final_score", "performance_band"]:
        assert col in df.columns
    assert df["final_score"].between(0, 100).all()
    assert set(df["performance_band"]).issubset(set(BAND_ORDER))
    assert not df.isna().any().any()


def test_validate_student_payload_rejects_bad_input():
    bad = dict(SAMPLE_STRONG, attendance_rate=150)
    with pytest.raises(ValueError, match="attendance_rate"):
        validate_student_payload(bad)

    bad_cat = dict(SAMPLE_STRONG, parental_education="Doctorate")
    with pytest.raises(ValueError, match="parental_education"):
        validate_student_payload(bad_cat)


def test_predict_single_ordering_and_shape():
    strong = predict_single(SAMPLE_STRONG)
    weak = predict_single(SAMPLE_WEAK)

    assert 0 <= strong["predicted_score"] <= 100
    assert 0 <= weak["predicted_score"] <= 100
    assert strong["predicted_score"] > weak["predicted_score"] + 20
    assert strong["predicted_band"] in BAND_ORDER
    assert weak["predicted_band"] in BAND_ORDER
    assert len(strong["recommendations"]) >= 1
    assert len(weak["recommendations"]) >= 1


def test_predict_dataframe_appends_columns():
    df = pd.DataFrame([SAMPLE_STRONG, SAMPLE_WEAK])
    out = predict_dataframe(df)
    for col in ("predicted_score", "predicted_band", "pass_status", "risk_level"):
        assert col in out.columns
    assert len(out) == 2


def test_flask_api_endpoints():
    client = app.test_client()

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["models_ready"] is True

    page = client.get("/")
    assert page.status_code == 200

    pred = client.post("/api/predict", json=SAMPLE_STRONG)
    assert pred.status_code == 200
    data = pred.get_json()
    assert data["predicted_score"] > 70

    bad = client.post("/api/predict", json={"attendance_rate": -5})
    assert bad.status_code == 400

    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    assert "regression" in metrics.get_json()

    ds = client.get("/api/dataset?page=1&page_size=5")
    assert ds.status_code == 200
    assert len(ds.get_json()["rows"]) == 5

    csv_buf = io.BytesIO(pd.DataFrame([SAMPLE_STRONG, SAMPLE_WEAK]).to_csv(index=False).encode("utf-8"))
    batch = client.post(
        "/api/predict-batch",
        data={"file": (csv_buf, "test.csv")},
        content_type="multipart/form-data",
    )
    assert batch.status_code == 200
    assert batch.get_json()["summary"]["total_students"] == 2
