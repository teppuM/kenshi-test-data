#!/usr/bin/env python3
"""Works out which faction(s) each character of the base game spawns in, from Kenshi's own data files.

Usage:
    python kenshi_character_factions.py <Kenshi install folder> [--out factions.json] [--validate <save folder> ...]

Needs only Python 3.8 or later. It reads the four core data files in the game's load order
(data/gamedata.base, data/Newwworld.mod, data/Dialogue.mod, data/rebirth.mod), merges them the way the game's
loader does, and writes one entry per CHARACTER record: every squad template that places the character, the
faction each of those squads spawns in, and how that faction was reached, with record string IDs throughout.
It prints the SHA-256 of each data file read so a result can be tied to one game version.

The faction a squad spawns in:
  1. the squad template's own `faction`, if it names one;
  2. else the faction of the town that places it (the town's `residents`, `bar squads`, `default resident` or
     `roaming squads`; the same four lists on a FACTION record count for that faction's towns);
     a FACTION_CAMPAIGN's `squads to use` count for the faction that lists the campaign;
  3. else, for squads that spawn outside towns (a biome's or road's `spawns` / `homeless spawns`), the first
     faction in load order whose `squads` or `squad default` lists the template, else Wildlife.
  A housemate squad always takes its home squad's faction, whatever its own record says; slave, prisoner and
  "choose from" squads with no faction of their own take the faction of the squad they belong to.
  A template that no other record refers to never spawns and gives no faction. A building's own `spawns`
  take the faction of whichever town the building stands in, which the records do not say, so they are
  left out. Squads in a new-game start belong to the player and are reported as PLAYER.

--validate reads the PLATOON records of saves made by the game (quick.save) and checks each saved squad's
faction against the factions worked out for its template. Saves are only read, never written.
"""
import argparse, collections, hashlib, json, os, struct, sys

CORE = ['gamedata.base', 'Newwworld.mod', 'Dialogue.mod', 'rebirth.mod']
# Record types (the editor's itemType numbers)
CHARACTER, FACTION, TOWN, BIOMES, PLATOON, SQUAD, ROAD, START, UNIQUE_SQUAD, CAMPAIGN, BIOME_GROUP = 1, 10, 13, 28, 34, 52, 53, 64, 77, 93, 95
SQUADS = (SQUAD, UNIQUE_SQUAD)
WILDLIFE = '3943-gamedata.base'
REMOVED_REF = 0x7FFFFFFF


class Reader:
    def __init__(self, data): self.b, self.p = data, 0
    def take(self, n):
        if self.p + n > len(self.b): raise EOFError('file ends early')
        v = self.b[self.p:self.p + n]; self.p += n; return v
    def i32(self): return struct.unpack('<i', self.take(4))[0]
    def u32(self): return struct.unpack('<I', self.take(4))[0]
    def s(self): return self.take(self.u32()).decode('utf-8', 'surrogateescape')


def read_file(path):
    """Yields (type, name, string id, flags, tables, references) for each record of a .base/.mod/.save file."""
    r = Reader(open(path, 'rb').read())
    ftype = r.i32()
    if ftype == 17: r.take(r.u32())                       # header skipped by its length
    elif ftype == 16: r.i32(); [r.s() for _ in range(4)]  # version, author, description, dependencies, references
    elif ftype != 15: raise ValueError(f'{path}: file type {ftype} is not handled (installed files are 16 or 17, saves 15)')
    r.i32()                                               # next id
    for _ in range(r.i32()):
        r.u32(); rtype = r.i32(); r.i32(); name = r.s(); sid = r.s(); flags = r.u32()
        tables = {}
        for kind, read in (('bool', lambda: r.take(1)[0] != 0), ('float', lambda: struct.unpack('<f', r.take(4))[0]),
                           ('int', r.i32), ('vec3', lambda: r.take(12)), ('vec4', lambda: r.take(16)),
                           ('string', r.s), ('filename', r.s)):
            t = tables[kind] = {}
            for _ in range(r.i32()):
                k = r.s(); t[k] = read()
        refs = []
        for _ in range(r.i32()):
            lst = r.s()
            for _ in range(r.i32()):
                refs.append((lst, r.s(), r.i32(), r.i32(), r.i32()))
        for _ in range(r.i32()):                          # placed instances: not needed here
            r.s(); r.s(); r.take(28); [r.s() for _ in range(r.i32())]
        yield rtype, name, sid, flags, tables, refs


def load(data_dir):
    """Merges the core files as the game's loader does: by string id, field by field, references by (list, target)."""
    db = {}
    for fn in CORE:
        for rtype, name, sid, flags, tables, refs in read_file(os.path.join(data_dir, fn)):
            rec = db.get(sid)
            if rec is None:
                rec = db[sid] = {'type': rtype, 'name': name, 'f': {k: {} for k in tables}, 'r': {}}
            elif flags & 2:
                rec['name'] = name
            for k, t in tables.items(): rec['f'][k].update(t)
            for lst, target, v0, v1, v2 in refs:
                l = rec['r'].setdefault(lst, {})
                if v0 == v1 == v2 == REMOVED_REF: l.pop(target, None)
                else: l[target] = (v0, v1, v2)           # replaces in place, or appends at the end
            if rec['f'].get('bool', {}).get('REMOVED'):
                del db[sid]
    return db


