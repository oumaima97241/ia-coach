from .semantics import number

COST = [
    "Pièces",
    "Main-d’œuvre",
    "Investissement",
    "Formation",
    "Arrêt de production",
    "Maintenance",
    "Rebuts",
]
METRICS = [
    "Résolution (min)",
    "Investigation (min)",
    "Hypothèses vérifiées",
    "Coût de mise en œuvre",
    "Résultat industriel",
    "Gains mesurés",
]
CRITERIA = dict(
    zip(
        [
            "Temps de résolution",
            "Temps terrain",
            "Clarification",
            "Hypothèses",
            "Analyse causale",
            "Hypothèses vérifiées",
            "Contremesures",
            "Faisabilité",
            "Coût",
            "Plan d’action",
            "Standardisation",
            "Autonomie",
            "Apprentissage",
            "Résultat industriel",
            "Gains mesurés",
        ],
        [
            "Temps total consigné vs budget",
            "Temps au poste vs protocole",
            "QQOQCP et sources",
            "Pistes spécifiques et réfutables",
            "Lien mécanisme-preuve",
            "Nombre justifié par essais",
            "Lien avec la cause validée",
            "Risques et ressources documentés",
            "Devis à périmètre constant",
            "Pilotes et délais",
            "Audit et plan de réaction",
            "Tâches sans assistance",
            "Test avant et après",
            "KPI sur séries comparables",
            "Justificatifs à période constante",
        ],
    )
)


def default_grid():
    return [
        {
            "Critère": k,
            "Ancrage": v,
            "Poids": 1.0,
            **{a: None for a in "ABC"},
            **{"Preuve " + a: "" for a in "ABC"},
        }
        for k, v in CRITERIA.items()
    ]


def compare(grid, approved, measure):
    if not approved:
        return {}
    totals = {k: 0.0 for k in "ABC"}
    weights = 0
    used = []
    for r in grid:
        w = number(r["Poids"])
        if w == 0:
            continue
        if w is None or w < 0 or not r["Critère"]:
            raise ValueError("Critère ou poids invalide.")
        if not all(number(r[k]) is not None for k in "ABC"):
            continue
        if r["Critère"] in ["Résultat industriel", "Gains mesurés"] and any(
            not measure.get(k, {}).get("Terrain")
            or number(measure[k].get(r["Critère"])) is None
            for k in "ABC"
        ):
            raise ValueError("Mesure terrain absente pour ce critère.")
        for k in "ABC":
            if not 0 <= r[k] <= 5 or not str(r.get("Preuve " + k) or "").strip():
                raise ValueError(
                    "Note sur 5 et justification nécessaires pour chaque méthode."
                )
            totals[k] += w * r[k]
        weights += w
        used.append(r)
    if not used:
        return {}
    return {
        k: dict(
            score=round(20 * totals[k] / weights, 2),
            fort=max(used, key=lambda r: r[k])["Critère"],
            limite=min(used, key=lambda r: r[k])["Critère"],
            couverture=len(used),
        )
        for k in "ABC"
    }


def finance(costs):
    vals = [number(costs.get(k)) for k in COST]
    g = number(costs.get("Économies sur 12 mois"))
    if any(v != None and v < 0 for v in vals):
        raise ValueError("Les coûts doivent être positifs ou nuls.")
    total = sum(vals) if None not in vals else None
    net = g - total if g != None and total != None else None
    return {
        "Total": total,
        "Bénéfice net": net,
        "ROI (%)": 100 * net / total if net != None and total else None,
        "Retour simple (mois)": 12 * total / g
        if g and g > 0 and total != None
        else None,
    }
