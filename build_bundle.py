import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization as S
A = Path("artifacts/lev3"); B = Path("clawx-site/evidence/lev3-selection-fidelity-2026-11-30"); KP = Path("/root/.cain-lev3/study_key.pem")
if not KP.exists():
    KP.write_bytes(Ed25519PrivateKey.generate().private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, S.NoEncryption())); os.chmod(KP, 0o600)
key = S.load_pem_private_key(KP.read_bytes(), None)
pub = key.public_key().public_bytes(S.Encoding.Raw, S.PublicFormat.Raw).hex()
B.mkdir(parents=True, exist_ok=True)
for f in B.iterdir(): f.unlink()
for f in ("LEV3_PREREGISTRATION.json", "LEV3_ROWS.json", "LEV3_RESULT.json", "LEV3_REPORT.md", "LEV3_LIMITATIONS.md", "verify_lev3_offline.py"):
    shutil.copy(A / f, B / f)
(B / "LEV3_SEEDS_REVEALED.json").write_text((A / "SALTS.private.json").read_text())
(B / "README.md").write_text((A / "LEV3_REPORT.md").read_text() + "\n\nVerify: `python3 -I verify_lev3_offline.py .` (stdlib + cryptography; imports no CAIN code).\n")
H = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
files = {f.name: H(f) for f in sorted(B.iterdir())}
lv = [bytes.fromhex(files[f]) for f in sorted(files)]
while len(lv) > 1:
    if len(lv) % 2: lv.append(lv[-1])
    lv = [hashlib.sha256(lv[i] + lv[i + 1]).digest() for i in range(0, len(lv), 2)]
res = json.loads((A / "LEV3_RESULT.json").read_text())
man = dict(schema="cain42.lev3.manifest.v1", study="LEV-3 selection fidelity vs breadth", verdict=res["verdict"], files=files, merkle_root=lv[0].hex(),
           prereg_sha256=H(B / "LEV3_PREREGISTRATION.json"), public_key=pub, status_line="AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL", model_calls=0)
man["signature"] = key.sign(json.dumps(man, sort_keys=True, separators=(",", ":")).encode()).hex()
(B / "MANIFEST.json").write_text(json.dumps(man, indent=1)); (B / "MERKLE_ROOT.txt").write_text(lv[0].hex() + "\n")
t = Path(tempfile.mkdtemp()); shutil.copytree(B, t / "b")
r = subprocess.run([sys.executable, "-I", "verify_lev3_offline.py", "."], cwd=t / "b", capture_output=True, text=True); print("clean copy:", r.stdout.strip(), r.returncode)
def tamper(name, fn):
    d = Path(tempfile.mkdtemp()) / "b"; shutil.copytree(B, d); fn(d)
    return name, subprocess.run([sys.executable, "-I", "verify_lev3_offline.py", "."], cwd=d, capture_output=True).returncode != 0
def edit(f, g):
    def fn(d): p = d / f; p.write_text(g(p.read_text()))
    return fn
def resign(d, mut):  # semantic mutation with a re-signed manifest: only recomputation can catch it
    mut(d); fs = {f.name: H(f) for f in sorted(d.iterdir()) if f.name not in ("MANIFEST.json", "MERKLE_ROOT.txt")}
    l = [bytes.fromhex(fs[f]) for f in sorted(fs)]
    while len(l) > 1:
        if len(l) % 2: l.append(l[-1])
        l = [hashlib.sha256(l[i] + l[i + 1]).digest() for i in range(0, len(l), 2)]
    m = json.loads((d / "MANIFEST.json").read_text()); m.pop("signature"); m["files"] = fs; m["merkle_root"] = l[0].hex()
    m["signature"] = key.sign(json.dumps(m, sort_keys=True, separators=(",", ":")).encode()).hex()
    (d / "MANIFEST.json").write_text(json.dumps(m)); (d / "MERKLE_ROOT.txt").write_text(l[0].hex())
def flip_verdict(d):
    r = json.loads((d / "LEV3_RESULT.json").read_text()); r["verdict"] = "FIDELITY_SUPPORTED" if r["verdict"] != "FIDELITY_SUPPORTED" else "NOT_SUPPORTED"; (d / "LEV3_RESULT.json").write_text(json.dumps(r))
def bump_auc(d):
    rows = json.loads((d / "LEV3_ROWS.json").read_text()); rows[0]["arms"]["DEEP"]["auc"] += 0.05
    (d / "LEV3_ROWS.json").write_text(json.dumps(rows)); r = json.loads((d / "LEV3_RESULT.json").read_text())
    r["rows_sha256"] = H(d / "LEV3_ROWS.json"); (d / "LEV3_RESULT.json").write_text(json.dumps(r))
def swap_choice(d):
    rows = json.loads((d / "LEV3_ROWS.json").read_text()); a = rows[3]["arms"]["WIDE"]; a["choice"] = (a["choice"] + 1) % 18; a["auc"] = rows[3]["sealed_auc"][a["choice"]]
    (d / "LEV3_ROWS.json").write_text(json.dumps(rows)); r = json.loads((d / "LEV3_RESULT.json").read_text()); r["rows_sha256"] = H(d / "LEV3_ROWS.json"); (d / "LEV3_RESULT.json").write_text(json.dumps(r))
def drop_row(d):
    rows = json.loads((d / "LEV3_ROWS.json").read_text())[:-1]; (d / "LEV3_ROWS.json").write_text(json.dumps(rows))
    r = json.loads((d / "LEV3_RESULT.json").read_text()); r["rows_sha256"] = H(d / "LEV3_ROWS.json"); (d / "LEV3_RESULT.json").write_text(json.dumps(r))
def p_value(d):
    r = json.loads((d / "LEV3_RESULT.json").read_text()); r["hypotheses"]["H1"]["p"] = 0.0001; (d / "LEV3_RESULT.json").write_text(json.dumps(r))
cases = [tamper("byte flip in rows", edit("LEV3_ROWS.json", lambda s: s.replace("0.", "0.9", 1))),
         tamper("verdict flip (unsigned)", edit("LEV3_RESULT.json", lambda s: s.replace('"verdict"', '"verdict_x"', 1))),
         tamper("missing file", lambda d: (d / "LEV3_PREREGISTRATION.json").unlink()),
         tamper("forged signature", edit("MANIFEST.json", lambda s: s.replace('"signature": "', '"signature": "00', 1)))]
cases += [tamper(f"re-signed: {n}", lambda d, f=f: resign(d, f)) for n, f in [("verdict flip", flip_verdict), ("DEEP auc +0.05", bump_auc), ("swapped WIDE choice", swap_choice), ("dropped lineage", drop_row), ("forged H1 p", p_value)]]
print(json.dumps(dict(tamper=[c for c in cases], rejected=sum(c[1] for c in cases), total=len(cases))))
json.dump(dict(rejected=sum(c[1] for c in cases), total=len(cases), cases=cases), open(A / "LEV3_TAMPER.json", "w"), indent=1)
