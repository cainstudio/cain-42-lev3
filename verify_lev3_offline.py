#!/usr/bin/env python3
"""Standalone LEV-3 verifier (stdlib + cryptography). Imports no CAIN code.
Checks manifest signature, file hashes, Merkle root, seed commitment and preregistration identity, then
recomputes every arm's choice from the recorded meta scores, every statistic, the Holm verdict and the summary
from LEV3_ROWS.json. Exit 0 only if every check passes. A signature proves integrity, not that the claim is true."""
import hashlib, json, math, random, sys
from pathlib import Path
D = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
ok = 0; bad = []
def chk(name, cond):
    global ok
    if cond: ok += 1
    else: bad.append(name)
def H(b): return hashlib.sha256(b).hexdigest()
man = json.loads((D / "MANIFEST.json").read_text())
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
body = json.dumps({k: v for k, v in man.items() if k != "signature"}, sort_keys=True, separators=(",", ":")).encode()
try:
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(man["public_key"])).verify(bytes.fromhex(man["signature"]), body); sig = True
except Exception: sig = False
chk("manifest signature", sig)
for f, h in man["files"].items(): chk(f"hash {f}", (D / f).exists() and H((D / f).read_bytes()) == h)
lv = [bytes.fromhex(man["files"][f]) for f in sorted(man["files"])]
while len(lv) > 1:
    if len(lv) % 2: lv.append(lv[-1])
    lv = [hashlib.sha256(lv[i] + lv[i + 1]).digest() for i in range(0, len(lv), 2)]
chk("merkle root", lv[0].hex() == man["merkle_root"] == (D / "MERKLE_ROOT.txt").read_text().strip())
pre = json.loads((D / "LEV3_PREREGISTRATION.json").read_text())
chk("prereg sha256 committed", H((D / "LEV3_PREREGISTRATION.json").read_bytes()) == man["prereg_sha256"])
seeds = json.loads((D / "LEV3_SEEDS_REVEALED.json").read_text())
chk("seed commitment", H(json.dumps(seeds).encode()) == pre["design"]["seeds_commitment"])
rb = (D / "LEV3_ROWS.json").read_bytes(); rows = json.loads(rb); res = json.loads((D / "LEV3_RESULT.json").read_text())
chk("rows sha256", H(rb) == res["rows_sha256"])
chk("40 lineages, one per committed seed", sorted(r["seed"] for r in rows) == sorted(seeds) and len(rows) == 40)
chk("18 distinct candidates and 18 sealed AUCs per lineage", all(len({json.dumps(c, sort_keys=True) for c in r["candidates"]}) == 18 and len(r["sealed_auc"]) == 18 for r in rows))
chk("meta matrix shape 18/6/6/3/3/3", all([len(x) for x in r["meta"]] == [18, 6, 6, 3, 3, 3] for r in rows))
ARMS = {"WIDE": (18, 1), "DEEP": (6, 3), "DEEPER": (3, 6), "WIDE6": (6, 1)}
def pick(r, k, w):
    sc = [sum(r["meta"][j][i] for j in range(w)) / w for i in range(k)]
    return max(range(k), key=lambda i: (sc[i], -i))
chk("every arm's choice recomputed from recorded meta scores", all(r["arms"][a]["choice"] == pick(r, *ARMS[a]) and r["arms"][a]["auc"] == r["sealed_auc"][r["arms"][a]["choice"]] for r in rows for a in ARMS))
chk("equal meta compute: 18 world-evaluations per arm", all(k * w == 18 for k, w in ARMS.values() if (k, w) != (6, 1)))
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2
        i = j + 1
    return r
def spear(a, b):
    ra, rb_ = rank(a), rank(b); n = len(a); ma, mb = sum(ra) / n, sum(rb_) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb_)); den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb_)) ** .5
    return num / den if den else 0.0
def sign_p(d):
    w = sum(1 for x in d if x > 0); n = sum(1 for x in d if x != 0)
    return (sum(math.comb(n, k) for k in range(w, n + 1)) / 2 ** n) if n else 1.0, w, n
def boot(d, B=10000):
    r = random.Random(20261130); m = sorted(sum(r.choice(d) for _ in d) / len(d) for _ in range(B))
    return [round(m[int(.025 * B)], 4), round(m[int(.975 * B)], 4)]
A = lambda a: [r["arms"][a]["auc"] for r in rows]
f1 = [spear([r["meta"][0][i] for i in range(6)], r["sealed_auc"][:6]) for r in rows]
f3 = [spear([sum(r["meta"][j][i] for j in range(3)) / 3 for i in range(6)], r["sealed_auc"][:6]) for r in rows]
T = {"H1": (A("DEEP"), A("WIDE")), "H2": (A("DEEP"), A("WIDE6")), "H3": (A("DEEPER"), A("DEEP")), "H4": (f3, f1)}
st = {}
for h, (a, b) in T.items():
    d = [x - y for x, y in zip(a, b)]; p, w, n = sign_p(d)
    st[h] = dict(mean_diff=round(sum(d) / len(d), 4), wins=w, non_ties=n, p=round(p, 6), ci95=boot(d))
order = sorted(st, key=lambda h: st[h]["p"]); alive = True
for i, h in enumerate(order):
    g = alive and st[h]["p"] <= 0.05 / (len(order) - i) and st[h]["mean_diff"] > 0; st[h]["holm_pass"] = g; alive = alive and g
for h in T: chk(f"{h} recomputed (mean, wins, p, CI, Holm)", st[h] == res["hypotheses"][h])
v = "FIDELITY_SUPPORTED" if st["H1"]["holm_pass"] and st["H4"]["holm_pass"] else ("PARTIAL" if st["H2"]["holm_pass"] or st["H4"]["holm_pass"] else "NOT_SUPPORTED")
chk("verdict", res["verdict"] == v == man["verdict"])
m = lambda x: round(sum(x) / len(x), 4)
chk("summary AUC means", res["summary"]["auc_mean"] == {a: m(A(a)) for a in ("WIDE", "WIDE6", "DEEP", "DEEPER")})
chk("summary fidelity", res["summary"]["fidelity_spearman"] == dict(one_world=m(f1), three_worlds=m(f3)))
chk("status line", man.get("status_line") == "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL")
chk("no model calls declared", man.get("model_calls") == 0)
print(json.dumps({"checks_passed": ok, "failed": bad, "verdict": res["verdict"]}))
sys.exit(1 if bad else 0)
