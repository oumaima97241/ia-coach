"""Lancer depuis la racine avec python -m tests.real_cases "dossier des deux classeurs". Aucun classeur industriel n'est distribué."""

from pathlib import Path
import sys, io, json
from collections import Counter
from core.protocol import load_files, start, authorize, choose, restore, save, freeze
from core.coach import ask, payload, evaluate
from core.reports import pdf, tables
from pypdf import PdfReader
from openpyxl import load_workbook


def verify(f, brake):
    p = load_files([(f.name, f.read_bytes())])
    d = p["doc"]
    s = p["suggest"]
    ts = p["tables"]
    assert (s["initial"], s["cible"]) == ((1.41, 0.30) if brake else (0.42, 0.15))
    assert Counter(x["motif"] for x in d["issues"]) == {"#DIV/0!": 216, "#N/A": 9}
    tabs = (
        [t for t in ts if t["origin"] == "Pareto OCR"]
        if brake
        else [
            t
            for t in ts
            if t["sheet"].startswith("STEP2 - Pareto") and t["origin"] == "cellules"
        ]
    )
    assert [len(t["rows"]) for t in tabs] == ([14] if brake else [9, 6])
    chosen = [choose(t, validated=True) for t in tabs]
    if brake:
        assert [r["value"] for r in chosen[0]["records"]] == [
            0.317,
            0.120,
            0.105,
            0.071,
            0.052,
            0.010,
            0.009,
            0.009,
            0.004,
            0.003,
            0.003,
            0.002,
            0.002,
            0.001,
        ]
        assert (
            sum(r["label"].startswith("Non identifié") for r in chosen[0]["records"])
            == 7
        )
    else:
        assert [r["records"][0]["value"] for r in chosen] == [0.2394, 0.143715364622]
    start(p, authorize(s, chosen, True))
    c = p["common"]
    assert "Shape/Form" in ask(c, 0, [])
    forbidden = [
        "STEP4",
        "STEP5",
        "STEP6",
        "FISHBONE",
        "Direct causes",
        "Saving SCRAP",
        "ultimat",
        "Countermeasure",
    ]
    assert not any(
        t.lower() in json.dumps([c, payload(c, 0, [], "Expert")]).lower()
        for t in forbidden
    )
    for a in [
        "Déformation observable après formage au poste",
        "Nous suspectons la pression",
    ]:
        p["log"].append(dict(evaluate(0, a, p["log"], c), question=ask(c, 0, p["log"])))
    assert "pression" in ask(c, 0, p["log"])
    freeze(p)
    p2 = restore(save(p))
    assert p2["common"] == p["common"]
    pages = []
    for v in ("A", "B", "C", "ABC"):
        file = pdf(p, v)
        r = PdfReader(io.BytesIO(file))
        pages.append(len(r.pages))
        assert float(r.pages[0].mediabox.width) > 1190
        if v in ("B", "C"):
            text = "\n".join(page.extract_text() for page in r.pages)
            assert not any(frag.lower() in text.lower() for frag in forbidden)
    x, csv = tables(p)
    assert "Cellules" in load_workbook(io.BytesIO(x)).sheetnames
    sh = [s for s in d["sheets"] if s["kind"] == "cellules"]
    print(
        f.name,
        len(sh),
        sum(len(s["cells"]) for s in sh),
        len(d["charts"]),
        len(d["images"]),
        Counter(s["kind"] for s in d["sheets"]),
        len(ts),
        pages,
        d["warnings"],
    )
    print([(t["sheet"], t["area"], t["status"], t["flags"]) for t in tabs])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for key in ["brake", "e-k9"]:
        verify(
            next(f for f in folder.glob("*.xlsx") if key in f.name.lower()),
            key == "brake",
        )
