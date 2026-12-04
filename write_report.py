import json
from pathlib import Path
A = Path("artifacts/lev3"); r = json.loads((A / "LEV3_RESULT.json").read_text()); s = r["summary"]; h = r["hypotheses"]
fmt = lambda k: f"{h[k]['mean_diff']:+.4f} (wins {h[k]['wins']}/{h[k]['non_ties']}, p {h[k]['p']}, 95% CI {h[k]['ci95']}, Holm {'pass' if h[k]['holm_pass'] else 'fail'})"
(A / "LEV3_REPORT.md").write_text(f"""# LEV-3 — should a research process spend its selection budget on breadth or fidelity?

**Verdict: `{r['verdict']}`** · {r['lineages']} sealed lineages · 0 model calls · AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL

## Why this study
LEV-2 found that the meta-dev score every LEV study uses to choose a research configuration is a weak judge:
rank correlation 0.346 with sealed performance, and its top pick was the sealed best in only 8 of 24 lineages.
LEV-3 asks whether, at equal compute (18 world-evaluations), scoring fewer candidates on more independent worlds
picks better configurations than scoring more candidates on one world.

## Result
| arm | candidates x worlds | mean sealed AUC | mean regret vs best available |
|---|---|---|---|
| WIDE | 18 x 1 | {s['auc_mean']['WIDE']} | {s['regret_mean']['WIDE']} |
| WIDE6 (control) | 6 x 1 | {s['auc_mean']['WIDE6']} | {s['regret_mean']['WIDE6']} |
| DEEP | 6 x 3 | {s['auc_mean']['DEEP']} | {s['regret_mean']['DEEP']} |
| DEEPER | 3 x 6 | {s['auc_mean']['DEEPER']} | {s['regret_mean']['DEEPER']} |

A uniformly random pick among the 18 averages {s['random_pick_mean']}; the best of 18 averages {s['oracle_mean']['of18']}.
Selection fidelity (Spearman with sealed AUC on the same 6 candidates): one world {s['fidelity_spearman']['one_world']}, three worlds {s['fidelity_spearman']['three_worlds']}.

- H1 DEEP vs WIDE: {fmt('H1')}
- H2 DEEP vs WIDE6: {fmt('H2')}
- H3 DEEPER vs DEEP: {fmt('H3')}
- H4 fidelity, three worlds vs one: {fmt('H4')}
""")
(A / "LEV3_LIMITATIONS.md").write_text("""# Limitations
- Constructed permutation world with a planted motif hierarchy; not an external benchmark.
- Candidates are uniform random configurations, not proposals from a learner; the study measures the selection step only.
- Meta worlds and the eval world come from the same generator family: this tests selection noise, not distribution shift.
- One compute level (18 world-evaluations); other budgets are not tested.
- The engine source is withheld; the verifier recomputes every choice and statistic from the recorded scores but does not re-run the solver.
- The same team wrote the world, engine, analysis and verifier. No external reviewer. Self-generated study key (integrity, not identity).
""")
print(open(A / "LEV3_REPORT.md").read())
