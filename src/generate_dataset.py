"""Generate a reproducible synthetic student academic performance dataset."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_PATH, score_to_band


def generate_students(n_samples: int = 1200, seed: int = 42) -> pd.DataFrame:
    """Create a synthetic dataset of student academic performance.

    Includes academic habits, learning engagement, practice tests,
    and project completion indicators.
    """

    rng = np.random.default_rng(seed)

    student_ids = [f"STU{1001 + i:04d}" for i in range(n_samples)]

    # Latent academic preparedness factor
    ability = rng.normal(loc=0.0, scale=1.0, size=n_samples)

    # Existing numerical features
    previous_gpa = np.clip(
        2.85 + 0.55 * ability + rng.normal(0, 0.35, n_samples),
        1.0, 4.0
    )

    attendance_rate = np.clip(
        82 + 8.5 * ability + rng.normal(0, 9.0, n_samples),
        45, 100
    )

    study_hours_per_week = np.clip(
        13 + 4.5 * ability + rng.normal(0, 4.5, n_samples),
        1, 35
    )

    assignment_completion = np.clip(
        78 + 10.5 * ability + rng.normal(0, 10.0, n_samples),
        30, 100
    )

    sleep_hours = np.clip(
        rng.normal(7.1, 1.15, n_samples),
        4.0, 10.0
    )

    extracurricular_hours = np.clip(
        rng.normal(5.2, 3.1, n_samples),
        0.0, 15.0
    )

    absences = np.clip(
        np.round(
            (100 - attendance_rate) * 0.38
            + rng.normal(0, 1.8, n_samples)
        ),
        0,
        25,
    ).astype(int)

    # Existing categorical features
    parental_education = rng.choice(
        ["High School", "Bachelors", "Masters", "PhD"],
        size=n_samples,
        p=[0.30, 0.38, 0.22, 0.10],
    )

    internet_access = rng.choice(
        ["Yes", "No"],
        size=n_samples,
        p=[0.84, 0.16],
    )

    tutoring = rng.choice(
        ["Yes", "No"],
        size=n_samples,
        p=[0.34, 0.66],
    )

    school_type = rng.choice(
        ["Public", "Private"],
        size=n_samples,
        p=[0.72, 0.28],
    )

    # NEW FEATURE 1: CLASS PARTICIPATION
    participation_scores = (
        0.65 * ability
        + 0.015 * attendance_rate
        + rng.normal(0, 0.8, n_samples)
    )

    class_participation = np.where(
        participation_scores < 0.8,
        "Low",
        np.where(
            participation_scores < 1.8,
            "Medium",
            "High",
        ),
    )

    # NEW FEATURE 2: WEEKLY PRACTICE TESTS
    practice_raw = (
        3.5
        + 1.2 * ability
        + 0.07 * study_hours_per_week
        + rng.normal(0, 1.8, n_samples)
    )

    weekly_practice_tests = np.clip(
        np.round(practice_raw),
        0,
        10,
    ).astype(int)

    # NEW FEATURE 3: PROJECT COMPLETION RATE
    project_raw = (
        65
        + 0.35 * assignment_completion
        + 5.0 * ability
        + rng.normal(0, 9.0, n_samples)
    )

    project_completion_rate = np.clip(
        project_raw,
        0,
        100,
    )

    # Feature bonuses
    edu_bonus = pd.Series(parental_education).map(
        {
            "High School": 0.0,
            "Bachelors": 2.0,
            "Masters": 3.5,
            "PhD": 4.8,
        }
    ).to_numpy()

    internet_bonus = np.where(
        internet_access == "Yes", 2.8, -1.5
    )

    tutoring_bonus = np.where(
        tutoring == "Yes", 3.2, 0.0
    )

    school_bonus = np.where(
        school_type == "Private", 1.8, 0.0
    )

    # New feature effects
    participation_bonus = np.select(
        [
            class_participation == "Low",
            class_participation == "Medium",
            class_participation == "High",
        ],
        [0.0, 1.5, 3.0],
        default=0.0,
    )

    practice_bonus = 0.65 * np.sqrt(
        weekly_practice_tests
    )

    project_bonus = (
        project_completion_rate - 50
    ) * 0.045

    # Existing academic effects
    sleep_effect = -1.6 * np.abs(sleep_hours - 7.5)

    extra_effect = np.where(
        extracurricular_hours <= 6,
        0.35 * extracurricular_hours,
        2.1 - 0.55 * (extracurricular_hours - 6),
    )

    study_effect = 4.2 * np.sqrt(
        study_hours_per_week
    )

    # Midterm score calculation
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
        + participation_bonus * 0.35
        + practice_bonus * 0.4
        + project_bonus * 0.3
        + rng.normal(0, 7.2, n_samples)
    )

    midterm_score = np.clip(
        midterm_raw,
        20,
        100,
    )

    # Final score calculation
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
        + participation_bonus
        + practice_bonus
        + project_bonus
        + rng.normal(0, 5.2, n_samples)
    )

    final_score = np.clip(
        final_raw,
        18,
        100,
    )

    # Create dataset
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

            # Three new features
            "class_participation": class_participation,
            "weekly_practice_tests": weekly_practice_tests,
            "project_completion_rate": np.round(
                project_completion_rate, 1
            ),

            "final_score": np.round(final_score, 1),
        }
    )

    df["performance_band"] = df["final_score"].apply(
        score_to_band
    )

    return df


def save_dataset(
    output_path: Path = DATA_PATH,
    n_samples: int = 1200,
    seed: int = 42,
) -> Path:
    """Generate and persist the dataset CSV."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = generate_students(
        n_samples=n_samples,
        seed=seed,
    )

    df.to_csv(output_path, index=False)

    print(f"Saved {len(df)} student records to {output_path}")

    print("\nDataset columns:")
    for column in df.columns:
        print(f"  - {column}")

    print("\nNew feature summary:")

    print("\nClass Participation:")
    print(df["class_participation"].value_counts())

    print("\nWeekly Practice Tests:")
    print(df["weekly_practice_tests"].describe())

    print("\nProject Completion Rate:")
    print(df["project_completion_rate"].describe())

    print("\nPerformance band distribution:")

    for band, count in df["performance_band"].value_counts().items():
        percentage = count / len(df) * 100

        print(
            f"  - {band:10s}: "
            f"{count:4d} ({percentage:.1f}%)"
        )

    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic student dataset."
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=1200,
        help="Number of student rows.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DATA_PATH,
        help="Output CSV path.",
    )

    args = parser.parse_args()

    save_dataset(
        output_path=args.output,
        n_samples=args.samples,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
