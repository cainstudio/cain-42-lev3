# LEV-3 — should a research process spend its selection budget on breadth or fidelity?

**Verdict: `NOT_SUPPORTED`** · 40 sealed lineages · 0 model calls · AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL

## Why this study

LEV-2 found that the meta-dev score every LEV study uses to choose a research
configuration is a weak judge: rank correlation 0.346 with sealed performance, and its
top pick was the sealed best in only 8 of 24 lineages. LEV-3 asks whether, at equal
compute (18 world-evaluations), scoring fewer candidates on more independent worlds
picks better configurations than scoring more candidates on one world.

## Result

| arm | candidates x worlds | mean sealed AUC | mean regret vs best available |
|---|---|---|---|
| WIDE | 18 x 1 | 0.3995 | 0.0626 |
| WIDE6 | 6 x 1 | 0.3887 | 0.0417 |
| DEEP | 6 x 3 | 0.4074 | 0.0231 |
| DEEPER | 3 x 6 | 0.3876 | 0.0061 |

A uniform random pick among the 18 averages **0.3285**; the best of 18 averages **0.462**.
Selection fidelity (Spearman with sealed AUC on the same 6 candidates): one world **0.6079**, three worlds **0.7015**.

## The pre-registered gates

- **H1** — FAIL: mean +0.0079, 13/28 wins, p 0.714206, 95% CI [-0.0096, 0.026], Holm fail
- **H2** — FAIL: mean +0.0186, 10/14 wins, p 0.089783, 95% CI [0.0057, 0.0332], Holm fail
- **H3** — FAIL: mean -0.0197, 3/17 wins, p 0.998825, 95% CI [-0.0382, -0.0024], Holm fail
- **H4** — FAIL: mean +0.0936, 23/36 wins, p 0.066249, 95% CI [0.0112, 0.1828], Holm fail

## What this means

Fidelity **improves the ordering** (three-world Spearman 0.702 vs 0.608 one-world) and
**cuts regret against a cold pick roughly in half** (DEEP 0.023 vs WIDE 0.063), but it
does not clear the pre-registered significance gates: H1 p=0.714, H2 p=0.090, H4 p=0.066.
The verdict is **NOT_SUPPORTED** and the near-miss is published as such. A DEeper arm
(3 x 6) is *worse* than DEEP (H3 is negative), so there is an optimum in the middle, not
'more averaging is better'.

**Level E remains NOT PROVEN.** This study tests the selection step at equal compute;
it does not show that a better improver produces better future improvers. The next
experiment must make the produced artifact's quality the endpoint and carry it across
a generation boundary.
