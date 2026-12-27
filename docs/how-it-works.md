# How it works

LostError reads your source files and reports the lines that match a rule. It
needs no running server, no API key and no network.

## From file to finding

1. **Find files.** It walks the directory you name. It leaves out `.git`,
   `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build`, `.next`, and
   what your `.gitignore` files and `exclude` list. Symlinks below that directory
   are not followed. Files over `max_file_size` are skipped.
2. **Look before parsing.** A Python file that does not spell what a rule needs,
   such as `yield` and `delta`, cannot match. It counts as "not parsed".
3. **Parse.** The rest is turned into a syntax tree by
   [tree-sitter](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/src/losterror/parsers/parser.py).
4. **Extract facts.** From the tree it collects plain facts, such as "this
   handler only logs" or "this loop yields text".
5. **Apply rules.** A rule sees only those facts.
6. **Report.** Ignore comments are honoured and secrets are masked, then the
   result is printed as text, JSON or SARIF.

Each file has a time limit, 5 seconds unless you change it. The limit is best
effort: a hostile file can run past it before it is rejected.

## Why it never runs your code

Scanned code is data. LostError parses it and never imports, executes or
evaluates it, so scanning a project cannot run its setup scripts, open its
connections or spend money on its API keys.

That choice has a price. It cannot know what only happens at run time: which
client a factory returns, or what a function in another file does.

## One file at a time

A rule reports only what it can show from a single file. It prefers missing a bug
to raising a false alarm, so a clean result does not mean there are no silent
failures. [Limits](limits.md) lists what is not checked.
