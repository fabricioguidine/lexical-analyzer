# lexical-analyzer

A hand-written, educational lexical analyzer. Token categories are not hard-coded: you define named tags as regular expressions, the engine compiles each one into a non-deterministic finite automaton (NFA), and the tokenizer scans input choosing the longest match, breaking ties by definition order.

[![CI](https://github.com/fabricioguidine/lexical-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/fabricioguidine/lexical-analyzer/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

The analyzer runs as an interactive command interpreter. It reports errors for characters it cannot tokenize and for malformed tag definitions.

## Features

- **User-defined token categories** declared as `NAME: EXPRESSION` tag definitions.
- **Reverse Polish notation regexes** with union (`+`), concatenation (`.`) and Kleene star (`*`) operators.
- **Thompson-style NFA construction**: each tag is compiled from single-character, empty-string, union, concatenation and star fragments.
- **Longest-match tokenization** with definition-order priority on ties.
- **Escape sequences** (`\n`, `\\`, `\*`, `\.`, `\+`, and `\l` for the empty string) plus the wildcard `.` transition.
- **Error reporting** for untokenizable characters and for invalid or duplicate tag definitions.
- **Inspection commands** to list tag definitions and dump the formal definition of each automaton.
- **File I/O** to load and save tag sets and to redirect tokenizer output to a file.
- **Overlap detection** that warns when two tag definitions can match the same strings.
- **Zero runtime dependencies** (Python standard library only).

## Requirements

- Python 3.10 or newer.
- No external runtime dependencies.
- Optional development tooling (pytest, pytest-cov, ruff, mypy) installs via the `dev` extra.

## Installation

```powershell
python -m pip install -e ".[dev]"
```

## Usage

The driver is an interactive command interpreter. Start it from the repository root:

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

```powershell
Get-Content commands.txt | python main.py
```

## How it works

A tag expression is parsed left to right as RPN: characters and `\l` push automata onto a stack, while operators pop operands and push the combined automaton. Each NFA is then matched against the input via epsilon-closure simulation, returning the end of the longest accepting prefix. The tokenizer repeats this across every tag at each position.

```mermaid
flowchart LR
    A[Source text] --> B[Scanner: try every tag's NFA at pos]
    B --> C[Pick longest match]
    C --> D{Tie on length?}
    D -- yes --> E[Prefer earlier-defined tag]
    D -- no --> F[Keep longest]
    E --> G[Emit tag name; advance pos]
    F --> G
    G --> B
    B -- no match --> H[Error: cannot tokenize character]
    B -- end of text --> I[Space-separated token names]
```

## Token classes

The lexer does not ship with a fixed token vocabulary. Token categories are the tags you define; the analyzer recognizes a token whenever some tag's compiled automaton matches. The table below lists the building blocks the regex engine understands.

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

A tag definition requires no space before the colon and exactly one space after it, and names must be unique. For example:

| Example tag | RPN expression | Recognizes |
| --- | --- | --- |
| `EQUALS` | `=` | A single `=` |
| `EQ` | `= = .` | The two-character operator `==` |
| `DIGIT` | `0 1 +` | A single `0` or `1` |
| `BINARY` | `0 1 + *` | Any string of `0` and `1`, including empty |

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

## Testing

The test suite uses pytest with coverage configured in `pyproject.toml`:

```powershell
pytest
```

## License

Released under the [MIT License](LICENSE).
