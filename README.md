# factdiff

[![tests](https://github.com/Paulneumanndev/factdiff/actions/workflows/tests.yml/badge.svg)](https://github.com/Paulneumanndev/factdiff/actions/workflows/tests.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green) ![No dependencies](https://img.shields.io/badge/dependencies-none-lightgrey)

See which facts changed between two versions of a text, and only those. `factdiff` aligns the sentences of both versions and reports changed figures, quotes, names and negations. A sentence that was only reworded is not shown.

You ask a language model to tighten a paragraph, fix the grammar or translate a headline back. A normal diff marks every line. The one change that matters, 1,248 employees becoming "more than 1,200", or a "not" disappearing from a quote, is lost in the noise.

```
$ factdiff before.md after.md
1/1       FIGURE    1,248 -> more than 1,200
    At year end, the utility had more than 1,200 employees.
1/1       FIGURE    €4.23 million -> €4.2 million
    Revenue rose to €4.2 million in 2025.
3/3       QUOTE     “We will not raise the water tariff this year.”
    dropped "not"
3/3       NAME      Weber -> Wener
    Mayor Anna Wener said: “We will raise the water tariff this year.”
7/–       REMOVED   Investment in the northern pipeline totalled €812,000.
    facts: €812,000
–/7       ADDED     The new pumping station cost €1.2 million.
    facts: €1.2 million

6 fact changes (2 figures, 1 quote, 1 name, 0 negations, 1 removed, 1 added); 1 sentence reworded without a fact change
```

The numbers on the left are the line in the old and the new version.

## What it reports

| Change | Meaning |
|---|---|
| FIGURE | a number, amount, percentage or year changed, including its hedge ("about", "more than", "rund", "mehr als") |
| QUOTE | words inside quotation marks changed, with the changed words listed |
| NAME | a capitalised name changed (Weber to Wener). In German texts, where every noun is capitalised, only near spellings are reported |
| NEGATION | a "not", "no", "never", "nicht", "kein" appeared or disappeared outside a quote |
| REMOVED / ADDED | a sentence with figures or quotes has no counterpart in the other version |

- English and German: number formats, units (`€4.2m`, `39,6 Prozent`, `4,23 Mio. Euro`), quote marks (“…”, „…“, »…«, «…»).
- Inflections are not changes: "Stadtwerke" and "Stadtwerken", "report" and "reports".
- No dependencies, standard library only.

## Install

```bash
pip install git+https://github.com/Paulneumanndev/factdiff
```

## Use

```bash
factdiff before.md after.md
factdiff before.md after.md -f markdown    # table for a pull request comment
factdiff before.md after.md -f json        # for scripts
factdiff before.md after.md --fail         # exit 1 if any fact changed
```

### In Python

```python
from factdiff import diff

report = diff(original, edited_by_model)
if report.changes:
    raise ValueError(f"the edit changed {len(report.changes)} facts")
```

A guardrail for AI copy editing: let the model rewrite, then reject the rewrite if a fact moved.

### GitHub Action

Show the fact changes of an edited article in the job summary, or fail the job when an edit was supposed to be style only.

```yaml
- uses: Paulneumanndev/factdiff@v0.1.1
  with:
    old: drafts/article-v1.md
    new: content/article.md
    fail: "true"
```

## Limits

- It compares wording-level facts. A claim that changes in plain words ("approved" to "rejected") is only caught if it involves a negation, a figure, a quote or a name.
- Sentences are paired by similarity. A sentence rewritten beyond recognition shows up as removed and added, with its facts listed on both sides.
- Numbers written as words ("twelve") are not read.
- Related: [misquote](https://github.com/Paulneumanndev/misquote) checks quotes against their sources, [numcheck](https://github.com/Paulneumanndev/numcheck) does the same for figures, [datecheck](https://github.com/Paulneumanndev/datecheck) for dates. [quietedit](https://github.com/Paulneumanndev/quietedit) uses factdiff to watch published pages.
- To let an AI assistant run these checks on its own draft, use the MCP server [factcheck-mcp](https://github.com/Paulneumanndev/factcheck-mcp).

## Tests

```bash
pip install -e ".[dev]" && pytest
```

## License

MIT
