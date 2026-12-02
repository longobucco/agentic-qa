# Task-by-Task Comparison: O3 `pkgfix2` vs O3 `pkgfix3c` (361 OSWorld-Verified Tasks)

- **Generated (UTC)**: `2026-12-02T10:27:00Z` (`2026-12-02 11:27 CET`)
- **Purpose**: Descriptive infrastructure comparison across all `361` official OSWorld-Verified tasks under `null_agent` (zero LLM calls). Never used to select or modify E1.

## 1. Image Digest Verification
- **`pkgfix2` image**: `ghcr.io/longobucco/osworld-ab@sha256:d44d8858ae60adcc81db7d4c2241f0c8b2c910ee1a25479856b092169967c33b` (`n = 361`)
- **`pkgfix3c` image**: `ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e` (`n = 361`)
- **Confirmed distinct images**: **YES** (`sha256:d44d8858... != sha256:5d319f5fe...`).

## 2. Aggregate & Task-by-Task Agreement
- **Aggregate verdict counts (identical totals on both images)**:
  - `FAILURE`: `342/361` (`94.74%`)
  - `SUCCESS` (null-agent evaluator false positives): **`7/361` (`1.94%`)**
  - `EVAL_ERROR`: `11/361` (`3.05%`)
  - `ENVIRONMENT_ERROR`: `1/361` (`0.28%`)
- **Exact task-by-task verdict agreement**: **`357/361` (`98.89%`)** (`340` `FAILURE`, `6` `SUCCESS`, `10` `EVAL_ERROR`, `1` `ENVIRONMENT_ERROR`).
- **Shared null-agent `SUCCESS` false positives (`6` tasks on BOTH images)**: `3299584d` (`chrome`), `93eabf48` (`chrome`), `99146c54` (`chrome`), `28cc3b7e` (`os`), `4d117223` (`os`), `b6781586` (`os`).

## 3. Exact Task-by-Task Disagreements (`4/361` = `1.11%`)

| Task ID | App | `pkgfix2` Verdict | `pkgfix3c` Verdict | Cause / Evaluator Detail |
|---|---|---|---|---|
| `2cd43775-7085-45d8-89fa-9e35c0a915cf` | `libreoffice_impress` | `EVAL_ERROR` | `FAILURE` | `pkgfix2` hit `TypeError: expected str, bytes...` during eval; `pkgfix3c` ran `check_auto_saving_time -> 0.00`. |
| `9219480b-3aed-47fc-8bac-d2cffc5849f7` | `vscode` | `FAILURE` | `SUCCESS` | `check_python_file_by_test_suite`: `0.00` on `pkgfix2` vs `1.00` on `pkgfix3c` (image/package difference). |
| `dfac9ee8-9bc4-4cdc-b465-4a4bfcd2f397` | `thunderbird` | `FAILURE` | `EVAL_ERROR` | `pkgfix2` ran `check_csv -> 0.00`; `pkgfix3c` hit transient `_download_setup` upload failure during eval. |
| `ef9d12bd-bcee-4ba0-a40e-918400f43ddf` | `libreoffice_impress` | `SUCCESS` | `FAILURE` | `check_left_panel`: `1.00` on `pkgfix2` vs `0.00` on `pkgfix3c` (default LibreOffice Impress left-panel state). |
