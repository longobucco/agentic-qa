"""Per-task Daytona desktop for OSWorld.

Provision a sandbox from the OSWorld image, run the task's config, yield a Controller; fresh
sandbox per task. Set OSW_CONTROLLER_URL or OSW_SANDBOX_ID to skip provisioning. Disk caps at
10GB, so the image must be slim.

Two things handled here rather than by hand:
  - Daytona's own init owns PID 1, so the controller is never auto-started -- on creation or
    on resuming a stopped sandbox. Every path that hands back a sandbox must (re-)exec it.
  - Daytona can auto-stop an idle sandbox well before auto_stop_interval. A reused sandbox
    (OSW_SANDBOX_ID) must be checked and resumed before use.

CLI: python -m benchmarks.osworld.env.sandbox up|down <id>|list|resume <id>
"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from contextlib import contextmanager
from urllib.parse import urlparse

from PIL import Image

from benchmarks.osworld import config
from benchmarks.osworld.env.controller import Controller
from benchmarks.osworld.env.http_forwarder import LoopbackForwarder, split_for_getters
from core.dotenv import load_dotenv
from core.environment import Env

START_CMD = "supervisord -c /etc/supervisord.conf"
READY_POLL_TRIES = 60      # * 2s = up to 120s per attempt
READY_ATTEMPTS = 2         # attempts at (lock cleanup + start + poll)

# Every sandbox this module creates is tagged with the driver run that started it (empty outside
# a driver), so campaign_daytona.sweep can find and delete exactly its own orphans and nobody
# else's -- see that module's own docstring.
DRIVER_RUN_LABEL = "osworld.driver_run"

# Observed live (2026-08-12): a freshly-created sandbox auto-stopped mid-provisioning (idle gap
# between create() returning and the first exec against it), then the deprecated daytona_sdk's
# process.exec() blocked forever against the stopped VM -- no effective timeout, no exception,
# just poll() never returning. That froze an unattended --runs campaign for 4+ hours on ONE task
# out of 435 with no recovery. Every step below (create, controller-ready poll, upstream
# SetupController.setup()) is individually bounded EXCEPT the raw SDK exec call, so this
# wall-clock watchdog is the backstop: past _PROVISION_TIMEOUT_S the whole provision+configure
# step is treated as a hang and raised as a plain RuntimeError, which core.run's work() already
# catches and files as INFRA_FLAKE -- resume then retries the task's run untouched (see finally
# below: the sandbox reference is exposed to the caller via `holder` as soon as it exists, so a
# timed-out attempt still gets torn down instead of leaking a paid sandbox).
_PROVISION_TIMEOUT_S = int(os.environ.get("OSW_PROVISION_TIMEOUT", "600"))


def daytona_sdk():
    """The pinned daytona_sdk, imported without the DeprecationWarning it raises on import:
    the driver and every run.py child import it, and the warning would repeat in every log."""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="The 'daytona_sdk' package is deprecated",
                                category=DeprecationWarning)
        import daytona_sdk
    return daytona_sdk


def _client():
    load_dotenv()
    sdk = daytona_sdk()
    return sdk.Daytona(sdk.DaytonaConfig(api_key=os.environ["DAYTONA_API_KEY"]))


def _q(s):
    return "'" + s.replace("'", "'\\''") + "'"


def _exec(sandbox, cmd, timeout=300):
    r = sandbox.process.exec(f"bash -lc {_q(cmd)}", timeout=timeout)
    return getattr(r, "exit_code", None), (getattr(r, "result", "") or "").strip()


def _ensure_running(sb):
    """Resume a sandbox Daytona auto-stopped. No-op if it's already up."""
    if str(sb.state).endswith("STOPPED"):
        sb.start()
        sb.wait_for_sandbox_start()


