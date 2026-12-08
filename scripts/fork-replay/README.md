# Freehand fork patch replay

This rule replays only the `Server.open` return change from the ACP patch, not the full fork diff.
The resulting code depends on the companion `Conversation.model_options` change.
Use Git rebase to carry the complete ACP commits forward.

To try the rule on a disposable copy of upstream `src/freehand/acp.py`, run:

```sh
python3 scripts/fork-replay/replay.py /path/to/copy/acp.py
```

The script uses `npx` to run ast-grep 0.51.3. It requires exactly one match and checks
that the result compiles before writing. Zero or multiple matches leave the input unchanged.
