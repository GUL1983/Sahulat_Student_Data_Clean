# Sample student dataset

These files are the demo data for **Sahulat**. They are intentionally messy so
that every cleaning and validation feature has something to work on.

| File | Description |
|---|---|
| `students_dirty.csv` | UTF-8 CSV with 342 rows × 12 raw columns |
| `students_dirty.xlsx` | The same data as a single-sheet Excel workbook |

## Raw headers

The headers include padding and human-friendly spellings, which the schema
mapper resolves automatically:

```
Student ID, " Student Name ", Email Address, Age, Mobile No, Class, Section,
Gender, Marks, Attendance %, Admission Date, City
```

They map onto the canonical schema:

```
student_id, full_name, email, age, phone, class, section, gender, marks,
attendance_pct, enrollment_date, city
```

## Intentional data problems

- exact duplicate rows and repeated student IDs
- leading/trailing/double spaces and mixed name casing
- missing e-mail addresses and malformed addresses (`ali@example`, doubled `@`)
- ages written as text, non-numeric, or out of range
- marks such as `"88%"`, values above 100, and text values
- attendance percentages above 100
- phone numbers in local (`0300-…`), international (`+92 …`) and invalid forms
- gender spellings (`M`, `male`, `Boy`, `F`, `girl`, `Other`)
- class spellings (`9`, `"Class 10"`, `"Grade 11"`, Roman numerals)
- section casing (`a`, `B`)
- mixed date formats (`2020-01-15`, `15/03/2021`, `01-04-2019`) and a future date
- inconsistent city casing and padding

Loading the CSV produces 342 rows; the default cleaning run removes duplicates
and empty identity rows, leaving 320 students.

## Regenerating

From the project root, with the virtual environment active:

```bash
python -m utilities.sample_data_generator
```

The generator uses a fixed random seed, so running it twice produces identical
files.

## Using your own data

You do not need these files to use the app. Upload any CSV or Excel workbook
whose headers resemble the raw headers above; unmatched columns are kept as-is
and can be mapped manually on the **Upload data** page.
