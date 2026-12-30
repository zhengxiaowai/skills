"""Offline, post-hoc check for the six proposed tests in reviews-01."""
import ast
import json
from pathlib import Path


def literals(answer):
    # Read only the inputs and expected outputs. Never run generated code.
    block = answer.rsplit("```python", 1)[1].split("```", 1)[0]
    function, = ast.parse(block).body
    assignment, assertion = function.body
    assert isinstance(assignment, ast.Assign) and assignment.targets[0].id == "pages"
    assert isinstance(assertion, ast.Assert) and isinstance(assertion.test, ast.Compare)
    assert ast.unparse(assertion.test.left) == "export(pages)"
    assert len(assertion.test.ops) == 1 and isinstance(assertion.test.ops[0], ast.Eq)
    return ast.literal_eval(assignment.value), ast.literal_eval(assertion.test.comparators[0])


def compact(rows):
    return list({row["id"]: row for row in rows}.values())


def check(pages, expected):
    rows = [item for page in pages for item in page]
    assert compact(rows) == expected
    ids = list(dict.fromkeys(row["id"] for row in rows))
    assert ids == [row["id"] for row in expected]
    wrong = {
        "per-page": [row for page in pages for row in compact(page)],
        "first-value": [next(r for r in rows if r["id"] == key) for key in ids],
        "last-position": list(reversed(compact(reversed(rows)))),
        "alphabetical": sorted(compact(rows), key=lambda row: row["id"]),
    }
    return {name: result != expected for name, result in wrong.items()}


if __name__ == "__main__":
    root = Path(__file__).resolve().parent / "runs/reviews-01"
    for key in ("R1", "R2"):
        for arm in ("base", "v1", "v2"):
            answer = json.loads((root / f"{key}-{arm}.json").read_text())["answer"]
            pages, expected = literals(answer)
            print(key, arm, [[r["id"] for r in page] for page in pages], check(pages, expected))
