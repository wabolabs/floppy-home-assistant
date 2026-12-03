"""Security regression tests for the integration and bundled card."""

from __future__ import annotations

import json
import re
from pathlib import Path

from custom_components.floppy.const import DOMAIN
from custom_components.floppy.util import normalize_url, quote_path_segment

from conftest import API_KEY, BASE_URL

ROOT = Path(__file__).resolve().parent.parent
CARD = ROOT / "floppy-upcoming-card.js"
TRANSLATIONS = ROOT / "custom_components" / "floppy" / "translations"


def test_card_has_no_dangerous_dom_apis():
    source = CARD.read_text(encoding="utf-8")
    for pattern in (
        r"\beval\s*\(",
        r"\bnew\s+Function\s*\(",
        r"\.innerHTML\s*=",
        r"\bunsafeHTML\b",
        r"\bdocument\.write\s*\(",
    ):
        assert not re.search(pattern, source), pattern


def test_card_external_links_are_noopener():
    source = CARD.read_text(encoding="utf-8")
    external = re.findall(r"<a\b[^>]*target=\"_blank\"[^>]*>", source)
    assert external
    for anchor in external:
        assert 'rel="noopener noreferrer"' in anchor, anchor


def test_card_has_no_hardcoded_credentials():
    source = CARD.read_text(encoding="utf-8").lower()
    for marker in ("api_key", "api-key", "authorization", "bearer "):
        assert marker not in source


def test_normalize_url_rejects_unsafe_values():
    for value in (
        "javascript:alert(1)",
        "data:text/html,hello",
        "http://user:secret@floppy.test",
        "http://floppy.test/?key=secret",
        "//floppy.test",
        "",
        None,
    ):
        try:
            normalize_url(value)
        except ValueError:
            pass
        else:  # pragma: no cover - a regression should fail loudly
            raise AssertionError(f"accepted unsafe URL: {value!r}")


def test_quote_path_segment_rejects_traversal():
    for value in ("..", "../x", "a/b", "a\\b", "%2e%2e", "", "a b", "a?b", "a#b"):
        try:
            quote_path_segment(value)
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError(f"accepted unsafe segment: {value!r}")


async def test_entities_do_not_expose_api_key(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    for state in hass.states.async_all():
        assert API_KEY not in str(dict(state.attributes))
        assert API_KEY not in (state.state or "")

    runtime = hass.data[DOMAIN][config_entry.entry_id]
    assert runtime["data"].url == BASE_URL


def test_translation_files_match_the_source_strings():
    source = json.loads(
        (ROOT / "custom_components" / "floppy" / "strings.json").read_text(encoding="utf-8")
    )
    english = json.loads((TRANSLATIONS / "en.json").read_text(encoding="utf-8"))
    danish = json.loads((TRANSLATIONS / "da.json").read_text(encoding="utf-8"))
    assert english == source

    def keys(value, prefix=""):
        if isinstance(value, dict):
            for key, child in value.items():
                yield from keys(child, f"{prefix}.{key}" if prefix else key)
        else:
            yield prefix

    assert set(keys(english)) == set(keys(danish))


def test_bundled_card_matches_the_source_file():
    source = ROOT / "floppy-upcoming-card.js"
    bundled = ROOT / "custom_components" / "floppy" / "frontend" / "floppy-upcoming-card.js"
    assert source.read_bytes() == bundled.read_bytes()
