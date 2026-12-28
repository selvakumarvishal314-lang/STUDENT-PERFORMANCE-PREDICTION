
"""Single-student and batch prediction utilities + CLI."""

import argparse
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.config import (
    ALL_FEATURES,
    CATEGORICAL_FEATURES,
    CATEGORICAL_OPTIONS,
    FEATURE_RANGES,
    GRADE_MODEL_PATH,
    NUMERIC_FEATURES,
    PASS_THRESHOLD,
    SCORE_MODEL_PATH,
    score_to_band,
)


@lru_cache(maxsize=1)
def load_models():
    """Load trained regression and classification pipelines from disk."""
    if not SCORE_MODEL_PATH.exists() or not GRADE_MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained models not found. Run 'python -m src.train' first."
        )
    return joblib.load(SCORE_MODEL_PATH), joblib.load(GRADE_MODEL_PATH)


def validate_student_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and coerce a single student record dictionary."""
    cleaned: dict[str, Any] = {}

    for col in NUMERIC_FEATURES:
        if col not in payload or payload[col] in (None, ""):
            raise ValueError(f"Missing required numeric field: '{col}'")

        try:
            val = float(payload[col])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Field '{col}' must be a number.") from exc

        low, high = FEATURE_RANGES[col]
        if not (low <= val <= high):
            raise ValueError(
                f"Field '{col}' must be between {low} and {high}."
            )

        cleaned[col] = (
            int(round(val))
            if col in ("absences", "weekly_practice_tests")
            else round(val, 2)
        )

    for col in CATEGORICAL_FEATURES:
        if col not in payload or payload[col] in (None, ""):
            raise ValueError(f"Missing required categorical field: '{col}'")

        val = str(payload[col]).strip()
        allowed = CATEGORICAL_OPTIONS[col]

        if val not in allowed:
            raise ValueError(
                f"Field '{col}' must be one of: {', '.join(allowed)}."
            )

        cleaned[col] = val

    return cleaned


def generate_recommendations(
    student: dict[str, Any],
    predicted_score: float
) -> list[dict[str, str]]:
    """Produce actionable study recommendations tailored to the student's profile."""
    tips: list[dict[str, str]] = []

    if student["attendance_rate"] < 80:
        tips.append({
            "priority": "high",
            "area": "Attendance",
            "advice": (
                f"Attendance is {student['attendance_rate']}%. "
                "Try to maintain consistent class attendance."
            ),
        })

    if student["study_hours_per_week"] < 10:
        tips.append({
            "priority": "high",
            "area": "Study Time",
            "advice": (
                f"Only {student['study_hours_per_week']} hrs/week logged. "
                "Create a consistent weekly study schedule."
            ),
        })

    if student["assignment_completion"] < 80:
        tips.append({
            "priority": "high",
            "area": "Assignments",
            "advice": (
                f"Assignment completion is {student['assignment_completion']}%. "
                "Try to complete pending coursework."
            ),
        })

    if student["midterm_score"] < 65:
        tips.append({
            "priority": "high",
            "area": "Midterm Recovery",
            "advice": (
                f"Midterm score ({student['midterm_score']}) indicates "
                "that some topics may need further revision."
            ),
        })

    if student["sleep_hours"] < 6.5:
        tips.append({
            "priority": "medium",
            "area": "Sleep & Focus",
            "advice": (
                "Maintain a regular sleep routine to support concentration "
                "and learning."
            ),
        })
    elif student["sleep_hours"] > 9.0:
        tips.append({
            "priority": "low",
            "area": "Daily Routine",
            "advice": (
                "Maintain a consistent daily routine with balanced study "
                "and rest."
            ),
        })

    if student["absences"] >= 8:
        tips.append({
            "priority": "medium",
            "area": "Absences",
            "advice": (
                f"{student['absences']} absences recorded. "
                "Review notes and topics missed during those classes."
            ),
        })

    if student["extracurricular_hours"] > 10:
        tips.append({
            "priority": "medium",
            "area": "Time Balance",
            "advice": (
                "Plan your weekly activities so that academic work and "
                "extracurricular activities remain balanced."
            ),
        })

    if student["tutoring"] == "No" and predicted_score < 70:
        tips.append({
            "priority": "medium",
            "area": "Academic Support",
            "advice": (
                "Consider asking a teacher, classmate, or tutor for help "
                "with topics that are difficult."
            ),
        })

    if student["internet_access"] == "No":
        tips.append({
            "priority": "low",
            "area": "Study Resources",
            "advice": (
                "Use textbooks, class notes, and library resources "
                "for additional practice."
            ),
        })

    # New feature recommendations

    if student["class_participation"] == "Low":
        tips.append({
            "priority": "medium",
            "area": "Class Participation",
            "advice": (
                "Try participating in class discussions and asking "
                "questions whenever you need clarification."
            ),
        })

    if student["weekly_practice_tests"] < 3:
        tips.append({
            "priority": "medium",
            "area": "Practice Tests",
            "advice": (
                "Try completing more practice tests each week to identify "
                "topics that need revision."
            ),
        })

    if student["project_completion_rate"] < 70:
        tips.append({
            "priority": "medium",
            "area": "Project Completion",
            "advice": (
                "Work on pending project tasks and divide the project "
                "into smaller achievable milestones."
            ),
        })

    if not tips:
        tips.append({
            "priority": "low",
            "area": "Maintain Momentum",
            "advice": (
                "Your recorded academic habits look consistent. "
                "Continue regular revision and practice."
            ),
        })

    return tips[:5]


