from pathlib import Path

from factdiff import diff
from factdiff.cli import main
from factdiff.core import figures, names, quotes, sentences

EX = Path(__file__).parent.parent / "examples"


def kinds(old, new):
    return [c.kind for c in diff(old, new).changes]


def test_identical_text_has_no_changes():
    text = (EX / "before.md").read_text(encoding="utf-8")
    r = diff(text, text)
    assert r.changes == [] and r.reworded == 0


def test_example():
    r = diff((EX / "before.md").read_text(encoding="utf-8"), (EX / "after.md").read_text(encoding="utf-8"))
    got = [(c.kind, c.old, c.new) for c in r.changes if c.kind in ("figure", "name")]
    assert ("figure", "1,248", "more than 1,200") in got
    assert ("figure", "€4.23 million", "€4.2 million") in got
    assert ("name", "Weber", "Wener") in got
    quote = next(c for c in r.changes if c.kind == "quote")
    assert quote.detail == 'dropped "not"'
    assert [c.kind for c in r.changes if c.kind in ("removed", "added")] == ["removed", "added"]
    assert r.reworded == 1


def test_rewording_alone_is_not_a_change():
    assert kinds("Revenue rose to €4.2 million in 2025.", "In 2025, revenue climbed to €4.2 million.") == []


def test_negation_outside_quotes():
    assert kinds("The council approved the plan on Monday.", "The council did not approve the plan on Monday.") == ["negation"]


def test_german():
    old = "Die Verluste im Netz sanken auf 39,6 Prozent. Die Stadtwerke beschäftigten 1.248 Menschen."
    new = "Im Netz sanken die Verluste auf rund 40 Prozent. Bei den Stadtwerken arbeiteten 1.248 Menschen."
    r = diff(old, new)
    assert [(c.kind, c.old, c.new) for c in r.changes] == [("figure", "39,6 Prozent", "rund 40 Prozent")]


def test_extractors():
    assert figures("Up to €3bn and about 40% in 2025.") == ["Up to €3bn", "about 40%", "2025"]
    assert figures("1. First point costs $5m.") == ["$5m"]  # list marker skipped
    assert quotes('He said „wir bleiben“ and “we stay”.') == ["wir bleiben", "we stay"]
    assert names("Anna Weber met Tom Krause.") == ["Weber", "Tom", "Krause"]
    assert [s.line for s in sentences("One. Two.\n\nThree.")] == [1, 1, 3]


def test_cli(tmp_path, capsys):
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    a.write_text("It cost €4.23 million.", encoding="utf-8")
    b.write_text("It cost €4.2 million.", encoding="utf-8")
    assert main([str(a), str(b)]) == 0
    assert "€4.23 million -> €4.2 million" in capsys.readouterr().out
    assert main([str(a), str(b), "--fail"]) == 1
    assert main([str(a), str(a), "--fail"]) == 0
    assert main([str(a), str(b), "-f", "json"]) == 0


def test_abbreviations_do_not_end_a_sentence():
    from factdiff.core import sentences
    for text in ("The probe flew on Nov. 30, 2022.", "The report by K. W. Marvel is out.", "Dr. Weber came.",
                 "Die Sitzung ist am 3. März 2026."):
        assert [s.text for s in sentences(text)] == [text]
    assert len(sentences("He left. She stayed.")) == 2
    assert len(sentences("It closed in 2022. Nobody came.")) == 2


def test_apostrophe_style_is_not_a_change():
    from factdiff.core import diff
    assert not diff("We saw the Sun’s light and it didn’t fade.", "We saw the Sun's light and it didn't fade.").changes


def test_spaces_as_thousands_separator():
    from factdiff.core import figures
    assert figures("There were 634 000 deaths and 1 250 000 cases.") == ["634 000", "1 250 000"]
    assert figures("In 2025 100 people came.") == ["2025", "100"]
