"""Compare two versions of a text and report only the facts that changed.

Facts are figures (with their hedges: "more than 1,200"), quotations, names and
negations. Sentences are aligned between the versions; a sentence that was only
reworded is not reported. Deterministic, standard library only.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import asdict, dataclass, field

KINDS = ("figure", "quote", "name", "negation", "removed", "added")

_HEDGE = (r"(?:about|around|roughly|nearly|almost|approximately|over|more than|less than|fewer than|under|up to|"
          r"at least|at most|some|rund|etwa|ungefähr|fast|knapp|über|mehr als|weniger als|unter|bis zu|mindestens|"
          r"höchstens|gut)")
_SCALE = (r"(?:percentage points?|prozentpunkte|percent|per cent|prozent|%|million|mio\.?|billion|bn|milliarden|"
          r"mrd\.?|thousand|tausend|trillion|m\b|k\b)")
_CURRENCY = r"(?:€|\$|£|EUR|USD|GBP|Euro|euros?|dollars?|pounds?)"
_FIGURE = re.compile(
    rf"(?i:(?P<hedge>{_HEDGE})\s+)?(?P<fig>(?:{_CURRENCY}\s?)?\d{{1,3}}(?: \d{{3}})+(?![\d.,]*\d)|(?:{_CURRENCY}\s?)?\d[\d.,]*\d|(?:{_CURRENCY}\s?)?\d)"
    rf"(?P<tail>(?i:(?:\s?{_SCALE})?(?:\s?{_CURRENCY})?))",
)
_QUOTE = re.compile("“([^“”]+?)”|„([^“”„]+?)[“”]|«([^«»]+?)»|»([^«»]+?)«|\"([^\"]+?)\"")
_NEGATION = re.compile(r"(?i)\b(?:not|no|never|none|nobody|nothing|neither|nor|without|nicht|kein\w*|nie|niemals|"
                       r"nichts|niemand|weder|ohne)\b|n't\b")
_CAP = re.compile(r"(?<![\w-])[A-ZÄÖÜÀ-Þ][\w'’\-]+")
_SENTENCE = re.compile(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”“»«]))\s+(?=[\"„“»«]?[A-ZÄÖÜ0-9])|\n\s*\n")
# A full stop after these does not end a sentence: "Nov. 30", "K. W. Marvel", "Dr. Weber", "am 3. März".
_ABBREVIATION = re.compile(
    r"(?:\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Okt|Nov|Dec|Dez|Dr|Prof|Mr|Mrs|Ms|St|Sen|Rep|Gov|Gen|No|Nr|Ch|"
    r"Vol|Fig|Abb|vs|ca|bzw|Abs|Art|et al|z\. ?B|d\. ?h|u\. ?a)|(?<![\w'])[A-ZÄÖÜ])\.$")
_ORDINAL = re.compile(r"(?:^|\s)\d{1,2}\.$")
_MONTH = re.compile(r"(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\b")
_GERMAN = re.compile(r"(?i)\b(?:und|der|die|das|nicht|ist|mit|von|für|auf|dem|den|ein|eine|sich|auch|wird)\b")


@dataclass
class Sentence:
    text: str
    line: int


@dataclass
class Change:
    kind: str
    old_line: int | None
    new_line: int | None
    old: str
    new: str
    detail: str = ""


@dataclass
class Report:
    changes: list[Change]
    reworded: int = 0  # sentences changed without a fact change

    @property
    def summary(self) -> dict[str, int]:
        return {"changes": len(self.changes), **{k: sum(c.kind == k for c in self.changes) for k in KINDS},
                "reworded_without_fact_change": self.reworded}

    def to_dict(self) -> dict:
        return {"summary": self.summary, "changes": [asdict(c) for c in self.changes]}


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("\u00a0", " ").replace("\u2019", "'")
    return re.sub(r"\s+", " ", text).strip()


def words(text: str) -> list[str]:
    return re.findall(r"\w+", _plain(text).lower())


def sentences(text: str) -> list[Sentence]:
    parts, last = [], 0
    for m in _SENTENCE.finditer(text):
        before = text[last:m.start()]
        if "\n\n" not in re.sub(r"[ \t]", "", m.group(0)) and (
                _ABBREVIATION.search(before[-12:]) or _ORDINAL.search(before[-5:]) and _MONTH.match(text, m.end())):
            continue
        parts.append(before)
        last = m.end()
    parts.append(text[last:])
    out, pos = [], 0
    for part in parts:
        idx = text.find(part, pos)
        if part.strip():
            out.append(Sentence(_plain(part), text.count("\n", 0, idx) + 1))
        pos = idx + len(part)
    return out


def figures(s: str) -> list[str]:
    out = []
    for m in _FIGURE.finditer(s):
        if re.match(r"\d[.)]\s", s[m.start("fig"):m.start("fig") + 3]) and m.start() == 0:
            continue  # list marker "1. "
        hedge = (m["hedge"] + " ") if m["hedge"] else ""
        out.append(_plain(hedge + m["fig"] + m["tail"]))
    return out


def quotes(s: str) -> list[str]:
    return [next(g for g in m.groups() if g is not None).strip() for m in _QUOTE.finditer(s)]


def names(s: str) -> list[str]:
    """Capitalised words, except the first word of the sentence."""
    tokens = [m.group(0) for m in _CAP.finditer(s)]
    first = re.match(r"[\W\d]*([\w'’\-]+)", s)
    if tokens and first and tokens[0] == first.group(1):
        tokens = tokens[1:]
    return tokens


def negations(s: str) -> int:
    return len(_NEGATION.findall(s))


def _word_changes(old: list[str], new: list[str]) -> str:
    out = []
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if op == "replace":
            out.append(f'"{" ".join(old[a1:a2])}" became "{" ".join(new[b1:b2])}"')
        elif op == "delete":
            out.append(f'dropped "{" ".join(old[a1:a2])}"')
        elif op == "insert":
            out.append(f'added "{" ".join(new[b1:b2])}"')
    return "; ".join(out)


def _multiset_diff(old: list[str], new: list[str]) -> tuple[list[str], list[str]]:
    gone, came = list(old), []
    for x in new:
        if x in gone:
            gone.remove(x)
        else:
            came.append(x)
    return gone, came


def _similar(a: str, b: str) -> float:
    return difflib.SequenceMatcher(a=a.lower(), b=b.lower()).ratio()


def _same_sentence(a: str, b: str) -> float:
    """How likely two sentences are versions of each other: character similarity or shared words."""
    wa, wb = set(words(a)), set(words(b))
    jaccard = len(wa & wb) / len(wa | wb) if wa | wb else 0.0
    return max(_similar(a, b), jaccard + 0.15 if jaccard >= 0.35 else 0.0)


def compare(old: Sentence, new: Sentence, german: bool) -> list[Change]:
    """Fact changes between two versions of one sentence."""
    out: list[Change] = []
    gone, came = _multiset_diff(figures(old.text), figures(new.text))
    if gone or came:
        out.append(Change("figure", old.line, new.line, ", ".join(gone) or "–", ", ".join(came) or "–", new.text))

    oq, nq = quotes(old.text), quotes(new.text)
    for q in oq:
        if q in nq:
            continue
        best = max(nq, key=lambda n: _similar(q, n), default=None)
        if best is not None and _similar(q, best) >= 0.5:
            detail = _word_changes(words(q), words(best))
            if detail:
                out.append(Change("quote", old.line, new.line, q, best, detail))
            nq = [n for n in nq if n is not best]
        else:
            out.append(Change("quote", old.line, new.line, q, "–", "quote removed"))
    for q in nq:
        if q not in oq and not any(_similar(q, o) >= 0.5 for o in oq):
            out.append(Change("quote", old.line, new.line, "–", q, "quote added"))

    gone, came = _multiset_diff(names(old.text), names(new.text))
    # Inside quotes, names are part of the quote check already.
    pairs = []
    for g in gone:
        best = max(came, key=lambda c: _similar(g, c), default=None)
        if best is not None and (_similar(g, best) >= 0.75 or not german):
            pairs.append((g, best))
            came.remove(best)
    for g, c in pairs:
        short, long_ = sorted((g, c), key=len)
        if long_.startswith(short) and len(long_) - len(short) <= 2:
            continue  # inflection: Stadtwerke / Stadtwerken, report / reports
        if not any(g in q for q in oq):
            out.append(Change("name", old.line, new.line, g, c, new.text))

    if negations(old.text) != negations(new.text) and not any(c.kind == "quote" for c in out):
        out.append(Change("negation", old.line, new.line, old.text, new.text,
                          f"{negations(old.text)} negation(s) before, {negations(new.text)} after"))
    return out


def _has_facts(s: Sentence) -> bool:
    return bool(figures(s.text) or quotes(s.text))


def diff(old_text: str, new_text: str) -> Report:
    """Fact changes from old_text to new_text."""
    a, b = sentences(old_text), sentences(new_text)
    german = len(_GERMAN.findall(old_text + new_text)) > 0.02 * max(1, len(words(old_text + new_text)))
    changes: list[Change] = []
    reworded = 0
    sm = difflib.SequenceMatcher(a=[s.text for s in a], b=[s.text for s in b], autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal":
            continue
        olds, news = a[a1:a2], b[b1:b2]
        # Pair each old sentence with its most similar new sentence in the block.
        used: set[int] = set()
        for o in olds:
            scored = [(_same_sentence(o.text, n.text), j) for j, n in enumerate(news) if j not in used]
            score, j = max(scored, default=(0.0, -1))
            if score >= 0.5:
                used.add(j)
                found = compare(o, news[j], german)
                changes.extend(found)
                reworded += not found
            elif _has_facts(o):
                changes.append(Change("removed", o.line, None, o.text, "–",
                                      "; ".join(figures(o.text) + [f"“{q}”" for q in quotes(o.text)])))
        for j, n in enumerate(news):
            if j not in used and _has_facts(n):
                changes.append(Change("added", None, n.line, "–", n.text,
                                      "; ".join(figures(n.text) + [f"“{q}”" for q in quotes(n.text)])))
    changes.sort(key=lambda c: (c.new_line or c.old_line or 0))
    return Report(changes, reworded)
