# Inkeri Toolkit 0.1.0

Check genealogy tables before importing or sharing them. Runs locally with Python 3.9+ and the standard library. No network calls, edits or identity matching.

From the extracted folder run:

    python inkeri.py example
    python -m unittest -v

The fictional example should return two people, one event, one link and no issues.

## Check your own directory

    python inkeri.py my_folder > report.json

Use UTF-8 comma-separated CSV with a header. Extra columns are allowed.

| File | Required columns | Optional |
| --- | --- | --- |
| people.csv | ID | birth, death or Рождение, Смерть |
| events.csv | Ref | Any event details |
| links.csv | row, A, B | Relationship and evidence |

Keys are case-sensitive after trimming whitespace. A and B normally refer to person IDs. Checks cover duplicate or missing keys, inconsistent row widths, self-links, missing people and deaths before births. Dates use YYYY-MM-DD or DD.MM.YYYY. Partial, approximate and unrecognized nonempty dates are counted in unparsed_dates and excluded from chronological checks.

For tables mixing IDs such as P123 with narrative descriptions:

    python inkeri.py my_folder --id-pattern "P[0-9]+"

Unknown nonempty references outside this pattern appear in non_id_fields for manual review. This can include mistyped IDs. Blank or missing in-pattern references remain issues. Use strict mode first.

JSON line numbers refer to the last physical line of each record, including the header. unique_keys counts first occurrences of nonempty keys in correctly sized records. Exit status 0 means no issues, 1 means issues found, 2 means input or command error. Review non_id_fields and unparsed_dates even on success. Reports omit names and raw field values.

This release does not validate historical evidence, event provenance or biological relationships. It does not merge people. Use fictional data in bug reports.

MIT license.