def _ensure_controller_up(sb):
    """(Re-)start the in-guest controller and wait for it. Idempotent: no-op if already
    answering. Otherwise clears a leftover X11 lock (safety net for older images -- the
    current image's Xvfb -nolock avoids creating one) and execs supervisord if not running.

    Liveness check is `kill -0` on supervisord's own pidfile, not `pgrep -f <start cmd>` --
    pgrep -f also matches the `bash -lc "..."` wrapper's own argv, a false-positive self-match
    that silently skipped starting supervisord every time (exit 0, nothing ever spawned)."""
    ctrl = Controller(sb.get_preview_link(config.CONTROLLER_PORT).url)
    if ctrl.ready():
        return ctrl
    alive_check = "kill -0 $(cat /var/run/supervisord.pid 2>/dev/null) 2>/dev/null"
    for _ in range(READY_ATTEMPTS):
        _exec(sb, "rm -f /tmp/.X99-lock /tmp/.X11-unix/X99", timeout=20)
        _exec(sb, f"({alive_check}) || {START_CMD}", timeout=120)
        for _ in range(READY_POLL_TRIES):
            if ctrl.ready():
                return ctrl
            time.sleep(2)
    raise RuntimeError(f"OSWorld controller never became ready on sandbox {sb.id}")


# What this check can and can't discriminate: this gate cannot verify "the task's target app has
# rendered" -- a version that tried to require app-level content (2026-09-22) made every task
# without its own app-launching config step time out and misreport ENVIRONMENT_ERROR on a
# perfectly healthy, merely-still-empty desktop (openbox paints no wallpaper of its own, so an
# idle desktop stays near-monochrome -- background plus the mouse cursor -- indefinitely; opening
# any window changes this drastically, e.g. bare xterm jumped an idle desktop's color count from
# ~11 to 222). What it CAN still do, and is scoped to doing: catch a screenshot pipeline that
# isn't even producing the baseline cursor-on-background image at all (Xvfb never came up, or a
# genuinely corrupt/flat capture) -- that reads as exactly 1 color, comfortably below any
# legitimately empty-but-healthy desktop.
#
# Criterion (rewritten 2026-09-24, resolution-independent): count distinct colors on the FULL
# screenshot, no downsampling -- >=2 distinct colors means rendered. A blank/uninitialized Xvfb
# framebuffer is exactly 1 flat color; an empty-but-healthy desktop already clears 2 colors via
# the background plus the cursor, at any resolution, and any real app or wallpaper clears it by a
# huge margin. Also doubles as PIL's getcolors(maxcolors=...) argument: kept at 2 so getcolors()
# bails out (returns None) the instant an image has more colors than that, without ever having to
# enumerate colors on a busy, real screen -- None is treated the same as reaching the threshold.
#
# Why not the previous approach (thumbnail to 200x200, require >8 colors there, calibrated live
# at 1280x1024 where an empty desktop's cursor produced ~10-11 thumbnail colors purely from
# downsampling antialiasing): confirmed live on the 1920x1080 image, the identical empty desktop
# downsamples to only 7 thumbnail colors -- below that threshold -- so the gate failed every run
# on that resolution and every task reported ENVIRONMENT_ERROR. The thumbnail count was an
# artifact of downsampling interacting with a specific screen size, not a property of "rendered
# vs. not"; counting on the full-resolution image removes that dependency entirely.
_DESKTOP_READY_MIN_COLORS = 2
_DESKTOP_READY_TIMEOUT_S = 30
_DESKTOP_READY_POLL_S = 2
# Sustained-check shape (2 consecutive rendered reads, 3s apart) kept even though the
# specific race it was written for (2026-09-21, task 3ce045a0: gate passes, then the agent's
# own first screenshot is solid black) turned out to have a different explanation than assumed
# at the time -- see the threshold comment above. A legitimately empty desktop reads the same
# ~10-11 colors on both reads, so this costs a few extra seconds without narrowing what tasks
# can pass; kept as cheap insurance against a real transient screenshot glitch on a single read.
_DESKTOP_READY_STABLE_CHECKS = 2
_DESKTOP_READY_STABLE_INTERVAL_S = 3


