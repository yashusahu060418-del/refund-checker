"""Build an approval-status CSV from the attendance data."""

import csv
from pathlib import Path

INPUT_CSV = Path(r"C:\Users\chand\Downloads\attendance.csv")
OUTPUT_CSV = Path(__file__).with_name("attendance_output.csv")

APPROVE_THRESHOLD = 75
DOCUMENT_THRESHOLD = 40
FIELDNAMES = ["name", "attended", "total", "percentage", "status"]


def get_status(percentage):
    if percentage >= APPROVE_THRESHOLD:
        return "APPROVE"
    if percentage >= DOCUMENT_THRESHOLD:
        return "NEEDS DOCUMENT for approval"
    return "REJECTED"


def main():
    with INPUT_CSV.open(newline="", encoding="utf-8-sig") as source:
        students = list(csv.DictReader(source))

    output_rows = []
    for student in students:
        attended = int(student["attended"])
        total = int(student["total"])
        percentage = round(attended / total * 100, 2) if total else 0.0
        output_rows.append(
            {
                "name": student["name"],
                "attended": attended,
                "total": total,
                "percentage": f"{percentage:g}",
                "status": get_status(percentage),
            }
        )

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"Wrote {len(output_rows)} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
