import re, unicodedata, math
from difflib import get_close_matches
from collections import defaultdict
from .reader import coordinate_to_tuple, addr

NA = "Non identifié"
HEAD = [
    "Clarification",
    "Situation initiale",
    "Objectif",
    "Causes et preuves",
    "Contremesures",
    "Plan d’action",
    "Vérification",
    "Standardisation",
    "Bilan financier",
]


def norm(t):
    return " ".join(
        "".join(
            ch
            for ch in unicodedata.normalize("NFKD", str(t).casefold().replace("_", " "))
            if not unicodedata.combining(ch)
        ).split()
    )


SPECIAL = [
    (r"kwh\s*/\s*(?:piece[s]?|pcs?|unite[s]?|unit[s]?|u)\b", "kWh/pièce"),
    (r"kwh\s*/\s*kg\b", "kWh/kg"),
    (r"\bn\s*[.·*]?\s*m\b", "N·m"),
    (r"\b(?:pieces?|pcs|units?)\s*/\s*h\b", "pièces/h"),
    (r"\bm[³3]\s*/\s*h\b", "m³/h"),
    (r"\b(?:l|min)\s*/\s*min\b", "L/min"),
    (r"°\s*c\b", "°C"),
    (r"\b(?:microns?|μm|um)\b", "µm"),
    (r"\b(?:tr/min|rpm)\b", "tr/min"),
    (r"\bdb\(a\)", "dB(A)"),
    (r"\bmpa\b", "MPa"),
    (r"\b(?:nmol|mbar|kpa)\b", ""),
    (r"\bkwh\b", "kWh"),
    (r"\bkw\b", "kW"),
]


def number(v):
    if isinstance(v, bool) or v is None:
        return
    if type(v) in (int, float):
        return v if math.isfinite(v) else None
    t = norm(v).replace(" ", "").replace("−", "-").replace("٫", ".").replace("٬", "")
    for pattern, _ in SPECIAL:
        tail = re.search("(?:" + pattern.replace(r"\b", "") + ")$", t)
        if tail and tail.start() > 0:
            t = t[: tail.start()]
            break
    m = re.fullmatch(
        r"(?:[$€]|mad|eur|usd)?([+-]?(?:\d+[\d,.]*|[.,]\d+)(?:e[+-]?\d+)?)(?:[%٪€$]|dh|mad|eur|usd|sec|min|mn|h|s|hrs?|kg|g|pieces?|pcs|mm|kw[h]?|kwh/u|ppm|bar|°c|m|ms|rpm|n|kn|unites?)?",
        t,
    )
    if not m:
        return
    q = m[1]
    if "," in q and "." in q:
        q = q.replace("," if q.rfind(".") > q.rfind(",") else ".", "")
    try:
        x = float(q.replace(",", "."))
        if math.isfinite(x):
            return x
    except ValueError:
        pass


def unit(t):
    s = norm(t)
    for pat, u in SPECIAL:
        if re.search(pat, s) and u:
            return u
    for pat, u in [
        (r"[%٪]", "%"),
        (r"€|\beur\b", "EUR"),
        (r"\$|usd", "USD"),
        (r"\b(dh|mad)\b", "MAD"),
        (r"\b(min(utes?)?|mn)\b", "min"),
        (r"\bh(eures?|rs?)?\b", "h"),
        (r"\bs(ec(ondes?)?)?\b", "s"),
        (r"\b(pcs|pieces?|unites?)\b", "pièces"),
    ]:
        if re.search(pat, s):
            return u
    m = re.search(r"\b(kwh|kw|mm|ppm|dpmo|ms|kg|rpm|bar|kn|°c)\b", s)
    return m[0] if m else ""


def shown(c):
    v = c.get("v")
    return (
        (str(v) + ("%" if c.get("pct") else ""))
        if v is not None
        else c.get("error", "Sans cache")
    )


def matrix(sh):
    rows = defaultdict(dict)
    for a, c in sh["cells"].items():
        i, j = coordinate_to_tuple(a)
        rows[i][j] = c
    return rows


HIST = r"\b(?:gain reel|to.be|achieved|obtenu|ameliore|postintervention|corrige|future state|retour sur investissement|بعد|step\s*[- ]?[3-7]|etape\s*[3-7]|after|apres|post|gains?|solutions?|saving\w*|benefit\w*|results?|resultats?|cause[s]?|rca|fishbone|ishikawa|why|pourquoi|action[s]?|countermeasures?|contre.?mesures?|sustain|verification|standard\w*|exemple|example|realise\w*|amelioration|suivi|corrective|plan|effet|check|نتائج|اسباب|حلول)\b"


def forbidden(t):
    return bool(re.search(HIST, norm(t)))


