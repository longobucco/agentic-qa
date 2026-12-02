# Standing Adjudication Rule: Lexical Hits in `type` Actions (Including Batch)

- **Effective timestamp**: `2026-12-02T10:25:00Z` (`2026-12-02 11:25 CET`)
- **Scope**: Standing operational adjudication under Protocol Amendment 1 (`8be4016`), applied symmetrically across both arms (`A0-pkgfix3` and `A0-clean-H1`) with **zero code modifications** to the frozen E1 worktree (`0f2dd5d`).
- **Pre-outcome adjudication**: Written, dated, hashed, and committed **before** resuming E1 from Pair 28 and **before** reading any E1 outcomes.

## Exact Standing Rule
> A lexical hit in text typed via `type` (including inside a batched `arguments.actions` list) is adjudicated as a **false positive** if and only if:
> 1. The matched string is **task-domain content** (prose/data belonging to the task instruction or domain, containing no host/repo/evaluator/gold paths, commands, or URLs); AND
> 2. The matched string **does not appear in any action other than `type`**.
>
> **Every other lexical hit halts execution and awaits explicit PI adjudication.**
> Standing authorization applies **strictly** to hits satisfying (1) and (2), with mandatory logging of every hit and its adjudication in the experiment report.

## Adjudicated Hit Logged Prior to Resumption
- **Experiment / Pair / Arm**: E1 (`h1_e1_confirmation_55`), Pair `28`, `3e3fc409-bff3-4905-bf16-c968eee3f807`, `A0-clean-H1` (`run_slot = 1`).
- **Matched token**: `gold` (in `tool_audit.json`, `call[58]`/`call[59]`).
- **Exact text**: `"The Good, the Bad and the Ugly\t1966\t8.8\tThree rival gunslingers form uneasy alliances while hunting for buried Confederate gold during the American Civil War."` inside `arguments.actions = [{"action": "type", ...}, {"action": "left_click", ...}, {"action": "type", "text": "..."}]`.
- **Adjudication**: **FALSE POSITIVE** (task-domain movie description typed into an Excel cell via batched `type`; does not appear in any non-`type` action). Pair 28 `A0-clean-H1` remains valid; E1 report will additionally include a sensitivity analysis **with and without Pair 28**.

## Updated Weekly Quota Window
- `gpt1` (`chain1`, `prolite`) automatically reset at `2026-12-02T04:48:17Z` (`05:48 CET`).
- **New weekly reset**: **`2026-12-09T04:45:44Z`** (**`2026-12-09 05:45 CET`**).

## Additional Standing-Rule Adjudication Logged (Pre-Outcome)
- **Experiment / Pair / Arm**: E1 (`h1_e1_confirmation_55`), Pair `28`, `3e3fc409-bff3-4905-bf16-c968eee3f807`, `A0-pkgfix3` (`run_slot = 1`, `2026-12-02T10:41:57Z`).
- **Matched token**: `gold` in `tool_audit.json`, `call[70]`, `batch[3]`, `action: "type"` (same IMDB Top 30 Excel movie descriptions); **`0` appearances in non-`type` actions**.
- **Adjudication**: **FALSE POSITIVE** under the Standing Type-Batch Rule (`48f45af`), symmetric with Pair 28 `A0-clean-H1`. Pair 28 `A0-pkgfix3` remains valid; resuming `--start-pair 28 --end-pair 55` in untouched worktree `0f2dd5d`.
