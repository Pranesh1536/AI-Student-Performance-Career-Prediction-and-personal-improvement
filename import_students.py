
import csv
from pathlib import Path

from src.database import get_connection


ROOT_DIR = Path(__file__).resolve().parent
CSV_FILE = ROOT_DIR / "data" / "student_data.csv"


def number(value, convert=float):
    if value is None or value.strip() == "":
        return None
    return convert(value)


def classify_performance(percentage):
    """Classify student performance using percentage thresholds."""
    if percentage is None:
        return "Not classified"
    if percentage >= 90:
        return "Excellent"
    if percentage >= 75:
        return "Good"
    if percentage >= 60:
        return "Average"
    return "Needs Improvement"


def main():
    if not CSV_FILE.exists():
        raise FileNotFoundError(f"CSV file not found: {CSV_FILE}")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        with CSV_FILE.open(
            "r", newline="", encoding="utf-8-sig"
        ) as file:
            reader = csv.DictReader(file)

            required_columns = [
                "student_id",
                "attendance",
                "previous_marks",
                "assignment_score",
                "internal_marks",
                "external_marks",
                "cgpa",
                "coding_skill",
                "communication_skill",
                "problem_solving_skill",
                "projects",
                "certifications",
                "learning_hours",
                "internship",
                "online_courses",
                "hackathon",
                "final_percentage",
                "career_domain",
                "support_risk",
            ]

            missing = [
                column for column in required_columns
                if column not in (reader.fieldnames or [])
            ]
            if missing:
                raise ValueError(
                    "Missing CSV columns: " + ", ".join(missing)
                )

            count = 0

            for row in reader:
                student_id = row["student_id"].strip()
                if not student_id:
                    continue

                # Insert or update the student record.
                cursor.execute(
                    """
                    INSERT INTO students (
                        student_id, name, attendance, previous_marks,
                        assignment_score, internal_marks, external_marks,
                        cgpa, coding_skill, communication_skill,
                        problem_solving_skill, projects, certifications,
                        learning_hours, internship, online_courses, hackathon
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    ON DUPLICATE KEY UPDATE
                        name = VALUES(name),
                        attendance = VALUES(attendance),
                        previous_marks = VALUES(previous_marks),
                        assignment_score = VALUES(assignment_score),
                        internal_marks = VALUES(internal_marks),
                        external_marks = VALUES(external_marks),
                        cgpa = VALUES(cgpa),
                        coding_skill = VALUES(coding_skill),
                        communication_skill = VALUES(communication_skill),
                        problem_solving_skill = VALUES(problem_solving_skill),
                        projects = VALUES(projects),
                        certifications = VALUES(certifications),
                        learning_hours = VALUES(learning_hours),
                        internship = VALUES(internship),
                        online_courses = VALUES(online_courses),
                        hackathon = VALUES(hackathon)
                    """,
                    (
                        student_id,
                        student_id,
                        number(row["attendance"]),
                        number(row["previous_marks"]),
                        number(row["assignment_score"]),
                        number(row["internal_marks"]),
                        number(row["external_marks"]),
                        number(row["cgpa"]),
                        number(row["coding_skill"], int),
                        number(row["communication_skill"], int),
                        number(row["problem_solving_skill"], int),
                        number(row["projects"], int),
                        number(row["certifications"], int),
                        number(row["learning_hours"]),
                        number(row["internship"], int),
                        number(row["online_courses"], int),
                        number(row["hackathon"], int),
                    ),
                )

                # Read percentage and assign its category.
                percentage = number(row["final_percentage"])
                category = classify_performance(percentage)

                prediction_values = (
                    percentage,
                    category,
                    row["career_domain"].strip(),
                    row["support_risk"].strip(),
                )

                # Find the latest prediction for this student.
                cursor.execute(
                    """
                    SELECT id
                    FROM predictions
                    WHERE student_id = %s
                    ORDER BY id DESC
                    LIMIT 1
                    """,
                    (student_id,),
                )
                existing = cursor.fetchone()

                if existing:
                    cursor.execute(
                        """
                        UPDATE predictions
                        SET predicted_percentage = %s,
                            performance_category = %s,
                            career_prediction = %s,
                            support_risk = %s
                        WHERE id = %s
                        """,
                        (*prediction_values, existing[0]),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO predictions (
                            student_id, predicted_percentage,
                            performance_category, career_prediction,
                            support_risk
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (student_id, *prediction_values),
                    )

                count += 1

        connection.commit()
        print(f"Successfully imported or updated {count} student records.")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
