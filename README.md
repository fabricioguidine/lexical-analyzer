<div align="center">

<img src=".github/assets/banner.svg" alt="lexical-analyzer" width="100%">

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/) [![CI](https://github.com/fabricioguidine/lexical-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/fabricioguidine/lexical-analyzer/actions/workflows/ci.yml) [![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macOS%20%7C%20windows-lightgrey.svg)](https://github.com/fabricioguidine/lexical-analyzer/actions/workflows/ci.yml)

</div>

> Configurable lexer that compiles regular expressions in reverse Polish notation to finite automata and tokenizes input by longest match.

`lexical-analyzer` is a hand-written, educational lexical analyzer. Token categories are not hard-coded: you define named **tags** as regular expressions, the engine compiles each one into a non-deterministic finite automaton (NFA), and the tokenizer scans input choosing the longest match, breaking ties by definition order. It runs as an interactive command interpreter and reports errors for characters it cannot tokenize and for malformed tag definitions.

## Table of Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Token classes](#token-classes)
- [Requirements](#requirements)
- [Usage](#usage)
- [Testing](#testing)
- [Cross-platform support](#cross-platform-support)
- [Project structure](#project-structure)
- [License](#license)

## Features

- User-defined token categories declared as `NAME: EXPRESSION` tag definitions.
- Regular expressions written in **reverse Polish notation** with union (`+`), concatenation (`.`) and Kleene star (`*`) operators.
- Each tag is compiled to an NFA via Thompson-style construction (single character, empty string, union, concatenation, star).
- Longest-match tokenization with definition-order priority on ties.
- Escape sequences (`\n`, `\\`, `\*`, `\.`, `\+`, `\l` for the empty string) and the wildcard `.` transition.
- Error reporting for untokenizable characters and for invalid or duplicate tag definitions.
- Inspection commands: list tag definitions and dump the formal definition of each automaton.
- Load and save tag sets from files; redirect tokenizer output to a file.
- Overlap detection that warns when two tag definitions can match the same strings.
- Zero runtime dependencies (Python standard library only).

## How it works

A regular expression for a tag is parsed left to right as RPN: characters and `\l` push automata onto a stack, while operators pop operands and push the combined automaton. The resulting NFA is matched against the input using epsilon-closure simulation, returning the end position of the longest accepting prefix. The tokenizer repeats this across all tags at each position.

```mermaid
flowchart LR
    A[Input text] --> B[Tokenizer loop at position pos]
    B --> C{Try every tag's NFA at pos}
    C --> D[Pick longest match]
    D --> E{Tie on length?}
    E -- yes --> F[Prefer earlier-defined tag]
    E -- no --> G[Keep longest]
    F --> H[Emit tag name; advance pos]
    G --> H
    H --> B
    C -- no match --> I[Report error: cannot tokenize character]
    B -- pos = end of text --> J[Space-separated token names]
```

Each tag expression is compiled from RPN into an NFA before tokenization begins:

```mermaid
flowchart LR
    R[RPN expression] --> S[Scan symbols left to right]
    S --> T{Symbol type}
    T -- character / \l --> U[Push single-char or empty-string NFA]
    T -- '+' union --> V[Pop 2, push union NFA]
    T -- '.' concat --> W[Pop 2, push concatenation NFA]
    T -- '*' star --> X[Pop 1, push Kleene-star NFA]
    U --> S
    V --> S
    W --> S
    X --> S
    S -- end --> Y[Single NFA on stack = compiled tag]
```

NFA matching simulates the automaton with epsilon-closures, tracking the last accepting position:

```mermaid
stateDiagram-v2
    [*] --> Closure: epsilon-closure of start state
    Closure --> Accepting: any state is final (record pos)
    Closure --> Step: read next symbol
    Step --> Closure: transitions on symbol or wildcard '.'
    Step --> Done: no outgoing transition
    Accepting --> Step: read next symbol
    Done --> [*]: return longest accepting position
```

## Token classes

The lexer does not ship with a fixed token vocabulary. Token categories are the **tags** you define; the analyzer recognizes a token whenever some tag's compiled automaton matches. The table below lists the building blocks the regex engine understands and the kinds of token categories you can express with them.

| Element | Syntax | Meaning |
| --- | --- | --- |
| Literal character | any printable ASCII (32-126) | Matches that exact character |
| Wildcard | `.` as a transition symbol | Matches any single character |
| Empty string (lambda) | `\l` | Matches the empty string |
| Escape sequence | `\n` `\\` `\*` `\.` `\+` | Literal newline, backslash, `*`, `.`, `+` |
| Union | `e1 e2 +` | Matches `e1` or `e2` |
| Concatenation | `e1 e2 .` | Matches `e1` followed by `e2` |
| Kleene star | `e *` | Matches zero or more repetitions of `e` |
| Tag definition | `NAME: EXPRESSION` | Names a token class built from the above |

A tag definition requires no space before the colon and exactly one space after it, and names must be unique. For example, the following define common categories:

| Example tag | RPN expression | Recognizes |
| --- | --- | --- |
| `EQUALS` | `=` | A single `=` |
| `EQ` | `= = .` | The two-character operator `==` |
| `DIGIT` | `0 1 +` | A single `0` or `1` |
| `BINARY` | `0 1 + *` | Any string of `0` and `1`, including empty |

## Requirements

- Python 3.10 or newer.
- No external runtime dependencies (standard library only).
- Optional development tooling (pytest, pytest-cov, ruff, mypy) is installable via the `dev` extra.

Linux / macOS:

```bash
python -m pip install -e ".[dev]"
# or, with the pinned dev file:
python -m pip install -r requirements-dev.txt
```

Windows (PowerShell):

```powershell
python -m pip install -e ".[dev]"
# or:
python -m pip install -r requirements-dev.txt
```

## Usage

The driver is an interactive command interpreter. Start it from the repository root:

Linux / macOS:

```bash
python main.py
```

Windows (PowerShell):

```powershell
python main.py
```

Define tags inline, then tokenize text or a file. Commands begin with `:`.

| Command | Argument | Action |
| --- | --- | --- |
| `NAME: EXPRESSION` | — | Define a tag (token class) |
| `:c` | file path | Load tag definitions from a file |
| `:p` | text | Tokenize the given text |
| `:d` | file path | Tokenize the contents of a file |
| `:o` | file path | Redirect tokenizer output to a file |
| `:l` | — | List current tag definitions |
| `:a` | — | Print the formal definition of each automaton |
| `:s` | file path | Save current tag definitions to a file |
| `:q` | — | Exit |

Example session that loads tag definitions and tokenizes an input file:

```text
:c tags.txt
:d input.txt
:q
```

You can also pipe a script of commands into the driver:

Linux / macOS:

```bash
python main.py < commands.txt
```

Windows (PowerShell):

```powershell
Get-Content commands.txt | python main.py
```

## Testing

The suite runs under `pytest` (configured in `pyproject.toml`, `testpaths = test`).
It includes unit tests for the automaton, regex parser, tags, lexer and command
handler, plus an **end-to-end** suite (`test/test_e2e.py`) that feeds real
source snippets through the full *define -> compile -> tokenize* pipeline and
asserts exact token streams (identifiers, integers, multi-character operators,
quoted strings, line comments, whitespace runs, escaped metacharacters, the
wildcard transition, lambda, unknown characters, save/load round-trips and
UTF-8 file input).

Linux / macOS:

```bash
python -m pytest                 # full suite with coverage
python -m pytest test/test_e2e.py -v   # just the end-to-end suite
```

Windows (PowerShell):

```powershell
python -m pytest
python -m pytest test/test_e2e.py -v
```

Or via the Makefile (Git Bash / WSL on Windows): `make test`, `make lint`,
`make format`, `make typecheck`.

## Cross-platform support

The analyzer runs identically on Linux, macOS and Windows:

- All file reads/writes use an explicit `encoding="utf-8"`, and the CLI
  reconfigures `stdin`/`stdout`/`stderr` to UTF-8, so input and redirected
  output are not affected by a legacy Windows console code page.
- No hardcoded path separators; paths are passed straight to `open`.
- `.gitattributes` pins line endings to LF in the repository and working tree
  on every platform, so formatting checks and test fixtures behave the same.
- CI exercises the suite on `ubuntu-latest`, `macos-latest` and
  `windows-latest` across Python 3.11, 3.12 and 3.13.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the token grammar and component
layout.

## Project structure

```text
lexical-analyzer/
├── main.py                         # Entry point -> src.infrastructure.cli:main
├── src/
│   ├── domain/
│   │   ├── automaton.py            # State and FiniteAutomaton (NFA) with epsilon-closure matching
│   │   ├── regex_parser.py         # RPN regex -> NFA (union, concat, star, escapes)
│   │   └── tag.py                  # Tag (named automaton) and tag-definition parser
│   ├── application/
│   │   ├── lexer.py                # LexicalAnalyzer: longest-match tokenization, overlap check
│   │   └── command_handler.py      # Tag/file management and tokenization orchestration
│   └── infrastructure/
│       └── cli.py                  # Interactive command interpreter
├── test/                           # pytest suite
├── docs/project-specification.pdf  # Original assignment specification
├── pyproject.toml                  # Packaging, ruff, mypy, pytest/coverage config
├── Makefile                        # run / test / install / format / lint helpers
└── requirements.txt
```

## License

Released under the [MIT License](LICENSE).