def _desktop_rendered(ctrl):
    """True once the guest's screenshot shows real visual content, not a blank/uninitialized
    framebuffer. Never raises -- a transient screenshot failure here means "not ready yet", the
    same as a genuinely blank one, so the caller's retry loop is the only place that gives up."""
    try:
        raw = ctrl.screenshot()
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        # Full resolution, no downsampling -- see _DESKTOP_READY_MIN_COLORS above for why a
        # thumbnail made this resolution-dependent. maxcolors kept tiny (only needs to
        # distinguish "1 color" from "2+ colors") so getcolors() can bail out (return None)
        # the instant a busy, real screen has more colors than that, without ever enumerating
        # them -- None unambiguously means rendered, same as reaching the threshold explicitly.
        colors = img.getcolors(maxcolors=_DESKTOP_READY_MIN_COLORS)
        return colors is None or len(colors) >= _DESKTOP_READY_MIN_COLORS
    except Exception:
        return False


def _wait_for_desktop_ready(ctrl, *, timeout=_DESKTOP_READY_TIMEOUT_S, poll=_DESKTOP_READY_POLL_S,
                             stable_checks=_DESKTOP_READY_STABLE_CHECKS,
                             stable_interval=_DESKTOP_READY_STABLE_INTERVAL_S):
    """Block (bounded) until the guest desktop is actually painting real content, not just until
    the HTTP server is reachable (see Controller.ready(), which only checks /screenshot doesn't
    raise -- a blank Xvfb buffer returns a perfectly valid 200 OK). Returns None once ready, or a
    diagnostic error string if it never became ready within the timeout budget -- the caller
    treats a non-None return the same as any other setup failure (ENVIRONMENT_ERROR), so this
    task's run is correctly excluded from scoring rather than silently handed to the agent
    against a desktop that was never going to render.

    Deliberately unconditional -- runs whether or not the task has any `config` "launch" steps,
    unlike _verify_launches (which only checks apps the task's own config explicitly launches
    and is a no-op for a task with config=[]). Confirmed live: task 937087b6 (config=[], no
    launch step at all) still hit a blank/unrendered desktop -- a check that only fires for
    "launch" steps cannot catch that class of failure.

    Requires `stable_checks` consecutive rendered reads, spaced `stable_interval` seconds apart,
    before declaring ready (see _DESKTOP_READY_STABLE_CHECKS for why a single instantaneous read
    isn't enough). Any non-rendered read resets the streak, so a flicker right after an apparent
    pass does not get grandfathered in -- the two checks have to be back to back."""
    deadline = time.monotonic() + timeout
    consecutive = 0
    while True:
        if _desktop_rendered(ctrl):
            consecutive += 1
            if consecutive >= stable_checks:
                return None
        else:
            consecutive = 0
        if time.monotonic() >= deadline:
            return (f"desktop never rendered stable content within {timeout}s (screenshot "
                     f"stayed near-blank/monochrome, or rendered then relapsed before settling) "
                     f"-- Xvfb/openbox/D-Bus startup race, not specific to any task or app")
        time.sleep(stable_interval if consecutive else poll)


def provision(image=None, *, disk=10, memory=8, cpu=4, auto_stop=20, on_created=None):
    """`on_created(sb)`, if given, fires right after create() returns and before the
    (potentially hanging) controller-ready wait -- lets a caller capture the sandbox for
    teardown even if the next step never comes back (see _PROVISION_TIMEOUT_S above)."""
    sdk = daytona_sdk()
    CreateSandboxFromImageParams, Resources = sdk.CreateSandboxFromImageParams, sdk.Resources
    d = _client()
    # Only a driver run tags its sandboxes -- an empty label value is unverified against the
    # live Daytona API, so a manual/canary run (no OSW_DRIVER_RUN) sends no label at all rather
    # than risk the create() call being rejected outright.
    run_id = os.environ.get("OSW_DRIVER_RUN", "").strip()
    labels = {DRIVER_RUN_LABEL: run_id} if run_id else {}
    sb = d.create(CreateSandboxFromImageParams(
        image=image or config.IMAGE, public=True,
        resources=Resources(cpu=cpu, memory=memory, disk=min(disk, 10)),
        auto_stop_interval=auto_stop,
        labels=labels,
    ), timeout=2400)
    if on_created:
        on_created(sb)
    ctrl = _ensure_controller_up(sb)
    return sb, ctrl