def section(t):
    s = norm(t)
    for i, pat in [
        (8, "saving|benefit|financial|bilan|financier|gain"),
        (7, "standard|step ?-?7|sustain|control plan"),
        (
            3,
            "why|pourquoi|cause|ishikawa|fishbone|step ?4|verification plan|rca|5m|اسباب",
        ),
        (5, "plan |action plan|planning|project plan"),
        (4, "step ?5|countermeasure|contre.mesure|corrective"),
        (
            6,
            "step ?6|after|apres|result|effect confirmation|follow.up|verification|نتائج",
        ),
        (2, "target|objectif|goal|cible|هدف"),
        (1, "current|initial|gap|situation|step ?[12]|pareto|baseline|الحالية"),
        (0, "background|statement|clarification|contexte|probleme|problem|مشكلة"),
    ]:
        if re.search(pat, s):
            return i
    return None


# motif, indicateur, unité usuelle, sens, définition usuelle à confirmer
KPI = [
    (
        "scrap cost|cout de scrap",
        "Coût de rebut",
        "",
        "↓",
        "Quantité rebutée × coût unitaire",
    ),
    (
        "scrap|rebut|reject|non.conform|defect rate|taux de defaut|هدر|خردة",
        "Taux de rebut",
        "%",
        "↓",
        "Rebuts / production × 100 ou coût de rebut / ventes × 100 selon le périmètre",
    ),
    (
        "mttr|temps moyen de reparation",
        "MTTR",
        "min",
        "↓",
        "Somme des temps de réparation / nombre de réparations",
    ),
    ("mtbf", "MTBF", "h", "↑", "Temps de fonctionnement / pannes"),
    ("ppm", "PPM", "ppm", "↓", "Non conformes / production × 10⁶"),
    ("dpmo", "DPMO", "DPMO", "↓", "Défauts / opportunités × 10⁶"),
    ("fpy|first pass", "FPY", "%", "↑", "Conformes au premier passage / entrées × 100"),
    ("downtime|duree.*arret", "Temps d’arrêt", "min", "↓", "Somme des durées d’arrêt"),
    (
        "breakdown|pannes?",
        "Fréquence des pannes",
        "",
        "↓",
        "Nombre de pannes / exposition",
    ),
    (
        "disponibilite|availability",
        "Disponibilité",
        "%",
        "↑",
        "Temps de fonctionnement / temps requis × 100",
    ),
    (
        r"\b(trs|oee)\b",
        "TRS / OEE",
        "%",
        "↑",
        "Disponibilité × performance × qualité en fractions, puis × 100",
    ),
    ("efficien|efficacite|rendement", "Efficacité", "%", "↑", "Réalisé / prévu × 100"),
    (
        "smed|setup|changement de serie",
        "Changement de série",
        "min",
        "↓",
        "Dernière bonne pièce à première bonne pièce suivante",
    ),
    ("cycle time|temps de cycle", "Temps de cycle", "s", "↓", "Temps observé / cycles"),
    ("takt", "Takt time", "s", "≈", "Temps disponible / demande"),
    ("lead time|delai", "Délai", "", "↓", "Fin − début"),
    ("service", "Taux de service", "%", "↑", "Commandes servies / demandées × 100"),
    ("wip|stock|encours", "Stock", "", "↓", "Quantité en stock au relevé"),
    ("rupture", "Ruptures", "", "↓", "Nombre de ruptures par période"),
    (
        "cadence|output|capacite|productiv",
        "Productivité",
        "",
        "↑",
        "Sorties / ressources mobilisées",
    ),
    ("cout|cost|pertes financ", "Coût", "", "↓", "Somme des charges du périmètre"),
    (
        "energie|energy|kwh|consommation",
        "Consommation",
        "kWh",
        "↓",
        "Énergie du périmètre, par unité si spécifié",
    ),
]
FIELDS = {
    "Sujet": "project title|description du probleme|objet|subject|titre|title|sujet|probleme|problem statement|مشكل",
    "Projet": "project no|project number|n° projet|projet",
    "Pilote": "leader|responsable|owner|مسؤول",
    "Équipe": "team|equipe",
    "Département": "department|departement",
    "Machine": "machine|equipment",
    "Ligne": "ligne|line",
    "Produit": "product|produit",
    "Référence": "reference|part number|ref",
    "Processus": "process|processus",
    "Période": "period|periode|perimetre",
    "Début": "start date|debut",
    "Fin": "end date|fin",
    "Indicateur": "kpi|indicateur|indicator|indicateur de performance|metric|measure name|المؤشر",
    "Unité": "unite|unites|unit|uom|units|unite de mesure|الوحدة",
    "Initial": "valeur initiale|niveau initial|valeur de depart|reference initiale|as-is|as is|valeur actuelle|depart|actual value|baseline value|current value|القيمة الحالية|initial|baseline|current situation|situation actuelle|situation initiale|current condition|الحالية",
    "Objectif": "valeur cible|cible projet|target value|goal value|desired value|to-be|to be|objectif projet|القيمة المستهدفة|objectif|cible|target|project target|goal|الهدف",
    "Final": "ultimate goal|objectif final|ultimate target",
}
LOOK = {a: k for k, v in FIELDS.items() for a in v.split("|")}