def predict_single(payload: dict[str, Any]) -> dict[str, Any]:
    """Predict final score, performance band, probabilities, and tips."""
    cleaned = validate_student_payload(payload)
    score_model, grade_model = load_models()

    row_df = pd.DataFrame([cleaned], columns=ALL_FEATURES)

    predicted_score = float(
        np.clip(score_model.predict(row_df)[0], 0.0, 100.0)
    )
    predicted_score_rounded = round(predicted_score, 1)

    predicted_band = str(grade_model.predict(row_df)[0])

    probabilities: dict[str, float] = {}
    if hasattr(grade_model, "predict_proba"):
        probs = grade_model.predict_proba(row_df)[0]
        probabilities = {
            str(label): round(float(prob) * 100, 1)
            for label, prob in zip(grade_model.classes_, probs)
        }

    score_band = score_to_band(predicted_score_rounded)

    if predicted_score_rounded < 55:
        risk_level = "High Risk"
    elif predicted_score_rounded < 70:
        risk_level = "Moderate"
    else:
        risk_level = "On Track"

    return {
        "input": cleaned,
        "predicted_score": predicted_score_rounded,
        "predicted_band": predicted_band,
        "score_based_band": score_band,
        "pass_status": (
            "Pass"
            if predicted_score_rounded >= PASS_THRESHOLD
            else "Needs Support"
        ),
        "risk_level": risk_level,
        "band_probabilities": probabilities,
        "recommendations": generate_recommendations(
            cleaned, predicted_score_rounded
        ),
    }


def predict_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Append prediction columns to a DataFrame with required features."""
    missing = [col for col in ALL_FEATURES if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing required columns in CSV: {', '.join(missing)}"
        )

    score_model, grade_model = load_models()
    features_df = df[ALL_FEATURES].copy()

    scores = np.clip(score_model.predict(features_df), 0.0, 100.0)
    bands = grade_model.predict(features_df)

    out = df.copy()
    out["predicted_score"] = np.round(scores, 1)
    out["predicted_band"] = bands
    out["pass_status"] = np.where(
        scores >= PASS_THRESHOLD, "Pass", "Needs Support"
    )
    out["risk_level"] = np.where(
        scores < 55,
        "High Risk",
        np.where(scores < 70, "Moderate", "On Track"),
    )

    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Predict student final exam performance."
    )

    parser.add_argument("--csv", type=Path)
    parser.add_argument("--output", type=Path)

    parser.add_argument("--attendance", type=float, default=85.0)
    parser.add_argument("--study-hours", type=float, default=15.0)
    parser.add_argument("--previous-gpa", type=float, default=3.2)
    parser.add_argument("--midterm-score", type=float, default=78.0)
    parser.add_argument("--assignment-rate", type=float, default=90.0)
    parser.add_argument("--sleep-hours", type=float, default=7.5)
    parser.add_argument("--extracurricular-hours", type=float, default=4.0)
    parser.add_argument("--absences", type=int, default=3)

    parser.add_argument("--parental-education", default="Bachelors")
    parser.add_argument("--internet-access", default="Yes")
    parser.add_argument("--tutoring", default="No")
    parser.add_argument("--school-type", default="Public")

    # New feature arguments
    parser.add_argument(
        "--weekly-practice-tests", type=int, default=4
    )
    parser.add_argument(
        "--project-completion-rate", type=float, default=80.0
    )
    parser.add_argument(
        "--class-participation", default="Medium"
    )

    args = parser.parse_args()

    if args.csv:
        df = pd.read_csv(args.csv)
        pred_df = predict_dataframe(df)

        out_path = args.output or args.csv.with_name(
            f"{args.csv.stem}_predictions.csv"
        )
        pred_df.to_csv(out_path, index=False)

        print(
            f"Batch predictions for {len(pred_df)} students "
            f"saved to {out_path}"
        )
        return

    payload = {
        "attendance_rate": args.attendance,
        "study_hours_per_week": args.study_hours,
        "previous_gpa": args.previous_gpa,
        "midterm_score": args.midterm_score,
        "assignment_completion": args.assignment_rate,
        "sleep_hours": args.sleep_hours,
        "extracurricular_hours": args.extracurricular_hours,
        "absences": args.absences,
        "parental_education": args.parental_education,
        "internet_access": args.internet_access,
        "tutoring": args.tutoring,
        "school_type": args.school_type,

        # New features
        "weekly_practice_tests": args.weekly_practice_tests,
        "project_completion_rate": args.project_completion_rate,
        "class_participation": args.class_participation,
    }

    result = predict_single(payload)

    print("\n=== Student Academic Performance Prediction ===")
    print(f"Predicted Final Score : {result['predicted_score']} / 100")
    print(f"Predicted Grade Band  : {result['predicted_band']}")
    print(
        f"Status / Risk Level   : "
        f"{result['pass_status']} ({result['risk_level']})"
    )

    if result["band_probabilities"]:
        print("\nBand Probabilities:")
        for band, pct in result["band_probabilities"].items():
            print(f"  - {band:10s}: {pct:5.1f}%")

    print("\nRecommendations:")
    for tip in result["recommendations"]:
        print(
            f"  [{tip['priority'].upper():6s}] "
            f"{tip['area']}: {tip['advice']}"
        )


if __name__ == "__main__":
    main()
