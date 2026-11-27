"""Declared Phase 3 intervention arms, for both runners (OSW_ARM: Claude, OSW_ASTRA_ARM: Astra).

An arm only ADDS to the official protocol: the upstream system prompt, the single `computer` tool,
the step budget and the evaluators stay exactly as in the replication. It always runs in its own
results tree (config appends the arm name to the tree name), records what it added in every
run's provenance, and is never pooled with the replication numbers. The groups each arm runs
on are declared in phase3.py.
"""
import hashlib
import re

# E1 (capability card): generic knowledge about this guest, never keyed to particular tasks. It
# names the fallback the agent never tried on the settings tasks (a terminal and gsettings/dconf
# or config files) and asks for a direct probe before an infeasibility verdict.
E1_CARD = (
    "Note on this environment: the desktop session is minimal (an Openbox window manager, no "
    "GNOME Shell, no panel and no Settings application). When a graphical settings or "
    "configuration application is missing, the underlying settings usually remain readable and "
    "writable from a terminal: desktop settings through gsettings or dconf, applications through "
    "their own configuration files. Before concluding that a task is infeasible, check directly "
    "whether the capability it needs is really missing, for example by querying the relevant "
    "setting from a terminal, and answer [INFEASIBLE] only if that check shows the task cannot "
    "be done. Prefer the graphical interface whenever it is available."
)

# E1 bounce: the same card, plus one bounce of an [INFEASIBLE] answer given without a direct probe
# of the missing capability (the research report's "INFEASIBLE needs evidence" rule). The
# resumed session continues the same step budget; the episode's answer is read from the part
# after the bounce, because the rejected [INFEASIBLE] would otherwise end it under the upstream
# rule ("[INFEASIBLE] anywhere -> FAIL").
BOUNCE_MESSAGE = (
    "Your [INFEASIBLE] answer is not accepted yet: the session shows no direct check that the "
    "capability the task needs is really missing. Check it now, for example by querying the "
    "relevant setting, file or program from a terminal. If the check shows the task can be done, "
    "do it; if it confirms the task is impossible, answer [INFEASIBLE] again and name the "
    "evidence."
)

# Shell commands that count as a direct probe of a capability, when typed by the agent.
_PROBE = re.compile(r"\b(gsettings|dconf|which|command -v|dpkg|apt-cache|apt list|xdg-mime|"
                    r"pactl|ls |cat |grep |find |--help|--version|systemctl|snap list|flatpak)\b")

# E1b (capability + evaluator-awareness card): E1 plus generic rules about how results are
# checked. Distilled from the knowledge banks of the leading open harnesses (Pointer's
# knowledge.py, Intelligence-Indeed's generic skills; research report of 21-22/10), never from the
# evaluated tasks or their checkers; the official [INFEASIBLE] rule is restated, not relaxed.
E1B_CARD = E1_CARD + (
    "\n\nHow results are checked: the outcome is read from the real state of the system after "
    "you finish (files on disk, application settings and preference files, command output), not "
    "from what the screen shows. Before you answer, make sure the result is persisted: save the "
    "document in the requested file and format, and keep any setting live in the application it "
    "belongs to. Use the application's real feature for what is asked (a real pivot table, a real "
    "hidden row, a slide-master property, the application's own export), not something that only "
    "looks the same. Do not add content the task did not ask for, and choose exactly the colour, "
    "value or name that is requested. If you change an application's file from a terminal, close "
    "the application first and reopen the file afterwards, so the application does not overwrite "
    "your change. If the task is genuinely impossible, answer [INFEASIBLE] as usual."
)

# E1 card v2: E1 found the card turns correct refusals into false DONEs on infeasible tasks (both
# models, X5): the agent works around a confirmed gap. Same card, the infeasibility rule closed.
E1C2_CARD = E1_CARD.replace(
    "and answer [INFEASIBLE] only if that check shows the task cannot be done.",
    "and answer [INFEASIBLE] only if that check shows the task cannot be done. If it confirms the "
    "capability is missing, answer [INFEASIBLE]: do not work around it by installing or "
    "downloading software, or by building a substitute for what the task asks.")
