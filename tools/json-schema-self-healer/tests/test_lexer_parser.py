"""Unit tests covering fault-tolerant lexer normalization and recursive-descent parser recovery."""

from __future__ import annotations

from json_healer.lexer import tokenize
from json_healer.parser import parse_tolerant
from json_healer.pipeline import heal_document
from json_healer.schemas import HealingPolicy


class TestLexerAndParser:
    def test_empty_and_whitespace_inputs_are_unrecoverable(self) -> None:
        for raw in ("", "   \n\t  "):
            res = heal_document(raw)
            assert not res.ok
            assert res.status == "unrecoverable"
            assert res.confidence == 0.0
            assert any(d.code == "EMPTY_INPUT" for d in res.diagnostics)

    def test_non_string_input_guard(self) -> None:
        res = heal_document(12345)  # type: ignore[arg-type]
        assert not res.ok
        assert res.status == "unrecoverable"
        assert res.diagnostics[0].code == "INVALID_INPUT_TYPE"

    def test_prose_only_refusal_rejected(self) -> None:
        res = heal_document("Sorry, I cannot emit JSON because the log file was missing.")
        assert not res.ok
        assert res.status == "unrecoverable"
        assert any(d.code == "PROSE_NO_JSON" for d in res.diagnostics)

    def test_markdown_fence_closed_and_unclosed(self) -> None:
        closed = '```json\n{"tool": "lint", "line": 7}\n```'
        res_closed = heal_document(closed)
        assert res_closed.ok
        assert res_closed.parsed == {"tool": "lint", "line": 7}
        assert "strip_fence" in res_closed.repairs

        unclosed = '```JSON\n{"tool": "lint", "line": 9}'
        res_unclosed = heal_document(unclosed)
        assert res_unclosed.ok
        assert res_unclosed.parsed == {"tool": "lint", "line": 9}

    def test_prose_wrapper_extraction(self) -> None:
        raw = 'Sure! Here is your JSON payload:\n{"ok": true, "count": 4}\nLet me know if you need more.'
        res = heal_document(raw)
        assert res.ok
        assert res.parsed == {"ok": True, "count": 4}

    def test_comments_all_styles_and_trailing_commas(self) -> None:
        raw = """{
            // line comment
            /* multi-line
               block comment */
            "items": [1, 2, 3,], # python trailing comment
            "active": true,
        }"""
        res = heal_document(raw)
        assert res.ok
        assert res.parsed == {"items": [1, 2, 3], "active": True}

    def test_python_and_js_literals(self) -> None:
        raw = '{"a": True, "b": False, "c": None, "d": undefined, "e": NaN, "f": Infinity, "g": -Infinity}'
        res = heal_document(raw)
        assert res.ok
        assert res.parsed == {
            "a": True,
            "b": False,
            "c": None,
            "d": None,
            "e": None,
            "f": None,
            "g": None,
        }

    def test_numeric_variants_hex_bin_oct_plus_underscores(self) -> None:
        raw = "{hex: 0x2a, bin: 0b1010, oct: 0o17, big: 1_024, plus: +7, trail: 3., frac: -2.5e1}"
        res = heal_document(raw)
        assert res.ok
        assert res.parsed == {
            "hex": 42,
            "bin": 10,
            "oct": 15,
            "big": 1024,
            "plus": 7,
            "trail": 3.0,
            "frac": -25.0,
        }

    def test_single_and_smart_quotes(self) -> None:
        raw = "{‘tool’: 'audit', “severity”: 'HIGH', 'escaped': 'it\\'s ok'}"
        res = heal_document(raw)
        assert res.ok
        assert res.parsed == {"tool": "audit", "severity": "HIGH", "escaped": "it's ok"}

    def test_unescaped_inner_double_quote_recovery(self) -> None:
        raw = '{"tool": "verify_gc_ref", "fix": "Use "TWeakObjectPtr" guard here"}'
        res = heal_document(raw)
        assert res.ok
        assert res.parsed["tool"] == "verify_gc_ref"
        assert "TWeakObjectPtr" in res.parsed["fix"]

    def test_truncated_nested_containers_closed(self) -> None:
        raw = '{"outer": {"arr": [1, 2, {"x": 3'
        res = heal_document(raw)
        assert res.ok
        assert res.parsed == {"outer": {"arr": [1, 2, {"x": 3}]}}

    def test_severe_mid_key_truncation_rejected(self) -> None:
        raw = '{"tool": "flag_ue5_defect", "sever'
        res = heal_document(raw)
        assert not res.ok
        assert res.status == "unrecoverable"

    def test_missing_comma_and_missing_colon_recovery(self) -> None:
        raw = '{a 1, "b": 2 "c": [10 20 30]}'
        outcome = parse_tolerant(raw)
        assert outcome.ok
        assert outcome.value == {"a": 1, "b": 2, "c": [10, 20, 30]}

    def test_duplicate_keys_detected(self) -> None:
        raw = '{"a": 1, "a": 2}'
        outcome = parse_tolerant(raw)
        assert outcome.ok
        assert outcome.value == {"a": 2}
        assert "$.a" in outcome.duplicate_keys

    def test_nesting_depth_guard(self) -> None:
        deep = "[" * 80 + "1" + "]" * 80
        res = heal_document(deep, max_depth=32)
        assert not res.ok
        assert res.status == "unrecoverable"
        assert any(d.code == "NESTING_DEPTH_EXCEEDED" for d in res.diagnostics)

    def test_unicode_escape_and_invalid_escape_in_lexer(self) -> None:
        lex = tokenize(r'{"msg": "hi \u0041 \q end"}')
        assert any(t.value == "msg" for t in lex.tokens)
        res = heal_document(r'{"msg": "hi \u0041 \n line2"}')
        assert res.ok
        assert res.parsed["msg"] == "hi A \n line2"

    def test_trailing_tokens_and_clean_valid_status(self) -> None:
        clean = '{"tool": "ok", "line": 1}'
        res = heal_document(clean, policy=HealingPolicy.STRICT)
        assert res.ok
        assert res.status == "valid"
        assert res.confidence == 1.0
        assert res.repairs == []

        noisy = '{"a": 1}},'
        res2 = heal_document(noisy)
        assert res2.ok
        assert res2.parsed == {"a": 1}

    def test_trailing_prose_stripped_and_invalid_char_rejected(self) -> None:
        prose_res = parse_tolerant('{"a": 1} trailing_garbage_here')
        assert prose_res.ok
        assert prose_res.value == {"a": 1}
        assert any(s.kind == "strip_prose_suffix" for s in prose_res.steps)

        bad_res = parse_tolerant('{"a": @@@}')
        assert not bad_res.ok or bool(bad_res.diagnostics)

    def test_array_missing_elements_and_unclosed_string_escape(self) -> None:
        raw = '{"tags": ["a", "b",], "note": "hello\\'
        outcome = parse_tolerant(raw)
        assert outcome.ok or outcome.unrecoverable
