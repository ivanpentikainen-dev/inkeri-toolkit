"""Conservative parent graphs and review-only name matching."""
import itertools
import json
import re
import unicodedata
from collections import defaultdict
from graphlib import TopologicalSorter, CycleError


def normalize(value):
    text = unicodedata.normalize('NFC', value.casefold())
    return re.sub(r"[-‐’']", "", " ".join(text.split()))


def analyze(tables, parse_date, aliases):
    people = tables['people']
    groups = defaultdict(list)
    dates, names = {}, {}
    for key, row in people.items():
        name = row.get('name') or row.get('Имя нормализованное') or key
        names[key] = " ".join(name.split())
        dates[key] = tuple(parse_date(row.get(en) or row.get(ru, ''))
                           for en, ru in [('birth', 'Рождение'), ('death', 'Смерть')])
        parts = normalize(name).split()
        if len(parts) >= 2:
            parts[-1] = aliases.get(parts[-1], parts[-1])
            groups[tuple(parts)].append(key)

    matches = []
    for group in groups.values():
        for a, b in itertools.combinations(group, 2):
            x, y = dates[a][0], dates[b][0]
            if x and y and x != y:
                continue
            matches.append([a, b, 'same_birth' if x and y else 'name_only'])

    parents = {key: set() for key in people}
    spouses, evidence = set(), []
    roles = defaultdict(set)
    warnings, skipped = [], 0
    for row in tables['links'].values():
        a, b = row['A'], row['B']
        role = (row.get('relationship') or row.get('Отношение', '')).casefold()
        levels = [row[k].casefold() for k in ('confidence', 'Достоверность') if k in row]
        if a in people and b in people and a != b:
            evidence.append(dict(a=a, b=b, role=role, level=' / '.join(levels), row=row['row']))
            if role in {'spouse', 'супруг'} and all(
                    level in {'documented', 'документально'} for level in levels):
                spouses.add(tuple(sorted((a, b))))
                continue
        if (role not in {'parent', 'father', 'mother', 'отец', 'мать'}
                or any(level not in {'documented', 'документально'} for level in levels)
                or a not in people or b not in people or a == b):
            skipped += 1
            continue
        if role != 'parent':
            roles[a].add('WIFE' if role in {'мать', 'mother'} else 'HUSB')
        if a in parents[b]:
            continue
        parents[b].add(a)
        born, died = dates[a]
        child = dates[b][0]
        if born and child and child <= born:
            warnings.append(['parent_not_older', a, b])
        if died and child and (child - died).days > 310:
            warnings.append(['late_posthumous_birth', a, b])
    for key, tags in roles.items():
        if len(tags) > 1:
            warnings.append(['conflicting_roles', key])
    for key, ids in parents.items():
        if len(ids) == 2 and len(set.union(*(roles.get(x, set()) for x in ids))) == 1 and all(roles.get(x) for x in ids):
            warnings.append(['same_parent_role', key])
        if len(ids) > 2:
            warnings.append(['multiple_parents', key])
    try:
        tuple(TopologicalSorter(parents).static_order())
    except CycleError as exc:
        warnings.append(['ancestry_cycle', *exc.args[1]])
    summary = dict(spouse_edges=len(spouses), duplicate_candidates=matches, family_warnings=warnings,
                   parent_edges=sum(map(len, parents.values())), skipped_links=skipped)
    return summary, (names, dates, parents, roles, spouses, people, evidence)


def render(names, dates, parents, roles, spouses, people, evidence):
    """GEDCOM 7 ancestry subset and a Graphviz forest."""
    ids = {key: f'@I{i}@' for i, key in enumerate(names, 1)}
    records = defaultdict(list)
    families = defaultdict(list)
    dot = ['digraph Family {', 'node [shape=box];']
    quote = lambda s: json.dumps(s, ensure_ascii=False)
    for child, group in parents.items():
        if group:
            families[tuple(sorted(group))].append(child)
    partners = defaultdict(list)
    for pair in sorted(spouses):
        a, b = pair
        partners[a].append(b)
        partners[b].append(a)
        families.setdefault(pair, [])
    fam = []
    viewer = []
    for i, (group, children) in enumerate(families.items(), 1):
        ref = f'@F{i}@'
        fam.append(f'0 {ref} FAM')
        if group in spouses:
            fam.append('1 MARR Y')
        slots = ['HUSB', 'WIFE']
        for key in sorted(group, key=lambda x: not roles.get(x)):
            tag = next(iter(roles.get(key, ())), slots[0])
            if tag not in slots:
                tag = slots[0]
            slots.remove(tag)
            fam.append(f'1 {tag} {ids[key]}')
            records[key].append(f'1 FAMS {ref}')
        for child in children:
            fam.append(f'1 CHIL {ids[child]}')
            records[child].append(f'1 FAMC {ref}')
            for parent in group:
                dot.append(f'{quote(parent)} -> {quote(child)};')
    ged = ['0 HEAD', '1 GEDC', '2 VERS 7.0']
    months = 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()
    for key, name in names.items():
        birth, death = dates[key]
        label = name + ('\n' + birth.isoformat() if birth else '')
        dot.append(f'{quote(key)} [label={quote(label)}];')
        safe = name.replace('/', '／')
        ged.extend([f'0 {ids[key]} INDI', '1 NAME ' + ('@' if safe.startswith('@') else '') + safe])
        raw = people[key]
        birth_text, death_text = [clean_date(raw.get(k) or raw.get(ru, ''))
                                  for k, ru in [('birth', 'Рождение'), ('death', 'Смерть')]]
        viewer.append(dict(id=key, name=name, birth=birth_text, death=death_text,
                           place=raw.get('birthplace', ''), parents=sorted(parents[key]),
                           partners=partners[key]))
        for tag, d, original in zip(('BIRT', 'DEAT'), (birth, death), (birth_text, death_text)):
            if d:
                ged.extend([f'1 {tag}', f'2 DATE {d.day} {months[d.month-1]} {d.year}'])
            elif original:
                match = re.fullmatch(r'(~?)([0-9]{4})(?:-([0-9]{2}))?', original)
                value = ''
                if match and 1 <= int(match[3] or 1) <= 12:
                    value = ('ABT ' if match[1] else '') + (
                        months[int(match[3])-1] + ' ' if match[3] else '') + match[2]
                ged.extend([f'1 {tag}', '2 DATE' + (' ' + value if value else ''),
                            '3 PHRASE ' + ('@' if original.startswith('@') else '') + original])
        ged.extend(records[key])
    return {'tree.json': json.dumps(dict(inkeri=1, people=viewer, evidence=evidence), ensure_ascii=False),
            'tree.ged': '\n'.join(ged + fam + ['0 TRLR', '']),
            'tree.dot': '\n'.join(dot + ['}', ''])}


def clean_date(value):
    return '' if value.strip().casefold() in {'none', 'null'} else ' '.join(value.split())