assert E1C2_CARD != E1_CARD

# Declared code arm: the E1 card v2 plus a second tool, run_command, served by the same MCP server
# and executed inside the guest (never on the harness host). Each call is one step of the budget.
CODE_CARD = E1C2_CARD + (
    "\n\nYou also have a second tool, run_command, which runs one bash command inside this Ubuntu "
    "desktop and returns its exit code, standard output and standard error. Use it where a "
    "terminal is the better route: reading or changing settings (gsettings, dconf, configuration "
    "files), and inspecting or editing files. Each call counts as one step of your budget, like a "
    "computer action. A command runs for at most `timeout` seconds (default 60, at most 110). If "
    "you change an application's file with a command, close the application first and reopen "
    "the file afterwards, so the application does not overwrite your change. After changing "
    "something, check the result before you answer."
)

# E1b v2 (X16): X10's decision rule makes e1card2 the base card of E1b, so the evaluator-awareness
# paragraph of E1B_CARD is appended to E1C2_CARD unchanged. `e1b` (on the old card) never ran and is
# kept only for traceability.
E1B2_CARD = E1C2_CARD + E1B_CARD[len(E1_CARD):]
assert E1B_CARD.startswith(E1_CARD) and E1B2_CARD != E1B_CARD

# Code arm, contract v2 (X20 amendment 1, F1 sheet C): Codex sometimes called its own built-in exec
# tool instead of run_command (tool-surface violations in 7 of 98 code-arm runs, X12), which the
# harness scores as a failure. The text of `code` is kept unchanged; v2 appends an explicit
# prohibition (three sentences). Tool, permissions and step budget are identical to `code`.
CODE2_CONTRACT = (
    "\n\nUse only computer, run_command, and the permitted MCP resource functions. Run every "
    "command through run_command and perform desktop interactions through computer. Do not call "
    "any other shell, exec, or code-execution tool.")
CODE2_CARD = CODE_CARD + CODE2_CONTRACT

# Pilot 3-arm experimental arms (branch exp/pilot-3arms-prep; zero changes to frozen arms above).
# 1. spec_anchor: same computer-only tool surface, same screenshot observation; enforces an
#    explicit, log-observable task contract (deliverables, paths/order, do-not-modify scope) and
#    final visual/state check before DONE, preserving the official [INFEASIBLE] rule unchanged.
SPEC_ANCHOR_CARD = (
    "Structured execution discipline:\n"
    "1. Before making any modifying action, inspect the initial screen and establish a minimal "
    "task contract listing: (a) each explicit deliverable requested, (b) exact target paths, "
    "filenames, or ordering stated in the instruction, and (c) what must NOT be added, renamed, "
    "reformatted, or resized unless explicitly requested. If using Code Mode, emit this contract "
    "once via text(\"[TASK_CONTRACT] ... [/TASK_CONTRACT]\").\n"
    "2. Do not add unrequested headers, notes, helper columns, new files, or layout changes; "
    "only create additions that are explicitly requested as deliverables.\n"
    "3. Before concluding DONE, visually verify every explicit deliverable against your contract "
    "and include a concise [SPEC_CHECK] ... [/SPEC_CHECK] block in your final response stating "
    "each verified deliverable and confirming no unrequested edits were left behind.\n"
    "4. Keep the official [INFEASIBLE] rule unchanged: if a task is genuinely impossible, "
    "declare [INFEASIBLE] without inventing workarounds."
)

