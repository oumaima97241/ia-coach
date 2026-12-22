import io, json, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from core.document_ai import interpret, options
from core.protocol import load_files, choose, save, restore
from core import profiles
from core.vision import weekly
from tests.benchmark import build, evaluate


def project(n):
    return load_files([("fiche.xlsx", build(n)[0])], visual=False)


class TestDossier(unittest.TestCase):
    def test_benchmark(self):
        for i in range(12):
            result = evaluate(i)
            self.assertTrue(all(list(result.values())[2:]), result)

    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            a = project(0)["tables"][0]
            folder = Path(d)
            self.assertTrue(profiles.remember(folder, a, a["label"], a["metric"]))
            text = next(folder.glob("*.json")).read_text()
            self.assertEqual([len(x) for x in json.loads(text)], [64, 64])
            b = next(
                b
                for n in range(12, 360, 12)
                if (b := project(n))["tables"][0]["headers"] != a["headers"]
            )
            t = b["tables"][0]
            t["metric"] = None
            profiles.apply(folder, b)
            self.assertEqual(t["headers"][t["metric"]], "Quantité")
            self.assertEqual(t["status"], "À vérifier")
            self.assertNotEqual(b["tables"][0]["rows"], a["rows"])
            t["status"] = "Référence A"
            self.assertFalse(profiles.remember(folder, t, 0, 1))

    def test_percent(self):
        with self.assertRaises(ValueError):
            choose(project(2)["tables"][0], scale=100, validated=True)

    def test_legacy(self):
        p = project(0)
        p["version"] = 4
        self.assertEqual(restore(save(p))["uid"], p["uid"])

    def test_without_consent(self):
        with patch("urllib.request.build_opener") as net:
            with self.assertRaises(ValueError):
                interpret({"A1": "Zone", "B2": "Fours"}, "local")
            net.assert_not_called()

    def test_model(self):
        for mode in ("OpenAI", "Ollama"):
            with patch("urllib.request.build_opener") as net:
                answer = {
                    "message": {
                        "content": json.dumps(
                            {
                                "initial": "B1",
                                "cible": "G100",
                                "sujet": "A1",
                                "unite": "B1",
                                "indicateur": 12345,
                            }
                        )
                    }
                }
                net.return_value.open.return_value = io.BytesIO(
                    json.dumps(
                        {"choices": [answer]} if mode == "OpenAI" else answer
                    ).encode()
                )
                data = interpret(
                    {"A1": "Usinage", "B1": "0,5%"}, "model", "dummy", mode, True
                )
                self.assertEqual(data["initial"]["valeur"], 0.5)
                self.assertEqual(set(data), {"initial", "sujet", "unite"})

    def test_filtered(self):
        self.assertFalse(
            options({"name": "STEP4", "kind": "cellules", "cells": {"A1": {"v": "X"}}})
        )
        self.assertFalse(
            options(
                {
                    "name": "Base",
                    "kind": "cellules",
                    "cells": {"A1": {"v": "Pilote"}, "B1": {"v": "X"}},
                }
            )
        )

    def test_axis(self):
        points = [(40, 50, "0%", 1), (40, 40, "1%", 1), (40, 30, "2%", 1)]
        for i, x in enumerate([100, 155, 210, 265]):
            points.extend(
                [(x, 60, "W" + str(i + 1), 1), (x, 45, "41%" if i == 3 else "0,5%", 1)]
            )
        self.assertEqual(weekly(points)[-1], ["W4", None])

    def test_before(self):
        for n in (3, 8):
            t = project(n)["tables"][0]
            self.assertTrue(t.get("recovered"))
            self.assertEqual(t["status"], "À vérifier")
            self.assertNotIn("98765", str(choose(t, validated=True)))
