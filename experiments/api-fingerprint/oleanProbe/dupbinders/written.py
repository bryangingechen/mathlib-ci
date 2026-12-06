"""PROBE: which of scan.lean's rows a person wrote, and which repeats a PR adds.

  written.py written ROWS CHECKOUT > written.tsv
      ROWS is scan.lean's output. Keeps the `hand` rows by declaration range `written` in
      modules under `Mathlib`, and marks each `decl` where its selection line declares its own
      name (`theorem`, `lemma`, `def`, `abbrev`, `instance`), `other` otherwise (`@[simps]`
      lemmas, aliases, structures' constructors). Columns: that mark, kind, name, module:line,
      the shared names, the source line.
  written.py new BASE HEAD
      BASE and HEAD are files.lean's output on the same modules of two sides. Prints each
      name whose shared names differ.

FINDINGS.md, *Binders that share a name*.
"""
import os
import re
import sys


def written(rows, root):
    out = {'decl': 0, 'other': 0}
    for line in open(rows):
        auto, prov, ln, kind, name, mod, shared = line.rstrip('\n').split('\t')
        if auto != 'hand' or prov != 'written' or not mod.startswith('Mathlib'):
            continue
        src = open(os.path.join(root, mod.replace('.', '/') + '.lean')).read().split('\n')
        s = src[int(ln) - 1]
        m = re.search(r'\b(theorem|lemma|def|abbrev|instance)\s+(\S+)', s)
        last = name.split('.')[-1].strip('«»')
        mark = 'decl' if m and m.group(2).split('.')[-1].strip('«»') == last else 'other'
        out[mark] += 1
        print('\t'.join([mark, kind, name, f'{mod}:{ln}', shared, s.strip()[:110]]))
    print(out, file=sys.stderr)


def new(base, head):
    def load(p):
        return {f[0]: f[2] for f in (l.rstrip('\n').split('\t') for l in open(p))}
    b, h = load(base), load(head)
    print(f'base {len(b)}, head {len(h)}', file=sys.stderr)
    for n in sorted(set(b) | set(h)):
        if b.get(n) != h.get(n):
            print(f'{n}\tbase: {b.get(n, "")}\thead: {h.get(n, "")}')


if __name__ == '__main__':
    {'written': written, 'new': new}[sys.argv[1]](*sys.argv[2:])
