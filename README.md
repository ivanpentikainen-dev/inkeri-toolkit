# Inkeri Toolkit 0.4.0

## Offline viewer

Download Inkeri.html and open the saved file in a modern browser with JavaScript enabled. No server, Python installation or internet connection is required. Switch between English, Finnish and Russian. Explore the fictional four-generation demo or open a UTF-8 GEDCOM file. Search by name or ID, select a relative to center the view, and use the arrow to return. All lists everyone, including disconnected branches. Reloading clears the import.

The interactive view shows multiple generations. It reads INDI names, birth dates and places, death dates and FAM relationships (HUSB, WIFE, CHIL, FAMS, FAMC). Dates remain as written. Family members are shown as recorded, without distinguishing adoption or biological parentage. Partners need not be married. Missing pointers are counted. Unsupported tags including notes, sources and media are ignored. Convert legacy encodings to UTF-8 first. Keep the original file. The viewer does not rewrite GEDCOM or validate the full standard.

The Python checks and exports below remain command-line tools. Optional viewer smoke tests use Playwright for Python with Chromium (run python smoke_viewer.py).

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

JSON line numbers refer to the last physical line of each record, including the header. unique_keys counts first occurrences of nonempty keys in correctly sized records. Exit status 0 means no issues, 1 means issues or family warnings found, 2 means input or command error. Review non_id_fields and unparsed_dates even on success. Reports omit names and raw field values.

This release does not validate historical evidence, event provenance or biological relationships. It does not merge people. Use fictional data in bug reports.

MIT license.

## Family tools

    python inkeri.py example --alias Kallin=Kallinen --export output
    dot -Tsvg output/tree.dot -o output/tree.svg

Only the second command requires Graphviz. Open the SVG in a browser. Use a new directory each time. Exports contain personal data, including isolated individuals. Keep them private.

Use name or Имя нормализованное in people.csv. Matching compares full names ignoring case, hyphens and apostrophes. Repeat --alias for historical spellings of the last word. Aliases apply once. Different parsed birth dates exclude a match. Name-only matches may be unrelated. No records are merged.

In links.csv use relationship or Отношение. A is the parent and B the child for parent, father, mother, отец and мать. If confidence or Достоверность exists, only documented or документально qualifies. Without a confidence column all recognized parent rows are trusted. Spouses, narrative references and uncertain links are omitted. Inspect skipped_links and non_id_fields before relying on output.

Cycles, conflicting parental roles, over two parents, a parent born on or after the child, or a child born over 310 days after a parent's death trigger review and block export, as do structural issues. These checks cover full dates only.

The GEDCOM 7 subset includes names, exact dates and parent families grouped by identical parent sets. It omits sources, original IDs, marriage events and uncertain dates. Literal slashes in names become full-width slashes. Generic parents fill unused HUSB/WIFE slots in ID order without a SEX assertion. Some importers may infer gender or partnerships from these slots. Prefer DOT for ambiguous cases. Do not use this export as an archival backup.

## Editing and printing in 0.4

Select any card, then Edit. Save JSON downloads the current names, birth and death details and family links. Open that JSON to resume. Keep downloads private. Unsaved changes can be lost when closing the browser. The original GEDCOM remains unchanged. JSON is a working copy of the supported fields only.

Drag or scroll to pan, use + and − to zoom and Fit to reset. Solid lines connect parents to children, dashed lines indicate partners. Generations are inferred from relationships. Conflicting generations, cycles and large trees can produce overlapping connectors. Select PDF and choose Save as PDF in the browser print dialog. The full graph fits one A3 landscape page. Large trees may be difficult to read. Long labels are shortened on cards. Open Edit to see full values.

The static Pages entry point docs/index.html is identical to Inkeri.html. No network access is required after opening.
