"""Generate the bundled, deliberately messy sample dataset.

The generator is deterministic: running it twice produces byte-identical data.
The output is intentionally *dirty* so every cleaning feature of the app can be
demonstrated:

* messy headers (``" Student Name "``, ``"Attendance %"``)
* inconsistent name casing and extra spaces
* malformed and empty e-mail addresses
* ages and marks written as text, out of range or nonsensical
* phone numbers in several formats
* class/section/gender spelling variants
* mixed date formats, including a future date
* exact duplicate rows and repeated student IDs

Run ``python -m utilities.sample_data_generator`` to regenerate
``sample_data/students_dirty.csv`` and ``sample_data/students_dirty.xlsx``.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

#: Headers exactly as they appear in the messy source files.
RAW_COLUMNS = [
    "Student ID",
    " Student Name ",
    "Email Address",
    "Age",
    "Mobile No",
    "Class",
    "Section",
    "Gender",
    "Marks",
    "Attendance %",
    "Admission Date",
    "City",
]

#: Canonical names, in the same order as :data:`RAW_COLUMNS`.
CANONICAL_COLUMNS = [
    "student_id",
    "full_name",
    "email",
    "age",
    "phone",
    "class",
    "section",
    "gender",
    "marks",
    "attendance_pct",
    "enrollment_date",
    "city",
]

FIRST_NAMES = [
    "Ayesha", "Ali", "Fatima", "Usman", "Hina", "Bilal", "Sara", "Hamza",
    "Zainab", "Omar", "Maryam", "Ahmed", "Noor", "Hassan", "Amna", "Danish",
    "Iqra", "Faisal", "Rabia", "Talha", "Sana", "Kashif", "Mehwish", "Adnan",
    "Areeba", "Shahid", "Laiba", "Imran", "Anum", "Yasir", "Komal", "Waqar",
]

LAST_NAMES = [
    "Khan", "Ahmed", "Malik", "Raza", "Sheikh", "Butt", "Iqbal", "Hussain",
    "Qureshi", "Siddiqui", "Chaudhry", "Farooq", "Abbasi", "Baig", "Javed",
    "Nawaz", "Rashid", "Shah", "Tariq", "Zafar",
]

CITIES = [
    "Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad", "Multan",
    "Peshawar", "Quetta", "Sialkot", "Gujranwala", "Hyderabad", "Bahawalpur",
]

GENDERS = ["Male", "Female"]

EMAIL_DOMAINS = ["school.edu.pk", "gmail.com", "yahoo.com", "students.edu"]

#: Fixed "today" so the generated data never changes meaning over time.
TODAY = date(2025, 6, 30)


def build_dataframe(rows: int = 320, seed: int = 2024) -> pd.DataFrame:
    """Return a dirty student DataFrame with *rows* base records.

    Args:
        rows: number of unique student records before duplicates are added.
        seed: random seed; the same seed always yields the same dataset.
    """
    rng = random.Random(seed)
    records: list[dict[str, object]] = []

    for position in range(rows):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        name = f"{first} {last}"
        student_id = f"STU{1000 + position}"
        email = f"{first.lower()}.{last.lower()}{position}@{rng.choice(EMAIL_DOMAINS)}"
        age = rng.randint(13, 19)
        phone = f"03{rng.randint(0, 4)}{rng.randint(1000000, 9999999)}"
        klass = rng.choice([8, 9, 10, 11, 12])
        section = rng.choice(["A", "B", "C"])
        gender = rng.choice(GENDERS)
        marks = rng.randint(35, 98)
        attendance = rng.randint(62, 100)
        enrollment = TODAY - timedelta(days=rng.randint(60, 1400))
        city = rng.choice(CITIES)

        records.append(
            {
                "student_id": student_id,
                "full_name": name,
                "email": email,
                "age": age,
                "phone": phone,
                "class": str(klass),
                "section": section,
                "gender": gender,
                "marks": marks,
                "attendance_pct": attendance,
                "enrollment_date": enrollment.isoformat(),
                "city": city,
            }
        )

    _add_duplicate_rows(records, rng)
    _add_duplicate_ids(records, rng)
    dirty = [_dirty_record(record, rng) for record in records]
    frame = pd.DataFrame(dirty, columns=CANONICAL_COLUMNS)
    return frame.rename(columns=dict(zip(CANONICAL_COLUMNS, RAW_COLUMNS)))


def _add_duplicate_rows(records: list[dict[str, object]], rng: random.Random) -> None:
    """Append exact copies of a handful of records."""
    for record in rng.sample(records, k=12):
        records.append(dict(record))


def _add_duplicate_ids(records: list[dict[str, object]], rng: random.Random) -> None:
    """Append the same student ID with slightly different values."""
    for record in rng.sample(records, k=10):
        clone = dict(record)
        clone["marks"] = rng.randint(35, 98)
        clone["city"] = rng.choice(CITIES)
        records.append(clone)


#: Probability that a value is simply missing in the source export.
BLANK_CHANCES = {
    "email": 0.15,
    "age": 0.08,
    "phone": 0.15,
    "class": 0.05,
    "section": 0.08,
    "gender": 0.06,
    "marks": 0.09,
    "attendance_pct": 0.10,
    "enrollment_date": 0.10,
    "city": 0.10,
}


def _dirty_record(record: dict[str, object], rng: random.Random) -> dict[str, object]:
    """Return one record with realistic data-entry mistakes applied."""
    dirty = dict(record)

    # Names -------------------------------------------------------------
    name = str(record["full_name"])
    style = rng.random()
    if style < 0.18:
        dirty["full_name"] = name.upper()
    elif style < 0.34:
        dirty["full_name"] = name.lower()
    elif style < 0.46:
        dirty["full_name"] = f"  {name.replace(' ', '   ')}  "

    # E-mail ------------------------------------------------------------
    email = str(record["email"])
    roll = rng.random()
    if roll < 0.06:
        dirty["email"] = email.replace("@", "")
    elif roll < 0.10:
        dirty["email"] = email.replace("@", "@@")
    elif roll < 0.14:
        dirty["email"] = f"  {email.upper()}  "
    elif roll < 0.20:
        dirty["email"] = rng.choice(["", "n/a", "none", "-"])

    # Age ---------------------------------------------------------------
    age = int(record["age"])
    roll = rng.random()
    if roll < 0.06:
        dirty["age"] = f"{age} years"
    elif roll < 0.09:
        dirty["age"] = rng.choice([200, 0, -4, 150])
    elif roll < 0.12:
        dirty["age"] = rng.choice(["abc", "teen", "?"])
    elif roll < 0.14:
        dirty["age"] = age + 0.5

    # Phone -------------------------------------------------------------
    phone = str(record["phone"])
    roll = rng.random()
    if roll < 0.20:
        dirty["phone"] = f"{phone[:4]}-{phone[4:]}"
    elif roll < 0.32:
        dirty["phone"] = f"{phone[:4]} {phone[4:]}"
    elif roll < 0.40:
        dirty["phone"] = f"+92 {phone[1:4]} {phone[4:]}"
    elif roll < 0.45:
        dirty["phone"] = rng.choice(["12345", "not available", "N/A"])

    # Class / section / gender -----------------------------------------
    klass = str(record["class"])
    roll = rng.random()
    if roll < 0.15:
        dirty["class"] = f"Class {klass}"
    elif roll < 0.25:
        dirty["class"] = f"grade {klass}"
    elif roll < 0.32:
        dirty["class"] = _roman(klass)

    section = str(record["section"])
    roll = rng.random()
    if roll < 0.25:
        dirty["section"] = section.lower()
    elif roll < 0.35:
        dirty["section"] = f" {section} "

    gender = str(record["gender"])
    roll = rng.random()
    if roll < 0.18:
        dirty["gender"] = gender[0].lower()
    elif roll < 0.30:
        dirty["gender"] = gender.upper()
    elif roll < 0.36:
        dirty["gender"] = "Boy" if gender == "Male" else "Girl"
    elif roll < 0.40:
        dirty["gender"] = ""

    # Marks -------------------------------------------------------------
    marks = int(record["marks"])
    roll = rng.random()
    if roll < 0.08:
        dirty["marks"] = rng.choice([110, 150, -5, 999])
    elif roll < 0.13:
        dirty["marks"] = rng.choice(["seventy", "A+", "?"])
    elif roll < 0.18:
        dirty["marks"] = f"{marks}%"
    elif roll < 0.22:
        dirty["marks"] = marks + 0.5

    # Attendance --------------------------------------------------------
    attendance = int(record["attendance_pct"])
    roll = rng.random()
    if roll < 0.10:
        dirty["attendance_pct"] = f"{attendance}%"
    elif roll < 0.16:
        dirty["attendance_pct"] = f"{attendance} %"
    elif roll < 0.20:
        dirty["attendance_pct"] = rng.choice([101, 120, -10])
    elif roll < 0.24:
        dirty["attendance_pct"] = rng.choice(["N/A", "ninety", ""])

    # Enrollment date ---------------------------------------------------
    enrolled = date.fromisoformat(str(record["enrollment_date"]))
    roll = rng.random()
    if roll < 0.15:
        dirty["enrollment_date"] = enrolled.strftime("%d/%m/%Y")
    elif roll < 0.28:
        dirty["enrollment_date"] = enrolled.strftime("%B %d, %Y")
    elif roll < 0.36:
        dirty["enrollment_date"] = enrolled.strftime("%Y/%m/%d")
    elif roll < 0.40:
        dirty["enrollment_date"] = "not a date"
    elif roll < 0.43:
        dirty["enrollment_date"] = "2030-01-01"

    # City --------------------------------------------------------------
    city = str(record["city"])
    roll = rng.random()
    if roll < 0.20:
        dirty["city"] = city.upper()
    elif roll < 0.34:
        dirty["city"] = city.lower()
    elif roll < 0.42:
        dirty["city"] = f" {city} "

    # A few unusable identifiers ---------------------------------------
    if rng.random() < 0.01:
        dirty["student_id"] = rng.choice(["##", "S 12", ""])

    # Plain missing cells, as left by a rushed export -------------------
    for column, chance in BLANK_CHANCES.items():
        if rng.random() < chance:
            dirty[column] = rng.choice(["", "N/A", "n/a", "-", None])

    return dirty


def _roman(klass: str) -> str:
    """Return the Roman numeral for a class number (``"10"`` -> ``"X"``)."""
    numerals = {
        8: "VIII", 9: "IX", 10: "X", 11: "XI", 12: "XII",
    }
    try:
        return numerals[int(klass)]
    except (KeyError, ValueError):
        return klass


def write_sample_files(directory: str | Path) -> tuple[Path, Path]:
    """Write the CSV and Excel samples into *directory* and return their paths."""
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    dataframe = build_dataframe()

    csv_path = folder / "students_dirty.csv"
    xlsx_path = folder / "students_dirty.xlsx"

    dataframe.to_csv(csv_path, index=False)
    dataframe.to_excel(xlsx_path, index=False, sheet_name="Students")
    return csv_path, xlsx_path


def main() -> None:
    """Generate the sample files next to the project root."""
    folder = Path(__file__).resolve().parent.parent / "sample_data"
    csv_path, xlsx_path = write_sample_files(folder)
    print(f"Wrote {csv_path}")
    print(f"Wrote {xlsx_path}")


if __name__ == "__main__":
    main()
