"""Read-only integrity checks for genealogical CSV tables."""
import argparse
from family import clean_date, analyze, normalize, render
import csv
import datetime
import json
import re
import sys
from pathlib import Path

KEYS = {'people': 'ID', 'events': 'Ref', 'links': 'row'}


def date(value):
    for fmt in ('%Y-%m-%d', '%d.%m.%Y'):
        try:
            return datetime.datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def audit(folder, id_pattern=None, *, aliases=None, output=None):
    descriptive = []
    issues, tables = [], {}
    skipped = 0

    def flag(table, line, code):
        issues.append(dict(table=table, line=line, code=code))

    for name, key in KEYS.items():
        rows = tables[name] = {}
        with (Path(folder) / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            header = [s.strip() for s in next(reader, [])]
            required = {key, 'A', 'B'} if name == 'links' else {key}
            if not required.issubset(header) or len(set(header)) != len(header) or '' in header:
                raise ValueError(f'{name}: invalid header, expected {sorted(required)}')
            for fields in reader:
                line = reader.line_num
                if not fields:
                    continue
                if len(fields) != len(header):
                    flag(name, line, 'wrong_column_count')
                    continue
                row = dict(zip(header, (v.strip() for v in fields)))
                uid = row[key]
                if not uid or uid in rows:
                    flag(name, line, 'duplicate_key' if uid else 'empty_key')
                    continue
                rows[uid] = row
                if name == 'people':
                    raw = [clean_date(row.get(k) or row.get(ru, '')) for k, ru in
                           [('birth', 'Рождение'), ('death', 'Смерть')]]
                    birth, death = map(date, raw)
                    skipped += sum(bool(v) and d is None for v, d in zip(raw, (birth, death)))
                    if birth and death and death < birth:
                        flag(name, line, 'death_before_birth')
                if name == 'links':
                    for side in ('A', 'B'):
                        if row[side] not in tables['people']:
                            if row[side] and id_pattern and not re.fullmatch(id_pattern, row[side]):
                                descriptive.append(dict(line=line, side=side))
                            else:
                                flag(name, line, 'unknown_' + side)
                    if row['A'] and row['A'] == row['B']:
                        flag(name, line, 'self_link')
    counts = {name: len(rows) for name, rows in tables.items()}
    summary, graph = analyze(tables, date, aliases or {})
    if output and not issues and not summary['family_warnings']:
        files = render(*graph)
        output.mkdir(parents=True, exist_ok=False)
        for filename, content in files.items():
            (output / filename).write_text(content, encoding='utf-8')
        summary['exported'] = list(files)
    return dict(**summary, unique_keys=counts, non_id_fields=descriptive, unparsed_dates=skipped, issues=issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--id-pattern', help='Full regex for person IDs in mixed tables')
    parser.add_argument('--export', type=Path, help='New directory for GEDCOM, JSON and DOT')
    parser.add_argument('--alias', action='append', default=[], help='Variant=Canonical surname')
    args = parser.parse_args()
    aliases = {}
    for pair in args.alias:
        parts = pair.split('=')
        if len(parts) != 2 or not all(len(x.split()) == 1 for x in parts):
            parser.error('Expected Variant=Canonical')
        aliases[normalize(parts[0])] = normalize(parts[1])
    try:
        report = audit(args.folder, re.compile(args.id_pattern) if args.id_pattern else None,
                       aliases=aliases, output=args.export)
    except (OSError, ValueError, csv.Error, re.error) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(bool(report['issues'] or report['family_warnings']))


if __name__ == '__main__':
    sys.exit(main())
