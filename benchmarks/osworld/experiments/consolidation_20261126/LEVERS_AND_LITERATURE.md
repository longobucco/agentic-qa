# Evaluation of Candidate Levers and Primary Literature Verification

## 1. Evaluation of the Three Candidate Levers

### Lever A — Environment Capability Card (`e1card2` and Extensions)

- **Reconciliation of `X5`, `X10`, and `X12` denominators (`50` vs. `55`)**:
  - The `classF` set in `phase3_sets.json` contains `11` tasks × `5` runs = **`55` slots** (`99146c54`, `dbbf4b99`, `28cc3b7e`, `94d95f96`, `a4d98375`, `bedcedc4`, `e0df059f`, `ec4e3f68`, `f9be0997`, `937087b6`, `3ce045a0`).
  - In `X5` (`e1card`) and `X10` (`e1card2`), the contemporaneous `A0` run on `pkgfix3` covered only `10` of those `11` tasks (**`50` slots**, `14/50`), while `3ce045a0` had `0/5` only in the archived `X2` run (`0/0` in contemporaneous `A0`).
  - Therefore, paired comparisons against contemporaneous `A0` use denominator **`50`** (`A0: 14/50`, `e1card: 24/50`, `e1card2: 22/50`), whereas full `classF` totals including `3ce045a0` (`5/5` under both cards) use denominator **`55`** (`e1card: 29/55`, `e1card2: 27/55`, `code` in `X12`: `26/55`).
- **Observed evidence (non-interleaved exploratory runs)**:
  - `X5` (`e1card` v1): Associated with an observed improvement from `14/50` (`A0`) to `24/50` (`+20 pp` on shared `classF`), taking `bedcedc4`, `f9be0997`, and `3ce045a0` from `0/5` to `5/5` (`gsettings`/`dconf` used in `25/55` runs vs. `0/50` in `A0`), with `60/60` on `controls` and `-2%` mean cost, but `+2` extra false `DONE`s on infeasible task `5ca86c6f` (`27/30` vs. `29/30`).
  - `X10` (`e1card2`): Added the explicit no-workaround refusal clause (`arms.py`, lines 62–66). On `gpt-6-astra` (`145/145` judged runs): **`infeasible 30/30` (`0` false `DONE`)**, `classF` **`22/50`** (`27/55` with `3ce045a0`), `controls` **`59/60`**. Because `pkgfix3` exploratory trees were non-interleaved and recorded `harness_dirty: true` (`X22`), these gains are treated as **observed exploratory associations**, not yet interleaved confirmatory proof.
  - `X12` (`code` arm = `e1card2` + `run_command`): `Astra` used `run_command` in `47/55` (`85%`) of `classF` runs (median `86%` of steps) and `7/60` (`12%`) of `controls`, yet `code` scored **`26/55`** vs. `e1card2` **`27/55`** (`-1.8 pp`). Thus the observed gain over `A0` on `classF` was associated with `e1card2`, not with exposing a shell tool.
- **Structural scope and ceiling**: `e1card2` addresses tasks where missing GNOME GUI is misread as impossibility (`mechanism_applicable` stratum: `47` tasks = `13.0%` of the `361`-task benchmark). It does not address evaluator defects, live web blocks, missing schemas (`ec4e3f68`), or Office/GIMP content errors.

### Lever B — `A0-clean` (Protocol Hygiene, Declared Arm)

Components are kept strictly separable and declared as a distinct arm (never silently merged into `A0-pkgfix3`):
1. **`H1` — Tool-surface prohibition contract**: Targets the **`44` exact `FAILURE` slots** on `23` tasks in `pkgfix2` (`21` `clock__curr_time`, `14` `apply_patch`/`file_change`, `9` `exec.<dynamic>`), plus `4` occurrences in general screening Block 2 and `1` in focused screening (`82bc8d6a`). On non-violating runs of those `23` tasks, `Astra` passed **`40/71` (`56.3%`)**. Theoretical ceiling: **`+2.46 pp`** (`44/1,788`); probable effect: **`+1.1–1.6 pp`** (`~0%` cost delta). Exempting `clock` in the scorer is a measurement-rule change and is kept separate from prompt-level prohibition.
2. **`H2` — Prompt accuracy (`DISPLAY=:99` vs `:0`)**: Verified live in `daytona_probe_out/daytona_nomodel_report.json` (`DISPLAY=:99` active, `:0` fails). Typed in `56` historical runs (`BUG_REGISTER.md` `G8`); probable effect small (`+0.1–0.5 pp`).
3. **`H3` — Zero-step `DONE` / initial screenshot**: Negligible on `pkgfix3` (`0` occurrences across `155` pilot/screening runs; `11` broken sessions already handled by `inconclusive_rule.py`). Excluded.

