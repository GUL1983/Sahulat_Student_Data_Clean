"""Header aliases used to recognise real-world student columns.

Datasets from schools rarely use the same headers twice.  ``COLUMN_ALIASES``
maps a canonical column name to the spellings we have seen in practice.  The
matching itself is done on a normalised form (lower case, alphanumerics only),
so ``"Student ID"``, ``"student_id"`` and ``"StudentID"`` all collapse to
``"studentid"``.
"""

from __future__ import annotations

import re

#: canonical column name -> alternative headers found in real files
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "student_id": (
        "student id",
        "studentid",
        "id",
        "roll no",
        "roll number",
        "rollno",
        "reg no",
        "registration no",
        "registration number",
        "reg_no",
        "sr no",
        "srno",
        "student code",
        "enrollment no",
    ),
    "full_name": (
        "name",
        "student name",
        "full name",
        "fullname",
        "studentname",
        "naam",
        "candidate name",
        "student",
    ),
    "email": (
        "email",
        "e mail",
        "email address",
        "emailaddress",
        "mail",
        "email id",
        "emailid",
        "student email",
    ),
    "age": (
        "age",
        "student age",
        "years",
        "age years",
        "umar",
    ),
    "phone": (
        "phone",
        "phone no",
        "phone number",
        "mobile",
        "mobile no",
        "mobile number",
        "contact",
        "contact no",
        "contact number",
        "cell",
        "cell no",
        "whatsapp",
    ),
    "class": (
        "class",
        "grade level",
        "standard",
        "semester",
        "class name",
        "classname",
        "study class",
    ),
    "section": (
        "section",
        "sec",
        "section name",
    ),
    "gender": (
        "gender",
        "sex",
        "gender identity",
    ),
    "marks": (
        "marks",
        "mark",
        "score",
        "scores",
        "obtained marks",
        "total marks",
        "percentage",
        "percent",
        "result",
        "marks obtained",
    ),
    "attendance_pct": (
        "attendance",
        "attendance %",
        "attendance percentage",
        "attendance percent",
        "attendance pct",
        "present %",
        "attendance rate",
    ),
    "enrollment_date": (
        "enrollment date",
        "enrollment",
        "admission date",
        "date of admission",
        "doa",
        "doj",
        "joining date",
        "enrolled on",
    ),
    "city": (
        "city",
        "district",
        "town",
        "location",
        "area",
    ),
}

#: Human readable labels used by the interface.
COLUMN_LABELS: dict[str, str] = {
    "student_id": "Student ID",
    "full_name": "Full name",
    "email": "Email",
    "age": "Age",
    "phone": "Phone",
    "class": "Class",
    "section": "Section",
    "gender": "Gender",
    "marks": "Marks",
    "attendance_pct": "Attendance %",
    "enrollment_date": "Enrollment date",
    "city": "City",
}

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def normalize_header(name: object) -> str:
    """Return a comparison key for a column header.

    ``" Student Name "`` becomes ``"studentname"`` so whitespace, case and
    punctuation never break the alias lookup.
    """
    text = str(name).strip().lower()
    return _NON_ALNUM.sub("", text)