def work_out(db):
    T = lambda s: db[s]['type'] if s in db else None
    N = lambda s: db[s]['name'] if s in db else s
    refs = lambda x, lst: list(x['r'].get(lst, {}))
    first = lambda x, lst: (refs(x, lst) or [None])[0]
    squads = [s for s, x in db.items() if x['type'] in SQUADS]
    own = {s: first(db[s], 'faction') for s in squads}
    via = collections.defaultdict(set)                    # template -> {(faction sid, how)}
    PLACES = ('residents', 'bar squads', 'default resident', 'roaming squads')
    camp_owner = {}
    for s, x in db.items():
        if x['type'] == FACTION:
            for lst in x['r']:
                for t in x['r'][lst]:
                    if T(t) == CAMPAIGN: camp_owner.setdefault(t, s)
    listed = {}
    for s, x in db.items():
        if x['type'] == TOWN:
            for lst in PLACES:
                for t in refs(x, lst):
                    if T(t) in SQUADS: via[t].add((first(x, 'faction'), f'placed by town {s} "{x["name"]}" ({lst})'))
        elif x['type'] == FACTION:
            for lst in PLACES:
                for t in refs(x, lst):
                    if T(t) in SQUADS: via[t].add((s, f'placed by the towns of faction {s} ({lst})'))
            for lst in ('squads', 'squad default'):
                for t in refs(x, lst): listed.setdefault(t, s)
        elif x['type'] == CAMPAIGN:
            for t in refs(x, 'squads to use'):
                via[t].add((camp_owner.get(s), f'sent by campaign {s} "{x["name"]}" of {camp_owner.get(s)}'))
    for s, x in db.items():
        if x['type'] in (BIOME_GROUP, BIOMES, ROAD):
            for t in refs(x, 'homeless spawns') + refs(x, 'spawns'):
                if t in listed: via[t].add((listed[t], f'spawns outside towns ({s} "{x["name"]}"); first faction listing it: {listed[t]}'))
                else: via[t].add((WILDLIFE, f'spawns outside towns ({s} "{x["name"]}"); no faction lists it: Wildlife'))
        elif x['type'] == START:
            for t in refs(x, 'squad'): via[t].add(('PLAYER', f'game start {s} "{x["name"]}"'))
    referenced = {t for s, x in db.items() for lst in x['r'].values() for t in lst if t != s}

    def eff(t):
        if t not in referenced: return set()
        house = {(f, how) for f, how in via.get(t, ()) if how.startswith('housemates of')}
        direct = {(f, how) for f, how in via.get(t, ()) if not how.startswith('housemates of')}
        if own.get(t): return ({(own[t], 'own faction')} if direct or not house else set()) | house
        return direct | house
    changed = True
    while changed:
        changed = False
        for s in squads:
            x = db[s]
            for lst in ('housemates', 'slaves', 'prisoners', 'choosefrom list'):
                for t in refs(x, lst):
                    if T(t) not in SQUADS: continue
                    for f, how in eff(s):
                        k = (f, f'{lst} of {s} "{x["name"]}"')
                        if (lst == 'housemates' or not own.get(t)) and k not in via[t]: via[t].add(k); changed = True
    out = {}
    for c, x in db.items():
        if x['type'] != CHARACTER: continue
        out[c] = {'name': x['name'], 'record faction': [{'sid': f, 'name': N(f)} for f in refs(x, 'faction')], 'spawns': []}
    for s in squads:
        x = db[s]
        for lst in ('leader', 'squad', 'squad2', 'choosefrom list'):
            for c in refs(x, lst):
                if T(c) != CHARACTER: continue
                for f, how in sorted(eff(s), key=str):
                    out[c]['spawns'].append({'faction sid': f, 'faction': N(f) if f not in (None, 'PLAYER') else (f or 'UNRESOLVED'),
                                             'squad sid': s, 'squad': x['name'], 'as': lst, 'how': how})
    for c in out:
        names = []
        for e in out[c]['spawns']:
            if e['faction'] not in names: names.append(e['faction'])
        out[c]['factions'] = names
    tf = {s: {N(f) if f not in (None, 'PLAYER') else f for f, _ in eff(s)} for s in squads}
    return out, tf


def validate(save_dirs, tf, N):
    total = ok = 0; bad = collections.Counter(); other = collections.Counter(); templates = set()
    for d in save_dirs:
        for rtype, name, sid, flags, tables, refs in read_file(os.path.join(d, 'quick.save')):
            if rtype != PLATOON: continue
            t = tables['string'].get('squad template'); f = tables['string'].get('faction name')
            if not t or not f: other['no template or faction'] += 1; continue
            if t not in tf: other['template not in the base data (the player\'s squads, mods)'] += 1; continue
            if 'PLAYER' in tf[t] or t == 'blank squad': other["the player's own squads"] += 1; continue
            total += 1; templates.add(t)
            if f in tf[t] or (not tf[t] and f == 'Wildlife'): ok += 1
            else: bad[(os.path.basename(os.path.normpath(d)), t, N(t), f, '/'.join(sorted(str(x) for x in tf[t])))] += 1
    print(f'saved squads from base templates: {total}; saved faction is one worked out: {ok}; templates seen: {len(templates)}')
    for k, n in sorted(other.items()): print(f'  not checked, {k}: {n}')
    for k, n in sorted(bad.items()): print('  MISMATCH', k, n)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('kenshi'); ap.add_argument('--out', default='character-factions.json'); ap.add_argument('--validate', nargs='*', default=[])
    a = ap.parse_args()
    data_dir = os.path.join(a.kenshi, 'data')
    for fn in CORE:
        print(f'{fn}  sha256 {hashlib.sha256(open(os.path.join(data_dir, fn), "rb").read()).hexdigest()}')
    db = load(data_dir)
    out, tf = work_out(db)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    cnt = collections.Counter(len(v['factions']) for v in out.values())
    print(f'records {len(db)}, characters {len(out)}, by number of factions {sorted(cnt.items())}; written to {a.out}')
    if a.validate: validate(a.validate, tf, lambda s: db[s]['name'] if s in db else s)


if __name__ == '__main__':
    main()
