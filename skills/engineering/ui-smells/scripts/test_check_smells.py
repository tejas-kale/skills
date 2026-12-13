"""Tests for check_smells: fixtures per platform, plus allow markers and false-positive guards."""

import pathlib

import pytest

from check_smells import check_text, main

FIX = pathlib.Path(__file__).parent / "fixtures"


def codes(name, text=None):
    path = FIX / name
    return {(f.level, f.code) for f in check_text(str(path), text if text is not None else path.read_text())}


@pytest.mark.parametrize("name, expected", [
    ("smelly.html", {"purple", "gradient", "aurora", "glass", "parallax", "glow", "eyebrow", "pulse",
                     "emoji", "hype", "not-just", "telemetry", "card-grid"}),
    ("SmellyView.swift", {"purple", "gradient", "aurora", "eyebrow", "emoji", "hype", "pulse", "telemetry", "glass"}),
    ("smelly.lvdash.json", {"emoji", "hype", "telemetry"}),
    ("smelly_tui.py", {"eyebrow", "emoji", "hype", "telemetry"}),
])
def test_smelly_fixture_raises_every_smell(name, expected):
    assert {code for _, code in codes(name)} == expected


@pytest.mark.parametrize("name", ["clean.html", "CleanView.swift", "clean.lvdash.json", "clean_tui.py"])
def test_clean_fixture_is_clean(name):
    assert codes(name) == set()


def test_allow_marker_needs_a_reason():
    text = '<span class="animate-pulse">x</span> <!-- ui-smells: allow pulse -->\n'
    assert codes("x.html", text) == {("error", "allow-no-reason"), ("error", "pulse")}


def test_allow_marker_on_line_above_covers_next_line():
    text = "/* ui-smells: allow glass — overlay keeps text legible */\n.modal { backdrop-filter: blur(4px); }\n"
    assert codes("x.css", text) == set()


def test_allow_marker_covers_only_named_code():
    text = '<h1 class="text-violet-600">🚀 Hi</h1> <!-- ui-smells: allow purple — brand colour -->\n'
    assert codes("x.html", text) == {("error", "emoji")}


@pytest.mark.parametrize("text", [
    '<div class="transform rotate-3">Pagination 10 / 20</div>',  # CSS class and page counter
    '<p>Active projects</p>',  # status word inside a sentence
    '<a href="https://EXAMPLE.com//x">docs</a>',
    '<p>Read about how to transform data</p>',
])
def test_false_positive_guards(text):
    assert codes("x.html", text + "\n") == set()


def test_comments_are_not_ui_text():
    assert codes("x.ts", "// Supercharge 🚀 this later\nconst a = 1\n") == set()


def test_stylesheet_eyebrow_is_warning_not_error():
    assert codes("x.css", ".kicker { text-transform: uppercase; letter-spacing: .2em }\n") == {("warning", "eyebrow")}


def test_main_exit_codes(capsys):
    assert main([str(FIX / "clean.html")]) == 0
    assert main([str(FIX / "smelly.html")]) == 1
    assert "errors" in capsys.readouterr().out