def key(s):
    s = norm(s).strip(" :")
    s = re.sub(r"\s*[\[(][^)\]]{1,18}[\])]\s*$", "", norm(s)).strip(" :.%()")
    if s in LOOK:
        return LOOK[s]
    if 6 < len(s) < 30:
        near = get_close_matches(s, LOOK, n=1, cutoff=0.9)
        if near:
            return LOOK[near[0]]


def extract(d):
    hist = {k: [] for k in HEAD + ["À classer"]}
    params = {}
    sources = {}
    evidence = []
    titles = []
    headers = []
    remarks = []

    def add(k, v, src, rank):
        if k in ("Initial", "Objectif", "Final"):
            u = unit(v)
            v = number(v)
            if v is None:
                return
            evidence.append(dict(champ=k, valeur=v, unité=u, source=src, priorité=rank))
        if k not in params or rank > sources[k][0]:
            params[k] = v
            sources[k] = [rank, src]

    for sh in d["sheets"]:
        n = sh["name"]
        base = n.split(" · ")[0]
        if re.search(r"example|exemple|template", norm(n)):
            continue
        rows = matrix(sh)
        sec = section(base)
        if norm(base).replace(" ", "") == "step5":
            sec = 4
        if norm(base).replace(" ", "") == "step3":
            sec = 5
        if sh["kind"] == "forme":
            sec = (
                section(sh["cells"].get("A1", {}).get("v", "")) if sec is None else sec
            )
        for i, row in sorted(rows.items()):
            cells = sorted(row)
            text = " | ".join(f"{addr(i, j)} {shown(row[j])}" for j in cells)
            if not text.strip():
                continue
            first = shown(row[cells[0]])
            if (
                sh["kind"] in ("texte", "cellules")
                and not re.fullmatch(r"step ?[3-7]", norm(base))
                and len(row) <= 2
                and len(first) < 65
                and not forbidden(base)
            ):
                idx = section(first)
                if idx is not None:
                    sec = idx
            if (
                sh["kind"] == "forme"
                and sec is None
                and re.search("^what:|containment", norm(first))
            ):
                sec = 0
            target = HEAD[sec] if sec is not None else "À classer"
            if sh["kind"] == "Pareto OCR":
                target = HEAD[1]
            hist[target].append(f"[{n}] {text}")
            if norm(base).replace(" ", "") == "step5" and sh["kind"] == "cellules":
                hist[HEAD[5]].append(f"[{n}] {text}")
            if (
                sh["kind"] == "texte"
                and len(row) == 1
                and not forbidden(first)
                and len(first) > 8
                and "Sujet" not in params
            ):
                add("Sujet", first, n + "!" + addr(i, cells[0]), 1)
            if (
                forbidden(base)
                or sh["kind"] not in ("texte", "cellules", "forme")
                or i > 500
            ):
                continue
            for l, j in enumerate(cells):
                v = shown(row[j]).strip()
                src = n + "!" + addr(i, j)
                # Une zone explicitement intitulée « Project Target » peut contenir
                # une cible avec signe ≤/≥ dans une forme Excel, et non une cellule.
                # Extraire seulement l'objectif, jamais les actions ou résultats
                # qui pourraient figurer à la suite.
                explicit = re.match(
                    r"^(?:project target|objectif projet|objectif du projet|cible projet)\s*:\s*(.{3,140}?)\s+(?:from|de)\s*([+-]?[\d.,]+)\s*([%٪]|min|s|h|ppm|kwh)?\s*(?:to|à|a\b|→|->)\s*(?:[≤≥<>]=?\s*)?([+-]?[\d.,]+)\s*([%٪]|min|s|h|ppm|kwh)?",
                    v, re.I,
                )
                if explicit and not forbidden(explicit[1]):
                    u = explicit[3] or explicit[5] or ""
                    add("Initial", explicit[2] + u, src, 9)
                    add("Objectif", explicit[4] + u, src, 9)
                    add("Sujet", explicit[1].strip(), src, 12 if norm(params.get("Sujet","")) in ("", "category", "categorie") else 8)
                if not v or (forbidden(v) and key(v) != "Objectif"):
                    continue
                if len(v) < 85 and i < 35 and sh["kind"] == "cellules":
                    headers.append(v)
                match = re.search(
                    r"(?:\bfrom\b|\bde\b|من)\s*([+-]?[\d.,]+)\s*([%٪]|min|s|h|ppm|kwh)?\s*(?:to|à|a\b|إلى|→|->)\s*(?:[≤≥<>]=?\s*)?([\d.,]+)\s*([%٪]|min|s|h|ppm|kwh)?",
                    v,
                    re.I,
                )
                if match:
                    u = match[2] or match[4] or ""
                    rank = 9 if sh["kind"] == "cellules" else 5
                    add("Initial", match[1] + u, src, rank)
                    add("Objectif", match[3] + u, src, rank)
                    if rank >= 9 or "Sujet" not in params:
                        add("Sujet", v, src, rank)
                tag, sep, tail = v.partition(":")
                k = key(tag)
                if not k:
                    continue
                opts = []
                if sep and tail.strip():
                    opts.append((tail.strip(), src))
                if l + 1 < len(cells):
                    opts.append(
                        (
                            shown(row[cells[l + 1]]).strip(),
                            n + "!" + addr(i, cells[l + 1]),
                        )
                    )
                below = rows.get(i + 1, {}).get(j)
                if below:
                    opts.append((shown(below), n + "!" + addr(i + 1, j)))
                if (
                    l + 1 < len(cells)
                    and key(shown(row[cells[l + 1]]))
                    and below
                    and not sep
                ):
                    opts = opts[::-1]
                for value, at in opts:
                    if (
                        not value
                        or forbidden(value)
                        or key(value)
                        or value in ("Employee #", "Name - Surname")
                    ):
                        continue
                    if k in ("Initial", "Objectif", "Final") and number(value) == None:
                        continue
                    if k == "Sujet" and len(value) < 5:
                        continue
                    if (
                        k in ("Initial", "Objectif")
                        and number(value) != None
                        and not unit(value)
                    ):
                        declared = unit(tag)
                        if declared:
                            value = value + " " + declared
                    add(k, value, at, 10 if sh["kind"] == "cellules" else 4)
                    break
    subject = params.get("Sujet", "")
    candidates = (
        [subject, params.get("Indicateur", "")]
        + [
            s["name"]
            for s in d["sheets"]
            if s["kind"] == "cellules" and not forbidden(s["name"])
        ]
        + headers
    )
    if params.get("Indicateur"):
        candidates.insert(0, params["Indicateur"])
    result = next(
        (a for t in candidates for a in KPI if re.search(a[0], norm(t))),
        ("", params.get("Indicateur", NA), "", "?", NA),
    )
    _, metric, u, direction, definition = result
    if params.get("Unité"):
        u = unit(params["Unité"]) or params["Unité"]
    if params.get("Indicateur") and not any(
        re.search(a[0], norm(params["Indicateur"])) for a in KPI
    ):
        metric = params["Indicateur"]
        direction = "?"
        definition = NA
        u = unit(params.get("Unité", "")) or params.get("Unité", "") or unit(metric)
    for e in sorted(evidence, key=lambda e: -e["priorité"]):
        if e["unité"]:
            u = e["unité"]
            break
    if metric == NA and not subject:
        potential = [
            h
            for h in headers
            if unit(h)
            and not number(h)
            and not key(h)
            and len(h) < 80
            and not re.search(r"\d[,.]?\d*\s*%", h)
        ]
        if potential:
            metric = potential[0]
            u = unit(metric)
    if metric == NA:
        hd = next(
            (
                t
                for t in headers
                if unit(t) in ["mm", "bar", "kg", "kwh", "ms"] and number(t) == None
            ),
            None,
        )
        if hd:
            metric = hd
            u = unit(hd)
    if metric == "Taux de rebut" and any(
        sh["kind"] == "Pareto OCR" for sh in d["sheets"]
    ):
        remarks.append(
            "Comparer la définition du taux projet à celle du graphique OCR. Une part de coût sur ventes diffère d’une part de pièces rebutées."
        )
    if metric == "Taux de rebut" and any("ventes" in norm(t) for t in headers):
        definition = "Scrap / ventes × 100. Vérifier si le numérateur et les ventes sont en valeur ou en volume."
    for kind in ["Initial", "Objectif"]:
        if len(set(round(e["valeur"], 7) for e in evidence if e["champ"] == kind)) > 1:
            remarks.append(kind + " divergent selon la source. Arbitrage nécessaire.")
    if "Final" in params and params.get("Objectif") != params["Final"]:
        remarks.append(
            f"Objectif ultime distinct ({params['Final']} {u}). Ne pas le confondre avec la cible du projet."
        )
    return dict(
        meta=params,
        sources=sources,
        evidence=evidence,
        remarks=remarks,
        history={k: "\n".join(v) for k, v in hist.items()},
        suggest=dict(
            sujet=subject,
            indicateur=metric,
            unite=u,
            sens=direction,
            formule=definition,
            initial=params.get("Initial"),
            cible=params.get("Objectif"),
            periode=params.get("Période", ""),
            perimetre=params.get("Ligne", ""),
        ),
    )
