"""Compare a parsed program against a hand-checked one, entry by entry."""
import re
import sys


def load(path):
    entries, ev, heat = {}, None, None
    for line in open(path):
        p = line.rstrip("\n").split("|")
        if p[0] in ("E", "R"):
            ev = p[1].split()[0]
        elif p[0] == "H":
            heat = p[1].split()[1]
        elif p[0] in ("L", "T"):
            entries[(ev, heat, p[1], p[2])] = tuple(p[3:]) if p[-1] else tuple(p[3:-1])
        elif p[0] == "M":
            entries[(ev, heat, "M", p[1])] = (p[2],)
    return entries


truth, got = load(sys.argv[1]), load(sys.argv[2])
missing = sorted(set(truth) - set(got))
extra = sorted(set(got) - set(truth))
diff = sorted(k for k in set(truth) & set(got) if truth[k] != got[k])
print(f"truth {len(truth)}  parsed {len(got)}  exact {len(truth) - len(missing) - len(diff)}")
for k in missing:
    print("MISSING", k, truth[k])
for k in extra:
    print("EXTRA  ", k, got[k])
for k in diff:
    print("DIFF   ", k, truth[k], "->", got[k])
