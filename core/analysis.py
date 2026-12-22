import numpy as np, pandas as pd, re
from .semantics import norm, HEAD, NA
from .protocol import gap
from scipy.stats import spearmanr
from .tables import role

M = ["Machine", "Matière", "Méthode", "Main-d’œuvre", "Milieu", "Mesure"]
STATUS = ["À vérifier", "En cours", "Confirmée", "Rejetée", "Données insuffisantes"]
FIELDS = [
    "Phénomène",
    "6M",
    "Hypothèse",
    "Preuve recherchée",
    "Instrument",
    "Essai",
    "Pilote",
    "Échéance",
    "Résultat",
    "Preuve",
    "Statut",
    "Décision",
    "Action conditionnelle",
]


def proposal(label, feature):
    s = norm(label + " " + feature)
    rules = [
        (
            "shape|form|oval|geometr|dimension|deform|cintr|longueur",
            "Machine",
            "Maintien ou géométrie variable au poste de transformation",
            "Comparer les cotes avant et après opération, par lot et empreinte si applicable",
            "Moyen dimensionnel étalonné",
            "Contrôler le maintien et standardiser la vérification des cotes",
        ),
        (
            "fuite|leak|pression|pression|pressure",
            "Machine",
            "Étanchéité ou mesure de pression instable",
            "Comparer les courbes et le zéro sur cycles conformes et non conformes",
            "Capteur étalonné",
            "Requalifier la chaîne de mesure ou le composant incriminé",
        ),
        (
            "setup|reglage|changement|serie",
            "Méthode",
            "Attente ou reprise entre opérations de changement",
            "Chronométrer chaque élément interne et externe par référence",
            "Chronomètre et séquence horodatée",
            "Tester une préparation externe et une liste de contrôle",
        ),
        (
            "casse|broken|rupture|fissure",
            "Matière",
            "Variation de résistance ou concentration locale de contraintes",
            "Comparer lot, position et faciès de rupture aux témoins",
            "Loupe et rapport matière",
            "Renforcer le contrôle du lot ou le guidage identifié",
        ),
        (
            "panne|arret|mttr|breakdown|downtime|duree",
            "Méthode",
            "Le délai de diagnostic ou d’accès aux pièces prolonge les arrêts",
            "Ventiler attente, diagnostic et réparation sur incidents comparables",
            "Horodatages GMAO",
            "Tester un standard de diagnostic pour le mode dominant",
        ),
        (
            "trs|oee|cycle|cadence",
            "Méthode",
            "Micro-arrêts ou ralentissements concentrés sur une opération",
            "Comparer temps théorique, cycles et temps bloqués par référence",
            "Journal des cycles",
            "Tester un équilibrage sur le poste limitant",
        ),
        (
            "energie|kwh",
            "Milieu",
            "Charge de base élevée pendant les attentes",
            "Comparer kWh par pièce et consommation à vide par régime",
            "Compteur vérifié",
            "Étudier une veille autorisée pour les attentes longues",
        ),
        (
            "assembl|montage",
            "Machine",
            "Dispersion du positionnement à l’assemblage",
            "Comparer alignement et jeux entre bonnes et mauvaises pièces",
            "Gabarit qualifié",
            "Piloter un contrôle de positionnement",
        ),
    ]
    _, m, h, test, inst, act = next(
        (a for a in rules if re.search(a[0], s)),
        (
            "",
            "Mesure",
            "Variation de classement ou de mesure entre séries",
            "Faire recoder le même échantillon à l’aveugle par deux évaluateurs",
            "Étalon ou grille de référence",
            "Clarifier les critères de classement et qualifier la mesure",
        ),
    )
    return dict(
        zip(
            FIELDS,
            [
                label,
                m,
                h,
                test,
                inst,
                "Isoler un facteur sur lots comparables. Définir le seuil avant essai.",
                "Maintenance" if m == "Machine" else "Qualité / méthodes",
                "J+7 proposé",
                "",
                "",
                STATUS[0],
                "",
                act,
            ],
        )
    )


def validate(rows):
    for r in rows:
        if r.get("Statut") in ["Confirmée", "Rejetée"] and not all(
            str(r.get(k) or "").strip() for k in ("Résultat", "Preuve", "Décision")
        ):
            raise ValueError("Documenter résultat, preuve et décision pour conclure.")
    return rows


def spc(values, lo=None, hi=None, qualified=False):
    a = np.array(values, dtype=float)
    if len(a) < 25 or not np.isfinite(a).all() or not qualified:
        return {}
    sigma = float(np.abs(np.diff(a)).mean() / 1.128)
    mu = float(a.mean())
    if sigma <= 0:
        return {}
    bad = np.where(abs(a - mu) > 3 * sigma)[0].tolist()
    res = dict(
        centre=mu, LIC=mu - 3 * sigma, LSC=mu + 3 * sigma, hors_limites=bad, sigma=sigma
    )
    if not bad and lo is not None and hi is not None and lo < hi:
        res.update(Cp=(hi - lo) / (6 * sigma), Cpk=min(hi - mu, mu - lo) / (3 * sigma))
    return res