def _launch_binary(step):
    cmd = step.get("parameters", {}).get("command", "")
    tokens = cmd if isinstance(cmd, list) else cmd.split()
    # Skip any leading shell-style KEY=VALUE env-var assignments (e.g. "VLC_VERBOSE=-1 vlc
    # --no-audio ...", used by 18 tasks in the official task set) -- otherwise tokens[0] is the
    # env assignment, not the actual binary, and _window_mapped's wmctrl -l (which lists window
    # titles, not command lines) can never match it. Confirmed live: this silently turned 4 real
    # closed-book tasks (8ba5ae7a, 9195653c, a5bbbcd5, 215dfd39) into false ENVIRONMENT_ERRORs
    # the moment the window-mapped check shipped -- _process_running's pgrep -f had tolerated it
    # by accident (substring match against the whole command line), wmctrl -l does not.
    while tokens and re.match(r'^[A-Za-z_][A-Za-z0-9_]*=', tokens[0]):
        tokens = tokens[1:]
    return os.path.basename(tokens[0]) if tokens else None


def _controller_error_body(out):
    """True when `out` is a controller/proxy ERROR RECORD rather than a command's output.

    Controller.execute returns the error body as if it were output: it does
    `json.loads(out).get("output", out)`, and a Daytona 400
    {"statusCode":400,"code":"SANDBOX_NOT_RUNNING",...} has no "output" key, so the whole body
    comes back as the command's stdout. Every liveness probe built on execute() therefore has to
    reject it explicitly, or it FAILS OPEN on a dead guest -- which is exactly how a dead sandbox
    was scored as an agent FAILURE (INC-2026-11-15-01: 3 of 69 runs).
    """
    s = (out or "").strip()
    if not s.startswith("{"):
        return False
    try:
        rec = json.loads(s)
    except ValueError:
        return False
    return (isinstance(rec, dict) and "output" not in rec
            and (rec.get("status") == "error" or "statusCode" in rec or "code" in rec))


def _process_running(ctrl, name):
    """True only when the guest ANSWERED and pgrep actually printed something.

    Fails CLOSED: an unreachable guest means "not running", never "running". See
    _controller_error_body for why the naive check was the opposite.
    """
    try:
        out = ctrl.execute(f"pgrep -f {name}", shell=True) or ""
    except Exception:
        return False
    if _controller_error_body(out):
        return False
    return bool(out.strip())


# Launch targets that never open a window (headless/background helpers) -- checking them for a
# mapped window would always fail after _verify_launches's retries, turning a perfectly working
# environment into a false failure. socat is the one confirmed real case: used as a CDP-
# forwarding TCP relay alongside google-chrome in 79 task configs (see Dockerfile.osworld's own
# comment on the socat package), and never draws a window. Exempt, not removed from checking
# entirely -- _process_running still catches a socat that dies on startup; only the window-map
# requirement is skipped for it.
_HEADLESS_LAUNCH_BINARIES = {"socat"}


