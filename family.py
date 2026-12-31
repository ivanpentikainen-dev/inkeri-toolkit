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
    roles = defaultdict(set)
    warnings, skipped = [], 0
    for row in tables['links'].values():
        a, b = row['A'], row['B']
        role = (row.get('relationship') or row.get('Отношение', '')).casefold()
        levels = [row[k].casefold() for k in ('confidence', 'Достоверность') if k in row]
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
    summary = dict(duplicate_candidates=matches, family_warnings=warnings,
                   parent_edges=sum(map(len, parents.values())), skipped_links=skipped)
    return summary, (names, dates, parents, roles)


def render(names, dates, parents, roles):
    """GEDCOM 7 ancestry subset and a Graphviz forest."""
    ids = {key: f'@I{i}@' for i, key in enumerate(names, 1)}
    records = defaultdict(list)
    families = defaultdict(list)
    dot = ['digraph Family {', 'node [shape=box];']
    quote = lambda s: json.dumps(s, ensure_ascii=False)
    for child, group in parents.items():
        if group:
            families[tuple(sorted(group))].append(child)
    fam = []
    for i, (group, children) in enumerate(families.items(), 1):
        ref = f'@F{i}@'
        fam.append(f'0 {ref} FAM')
        slots = ['HUSB', 'WIFE']
        for key in sorted(group, key=lambda x: not roles.get(x)):
            tag = next(iter(roles.get(key, ())), slots[0])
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
        for tag, d in zip(('BIRT', 'DEAT'), (birth, death)):
            if d:
                ged.extend([f'1 {tag}', f'2 DATE {d.day} {months[d.month-1]} {d.year}'])
        ged.extend(records[key])
    return {'tree.ged': '\n'.join(ged + fam + ['0 TRLR', '']),
            'tree.dot': '\n'.join(dot + ['}', ''])}