def models(df):
    n = len(df)
    num = df.select_dtypes(include="number").replace([np.inf, -np.inf], np.nan)
    num = num[
        [
            k
            for k in num
            if num[k].nunique() > 1
            and not re.search(r"\bid\b|rang|numero|refere|index", norm(k))
        ]
    ]
    X = num.dropna()
    out = {"variables": list(num), "lignes complètes": len(X), "associations": []}
    if len(X) >= 12 and "Valeur" in X:
        for k in list(X)[:20]:
            if k == "Valeur" or X[k].nunique() < 3:
                continue
            rho, p = spearmanr(X[k], X["Valeur"])
            out["associations"].append(
                dict(variable=k, rho=float(rho), p_brut=float(p))
            )
    if (
        len(X) < 30
        or len(X) < 0.8 * n
        or len(X.columns) < 2
        or len(X.columns) > min(25, len(X) / 8)
        or len(X.drop_duplicates()) < 10
        or "Valeur" not in X
    ):
        out["décision"] = (
            "ML écarté. Il faut au moins 30 lignes complètes, 80 % de couverture, 10 profils et 2 variables non constantes dont la mesure, avec 8 lignes par variable."
        )
        return out
    from sklearn.ensemble import IsolationForest
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        data = StandardScaler().fit_transform(X)
        atyp = IsolationForest(
            n_estimators=120, random_state=17, contamination="auto"
        ).fit_predict(data)
        out["atypiques"] = [int(i) + 1 for i in X.index[atyp == -1]]
        opts = []
        for k in [2, 3, 4]:
            labels = KMeans(k, n_init=10, random_state=17).fit_predict(data)
            if len(set(labels)) != k or np.bincount(labels).min() < 3:
                continue
            try:
                opts.append(
                    (
                        float(
                            silhouette_score(
                                data,
                                labels,
                                sample_size=min(1200, len(X)),
                                random_state=17,
                            )
                        ),
                        k,
                        labels,
                    )
                )
            except ValueError:
                pass
        if opts:
            score, k, labels = max(opts, key=lambda r: r[0])
            out["silhouette"] = score
            if score >= 0.35:
                out["groupes"] = [
                    dict(ligne=int(i) + 1, groupe=int(v) + 1)
                    for i, v in zip(X.index, labels)
                ]
    out["décision"] = (
        "Isolation Forest recherche les profils rares. K-means explore 2 à 4 groupes standardisés, retenus si silhouette ≥ 0,35 et ≥ 3 observations par groupe. Indices à partir de 1. Vérifier redondances et biais. Aucune causalité démontrée."
    )
    return out


def group(g):
    rows = g["records"]
    a = np.array([r["value"] for r in rows], float)
    df = pd.DataFrame(
        [{"Libellé": r["label"], "Valeur": r["value"], **r["extra"]} for r in rows]
    )
    stat = pd.Series(a).describe().dropna().to_dict()
    if len(a) > 1:
        stat["variance"] = float(np.var(a, ddof=1))
    iqr = stat["75%"] - stat["25%"]
    stat["atypiques IQR"] = (
        [
            i + 1
            for i, x in enumerate(a)
            if x < stat["25%"] - 1.5 * iqr or x > stat["75%"] + 1.5 * iqr
        ]
        if len(a) >= 8
        else []
    )
    breakdown = {}
    for k in df:
        if role(k) == "facteur" or k == "Libellé" and role(g["label"]) == "facteur":
            breakdown[k] = (
                df.groupby(k)["Valeur"]
                .agg(["mean", "count", "median"])
                .reset_index()
                .to_dict("records")
            )
        if (
            role(k) == "fréquence"
            and g["role"] == "durée"
            and re.search("panne|repar|breakdown|failure", norm(k))
            and df[k].notna().all()
            and df[k].sum() > 0
            and all(x >= 0 and float(x).is_integer() for x in df[k])
            and not any((df[k] == 0) & (a != 0))
        ):
            stat["Durée pondérée par panne"] = float(a.sum() / df[k].sum())
    if role(g["label"]) == "temps" and len(a) >= 3:
        stat["Pente par relevé (ordre source)"] = float(
            np.polyfit(np.arange(len(a)), a, 1)[0]
        )
    pareto = []
    rankable = (
        (
            g["role"] in ("coût", "durée", "fréquence")
            or g["type"] in ("Pareto", "Pareto OCR")
        )
        and min(a) >= 0
        and sum(a) > 0
        and not re.search(
            "mttr|mtbf|cycle time|oee|trs|efficacite|cycle moyen", norm(g["feature"])
        )
    )
    if rankable:
        totals = (
            df.groupby("Libellé", sort=False)["Valeur"]
            .sum()
            .sort_values(ascending=False)
        )
        if g["unit"] == "%" and df["Libellé"].duplicated().any():
            totals = pd.Series(
                a, index=[r["label"] + " · " + r["ref"] for r in rows]
            ).sort_values(ascending=False)
        cum = 0
        for label, x in totals.items():
            part = 100 * x / float(totals.sum())
            cum += part
            pareto.append(
                {
                    "Libellé": label,
                    "Valeur": float(x),
                    "Part (%)": part,
                    "Cumul (%)": cum,
                }
            )
    costs = {}
    for k in df.select_dtypes(include="number"):
        if (
            role(k) == "coût"
            and df[k].notna().all()
            and min(df[k]) >= 0
            and df[k].sum() > 0
        ):
            parts = df.groupby("Libellé")[k].sum().sort_values(ascending=False)
            cumcost = parts.cumsum()
            sumcost = parts.sum()
            costs[k] = [
                {
                    "Libellé": lab,
                    "Coût": float(v),
                    "Cumul (%)": float(cumcost[lab] * 100 / sumcost),
                }
                for lab, v in parts.items()
            ]
    return dict(
        source=g["source"],
        stats=stat,
        by=breakdown,
        pareto=pareto,
        costs=costs,
        ml=models(df),
        unit=g["unit"],
    )


