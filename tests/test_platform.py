import unittest, io, zipfile, json
from unittest.mock import patch
from pathlib import Path
from core.reader import read
from core.semantics import extract, number, HEAD
from core.protocol import (
    init,
    load_files,
    authorize,
    start,
    choose,
    save,
    restore,
    freeze,
    gap,
)
from core.tables import detect
from core.analysis import spc, validate
from core.coach import ask, evaluate, generate, payload, synthesis, missing
from core.reports import pdf, tables
from core.evaluation import finance, compare, default_grid, COST
from openpyxl import Workbook, load_workbook
from pypdf import PdfReader
import pandas as pd
from verifier_interface import run


def demo(i):
    f = sorted((Path(__file__).resolve().parents[1] / "exemples").glob("*.xlsx"))[i - 1]
    return load_files([(f.name, f.read_bytes())])


def launch(i=1):
    p = demo(i)
    start(
        p,
        authorize(
            p["suggest"],
            [
                choose(t, validated=True)
                for t in p["tables"]
                if t["status"] == "Initial proposé"
            ],
            True,
        ),
    )
    return p


class Reading(unittest.TestCase):
    def test_sparse_merged_chart(self):
        p = demo(1)
        t = p["tables"][0]
        self.assertEqual(
            (t["area"], t["label"], t["metric"], len(t["rows"])), ("H20:K27", 0, 1, 6)
        )
        self.assertEqual(p["doc"]["charts"][0]["points"], 6)
        self.assertEqual(p["doc"]["sheets"][1]["merges"], ["H18:K18"])

    def test_percent(self):
        s = demo(1)["suggest"]
        self.assertEqual((s["initial"], s["cible"], s["unite"]), (2.4, 1.2, "%"))
        self.assertIn("78.72", gap(dict(initial=1.41, cible=0.3, unite="%")))

    def test_two_blocks(self):
        p = demo(2)
        self.assertEqual({t["area"] for t in p["tables"]}, {"A1:C4", "F1:H4"})

    def test_hidden_and_errors(self):
        d = demo(2)["doc"]
        sh = d["sheets"][-1]
        self.assertEqual(sh["state"], "hidden")
        self.assertEqual(len(d["issues"]), 2)
        self.assertEqual(sh["cells"]["A1"]["v"], 3)
        self.assertIsNone(sh["cells"]["C1"]["v"])

    def test_horizontal(self):
        t = demo(3)["tables"][0]
        self.assertEqual(
            (len(t["rows"]), t["direction"], t["units"][1]), (6, "Horizontal", "%")
        )
        self.assertEqual(number(t["rows"][0][1]), 72.5)

    def test_csv_tsv(self):
        for sep, ext in [(";", "csv"), ("\t", "tsv")]:
            b = "Défaut;Quantité\nA;9\nB;4\nTotal;13".replace(";", sep).encode()
            self.assertEqual(len(detect(read("a." + ext, b))[0]["rows"]), 2)

    def test_xls(self):
        import xlwt

        b = io.BytesIO()
        book = xlwt.Workbook()
        s = book.add_sheet("Initial")
        for i, r in enumerate([["Defect", "Count"], ["A", 2], ["B", 5]]):
            for j, v in enumerate(r):
                s.write(i, j, v)
        book.save(b)
        self.assertEqual(len(detect(read("a.xls", b.getvalue()))[0]["rows"]), 2)

    def test_ods(self):
        b = io.BytesIO()
        pd.DataFrame({"Defect": ["A", "B"], "Count": [3, 9]}).to_excel(
            b, engine="odf", index=False
        )
        self.assertEqual(len(detect(read("a.ods", b.getvalue()))[0]["rows"]), 2)

    def test_xlsm_multiline(self):
        w = Workbook()
        s = w.active
        s.append(["Machine", "Mesures", "Mesures"])
        s.append(["Ligne", "Durée (min)", "Pannes"])
        s.append(["M1", 12, 1])
        s.append(["M2", 19, 2])
        b = io.BytesIO()
        w.save(b)
        t = detect(read("a.xlsm", b.getvalue()))[0]
        self.assertEqual(len(t["rows"]), 2)
        self.assertEqual(t["units"][1], "min")

    def test_invalid(self):
        with self.assertRaises(Exception):
            read("a.xlsx", b"bad")

    def test_docs(self):
        import docx, pptx

        d = docx.Document()
        d.add_paragraph("Réduire le scrap de 2% à 1%")
        b = io.BytesIO()
        d.save(b)
        self.assertEqual(extract(read("a.docx", b.getvalue()))["suggest"]["initial"], 2)
        d = pptx.Presentation()
        d.slides.add_slide(d.slide_layouts[0]).shapes.title.text = "Objectif: 22%"
        b = io.BytesIO()
        d.save(b)
        self.assertEqual(extract(read("a.pptx", b.getvalue()))["suggest"]["cible"], 22)

    def test_units(self):
        self.assertEqual(
            [
                number(x)
                for x in ["1 200,5 min", "1,204.5 kg", "1.9%", "0", "NR", "2026-01-01"]
            ],
            [1200.5, 1204.5, 1.9, 0, None, None],
        )