### Lever C — Premature-`DONE` Content Errors (`O5`/`O7`)

- Three distinct lightweight mechanisms tested so far did not demonstrate a general gain on `gpt-6-astra`: `Spec-Anchor` (`STOP` in focused screening: `-1/24`, `5` regressions, `+45.66%` complete-cost overhead), `RO-ACI` (`STOP` in pilot: `+1/11`, `2/2` regressions), and `ARL v1` (`NO-GO` in offline audit: `0/12` verification triggers).
- This evidence indicates that **the specific lightweight prompt, read-only tool, and click-stall mechanisms tested so far are not demonstrated to transfer generally** on `gpt-6-astra`. It does **not** prove that all lightweight interventions for content errors are impossible; rather, any future candidate targeting `O5`/`O7` would require a substantially different mechanism supported by offline trajectory evidence prior to online runs.

---

## 2. Primary Literature Verification

All primary sources below were verified by checking their reported architectures, models, step budgets, and OSWorld evaluation protocols (distinguishing model training, multi-model pipelines, tool access, and single-model harnesses):

| Primary Source | Verified Findings & Protocol | Distinction (Training / Harness / Tools / Budget) | Transferability to Fixed `gpt-6-astra` |
| :--- | :--- | :--- | :--- |
| **Agent S2** (Agashe et al., Apr 2025, `arXiv:2504.00906`) | Compositional generalist-specialist architecture using Mixture-of-Grounding (specialized visual/structural grounding models) + Proactive Hierarchical Planning (PHP). On OSWorld with Claude 3.7 Sonnet: **`27.0%`** at 15 steps (`+4.3 pp` / `+18.9%` relative) and **`34.5%`** at 50 steps (`+8.5 pp` / `+32.7%` relative). | **Multi-model pipeline + specialized grounding models** at 15/50 steps (not a single-model fixed-budget prompt harness). | Shows that accurate environment/UI grounding helps planning, but the multi-model specialist grounding stack does not transfer under a single-model fixed-budget constraint. |
| **OSWorld-Human** (Abhyankar et al., Jun 2025, `arXiv:2506.16042`) | Manually annotated human reference trajectories on OSWorld. Shows frontier agents take **`1.4x–2.7x`** more steps than humans due to redundant reflection and meandering navigation. | **Efficiency benchmark** measuring step/latency overhead across agents. | Explains why verbose always-on checklists (`Spec-Anchor`) inflate step count and cost (`+45.66%` on focused screening), favoring concise factual context (`e1card2`). Does not by itself prove that lightweight verification cannot work if tightly targeted. |
| **CoAct-1** (Aug 2025, `arXiv:2508.03923`) | Multi-agent Orchestrator routing between a GUI Operator and a Programmer Agent executing Python/Bash scripts. Reported **`60.76%`** on OSWorld with **`10.15`** average steps. | **Multi-agent architecture + unconstrained coding actions**. | Local evidence (`X12`: `run_command` next to `e1card2`) showed `-1.8 pp` (`26/55` vs. `27/55`) despite `85%` adoption on `classF`, suggesting that once `gpt-6-astra` knows the terminal route via `e1card2`, adding a dedicated shell tool yields no additional pass-rate gain. |
| **Jedi / OSWorld-G** (`arXiv:2505.13227`, May 2025) & **UI-TARS** (`arXiv:2501.12326`, Jan 2025) | `Jedi` scales synthetic UI grounding data to **`4M` examples** (`Jedi-3B/7B`) and introduces `OSWorld-G` (`564` annotated grounding samples); `UI-TARS` trains native end-to-end GUI models from raw screenshots. | **Model training / fine-tuning** (weight updates), not fixed-model harness design. | Demonstrates that fine-grained layout/manipulation accuracy benefits from grounding training; cannot be directly transferred to frozen `gpt-6-astra` weights, though it does not rule out future harness-level improvements. |
