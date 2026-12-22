"""Jeu synthétique déterministe. La vérité terrain est définie avant la lecture.
Chaque classeur comporte un volet KPI, une source initiale et une source postérieure.
Les coordonnées, l'ordre des colonnes et la taille varient avec la graine.
"""

import csv, random, io, sys, json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from core.protocol import load_files
from core.semantics import number

cases = [
    # nature, KPI affiché, valeur source, cible, unité, libellé, mesure, unité du tableau
    (
        "Classique FR",
        "Taux de rebut",
        2.7,
        1.3,
        "%",
        "Défaut",
        "Quantité",
        "occurrences",
    ),
    ("Libellés EN", "MTTR", 41, 25, "min", "Failure", "Downtime (min)", "min"),
    ("Horizontal", "TRS", 68, 85, "%", "Mois", "TRS (%)", "%"),
    ("Avant et après", "Temps de cycle", 28, 24, "s", "Poste", "Avant (s)", "s"),
    (
        "Unités composées",
        "Énergie spécifique",
        8.3,
        7.5,
        "kWh/pièce",
        "Lot",
        "Énergie spécifique (kWh/pièce)",
        "kWh/pièce",
    ),
    (
        "En-tête double",
        "Taux de service",
        89,
        96,
        "%",
        "Référence",
        "Taux de service (%)",
        "%",
    ),
    ("Décalé arabe", "نسبة الهدر", 4.3, 1.8, "%", "عيب", "عدد", "occurrences"),
    (
        "Une colonne",
        "Couple de serrage",
        38,
        42,
        "N·m",
        None,
        "Couple de serrage (N·m)",
        "N·m",
    ),
    ("Périodes mixtes", "MTBF", 80, 99, "h", "Machine", "MTBF (h)", "h"),
    (
        "Cellules séparées",
        "Temps de changement de série",
        34,
        17,
        "min",
        "Équipe",
        "Durée (min)",
        "min",
    ),
    (
        "Mesure inconnue",
        "Dérive axiale",
        0.24,
        0.1,
        "mm",
        "N° lot",
        "Dérive axiale [mm]",
        "mm",
    ),
    (
        "Fiche narrative",
        "Taux de rebut",
        3.8,
        2.1,
        "%",
        "Motif",
        "Rebuts (pièces)",
        "pièces",
    ),
]