# 2. ro_aci: asymmetric read-only observation extension (`inspect_guest`) next to `computer`.
#    All modifications remain GUI-only via `computer`; `inspect_guest` provides bounded read-only
#    inspection of guest files, Office document structure, mapped windows, and gsettings values.
RO_ACI_CARD = (
    "Additional read-only inspection tool (`inspect_guest`):\n"
    "- You have a second MCP tool, `inspect_guest`, strictly for read-only inspection inside the "
    "Ubuntu desktop (`op` in: `list_dir`, `read_text`, `inspect_office`, `list_windows`, "
    "`gsettings_get`).\n"
    "- All modifications must still be performed through the GUI (`computer`). `inspect_guest` "
    "cannot write files or run arbitrary shell commands.\n"
    "- Each `inspect_guest` call consumes 1 step of the same 100-step budget as `computer`.\n"
    "- Use `inspect_guest` only when direct read-only inspection clarifies existing files, "
    "persisted document structure/contents, window state, or settings (e.g., verifying saved "
    "paths, exact ordering, or table/text contents before concluding DONE).\n"
    "- Use only `computer`, `inspect_guest`, and permitted MCP resource functions. Do not call "
    "any other tool (such as `apply_patch` or host shell/exec tools)."
)

# 3. a0_clean_h1: declared protocol-hygiene arm (same computer-only tool surface, same 100-step
#    budget, zero evaluator/gold/environment hints). Explicitly prohibits Codex built-in/host-side
#    tools (clock, apply_patch, file_change, exec) that trigger tool-surface violations.
A0_CLEAN_H1_CARD = (
    "Tool-surface contract: use only the `computer` tool and permitted MCP resource functions "
    "to interact with the desktop. Do not call any built-in or host-side tool (such as `clock`, "
    "`apply_patch`, `file_change`, or `exec`). Perform all file edits, time checks, and shell "
    "commands inside the Ubuntu desktop through `computer`."
)

ADDENDA = {"e1card": E1_CARD, "e1bounce": E1_CARD, "e1b": E1B_CARD, "e1card2": E1C2_CARD,
           "code": CODE_CARD, "e1b2": E1B2_CARD, "code2": CODE2_CARD,
           "spec_anchor": SPEC_ANCHOR_CARD, "ro_aci": RO_ACI_CARD,
           "a0_clean_h1": A0_CLEAN_H1_CARD}
BOUNCE_ARMS = frozenset({"e1bounce"})
# MCP tools an arm adds next to `computer` (mcp/server.py registers them only for that arm).
ARM_TOOLS = {"code": ("run_command",), "code2": ("run_command",), "ro_aci": ("inspect_guest",)}


def bounces(name):
    """Whether arm `name` bounces an unsupported [INFEASIBLE] answer once."""
    return name in BOUNCE_ARMS


def has_probe(typed_texts):
    """True when any text the agent typed into the desktop contains a capability probe."""
    return any(_PROBE.search(t or "") for t in typed_texts)


def addendum(name):
    """The text arm `name` appends to the official system prompt ('' for the official protocol).
    An unknown arm name is refused: a typo must never silently run the plain protocol."""
    if not name:
        return ""
    if name not in ADDENDA:
        raise SystemExit(f"arm {name!r}: unknown arm (known: {', '.join(sorted(ADDENDA))})")
    return ADDENDA[name]


def tools(name):
    """The MCP tools arm `name` adds next to `computer` (() for the official protocol)."""
    addendum(name)
    return ARM_TOOLS.get(name, ())


def system_prompt(official, name):
    """The base instructions for a run: the official prompt, plus the arm's addendum if any."""
    extra = addendum(name)
    return f"{official}\n\n{extra}" if extra else official


def provenance(name):
    """What a run records about its arm: the name and a hash of the exact text it added."""
    extra = addendum(name)
    rec = {"arm": name or None,
           "arm_addendum_sha256": hashlib.sha256(extra.encode()).hexdigest() if extra else None}
    if tools(name):
        rec["arm_tools"] = list(tools(name))
    if bounces(name):
        rec["arm_bounce_message_sha256"] = hashlib.sha256(BOUNCE_MESSAGE.encode()).hexdigest()
    return rec
