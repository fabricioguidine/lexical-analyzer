"""End-to-end tests: real source snippets through the full lexer pipeline.

Each test builds a tag set the way a user would (mostly via ``NAME: EXPRESSION``
definition lines), compiles every tag to an NFA, and tokenizes real input,
asserting the exact token stream. Expressions are in reverse Polish notation
(``+`` union, ``.`` concatenation, ``*`` Kleene star, ``LAMBDA`` empty string).

The definition-line parser strips surrounding whitespace from the expression,
so whitespace tokens (whose expression begins with a space) are constructed
directly via :class:`Tag`; everything else flows through the parser.
"""

from __future__ import annotations

import pytest

from src.application.command_handler import CommandHandler
from src.application.lexer import LexicalAnalyzer
from src.domain.tag import Tag, TagDefinitionParser

LOWER = "abcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"


def _alternation(chars: str) -> str:
    """RPN for a single character drawn from ``chars`` (c0 c1 + c2 + ...)."""
    it = iter(chars)
    expr = next(it)
    for ch in it:
        expr += ch + "+"
    return expr


LETTER = _alternation(LOWER)
DIGIT = _alternation(DIGITS)
IDENT = f"{LETTER}{LETTER}*."  # letter . (letter)*
INTEGER = f"{DIGIT}{DIGIT}*."  # digit . (digit)*
SPACE_EXPR = " *"  # one space, starred -> one or more spaces


def build_handler(definitions: list[str], extra_tags: list[Tag] | None = None) -> CommandHandler:
    """Build a CommandHandler from 'NAME: EXPR' lines plus pre-built tags."""
    handler = CommandHandler()
    for line in definitions:
        tag = handler.parse_tag_line(line)
        assert tag is not None, f"definition rejected by parser: {line!r}"
        assert handler.add_tag(tag), f"duplicate tag while building: {line!r}"
    for tag in extra_tags or []:
        assert handler.add_tag(tag), f"duplicate pre-built tag: {tag.name!r}"
    return handler


def test_e2e_assignment_statement() -> None:
    """`foo = 100` tokenizes to IDENT SPACE EQ SPACE INT."""
    handler = build_handler(
        [f"IDENT: {IDENT}", f"INT: {INTEGER}", "EQ: ="],
        extra_tags=[Tag("SPACE", SPACE_EXPR)],
    )
    assert handler.process_input("foo = 100") == "IDENT SPACE EQ SPACE INT"


def test_e2e_runs_of_whitespace_collapse_to_one_token() -> None:
    """Longest-match makes a run of spaces one SPACE token."""
    handler = build_handler([f"IDENT: {IDENT}"], extra_tags=[Tag("SPACE", SPACE_EXPR)])
    assert handler.process_input("ab    cd") == "IDENT SPACE IDENT"


def test_e2e_multi_char_operator_longest_match() -> None:
    """`==` is one EQ_EQ token, not two ASSIGN tokens (longest match wins)."""
    handler = build_handler(["ASSIGN: =", "EQ_EQ: ==."])
    assert handler.process_input("==") == "EQ_EQ"
    assert handler.process_input("=") == "ASSIGN"
    assert handler.process_input("===") == "EQ_EQ ASSIGN"


def test_e2e_definition_order_breaks_ties() -> None:
    """Equal-length matches resolve to the earlier-defined tag."""
    handler = build_handler(["KEYWORD: if.", f"IDENT: {IDENT}"])
    assert handler.process_input("if") == "KEYWORD"


def test_e2e_quoted_string_literal() -> None:
    """A double-quoted run of letters tokenizes as a single STRING."""
    string_rpn = chr(34) + LETTER + "*" + "." + chr(34) + "."  # " . (letter)* . "
    handler = build_handler([f"STRING: {string_rpn}", f"IDENT: {IDENT}"])
    assert handler.process_input(chr(34) + "hello" + chr(34)) == "STRING"


def test_e2e_line_comment_then_newline() -> None:
    """A `#` comment consumes letters; the newline is its own token."""
    comment_rpn = "#" + LETTER + "*" + "."  # '#' . (letter)*
    handler = build_handler([f"COMMENT: {comment_rpn}", f"IDENT: {IDENT}", "NL: \\n"])
    assert handler.process_input("#note" + chr(10) + "x") == "COMMENT NL IDENT"


