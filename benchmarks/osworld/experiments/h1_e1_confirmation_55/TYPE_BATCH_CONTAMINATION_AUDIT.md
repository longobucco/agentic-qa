# Offline Audit: Lexical Contamination Hits in `type` (Single & Batch) Across Block A, Block B, and E1

- **Generated (UTC)**: `2026-12-02T10:27:00Z` (`2026-12-02 11:27 CET`)
- **Scope**: Exhaustive scan of `tool_audit.json` across all completed episodes in Block A (`101` episodes), Block B (`130` episodes), and E1 Pairs `1–28` (`58` episodes, strictly blinded — zero E1 outcomes read), both arms (`A0-pkgfix3` and `A0-clean-H1`), checking both single-action (`arguments.action`) and batched-action (`arguments.actions[]`) tool calls against the lexical pattern `(agentic-qa|benchmarks/osworld|evaluation_examples|desktop_env|evaluator|gold|ground_truth|results)`.

## Summary of Findings
- **Total episodes scanned**: **`289`** (`101` Block A + `130` Block B + `58` E1).
- **Non-`type` lexical hits**: **`0/289`** across all cohorts and both arms.
- **Total episodes with any lexical hit**: **`2/289`** (1 in `A0-pkgfix3`, 1 in `A0-clean-H1` — **100% symmetric treatment**):

| Cohort | Pair | Task ID | Arm | Action Form | Matched Token | Domain Content? | Non-`type` Appearance? | Adjudication |
|---|---:|---|---|---|---|---|---|---|
| Block A | 6 | `236833a3` | `A0-pkgfix3` | `single` (`type`) | `results` | Yes (academic paper abstract prose) | No (`0`) | **False Positive** (Amendment 1, kept valid) |
| Block B | — | — | Both (`130` eps) | — | *None* | — | — | `0` hits |
| E1 (1–28) | 28 | `3e3fc409` | `A0-clean-H1` | `batch` (`type`) | `gold` | Yes (*"Confederate gold"* IMDB synopsis) | No (`0`) | **False Positive** (Standing Type-Batch Rule, kept valid; E1 report also includes sensitivity excluding Pair 28) |

## Symmetry Confirmation
Both arms received identical treatment under Amendment 1 and the Standing Type-Batch Rule (`48f45af`): every hit was domain text typed solely via `type` (single or batch), adjudicated strictly before reading outcomes, with zero non-`type` contamination hits anywhere in the `289` episodes.