def _window_mapped(ctrl, name):
    """wmctrl lists mapped (visible, painted) windows -- stricter than _process_running's pgrep,
    which only proves the process forked, not that it rendered. Falls back to True (don't block)
    if wmctrl itself errors, so a wmctrl hiccup never becomes a new false-failure mode on top of
    the one this is fixing. Also returns True unconditionally for known headless launch targets
    (see _HEADLESS_LAUNCH_BINARIES) -- they legitimately never map a window, so requiring one
    would itself be a false-failure mode.

    -x adds each window's WM_CLASS to wmctrl's output (WINDOW_ID DESKTOP_ID WM_CLASS.INSTANCE
    HOSTNAME TITLE) -- a stable, machine-readable app identifier that (unlike the free-form,
    human-facing window TITLE) usually echoes the binary's own name. Confirmed live: the launch
    binary "google-chrome" never appears in Chrome's window TITLE ("Google Chrome", a space, not
    a hyphen -- .lower() fixes case but not that), so a title-only check always failed for it,
    turning the single largest task category in the whole benchmark (~88 chrome tasks) into a
    false ENVIRONMENT_ERROR. Adding -x is a strict superset of the previous check (the title is
    still in the output, plus the class now too), so it cannot break any match that used to
    succeed. The hyphen/underscore-to-space normalization below is an extra generic safety net
    for any binary/window-identifier pair that still doesn't share exact punctuation even via
    WM_CLASS."""
    if name in _HEADLESS_LAUNCH_BINARIES:
        return True
    out = ctrl.execute("wmctrl -lx", shell=True)
    if out is None:
        return True
    if name.lower() in out.lower():
        return True
    normalize = lambda s: s.lower().replace('-', ' ').replace('_', ' ')
    return normalize(name) in normalize(out)


def _verify_launches(ctrl, steps, *, wait=3, retries=4):
    """SetupController._launch_setup doesn't raise on failure (unlike _open_setup) -- a missing
    app binary silently "succeeds", so a bad launch would otherwise surface as an agent FAILURE
    that was never the agent's fault. Independently confirm every launched process started AND
    mapped a window -- a cold-started process can be alive for several seconds before painting
    anything, during which the agent's first screenshot would be handed over blank (observed:
    closed-book tasks 215dfd39/a5bbbcd5/28cc3b7e run 1, filed as "blank screen for the entire
    session" -- a process-only check would have missed this)."""
    binaries = {b for s in steps if s.get("type") == "launch" for b in [_launch_binary(s)] if b}
    if not binaries:
        return None
    for _ in range(retries):
        time.sleep(wait)
        binaries = {b for b in binaries
                    if not (_process_running(ctrl, b) and _window_mapped(ctrl, b))}
        if not binaries:
            return None
    return f"launched app(s) never started/rendered: {', '.join(sorted(binaries))}"