class Experiment(unittest.TestCase):
    def test_blind(self):
        p = launch()
        self.assertIn("ZETA", json.dumps(p["history"]))
        self.assertNotIn(
            "ZETA",
            json.dumps(
                [p["common"], p["stats"], payload(p["common"], 0, [], "Expert")]
            ),
        )
        t = next(t for t in p["tables"] if "après" in t["sheet"])
        with self.assertRaises(ValueError):
            choose(t, validated=True)

    def test_validation(self):
        p = demo(1)
        t = p["tables"][0]
        with self.assertRaises(ValueError):
            choose(t)
        with self.assertRaises(ValueError):
            authorize(p["suggest"], [], False)
        g = choose(t, validated=True)
        with self.assertRaises(ValueError):
            authorize(p["suggest"], [g, g], True)

    def test_mttr(self):
        g = launch(2)["stats"]["groups"][0]
        self.assertEqual(g["stats"]["Durée pondérée par panne"], 24)

    def test_pareto(self):
        g = launch()["stats"]["groups"][0]
        self.assertAlmostEqual(g["pareto"][0]["Part (%)"], 35)
        self.assertAlmostEqual(g["pareto"][-1]["Cumul (%)"], 100)
        self.assertNotIn("atypiques", g["ml"])

    def test_ml(self):
        g = launch(4)["stats"]["groups"][0]
        self.assertIn("atypiques", g["ml"])
        self.assertIn(46, g["ml"]["atypiques"])
        self.assertTrue(g["ml"]["associations"])

    def test_spc(self):
        self.assertFalse(spc([1, 2], 0, 3, True))
        self.assertIn("Cpk", spc([9.9, 10.1] * 20, 9, 11, True))

    def test_no_table(self):
        p = init(read("x.txt", b"Panne au poste de coupe"))
        c = authorize(p["suggest"], [], True)
        start(p, c)
        self.assertTrue(ask(c, 0, []))
        self.assertFalse(p["stats"]["groups"])

    def test_adaptive(self):
        p = launch()
        c = p["common"]
        log = p["log"]
        for a, word in [
            ("La pièce est déformée après le formage", "géométrie"),
            ("Nous suspectons la pression", "pression"),
        ]:
            q = ask(c, 0, log)
            e = evaluate(0, a, log, c)
            log.append(dict(e, question=q))
            self.assertIn(word, ask(c, 0, log))
        self.assertTrue(missing(0, log))
        self.assertIn("pression", synthesis(p)[HEAD[0]])
        self.assertTrue(evaluate(2, "La cible est 5%", [], c)["flags"])
        self.assertTrue(evaluate(0, "Oui", [], c)["flags"])

    def test_api(self):
        with patch("urllib.request.build_opener") as build:
            with self.assertRaises(ValueError):
                generate({}, "model", mode="Ollama")
            build.assert_not_called()
            build.return_value.open.return_value = io.BytesIO(
                b'{"message":{"content":"Quelle mesure ?"}}'
            )
            self.assertEqual(generate({}, "model", consent=True), "Quelle mesure ?")
            build.return_value.open.return_value = io.BytesIO(
                b'{"choices":[{"message":{"content":"Quel essai ?"}}]}'
            )
            self.assertEqual(
                generate({}, "mock", "dummy", "OpenAI", True), "Quel essai ?"
            )

    def test_saving(self):
        p = launch()
        freeze(p)
        self.assertEqual(p, restore(save(p)))
        with self.assertRaises(ValueError):
            restore(save(p).replace(b"ZETA", b"XXX"))

    def test_evidence(self):
        with self.assertRaises(ValueError):
            validate([{"Statut": "Confirmée"}])

    def test_budget(self):
        self.assertEqual(
            finance({k: 10 for k in COST} | {"Économies sur 12 mois": 140})["ROI (%)"],
            100,
        )
        self.assertIsNone(finance({})["Total"])

    def test_grid(self):
        g = default_grid()
        g[0].update(A=5, B=3, C=2)
        with self.assertRaises(ValueError):
            compare(g, True, {})
        g[0].update({"Preuve " + v: "essai" for v in "ABC"})
        self.assertEqual(compare(g, True, {})["C"]["score"], 40)
        self.assertFalse(compare(g, False, {}))

    def test_pdf(self):
        p = launch()
        p["overrides"]["B"] = {HEAD[0]: "Un texte long. " * 1600 + "FINANNEXE"}
        for v in ["A", "B", "C", "ABC"]:
            r = PdfReader(io.BytesIO(pdf(p, v)))
            self.assertGreater(len(r.pages), 1)
            self.assertAlmostEqual(float(r.pages[0].mediabox.width), 1190.55, places=1)
            if v == "B":
                self.assertIn("FINANNEXE", "".join(q.extract_text() for q in r.pages))

    def test_excel_csv(self):
        p = launch()
        p["conclusion"] = "=3+5"
        x, z = tables(p)
        w = load_workbook(io.BytesIO(x))
        self.assertIn("Cellules", w.sheetnames)
        self.assertIsNone(zipfile.ZipFile(io.BytesIO(z)).testzip())
        self.assertFalse(any(c.data_type == "f" for s in w for row in s for c in row))

    def test_streamlit(self):
        run()


if __name__ == "__main__":
    unittest.main()


class Isolation(unittest.TestCase):
    def test_participant(self):
        from core.protocol import participant, incorporate

        p = launch()
        raw = participant(p)
        q = restore(raw)
        self.assertNotIn(b"ZETA", raw)
        self.assertFalse(q["stats"])
        self.assertFalse(q["register"]["B"])
        q["log"] = [
            dict(
                evaluate(0, "Rebut au poste 3", [], q["common"]),
                question="Quel défaut ?",
            )
        ]
        incorporate(p, save(q))
        self.assertEqual(p["log"], q["log"])
        with self.assertRaises(ValueError):
            incorporate(p, save(q))

    def test_merge(self):
        p = demo(2)
        t = p["tables"][0]
        a = choose(t, validated=True)
        b = json.loads(json.dumps(a))
        b["id"] = "suite"
        with self.assertRaises(ValueError):
            authorize(p["suggest"], [a, b], True, True)
        for r in b["records"]:
            r["label"] += " 2"
        self.assertEqual(
            len(authorize(p["suggest"], [a, b], True, True)["groups"][0]["records"]), 6
        )
