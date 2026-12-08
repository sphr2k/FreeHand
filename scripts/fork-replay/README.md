# Freehand fork patch replay

`fork-patches.json` records the complete fork changes from base `67dfee3a8c7e3b4bb0359d8b9a77fc909db0c3e9`:
ACP integration and connection selection, goal mode, Copilot Enterprise login and shared Copilot CLI state,
plus their tests, documentation and agent instruction. The replay infrastructure itself is not part of the patch.

To validate and apply the fork to a **disposable upstream checkout**:

```sh
python3 scripts/fork-replay/apply.py /path/to/checkout --check
python3 scripts/fork-replay/apply.py /path/to/checkout
```

The complete replay uses Python's AST to restrict each Python change to module statements and direct class members,
including decorators. Each source anchor must match exactly once; unrelated methods and statements may change.
It parses the result after each change. New files and non-Python files are guarded by exact baseline content.
All files are validated before any are written. As with ordinary file writes, an I/O failure during the write phase
can leave a partial result: use a clean disposable checkout and inspect `git diff` before committing.

This is deliberately fail-closed, not a semantic merge: a changed anchor or documentation conflict requires a
manual port and updated replay. In particular, newer upstream Copilot login changes must not be overwritten. The
recorded base can be replayed and tested exactly; success on that base does not imply compatibility with a later
upstream revision. Never run the replay over uncommitted work without a backup.

The two individual ast-grep 0.51.3 rules are retained for independent experiments. They do **not** constitute the
complete fork and must not be run in addition to the complete replay:

```sh
python3 scripts/fork-replay/replay.py /path/to/copy/acp.py server-open
python3 scripts/fork-replay/replay.py /path/to/copy/copilot_bridge.py copilot-home
```

The individual runner requires exactly one match, checks that the result compiles and leaves the input unchanged
on zero or multiple matches. The ACP rule depends on the companion `Conversation.model_options` change.
