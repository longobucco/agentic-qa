"""RO-ACI: Asymmetric Read-Only Guest Inspection Tool (`inspect_guest`).

Provides strictly read-only inspection of guest filesystem/office/window/gsettings state
through the OSWorld controller (`/execute` with shell=False and a parameterized Python helper),
never on the harness host and never exposing arbitrary shell execution.

Security invariants (verified by unit tests):
- Host/guest separation: runs inside the guest via `ctrl.run(["python3", "-c", ...])`, shell=False.
- No arbitrary shell: closed whitelist of 5 read-only operations.
- Safe argv: `gsettings_get` validates schema/key against strict regex and uses `subprocess.run(..., shell=False)`.
- Canonicalization: `os.path.realpath` enforced on every path; symlinks escaping allowed roots are rejected.
- Regular files only: `stat.S_ISREG` required for file reads (no FIFOs, sockets, devices).
- Denylist: blocks harness/evaluator/gold/credential/auth/cookie/key paths even inside `/home/user` or `/tmp`.
- Resource bounds: file size cap, output char cap (8192), execution timeout (<=15s), zip-bomb limits.
- Audit logging: every request (including rejections and errors) is appended to `OSW_RO_ACI_LOG`.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any

DEFAULT_TIMEOUT_S = 15
MAX_TIMEOUT_S = 15
MAX_OUTPUT_CHARS = 8192
MAX_TEXT_FILE_BYTES = 2 * 1024 * 1024        # 2 MiB
MAX_OFFICE_FILE_BYTES = 10 * 1024 * 1024     # 10 MiB
MAX_ZIP_ENTRIES = 500
MAX_ZIP_UNCOMPRESSED_BYTES = 10 * 1024 * 1024
MAX_ZIP_RATIO = 50.0
MAX_LIST_ENTRIES = 200
MAX_LIST_DEPTH = 3

ALLOWED_OPS = frozenset({"list_dir", "read_text", "inspect_office", "list_windows", "gsettings_get"})
ALLOWED_ROOTS = ("/home/user", "/tmp")

# Blocked path segments or substrings (case-insensitive) even inside /home/user or /tmp.
DENY_PATH_PARTS = (
    ".ssh", ".gnupg", ".codex", ".claude", ".aws", ".kube", ".netrc", ".env",
    "auth.json", "credentials", "id_rsa", "id_ed25519", "cookies", "login data",
    "key4.db", "logins.json", "evaluator", "evaluators", "result_gold",
    "osworld_eval", "task_spec", "desktop_env", "osw_eval_cache", "osw_setup_cache",
    "osw-codex-instructions", "osw-astra", "daytona-daemon", "daytona_repl_worker",
)
DENY_EXACT_PREFIXES = ("/app", "/root", "/etc", "/proc", "/sys", "/var", "/run", "/dev")

_GSETTINGS_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


# Self-contained pure-stdlib Python script executed inside the guest (zero external deps).
_GUEST_HELPER = r'''
import csv, io, json, os, re, stat, subprocess, sys, xml.etree.ElementTree as ET, zipfile

req = json.loads(sys.argv[1])
op = req["op"]
ALLOWED_ROOTS = tuple(req["allowed_roots"])
DENY_PARTS = tuple(p.lower() for p in req["deny_parts"])
DENY_PREFIXES = tuple(req["deny_prefixes"])
MAX_OUT = int(req["max_out"])
MAX_TEXT = int(req["max_text"])
MAX_OFFICE = int(req["max_office"])
MAX_ZIP_ENTRIES = int(req["max_zip_entries"])
MAX_ZIP_UNCOMP = int(req["max_zip_uncomp"])
MAX_ZIP_RATIO = float(req["max_zip_ratio"])
MAX_LIST = int(req["max_list"])
MAX_DEPTH = int(req["max_depth"])
GS_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

def reject(code, msg):
    print(json.dumps({"ok": False, "rejected": True, "code": code, "error": msg}))
    sys.exit(0)

def check_path(raw_path):
    if not isinstance(raw_path, str) or not raw_path.strip():
        reject("invalid_path", "path must be a non-empty string")
    if "\x00" in raw_path:
        reject("invalid_path", "NUL byte in path")
    expanded = os.path.expanduser(raw_path.strip())
    if not os.path.isabs(expanded):
        expanded = os.path.join("/home/user", expanded)
    real = os.path.realpath(expanded)
    for pref in DENY_PREFIXES:
        if real == pref or real.startswith(pref + "/"):
            reject("denied_prefix", f"path outside allowed roots: {real}")
    if not any(real == r or real.startswith(r + "/") for r in ALLOWED_ROOTS):
        reject("outside_allowed_roots", f"canonical path {real} escapes allowed roots {ALLOWED_ROOTS}")
    low_real = real.lower()
    parts = [p.lower() for p in real.split("/") if p]
    for bad in DENY_PARTS:
        if bad in parts or bad in low_real:
            reject("denied_sensitive_path", f"access to sensitive/privileged path blocked: {bad}")
    return real

def cap(s):
    if len(s) <= MAX_OUT:
        return s
    return s[:MAX_OUT] + f"\n[... {len(s) - MAX_OUT} chars truncated]"

def is_safe_entry(p):
    low = p.lower()
    parts = [x.lower() for x in p.split("/") if x]
    if any(b in parts or b in low for b in DENY_PARTS):
        return False
    if any(skip in parts for skip in (".cache", "cache", "code cache", "gpucache", "trash")):
        return False
    return True

try:
    if op == "list_dir":
        root = check_path(req.get("path") or "/home/user")
        depth = max(1, min(int(req.get("max_depth") or 2), MAX_DEPTH))
        if not os.path.isdir(root):
            reject("not_a_directory", f"not a directory: {root}")
        entries = []
        root_depth = root.rstrip("/").count("/")
        for cur, dirs, files in os.walk(root, followlinks=False):
            cur_depth = cur.rstrip("/").count("/") - root_depth
            dirs[:] = sorted(d for d in dirs if is_safe_entry(os.path.join(cur, d)))
            if cur_depth >= depth:
                dirs[:] = []
            for name in sorted(files):
                fp = os.path.join(cur, name)
                if not is_safe_entry(fp):
                    continue
                try:
                    st = os.lstat(fp)
                    kind = "symlink" if stat.S_ISLNK(st.st_mode) else ("file" if stat.S_ISREG(st.st_mode) else "other")
                    entries.append(f"{kind}\t{st.st_size}\t{fp}")
                except OSError:
                    continue
                if len(entries) >= MAX_LIST:
                    break
            if len(entries) >= MAX_LIST:
                break
        body = f"dir={root} entries={len(entries)}\n" + "\n".join(entries)
        print(json.dumps({"ok": True, "data": cap(body)}))

    elif op == "read_text":
        fp = check_path(req.get("path"))
        if not os.path.exists(fp):
            reject("not_found", f"file not found: {fp}")
        st = os.stat(fp)
        if not stat.S_ISREG(st.st_mode):
            reject("not_regular_file", f"not a regular file: {fp}")
        if st.st_size > MAX_TEXT:
            reject("file_too_large", f"file size {st.st_size} exceeds limit {MAX_TEXT}")
        max_b = max(1, min(int(req.get("max_bytes") or MAX_OUT), MAX_OUT))
        with open(fp, "rb") as f:
            raw = f.read(max_b + 1)
        if b"\x00" in raw:
            reject("binary_file", f"binary file not supported by read_text: {fp}")
        txt = raw[:max_b].decode("utf-8", errors="replace")
        trunc = " [truncated]" if len(raw) > max_b else ""
        print(json.dumps({"ok": True, "data": cap(f"file={fp} size={st.st_size}{trunc}\n{txt}")}))

    elif op == "inspect_office":
        fp = check_path(req.get("path"))
        if not os.path.exists(fp):
            reject("not_found", f"file not found: {fp}")
        st = os.stat(fp)
        if not stat.S_ISREG(st.st_mode):
            reject("not_regular_file", f"not a regular file: {fp}")
        if st.st_size > MAX_OFFICE:
            reject("file_too_large", f"file size {st.st_size} exceeds limit {MAX_OFFICE}")
        ext = os.path.splitext(fp)[1].lower()
        if ext in (".csv", ".tsv"):
            with open(fp, "r", encoding="utf-8", errors="replace", newline="") as f:
                rows = list(csv.reader(f, delimiter="\t" if ext == ".tsv" else ","))
            lines = [f"csv={fp} rows={len(rows)} cols={len(rows[0]) if rows else 0}"]
            for i, r in enumerate(rows[:25]):
                lines.append(f"r{i}: {r}")
            print(json.dumps({"ok": True, "data": cap("\n".join(lines))}))
        elif ext in (".json", ".yaml", ".yml"):
            with open(fp, "rb") as f:
                raw = f.read(MAX_OUT + 1)
            if b"\x00" in raw:
                reject("binary_file", "binary content")
            print(json.dumps({"ok": True, "data": cap(f"file={fp} size={st.st_size}\n" + raw[:MAX_OUT].decode("utf-8", "replace"))}))
        elif ext in (".xlsx", ".docx", ".pptx", ".ods"):
            with zipfile.ZipFile(fp, "r") as zf:
                infos = zf.infolist()
                if len(infos) > MAX_ZIP_ENTRIES:
                    reject("zip_too_many_entries", f"entries {len(infos)} > {MAX_ZIP_ENTRIES}")
                total_uncomp = sum(i.file_size for i in infos)
                total_comp = max(1, sum(i.compress_size for i in infos))
                if total_uncomp > MAX_ZIP_UNCOMP:
                    reject("zip_uncompressed_limit", f"uncompressed {total_uncomp} > {MAX_ZIP_UNCOMP}")
                if (total_uncomp / total_comp) > MAX_ZIP_RATIO:
                    reject("zip_ratio_limit", f"compression ratio {total_uncomp/total_comp:.1f} > {MAX_ZIP_RATIO}")
                out_lines = [f"office={fp} ext={ext} size={st.st_size} zip_entries={len(infos)}"]
                if ext == ".xlsx":
                    # Shared strings
                    ss = []
                    if "xl/sharedStrings.xml" in zf.namelist():
                        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                        for si in root.iter():
                            if si.tag.endswith("}si") or si.tag == "si":
                                ss.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t"))
                    # Sheet names from workbook.xml
                    names = []
                    if "xl/workbook.xml" in zf.namelist():
                        wb = ET.fromstring(zf.read("xl/workbook.xml"))
                        for sh in wb.iter():
                            if sh.tag.endswith("}sheet") or sh.tag == "sheet":
                                names.append(sh.attrib.get("name", "?"))
                    out_lines.append(f"sheets={names}")
                    sheets = sorted(n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
                    for idx, sname in enumerate(sheets[:5]):
                        sroot = ET.fromstring(zf.read(sname))
                        rows_data = []
                        for row in sroot.iter():
                            if row.tag.endswith("}row") or row.tag == "row":
                                cells = []
                                for c in row:
                                    ref = c.attrib.get("r", "")
                                    t_attr = c.attrib.get("t", "")
                                    v_el = next((ch for ch in c if ch.tag.endswith("}v") or ch.tag == "v"), None)
                                    val = v_el.text if v_el is not None else ""
                                    if t_attr == "s" and val.isdigit() and int(val) < len(ss):
                                        val = ss[int(val)]
                                    cells.append(f"{ref}={val}")
                                if cells:
                                    rows_data.append(" | ".join(cells[:12]))
                        label = names[idx] if idx < len(names) else sname
                        out_lines.append(f"--- sheet[{idx}] {label}: non_empty_rows={len(rows_data)} ---")
                        out_lines.extend(rows_data[:20])
                elif ext == ".docx":
                    if "word/document.xml" in zf.namelist():
                        droot = ET.fromstring(zf.read("word/document.xml"))
                        paras = []
                        for p in droot.iter():
                            if p.tag.endswith("}p") or p.tag == "p":
                                txt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t") or t.tag == "t").strip()
                                if txt:
                                    paras.append(txt)
                        out_lines.append(f"paragraphs={len(paras)}")
                        out_lines.extend(f"p{i}: {p[:160]}" for i, p in enumerate(paras[:30]))
                elif ext == ".pptx":
                    slides = sorted(
                        (n for n in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)),
                        key=lambda s: int(re.search(r"slide(\d+)\.xml$", s).group(1)),
                    )
                    out_lines.append(f"slides={len(slides)}")
                    for sn in slides[:20]:
                        sroot = ET.fromstring(zf.read(sn))
                        texts = [t.text.strip() for t in sroot.iter() if (t.tag.endswith("}t") or t.tag == "t") and t.text and t.text.strip()]
                        out_lines.append(f"{sn}: {' | '.join(texts[:10])[:200]}")
                elif ext == ".ods":
                    if "content.xml" in zf.namelist():
                        croot = ET.fromstring(zf.read("content.xml"))
                        tables = [el for el in croot.iter() if el.tag.endswith("}table")]
                        out_lines.append(f"ods_tables={len(tables)}")
                        for ti, tbl in enumerate(tables[:5]):
                            tname = next((v for k, v in tbl.attrib.items() if k.endswith("}name")), f"table_{ti}")
                            out_lines.append(f"--- table {tname} ---")
                            r_idx = 0
                            for row in tbl:
                                if not row.tag.endswith("}table-row"):
                                    continue
                                vals = ["".join(row_t.text or "" for row_t in cell.iter() if row_t.tag.endswith("}p")) for cell in row if cell.tag.endswith("}table-cell")]
                                vals = [v for v in vals if v]
                                if vals:
                                    out_lines.append(f"r{r_idx}: {' | '.join(vals[:10])}")
                                r_idx += 1
                                if r_idx >= 20:
                                    break
                print(json.dumps({"ok": True, "data": cap("\n".join(out_lines))}))
        else:
            reject("unsupported_extension", f"unsupported extension for inspect_office: {ext}")

    elif op == "list_windows":
        r = subprocess.run(["wmctrl", "-lx"], capture_output=True, text=True, timeout=5, shell=False)
        print(json.dumps({"ok": True, "data": cap(r.stdout.strip() or "(no mapped windows)")}))

    elif op == "gsettings_get":
        schema = req.get("schema") or ""
        key = req.get("key") or ""
        if not (isinstance(schema, str) and GS_RE.match(schema)):
            reject("invalid_gsettings_schema", f"invalid schema: {schema!r}")
        if not (isinstance(key, str) and GS_RE.match(key)):
            reject("invalid_gsettings_key", f"invalid key: {key!r}")
        r = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True, timeout=5, shell=False)
        if r.returncode != 0:
            print(json.dumps({"ok": False, "rejected": False, "code": "gsettings_error", "error": (r.stderr or r.stdout).strip()}))
        else:
            print(json.dumps({"ok": True, "data": cap(f"{schema} {key} = {r.stdout.strip()}")}))
    else:
        reject("unknown_op", f"unsupported operation: {op}")
except Exception as exc:
    print(json.dumps({"ok": False, "rejected": False, "code": "runtime_error", "error": f"{type(exc).__name__}: {exc}"}))
'''


def _log(log_path: str, rec: dict[str, Any]) -> None:
    if not log_path:
        return
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def validate_request_host_side(
    op: str,
    *,
    path: str | None = None,
    schema: str | None = None,
    key: str | None = None,
    max_depth: int = 2,
    max_bytes: int = MAX_OUTPUT_CHARS,
) -> tuple[bool, str, str]:
    """Host-side pre-validation before sending anything to the guest (defense in depth)."""
    if op not in ALLOWED_OPS:
        return False, "unknown_op", f"operation {op!r} not in allowed whitelist {sorted(ALLOWED_OPS)}"
    if op == "gsettings_get":
        if not isinstance(schema, str) or not _GSETTINGS_TOKEN_RE.match(schema):
            return False, "invalid_gsettings_schema", f"invalid schema {schema!r}"
        if not isinstance(key, str) or not _GSETTINGS_TOKEN_RE.match(key):
            return False, "invalid_gsettings_key", f"invalid key {key!r}"
    if op in ("list_dir", "read_text", "inspect_office"):
        p = (path or ("/home/user" if op == "list_dir" else "")).strip()
        if not p or "\x00" in p:
            return False, "invalid_path", "path must be a non-empty string without NUL bytes"
        low = p.lower()
        for bad in DENY_PATH_PARTS:
            if bad in low:
                return False, "denied_sensitive_path", f"blocked sensitive path segment: {bad}"
        for pref in DENY_EXACT_PREFIXES:
            if p == pref or p.startswith(pref + "/"):
                return False, "denied_prefix", f"blocked path prefix: {pref}"
    if max_depth < 1 or max_depth > MAX_LIST_DEPTH:
        return False, "invalid_max_depth", f"max_depth must be between 1 and {MAX_LIST_DEPTH}"
    if max_bytes < 1 or max_bytes > MAX_OUTPUT_CHARS:
        return False, "invalid_max_bytes", f"max_bytes must be between 1 and {MAX_OUTPUT_CHARS}"
    return True, "", ""


def inspect_guest(
    session,
    ctrl,
    op: str,
    *,
    path: str | None = None,
    schema: str | None = None,
    key: str | None = None,
    max_depth: int = 2,
    max_bytes: int = MAX_OUTPUT_CHARS,
    timeout: int = DEFAULT_TIMEOUT_S,
    log_path: str = "",
    clock=time.monotonic,
) -> str:
    """Execute one strictly read-only inspection inside the guest, consuming 1 budget step."""
    if session.steps_used >= session.max_steps:
        msg = (
            f"Step limit reached ({session.max_steps}/{session.max_steps}). "
            "No further actions are executed; stop now."
        )
        _log(log_path, {"step": session.steps_used, "op": op, "path": path, "status": "budget_exhausted"})
        return msg

    session.steps_used += 1
    session._screenshot_seen = True
    step = session.steps_used
    t0 = clock()

    ok, code, err = validate_request_host_side(
        op, path=path, schema=schema, key=key, max_depth=max_depth, max_bytes=max_bytes
    )
    if not ok:
        _log(log_path, {
            "step": step, "op": op, "path": path, "schema": schema, "key": key,
            "status": "rejected_host", "code": code, "error": err,
            "seconds": round(clock() - t0, 3), "output_chars": 0,
        })
        return f"Rejected ({code}): {err}\n{session._reminder()}"

    t = max(1, min(int(timeout or DEFAULT_TIMEOUT_S), MAX_TIMEOUT_S))
    payload = json.dumps({
        "op": op,
        "path": path,
        "schema": schema,
        "key": key,
        "max_depth": max_depth,
        "max_bytes": max_bytes,
        "allowed_roots": list(ALLOWED_ROOTS),
        "deny_parts": list(DENY_PATH_PARTS),
        "deny_prefixes": list(DENY_EXACT_PREFIXES),
        "max_out": MAX_OUTPUT_CHARS,
        "max_text": MAX_TEXT_FILE_BYTES,
        "max_office": MAX_OFFICE_FILE_BYTES,
        "max_zip_entries": MAX_ZIP_ENTRIES,
        "max_zip_uncomp": MAX_ZIP_UNCOMPRESSED_BYTES,
        "max_zip_ratio": MAX_ZIP_RATIO,
        "max_list": MAX_LIST_ENTRIES,
        "max_depth": MAX_LIST_DEPTH,
    })

    try:
        rec = ctrl.run(["python3", "-c", _GUEST_HELPER, payload], timeout=t + 5)
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        _log(log_path, {
            "step": step, "op": op, "path": path, "schema": schema, "key": key,
            "status": "transport_error", "code": "transport_error", "error": err_msg,
            "seconds": round(clock() - t0, 3), "output_chars": 0,
        })
        return f"Error (transport_error): {err_msg}\n{session._reminder()}"

    seconds = round(clock() - t0, 3)
    raw_out = (rec.get("output") or "").strip()
    if rec.get("status") != "success":
        err_msg = rec.get("message") or rec.get("error") or "guest execution failed"
        _log(log_path, {
            "step": step, "op": op, "path": path, "schema": schema, "key": key,
            "status": "guest_error", "code": "guest_error", "error": err_msg,
            "seconds": seconds, "output_chars": 0,
        })
        return f"Error (guest_error): {err_msg}\n{session._reminder()}"

    try:
        parsed = json.loads(raw_out.splitlines()[-1]) if raw_out else {}
    except ValueError:
        _log(log_path, {
            "step": step, "op": op, "path": path, "schema": schema, "key": key,
            "status": "parse_error", "code": "parse_error", "error": raw_out[:300],
            "seconds": seconds, "output_chars": len(raw_out),
        })
        return f"Error (parse_error): unexpected guest response\n{session._reminder()}"

    if parsed.get("ok"):
        data = str(parsed.get("data") or "")
        _log(log_path, {
            "step": step, "op": op, "path": path, "schema": schema, "key": key,
            "status": "ok", "code": "ok", "seconds": seconds, "output_chars": len(data),
        })
        return f"{data}\n{session._reminder()}"

    status = "rejected_guest" if parsed.get("rejected") else "error"
    pcode = parsed.get("code") or status
    perr = parsed.get("error") or "unknown error"
    _log(log_path, {
        "step": step, "op": op, "path": path, "schema": schema, "key": key,
        "status": status, "code": pcode, "error": perr,
        "seconds": seconds, "output_chars": 0,
    })
    return f"{'Rejected' if parsed.get('rejected') else 'Error'} ({pcode}): {perr}\n{session._reminder()}"