def build(n):
    rng = random.Random(917300 + n)
    kind = n % len(cases)
    name, kpi, a, b, u, lab, met, unit = cases[kind]
    book = Workbook()
    meta = book.active
    meta.title = "Projet"
    r = rng.randrange(1, 21)
    j = rng.randrange(1, 12)

    def put(row, column, v):
        c = meta.cell(r + row, j + column, v)
        if isinstance(v, float) and u == "%" and kind % 2 == 0:
            c.value = v / 100
            c.number_format = "0.00%"

    if kind in [0, 2, 5, 7, 10]:
        for k, title in enumerate(
            ["Indicateur", "Situation initiale", "Objectif", "Unité"]
        ):
            put(0, k, title)
            put(1, k, [kpi, a, b, u][k])
    elif kind == 1:
        for k, (t, v) in enumerate(
            [("Indicator", kpi), ("As-is", str(a) + " min"), ("To-be", str(b) + " min")]
        ):
            put(k, 0, t)
            put(k, 2, v)
    elif kind == 6:
        for k, (t, v) in enumerate(
            [("المؤشر", kpi), ("القيمة الحالية", str(a) + "٪"), ("الهدف", str(b) + "٪")]
        ):
            put(k, 0, t)
            put(k, 1, v)
    elif kind == 11:
        put(0, 0, f"Passer le taux de rebut de {a} % à {b} %")
    else:
        put(0, 0, "KPI")
        put(0, 2, kpi)
        put(1, 0, "Valeur de départ")
        put(1, 2, f"{a} {u}")
        put(2, 0, "Cible projet")
        put(2, 2, f"{b} {u}")
    sh = book.create_sheet("État initial" if kind != 8 else "Mesures")
    sh.sheet_state = "hidden" if n % 5 == 0 else "visible"
    base = rng.randint(3, 70)
    left = rng.randint(1, 22)
    size = rng.randint(4, 11)
    if kind in [0, 5]:
        sh.merge_cells(
            start_row=base - 2, start_column=left, end_row=base - 2, end_column=left + 1
        )
        sh.cell(base - 2, left, "Relevés initiaux")
    colnames = [lab, met] if lab else [met]
    if kind == 3:
        colnames += ["Après (s)"]
    if kind == 8:
        colnames += ["Phase"]
    if kind not in [2, 7, 9]:
        rng.shuffle(colnames)
    if kind == 9:
        colnames.insert(1, None)
    if kind == 5:
        sh.cell(base, left, "Périmètre")
        sh.cell(base, left + 1, "Mesure")
        base += 1

    def coord(i, k):
        return (base + k, left + i) if kind == 2 else (base + i, left + k)

    for k, label in enumerate(colnames):
        if label:
            sh.cell(*coord(0, k), label)
    refs = []
    expected = []
    for i in range(1, size + 1):
        for k, h in enumerate(colnames):
            if h is None:
                continue
            row, col = coord(i, k)
            c = sh.cell(row, col)
            if h == met:
                v = rng.randint(20, 89) if unit != "mm" else rng.randint(1, 99) / 100
                if unit == "%" and i % 2:
                    c.value = v / 100
                    c.number_format = "0.00%"
                elif unit == "%":
                    c.value = str(v) + " %"
                else:
                    c.value = v
                refs.append(c.coordinate)
                expected.append(v)
            elif h == lab:
                c.value = "L" + str(i)
            elif h == "Phase":
                c.value = "Avant"
            else:
                c.value = 98765
    if kind == 8:
        for k, h in enumerate(colnames):
            sh.cell(*coord(size + 1, k), {"Phase": "Après", lab: "POST", met: 98765}[h])
    if lab and kind != 2:
        sh.cell(*coord(size + 2, colnames.index(lab)), "Total")
        sh.cell(*coord(size + 2, colnames.index(met)), sum(expected))
    post = book.create_sheet("Résultats après intervention")
    post.append(["Code", "Valeur"])
    post.append(["POST", 98765])
    post.append(["POST2", 98766])
    out = io.BytesIO()
    book.save(out)
    return out.getvalue(), dict(
        n=n,
        structure=name,
        indicateur=kpi,
        initial=a,
        cible=b,
        unite=u,
        sheet=sh.title,
        refs=refs,
        values=expected,
        label=lab,
        unit=unit,
    )


def evaluate(n):
    data, truth = build(n)
    p = load_files([("étude.xlsx", data)], visual=False)
    s = p["suggest"]
    candidates = [t for t in p["tables"] if t["status"] != "Référence A"]

    def test(t):
        if t["sheet"] != truth["sheet"] or t["metric"] == None:
            return False
        j = t["metric"]
        return (
            [r[j] for r in t["refs"]] == truth["refs"]
            and [number(r[j]) for r in t["rows"]] == truth["values"]
            and (
                not truth["label"] or t["headers"][t["label"]].endswith(truth["label"])
            )
        )

    right = next((t for t in candidates if test(t)), None)
    exact = all(s[k] == truth[k] for k in ["initial", "cible"])
    return {
        "cas": n,
        "structure": truth["structure"],
        "valeurs": int(exact),
        "unité KPI": int(s["unite"] == truth["unite"]),
        "tableau": int(bool(right)),
        "premier choix": int(bool(candidates and test(candidates[0]))),
        "unité mesure": int(
            bool(right and right["units"][right["metric"]] == truth["unit"])
        ),
        "séparation": int(
            all(
                "98765" not in str(t["rows"]) and "98766" not in str(t["rows"])
                for t in candidates
            )
        ),
    }


def run(first=0, count=120, filename=None):
    rows = [evaluate(n) for n in range(first, first + count)]
    if filename:
        with open(filename, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
            w.writeheader()
            w.writerows(rows)
    for name in [c[0] for c in cases] + ["Tous"]:
        rr = [r for r in rows if name == "Tous" or r["structure"] == name]
        if rr:
            print(name, len(rr), {k: sum(r[k] for r in rr) for k in list(rows[0])[2:]})
    return rows


if __name__ == "__main__":
    run(
        int(sys.argv[1]) if len(sys.argv) > 1 else 0,
        120,
        sys.argv[2] if len(sys.argv) > 2 else "benchmark.csv",
    )