def analyse(common):
    p = common["meta"]
    gs = common["groups"]
    results = [group(g) for g in gs]
    sections = {k: "" for k in HEAD}
    proposals = []
    facts = []
    for g, r in zip(gs, results):
        a = r["stats"]
        desc = f"{g['source']} • {len(g['records'])} mesures de {g['feature']}, moyenne {a['mean']:.5g} {g['unit']}, médiane {a['50%']:.5g}."
        if "Durée pondérée par panne" in a:
            desc += f" Durée pondérée {a['Durée pondérée par panne']:.4g} {g['unit']} par panne."
        if r["pareto"]:
            top = r["pareto"][0]
            desc += f" Premier poste : {top['Libellé']} ({top['Valeur']:.5g} {g['unit']}, {top['Part (%)']:.2f} % des valeurs retenues)."
            for q in r["pareto"][:3]:
                if not q["Libellé"].startswith(NA):
                    prop = proposal(q["Libellé"], g["feature"] + " " + p["indicateur"])
                    prop["Phénomène"] += " • " + g["source"]
                    proposals.append(prop)
        else:
            proposals.append(proposal(g["feature"], p["indicateur"]))
        facts.append(desc)
    if not facts:
        facts = [
            "Aucun relevé approuvé. Collecter les observations horodatées, volumes exposés et conditions comparables avant de classer les pertes."
        ]
    sections[HEAD[0]] = (
        f"{p['sujet']} | Où : {p['perimetre'] or NA} | Quand : {p['periode'] or NA}. Compléter QQOQCP au poste, identifier les lots concernés et la méthode de confinement."
    )
    sections[HEAD[1]] = (
        f"{p['indicateur']} : {p['initial'] if p['initial'] != None else NA} {p['unite']}. "
        + "\n".join(facts)
    )
    sections[HEAD[2]] = (
        f"Cible : {p['cible'] if p['cible'] != None else NA} {p['unite']}. " + gap(p)
    )
    sections[HEAD[3]] = (
        "\n".join(
            r["Phénomène"] + " • " + r["Hypothèse"] + " ? " + r["Preuve recherchée"]
            for r in proposals
        )
        or "Mécanisme non identifié."
    )
    sections[HEAD[4]] = (
        "\n".join("Si confirmé • " + r["Action conditionnelle"] for r in proposals)
        or "Attendre une preuve avant de proposer une modification."
    )
    sections[HEAD[5]] = (
        "Qualité, J+2 proposé • valider la mesure et le périmètre. À J+7, examiner les essais du registre. Pilote soumis aux responsables habilités, avec critères d’arrêt convenus."
    )
    sections[HEAD[6]] = (
        f"Comparer {p['indicateur']} sur deux périodes à volumes, références, équipes et conditions comparables. Documenter stabilité et incertitude. Effet non mesuré."
    )
    sections[HEAD[7]] = (
        "Après validation du pilote, formaliser le mode opératoire, former et auditer. Revoir chaque semaine les écarts à la cible avec la qualité."
    )
    sections[HEAD[8]] = "Coûts et économies à démontrer séparément."
    return dict(sections=sections, proposals=proposals, groups=results)