def _screen_size_mismatch(ctrl):
    """None if the guest's real screenshot size equals config.SCREEN_WIDTH x SCREEN_HEIGHT, else
    an error string. Never raises: an unreadable screenshot is reported, not crashed on."""
    try:
        w, h = Image.open(io.BytesIO(ctrl.screenshot())).size
    except Exception as e:
        return f"could not read guest screenshot size: {type(e).__name__}: {e}"
    want = (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
    if (w, h) != want:
        return (f"guest screen is {w}x{h} but the harness is configured for "
                f"{want[0]}x{want[1]} (OSW_SCREEN_WIDTH/HEIGHT vs docker/start.sh Xvfb) -- "
                f"task-config coordinates would land off target")
    return None


def _run_config(ctrl, task, *, enable_cdp_forwarder=False, sandbox=None):
    """Run the task's config via OSWorld's own SetupController, then independently verify any
    "launch" step actually started (see _verify_launches). Returns None on success, an error
    string on failure -- never silently swallowed. No fallback to a naive per-step POST: config
    dispatch is real host-side logic per step type, not a 1:1 REST route, and a naive POST 404s
    on "download"/"open". An unprepared environment is worse than none -- the caller must see
    the error and skip driving the agent rather than run it blind.

    `enable_cdp_forwarder`: activates a CdpForwarder (env/cdp_forwarder.py) and injects
    --remote-allow-origins=* into any Chrome launch step, making chrome_open_tabs/
    chrome_close_tabs steps (raw CDP from the harness host, previously always unroutable) actually
    work. True for every caller -- CdpForwarder.start() probes Chrome's CDP port immediately and
    raises CdpForwarderError (caught below, logged, harmless) if nothing is listening yet, so
    enabling it unconditionally costs nothing on a task that never launches Chrome. `sandbox`: the
    Daytona sandbox object, passed straight to CdpForwarder for its authoritative
    get_preview_link() call -- omit only for callers that never provision one (e.g.
    OSW_CONTROLLER_URL/OSW_SANDBOX_ID reuse paths), where CdpForwarder falls back to a verified
    URL-pattern instead.

    Also gates on _wait_for_desktop_ready before anything else, unconditionally (even for a task
    with no config steps at all) -- see that function's own docstring for why Controller.ready()
    alone isn't a sufficient readiness signal.
    """
    not_ready = _wait_for_desktop_ready(ctrl)
    if not_ready:
        return not_ready
    size_err = _screen_size_mismatch(ctrl)
    if size_err:
        return size_err
    steps = task.get("config", [])
    if not steps:
        return None
    try:
        from benchmarks.osworld.env.osworld_eval import make_setup_controller
    except ImportError as e:
        return f"desktop_env not importable, cannot run config setup: {e}"
    # own the cache dir so it can be cleaned up afterwards -- left to its own mkdtemp default,
    # every provisioned run leaks one uncleaned dir (found live 2026-08-16, part of a 5400-file/
    # 3.6GB leak across the temp-dir patterns in this codebase; see the matching fix in
    # agent_computer._score / osworld_eval.evaluate_official).
    cache_dir = tempfile.mkdtemp(prefix="osw_setup_cache_")
    cdp_fwd = None
    # A step that builds its own PythonController(vm_ip, server_port) needs
    # http://{vm_ip}:{server_port} to reach the controller: the loopback forwarder makes that true
    # on a Daytona https URL (see osworld_eval.make_setup_controller). It shares 127.0.0.1 with
    # the CDP forwarder below, so rebinding vm_ip there keeps it valid. A plain-http controller
    # (OSW_CONTROLLER_URL=http://...) is already addressable as is.
    loopback = (LoopbackForwarder(ctrl.base_url)
                if urlparse(ctrl.base_url).scheme != "http" else None)
    try:
        if loopback is not None:
            loopback.start()
        setup_ctrl = make_setup_controller(ctrl.base_url, cache_dir=cache_dir,
                                           server_address=split_for_getters(ctrl.base_url,
                                                                            loopback))
        if enable_cdp_forwarder:
            from benchmarks.osworld.env.cdp_forwarder import (
                CdpForwarder, CdpForwarderError, inject_remote_allow_origins)
            steps = inject_remote_allow_origins(steps)
            try:
                cdp_fwd = CdpForwarder(
                    ctrl.base_url, sandbox=sandbox, controller_port=config.CONTROLLER_PORT
                ).start()
                setup_ctrl.vm_ip, setup_ctrl.chromium_port = cdp_fwd.host, cdp_fwd.port
            except CdpForwarderError as e:
                print(f"[osworld] WARNING: CdpForwarder unavailable ({e}); any "
                     f"chrome_open_tabs/chrome_close_tabs step in this task's config will fail "
                     f"exactly as it did before this fix")
        setup_ctrl.setup(steps, use_proxy=False)
    except Exception as e:
        return f"config setup failed: {e}"
    finally:
        if cdp_fwd is not None:
            cdp_fwd.stop()
        if loopback is not None:
            loopback.stop()
        shutil.rmtree(cache_dir, ignore_errors=True)
    return _verify_launches(ctrl, steps)


_warned_reuse = False


def _warn_reuse_once(how):
    # printed once per process, not once per task, so a --limit 6 run doesn't spam it 6 times.
    global _warned_reuse
    if not _warned_reuse:
        print(f"[osworld] WARNING: {how} — reusing one desktop across tasks with NO state "
              f"reset between them (unlike the default fresh-sandbox-per-task path). Fine for a "
              f"spike/debug session; do not treat results from this mode as a valid run — a "
              f"later task can inherit an earlier task's leftover state.")
        _warned_reuse = True


def _provision_and_configure(task, holder):
    """Runs in a worker thread so osworld_environment can bound it with a wall-clock timeout
    (see _PROVISION_TIMEOUT_S) -- the deprecated daytona_sdk gives no such guarantee itself.
    `holder["sb"]` is set as soon as a sandbox exists, so a timed-out caller can still tear it
    down instead of leaking a paid sandbox the worker thread is stuck holding."""
    t0 = time.monotonic()
    if config.SANDBOX_ID:
        _warn_reuse_once("OSW_SANDBOX_ID set")
        d = _client()
        sb = next((s for s in d.list() if s.id == config.SANDBOX_ID), None)
        if sb is None:
            raise SystemExit(f"OSW_SANDBOX_ID={config.SANDBOX_ID} not found")
        holder["sb"] = sb
        _ensure_running(sb)
        ctrl = _ensure_controller_up(sb)
    else:
        sb, ctrl = provision(on_created=lambda s: holder.update(sb=s))
    holder["provision_seconds"] = round(time.monotonic() - t0, 2)
    t1 = time.monotonic()
    err = _run_config(ctrl, task, enable_cdp_forwarder=True, sandbox=sb)
    holder["setup_seconds"] = round(time.monotonic() - t1, 2)
    return ctrl, err


@contextmanager
def osworld_environment(task, *, port=None):
    # priority: OSW_CONTROLLER_URL (running desktop) > OSW_SANDBOX_ID (existing) > fresh per task
    if config.CONTROLLER_URL:
        _warn_reuse_once("OSW_CONTROLLER_URL set")
        ctrl = Controller(config.CONTROLLER_URL)
        t0 = time.monotonic()
        err = _run_config(ctrl, task, enable_cdp_forwarder=True)
        # Nothing was provisioned: this is an already-running desktop, which is why this branch
        # warns. 0.0, not None -- the phase happened and took no time, it is not unmeasured.
        yield Env(port=None, browser=ctrl, setup_error=err, provision_seconds=0.0,
                  setup_seconds=round(time.monotonic() - t0, 2))
        return

    holder = {}
    ex = ThreadPoolExecutor(max_workers=1)
    try:
        fut = ex.submit(_provision_and_configure, task, holder)
        try:
            ctrl, err = fut.result(timeout=_PROVISION_TIMEOUT_S)
        except FutureTimeoutError:
            raise RuntimeError(
                f"sandbox provisioning/setup exceeded {_PROVISION_TIMEOUT_S}s -- treated as a "
                f"hang, not a legitimate wait (observed live: sandbox auto-stopped mid-"
                f"provisioning, then the SDK's exec blocked against the stopped VM forever)"
            ) from None
        yield Env(port=None, browser=ctrl, setup_error=err,
                  provision_seconds=holder.get("provision_seconds"),
                  setup_seconds=holder.get("setup_seconds"))
    finally:
        ex.shutdown(wait=False)   # don't block the whole campaign on a still-stuck worker thread
        sb = holder.get("sb")
        if sb is not None and not config.SANDBOX_ID:   # tear down fresh sandboxes only
            try:
                sb.delete()
            except Exception:
                pass



def _main(argv):
    if not argv:
        print(__doc__); return
    cmd = argv[0]
    if cmd == "up":
        sb, ctrl = provision(argv[1] if len(argv) > 1 else None)
        print(f"sandbox={sb.id}\nOSW_CONTROLLER_URL={ctrl.base_url}\nready={ctrl.ready()}")
    elif cmd == "resume":
        d = _client()
        sb = next((s for s in d.list() if s.id == argv[1]), None)
        if sb is None:
            raise SystemExit(f"sandbox {argv[1]} not found")
        _ensure_running(sb)
        ctrl = _ensure_controller_up(sb)
        print(f"sandbox={sb.id}\nOSW_CONTROLLER_URL={ctrl.base_url}\nready={ctrl.ready()}")
    elif cmd == "down":
        d = _client()
        s = next((s for s in d.list() if s.id == argv[1]), None)
        if s is None:
            raise SystemExit(f"sandbox {argv[1]} not found")
        s.delete()
        print("deleted", argv[1])
    elif cmd == "list":
        for s in _client().list():
            print(s.id, getattr(s, "state", None))
    else:
        print(__doc__)


if __name__ == "__main__":
    _main(sys.argv[1:])
