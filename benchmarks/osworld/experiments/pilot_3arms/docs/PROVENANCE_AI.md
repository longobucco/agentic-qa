# AI Assistance Provenance Note

AI coding and research assistant tools (Antigravity agentic assistant running Google Gemini models) were used in this experimental phase for the following roles:
- implementing experimental harness arms (`Spec-Anchor`, `RO-ACI`), model-free Daytona verification scripts, post-run gates, and unit tests;
- writing and executing serial orchestration launchers and offline aggregation/statistical scripts;
- drafting technical documentation, protocol summaries, and the English closure report.

Quantitative metrics in `docs/summary_metrics.json` and `docs/FINAL_REPORT.md` are computed programmatically from frozen JSONL manifests via `generate_closure_tables.py` and checked by automated unit tests.

Human author review of the final English documentation, closure report, and repository state has **not** yet been completed and is pending final review prior to any push or publication.
