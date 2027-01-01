"""Tests for RFC 6902 JSON Patch generation, application, pointer escaping, and unified diffs."""

from __future__ import annotations

from json_healer.patch import (
    apply_rfc6902_patch,
    escape_pointer,
    generate_rfc6902_patch,
    unescape_pointer,
    unified_diff,
)


class TestRfc6902Patch:
    def test_pointer_escaping_round_trip(self) -> None:
        raw_key = "a/b~c/d~0"
        esc = escape_pointer(raw_key)
        assert esc == "a~1b~0c~1d~00"
        assert unescape_pointer(esc) == raw_key

    def test_dict_and_list_patch_round_trip(self) -> None:
        src = {"a/b": 1, "keep": "ok", "drop": True, "arr": [1, 2, 3]}
        dst = {"a/b": 2, "keep": "ok", "added": {"x": 9}, "arr": [1, 99, 3, 4]}
        ops = generate_rfc6902_patch(src, dst)
        assert ops
        patched = apply_rfc6902_patch(src, ops)
        assert patched == dst

    def test_list_shrink_and_root_replace(self) -> None:
        src = [1, 2, 3, 4]
        dst = [1, 2]
        ops = generate_rfc6902_patch(src, dst)
        assert apply_rfc6902_patch(src, ops) == dst

        assert apply_rfc6902_patch({"a": 1}, generate_rfc6902_patch({"a": 1}, "scalar")) == "scalar"
        assert generate_rfc6902_patch({"a": 1}, {"a": 1}) == []

    def test_unified_diff_contains_hunk_header(self) -> None:
        diff = unified_diff('{"a":1}\n', '{\n  "a": 1\n}\n')
        assert "@@" in diff
        assert "---" in diff
        assert "+++" in diff
