"""Validation du cadrage commun, distincte du filtre conservateur des sources A.

Les motifs sont des alertes ciblées sur des affirmations historiques explicites.
Un texte arbitraire ne peut pas être certifié par des expressions régulières :
la revue humaine reste obligatoire.
"""
import re
from .semantics import norm, number

LABELS = {
    "sujet": "Description initiale", "indicateur": "Indicateur",
    "unite": "Unité du KPI", "periode": "Période initiale",
    "perimetre": "Périmètre", "formule": "Définition et formule",
    "contraintes": "Contraintes connues", "numerateur": "Numérateur",
    "denominateur": "Dénominateur",
}
RULES = tuple(re.compile(p) for p in (
    r"\b(?:causes?|solutions?|resultats?|results?|countermeasures?|contre.mesures?|actions? correctives?)\s*[:=]\s*\S",
    r"\b(?:cause(?:s)? (?:racine(?:s)?|confirmee?s?|identifiee?s?|retenue?s?)|root causes?|confirmed causes?|diagnostic causal)\s*(?:[:=]|(?:est|sont|is|was|were)\b)\s*\S",
    r"\b(?:resultats? (?:obtenus?|finaux?|apres (?:action|intervention|amelioration))|gains? (?:reels?|obtenus?|realises?)|economies? realisees?|achieved results?|actual savings?|final results?|post.intervention results?)\s*(?:[:=]|de\b|est\b|sont\b|of\b|is\b|was\b|\d)",
    r"\b(?:solution|contre.mesure|action corrective|countermeasure|corrective action)\s+(?:retenue|choisie|appliquee|realisee|mise en (?:place|oeuvre)|implemented|selected|completed)\b",
    r"\b(?:a ete|ont ete|was|were|has been|have been)\s+(?:remplace[es]*|corrige[es]*|modifie[es]*|installe[es]*|replaced|corrected|implemented|installed|modified)\b",
    r"\b(?:apres|after)\s+(?:les?\s+|the\s+)?(?:contre.mesures?|countermeasures?|actions? correctives?|corrective actions?|intervention)\b",
    r"\b(?:step|etape)\s*[-–]?\s*[3-7]\s*[:=]",
    r"\b(?:ishikawa|fishbone|5 pourquoi|5 whys|plan d.action|action plan)\s*[:=]",
    r"(?:السبب الجذري|السبب المؤكد|النتائج المحققة|الحل المطبق)\s*[:=]",
))

def issues(fields):
    """Liste (champ, explication). Ne modifie aucune valeur saisie."""
    out = []
    for key, label in LABELS.items():
        text = fields.get(key)
        if not isinstance(text, str):
            continue
        normalized = norm(text)
        for rule in RULES:
            hit = rule.search(normalized)
            if hit:
                out.append((label, f"Information historique à isoler dans A : « {hit.group(0)} »"))
                break
    for key, label in (("initial", "Situation initiale"), ("cible", "Objectif commun")):
        value = fields.get(key)
        if value is not None and (isinstance(value, bool) or number(value) is None):
            out.append((label, "Saisir une valeur numérique finie ou laisser vide."))
    return out
