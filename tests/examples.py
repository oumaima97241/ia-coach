"""Jeux synthétiques reproductibles, sans données ni images du site industriel."""

from pathlib import Path
import xlsxwriter, random

folder = Path(__file__).resolve().parents[1] / "exemples"


def make():
    folder.mkdir(exist_ok=True)
    for name, title in [
        ("01_Qualite", "Réduire le scrap de 2,4% à 1,2%"),
        ("02_Maintenance", "Réduire le MTTR de 24 min à 16 min"),
        ("03_Productivite", "Porter le TRS de 74% à 86%"),
        ("04_Atelier", "Réduire la dispersion dimensionnelle"),
    ]:
        w = xlsxwriter.Workbook(str(folder / (name + ".xlsx")))
        head = w.add_format(dict(bold=True, bg_color="#172F58", font_color="#FFFFFF"))
        pct = w.add_format(dict(num_format="0.00%"))
        s = w.add_worksheet("Projet")
        s.set_column("A:B", 38)
        s.write_row("A1", ["Sujet", title])
        s.write_row("A2", ["Pilote", "Atelier fictif"])
        s.write_row("A3", ["Ligne", "Assemblage 04"])
        s.write_row("A4", ["Période", "S18 à S21"])
        s.write("A6", "Données entièrement simulées.")
        if name.startswith("01"):
            s = w.add_worksheet("Pareto initial")
            s.set_column("H:K", 25)
            s.merge_range("H18:K18", "Non-conformités avant intervention", head)
            s.write_row(
                "H20", ["Type de défaut", "Quantité", "Coût (MAD)", "% cumulé"], head
            )
            total = 0
            for i, (lab, n) in enumerate(
                [
                    ("Déformation", 84),
                    ("Rayure", 52),
                    ("Fuite", 35),
                    ("Casse", 29),
                    ("Assemblage", 22),
                    ("Autres", 18),
                ],
                20,
            ):
                total += n
                s.write_row(i, 7, [lab, n, n * 14])
                s.write(i, 10, total / 240, pct)
            s.write_row("H27", ["Total", 240, 3360, 1])
            chart = w.add_chart({"type": "column"})
            chart.add_series(
                {
                    "categories": "='Pareto initial'!$H$21:$H$26",
                    "values": "='Pareto initial'!$I$21:$I$26",
                }
            )
            s.insert_chart("M20", chart)
            s = w.add_worksheet("Objectifs")
            s.write_row("B2", ["Current situation", "Target", "Ultimate goal"])
            s.write_row("B3", [0.024, 0.012, 0.009], pct)
            s = w.add_worksheet("Résultats après")
            s.write_row("A1", ["Date", "Taux"])
            s.write_row("A2", ["S26", "1,4%"])
            s.write_row("A3", ["S27", "1,3%"])
            s = w.add_worksheet("Root Cause Analysis")
            s.write("A1", "Facteur historique confidentiel ZETA")
            s.write("A2", "why? Décalage constaté lors de la revue")
        if name.startswith("02"):
            s = w.add_worksheet("Baseline")
            s.set_column("A:H", 22)
            s.write_row("A1", ["Month", "Downtime (min)", "Breakdowns"], head)
            for i, r in enumerate(
                [["Jan", 120, 6], ["Feb", 240, 9], ["Mar", 120, 5]], 1
            ):
                s.write_row(i, 0, r)
            s.write_row("F1", ["Failure", "Duration (min)", "Count"], head)
            for i, r in enumerate(
                [["Setup", 200, 9], ["Arrêt mécanique", 175, 6], ["Fuite", 105, 5]], 1
            ):
                s.write_row(i, 5, r)
            s = w.add_worksheet("Contrôles")
            s.hide()
            s.write_formula("A1", "=1+2", None, 3)
            s.write_formula("B1", "=1/0", None, "#DIV/0!")
            s.write_formula("C1", "=2*3", None, "")
        if name.startswith("03"):
            s = w.add_worksheet("Historique initial")
            s.write_row(
                "B9", ["Mois", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin"]
            )
            s.write_row(
                "B10", ["TRS (%)", "72,5%", "74.5%", "72%", "75%", "74%", "76%"]
            )
        if name.startswith("04"):
            s = w.add_worksheet("Mesures initiales")
            s.write_row(
                "A1",
                ["Date", "Diamètre (mm)", "Pression (bar)", "Machine", "Équipe"],
                head,
            )
            rand = random.Random(12)
            for i in range(68):
                x = rand.gauss(5, 0.12)
                s.write_row(
                    i + 1,
                    0,
                    [
                        f"Cycle {i + 1}",
                        round(
                            20
                            + 0.2 * (x - 5)
                            + rand.gauss(0, 0.025)
                            + (0.32 if i == 45 else 0),
                            4,
                        ),
                        round(x, 4),
                        "P" + str(i % 2 + 1),
                        "E" + str(i % 3 + 1),
                    ],
                )
        w.close()


if __name__ == "__main__":
    make()