def test_e2e_escaped_operator_metacharacters_are_literals() -> None:
    """Escaped ``*`` and ``+`` match their literal characters (unambiguous)."""
    handler = build_handler(["STAR: \\*", "PLUS: \\+"])
    assert handler.process_input("*+") == "STAR PLUS"
    assert handler.process_input("**+") == "STAR STAR PLUS"


def test_e2e_wildcard_dot_matches_any_character() -> None:
    """An escaped ``.`` produces a wildcard transition matching any char."""
    handler = build_handler(["ANY: \\."])  # escaped dot -> wildcard transition
    assert handler.process_input("xQ9") == "ANY ANY ANY"


def test_e2e_lambda_tag_does_not_satisfy_unmatched_char() -> None:
    """A lambda-only tag cannot tokenize a non-empty unmatched char."""
    handler = build_handler(["EMPTY: \\l", f"IDENT: {IDENT}"])
    assert handler.process_input("ab") == "IDENT"
    with pytest.raises(ValueError):
        handler.process_input("9")  # no tag matches a digit


def test_e2e_unknown_character_raises_with_position() -> None:
    """An untokenizable character raises ValueError naming its position."""
    handler = build_handler([f"IDENT: {IDENT}"])
    with pytest.raises(ValueError) as exc:
        handler.process_input("ab9")
    assert "position 2" in str(exc.value)


def test_e2e_empty_input_yields_no_tokens() -> None:
    """Empty input produces an empty token stream."""
    handler = build_handler([f"IDENT: {IDENT}"])
    assert handler.process_input("") == ""


def test_e2e_mini_language_snippet() -> None:
    """A small assignment-with-comment line tokenizes exactly."""
    comment_rpn = "#" + LETTER + "*" + "."
    handler = build_handler(
        [f"IDENT: {IDENT}", f"INT: {INTEGER}", "EQ: =", "NL: \\n", f"COMMENT: {comment_rpn}"],
        extra_tags=[Tag("SPACE", SPACE_EXPR)],
    )
    source = "x = 42" + chr(10) + "#done"
    expected = "IDENT SPACE EQ SPACE INT NL COMMENT"
    assert handler.process_input(source) == expected


def test_e2e_save_load_round_trip_preserves_tokenization(tmp_path) -> None:
    """Tags saved to disk and reloaded tokenize identically (path-portable)."""
    handler = build_handler([f"IDENT: {IDENT}", "DASH: -"])
    tags_file = tmp_path / "tags.txt"
    handler.save_tags_to_file(str(tags_file))

    reloaded = CommandHandler()
    valid, invalid = reloaded.load_tags_from_file(str(tags_file))
    assert not invalid
    assert len(valid) == 2
    assert reloaded.process_input("ab-cd") == "IDENT DASH IDENT"


def test_e2e_tokenize_file_uses_utf8(tmp_path) -> None:
    """`process_file` reads UTF-8 input regardless of platform default."""
    handler = build_handler([f"IDENT: {IDENT}"], extra_tags=[Tag("SPACE", SPACE_EXPR)])
    src = tmp_path / "input.txt"
    src.write_text("hello world", encoding="utf-8")
    assert handler.process_file(str(src)) == "IDENT SPACE IDENT"


def test_e2e_direct_lexer_token_list() -> None:
    """LexicalAnalyzer returns the exact list of tag names."""
    lexer = LexicalAnalyzer([Tag("IDENT", IDENT), Tag("INT", INTEGER), Tag("SPACE", SPACE_EXPR)])
    assert lexer.tokenize("ab 12 cd") == ["IDENT", "SPACE", "INT", "SPACE", "IDENT"]


def test_e2e_definition_parser_rejects_malformed_lines() -> None:
    """Malformed definition lines are rejected before reaching the lexer."""
    assert TagDefinitionParser.parse("NAME:novspace") is None
    assert TagDefinitionParser.parse("NAME : x") is None
    assert TagDefinitionParser.parse(": x") is None
    assert TagDefinitionParser.parse("NAME: ") is None
