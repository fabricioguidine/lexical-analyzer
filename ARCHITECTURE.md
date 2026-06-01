# Architecture

`lexical-analyzer` is a hand-written, configurable lexer. Token categories are
not hard-coded: you declare named **tags** as regular expressions in reverse
Polish notation (RPN); each tag is compiled to a non-deterministic finite
automaton (NFA), and the tokenizer scans input choosing the longest match.

## Layered components

The code follows a small domain / application / infrastructure split under
`src/`:

```
src/
├── domain/                 # Pure logic, no I/O
│   ├── automaton.py        # State, FiniteAutomaton (NFA) + epsilon-closure matching
│   ├── regex_parser.py     # RPN expression -> NFA (Thompson construction)
│   └── tag.py              # Tag (named NFA) and TagDefinitionParser
├── application/            # Orchestration over the domain
│   ├── lexer.py            # LexicalAnalyzer: longest-match tokenization, overlap check
│   └── command_handler.py  # Tag/file management, UTF-8 file I/O, tokenization entry
└── infrastructure/
    └── cli.py              # Interactive command interpreter (REPL); UTF-8 stdio guard
```

`main.py` is a thin entry point that calls `src.infrastructure.cli:main`, also
exposed as the `lexer` console script.

## Token grammar (RPN regular expressions)

A tag is declared on one line as `NAME: EXPRESSION`. The parser requires no
space before the colon and exactly one space after it (it then strips the
expression, so leading/trailing whitespace in the expression must be supplied
programmatically via `Tag(name, expr)`). `EXPRESSION` is a regular expression in
postfix / reverse Polish notation:

| Token        | Meaning                                                        |
| ------------ | -------------------------------------------------------------- |
| any char     | a literal character operand (printable ASCII 32–126)           |
| `+`          | union — pops two operands, pushes their alternation            |
| `.`          | concatenation — pops two operands, pushes their concatenation  |
| `*`          | Kleene star — pops one operand, pushes zero-or-more repetition |
| `\n`         | literal newline operand                                        |
| `\`         | literal backslash operand                                      |
| `\*` `\+`    | literal `*` / `+` operand (escaped operators)                  |
| `\.`         | a transition on `.`, which the matcher treats as a **wildcard**|
| `\l`         | the empty string (lambda) operand                              |

The parser scans the expression left to right: operands are pushed onto a stack
and operators pop their operands and push the combined automaton (Thompson
construction in `regex_parser.py`). A well-formed expression leaves exactly one
automaton on the stack; otherwise a `ValueError` is raised and the tag is
rejected.

> Note: because the matcher treats a `.` transition symbol as "match any
> character", a literal-dot operand (`\.`) and the wildcard are the same thing —
> there is no way to match *only* a period. This is an intentional property of
> the original engine.

## Matching and tokenization

`FiniteAutomaton.match(text, start)` simulates the NFA with epsilon-closures,
advancing one input character at a time and recording the **last** position at
which any state is accepting. It returns that longest accepting position (or
`None`).

`LexicalAnalyzer.tokenize(text)`:

1. Starting at position 0, asks every tag's NFA to match at the current
   position.
2. Picks the **longest** match; ties are broken by **definition order**
   (earlier-defined tag wins).
3. Emits the winning tag's name and advances to the end of the match.
4. Raises `ValueError` (naming the offending position) if no tag matches, or if
   the best match fails to advance the position.

The result is the list of tag names; the CLI joins them with single spaces.

`LexicalAnalyzer.check_overlaps()` is a heuristic that flags pairs of tags that
both match one of a fixed set of probe strings.

## Build & test layout

- Packaging / tool config: `pyproject.toml` (setuptools, ruff, mypy, pytest,
  coverage). `setup.py` is a thin shim.
- Tests live in `test/` and run under `pytest` (`testpaths = ["test"]`). The
  suite mixes `unittest.TestCase` classes and plain `pytest` functions:
  - `test_automaton`-level coverage via `test_regex_parser.py`, `test_tag.py`
  - `test_lexer.py`, `test_command_handler.py` — application layer
  - `test_smoke.py` — import + basic tokenization sanity
  - `test_e2e.py` — **end-to-end**: real source snippets through the full
    definition → compile → tokenize pipeline, asserting exact token streams
    (identifiers, integers, multi-char operators, strings, comments,
    whitespace, escapes, wildcard, lambda, unknown characters, save/load
    round-trips, UTF-8 file input).

## Cross-platform notes

- All file I/O uses `pathlib`-friendly string paths opened with an explicit
  `encoding="utf-8"`, so behaviour is identical on Linux, macOS and Windows.
- `cli.main()` reconfigures `stdin`/`stdout`/`stderr` to UTF-8 (guarded with
  `getattr(..., "reconfigure")`) so the REPL and redirected I/O are not subject
  to a legacy Windows code page.
- `.gitattributes` pins repository and working-tree line endings to LF so
  `ruff format --check` and test fixtures behave identically across platforms.
- The CI workflow runs the suite on `ubuntu-latest`, `macos-latest` and
  `windows-latest` across Python 3.11–3.13.
