"""Generate a reproducible synthetic student academic performance dataset."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_PATH, score_to_band


def generate_students(n_samples: int = 1200, seed: int = 42) -> pd.DataFrame:
    """Create a realistic synthetic dataset of student records.

    Correlations reflect common educational research findings:
    prior GPA, midterm score, attendance, assignment completion, and
    structured study time drive final exam outcomes, with realistic
    diminishing returns, sleep optimality around 7.5 hours, and noise.
    """
    rng = np.random.default_rng(seed)

    student_ids = [f"STU{1001 + i:04d}" for i in range(n_samples)]

    # Latent academic preparedness factor creates realistic feature correlations
    ability = rng.normal(loc=0.0, scale=1.0, size=n_samples)

    previous_gpa = np.clip(2.85 + 0.55 * ability + rng.normal(0, 0.35, n_samples), 1.0, 4.0)
    attendance_rate = np.clip(82 + 8.5 * ability + rng.normal(0, 9.0, n_samples), 45, 100)
    study_hours_per_week = np.clip(13 + 4.5 * ability + rng.normal(0, 4.5, n_samples), 1, 35)
    assignment_completion = np.clip(78 + 10.5 * ability + rng.normal(0, 10.0, n_samples), 30, 100)
    sleep_hours = np.clip(rng.normal(7.1, 1.15, n_samples), 4.0, 10.0)
    extracurricular_hours = np.clip(rng.normal(5.2, 3.1, n_samples), 0.0, 15.0)
    absences = np.clip(
        np.round((100 - attendance_rate) * 0.38 + rng.normal(0, 1.8, n_samples)),
        0,
        25,
    ).astype(int)

    parental_education = rng.choice(
        ["High School", "Bachelors", "Masters", "PhD"],
        size=n_samples,
        p=[0.30, 0.38, 0.22, 0.10],
    )
    internet_access = rng.choice(["Yes", "No"], size=n_samples, p=[0.84, 0.16])
    tutoring = rng.choice(["Yes", "No"], size=n_samples, p=[0.34, 0.66])
    school_type = rng.choice(["Public", "Private"], size=n_samples, p=[0.72, 0.28])

    edu_bonus = pd.Series(parental_education).map(
        {"High School": 0.0, "Bachelors": 2.0, "Masters": 3.5, "PhD": 4.8}
    ).to_numpy()
    internet_bonus = np.where(internet_access == "Yes", 2.8, -1.5)
    tutoring_bonus = np.where(tutoring == "Yes", 3.2, 0.0)
    school_bonus = np.where(school_type == "Private", 1.8, 0.0)

    # Optimal sleep is around 7.5 hours; significant deviation lowers focus
    sleep_effect = -1.6 * np.abs(sleep_hours - 7.5)
    # Moderate extracurriculars help, excessive hours slightly reduce exam prep
    extra_effect = np.where(extracurricular_hours <= 6, 0.35 * extracurricular_hours, 2.1 - 0.55 * (extracurricular_hours - 6))
    # Diminishing returns on study hours
    study_effect = 4.2 * np.sqrt(study_hours_per_week)

    midterm_raw = (
        6.0
        + 9.8 * previous_gpa
        + 0.19 * attendance_rate
        + 0.17 * assignment_completion
        + 0.65 * study_effect
        + edu_bonus * 0.6
        + internet_bonus * 0.5
        + tutoring_bonus * 0.5
        + school_bonus * 0.5
        + rng.normal(0, 7.2, n_samples)
    )
    midterm_score = np.clip(midterm_raw, 20, 100)

    # Final score combines midterm mastery, habits, context, and stochastic variance
    final_raw = (
        -12.5
        + 0.44 * midterm_score
        + 5.4 * previous_gpa
        + 0.16 * attendance_rate
        + 0.15 * assignment_completion
        + 0.72 * study_effect
        - 0.38 * absences
        + sleep_effect
        + extra_effect
        + edu_bonus * 0.55
        + internet_bonus * 0.65
        + tutoring_bonus * 0.85
        + school_bonus * 0.5
        + rng.normal(0, 5.2, n_samples)
    )
    final_score = np.clip(final_raw, 18, 100)

    df = pd.DataFrame(
        {
            "student_id": student_ids,
            "attendance_rate": np.round(attendance_rate, 1),
            "study_hours_per_week": np.round(study_hours_per_week, 1),
            "previous_gpa": np.round(previous_gpa, 2),
            "midterm_score": np.round(midterm_score, 1),
            "assignment_completion": np.round(assignment_completion, 1),
            "sleep_hours": np.round(sleep_hours, 1),
            "extracurricular_hours": np.round(extracurricular_hours, 1),
            "absences": absences,
            "parental_education": parental_education,
            "internet_access": internet_access,
            "tutoring": tutoring,
            "school_type": school_type,
            "final_score": np.round(final_score, 1),
        }
    )
    df["performance_band"] = df["final_score"].apply(score_to_band)
    return df


def save_dataset(output_path: Path = DATA_PATH, n_samples: int = 1200, seed: int = 42) -> Path:
    """Generate and persist the dataset CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_students(n_samples=n_samples, seed=seed)
    df.to_csv(output_path, index=False)
    print(f"Saved {len(df)} student records to {output_path}")
    print("Performance band distribution:")
    for band, count in df["performance_band"].value_counts().items():
        print(f"  - {band:10s}: {count:4d} ({count / len(df) * 100:.1f}%)")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic student dataset.")
    parser.add_argument("--samples", type=int, default=1200, help="Number of student rows.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    parser.add_argument("--output", type=Path, default=DATA_PATH, help="Output CSV path.")
    args = parser.parse_args()
    save_dataset(output_path=args.output, n_samples=args.samples, seed=args.seed)


if __name__ == "__main__":
    main()
