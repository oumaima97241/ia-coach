"""Diagnostic C local. Aucun accès à l'historique A ni aux conclusions B."""
import re
from .analysis import M
from .semantics import norm

WHY = [f"Pourquoi {i}" for i in range(1, 6)]
KEYS = M + WHY
# Chaque branche associe un mécanisme possible et un contrôle discriminant.
PROFILES = [
    (r"formage|courbure|retour elastique|cintrage|ovalisation|emboutiss", [
        "Une pression de maintien instable pourrait modifier la forme. Superposer les courbes des cycles bons et rejetés.",
        "Une épaisseur ou une dureté variable pourrait modifier le retour élastique. Comparer les lots à pression identique.",
        "Une décharge trop rapide pourrait accentuer la courbure. Comparer les temps de relâchement à lot constant.",
        "Le positionnement dans l’outil pourrait varier. Observer les appuis de la pièce avec le même gabarit sur chaque poste.",
        "La température de l’outil pourrait évoluer en série. Comparer la flèche au démarrage et à chaud, à lot constant.",
        "Le point d’appui du comparateur pourrait biaiser la flèche. Répéter la mesure sur une pièce étalon, avec deux opérateurs.",
        "La pièce pourrait se courber à la décharge. Mesurer la flèche en mm sur les mêmes pièces avant et après relâchement.",
        "Un retour élastique excessif pourrait accentuer cette courbure. Comparer la variation de flèche aux pièces conformes.",
        "La déformation permanente pourrait être insuffisante si le maintien varie. Relier chaque flèche à sa courbe de pression.",
        "La pression réelle pourrait s’écarter de la consigne durant le maintien. Comparer les relevés synchronisés et vérifier le capteur.",
        "Une dérive brève pourrait échapper au contrôle du seul pic de pression. Vérifier les critères du plan de surveillance et les alarmes."
    ]),
    (r"serrage|vissage|couple de serrage|torque", [
        "Une dérive de la visseuse pourrait modifier le couple. Comparer le couple à un banc de référence.",
        "Le frottement des filetages pourrait varier. Comparer les lots de vis à procédé identique.",
        "Une séquence de serrage différente pourrait modifier l’appui. Relire les traces couple-angle.",
        "L’alignement de l’embout pourrait varier. Observer l’engagement sur plusieurs cycles.",
        "Une contamination du filetage pourrait changer le frottement. Comparer les postes et les lots.",
        "Un biais du capteur pourrait décaler les mesures. Vérifier l’étalonnage sur banc.",
        "Le couple final pourrait être hors tolérance. Confronter chaque mesure au plan.",
        "L’arrêt de la visseuse pourrait intervenir trop tôt. Examiner la trace couple-angle.",
        "Un frottement élevé pourrait déclencher cet arrêt avant la mise en appui. Contrôler le jeu résiduel.",
        "Un état de surface variable pourrait accroître le frottement. Comparer les lots à outil identique.",
        "La variation de surface pourrait échapper au contrôle de réception. Vérifier les critères appliqués aux lots concernés."
    ]),
    (r"mttr|panne|maintenance|arret|indisponibilite|downtime", [
        "Une alarme récurrente pourrait allonger les arrêts. Classer les événements par code et par durée.",
        "Une pièce de rechange indisponible pourrait retarder la remise en service. Vérifier les sorties de stock.",
        "Le diagnostic pourrait comporter des étapes répétées. Reconstituer la chronologie des interventions.",
        "Le délai de prise en charge pourrait varier selon les habilitations disponibles. Comparer les astreintes à panne égale.",
        "L’accès au poste pourrait retarder l’intervention. Relever les délais d’accès par zone.",
        "Les heures de début et de fin pourraient différer entre machine et GMAO. Rapprocher les deux journaux.",
        "Le délai de remise en service pourrait être excessif. Séparer attente, réparation et redémarrage.",
        "L’attente avant diagnostic pourrait dominer ce délai. Comparer l’alarme et la prise en charge.",
        "L’alerte pourrait parvenir tardivement au technicien habilité. Contrôler les accusés de réception.",
        "Une affectation manuelle pourrait retarder l’alerte. Comparer les tickets par équipe.",
        "Une règle d’escalade incomplète pourrait laisser des tickets en attente. Auditer la procédure et les délais réels."
    ]),
    (r"energie|kwh|surconsomm|electricite", [
        "Une marche à vide pourrait consommer inutilement. Relever la puissance hors production.",
        "Un lot plus exigeant pourrait consommer davantage. Comparer les kWh par unité à référence identique.",
        "Une longue mise en régime pourrait accroître la consommation. Isoler les phases de démarrage.",
        "Les pratiques de mise en veille pourraient varier. Comparer les séquences par équipe à charge constante.",
        "La température ambiante pourrait modifier les besoins. Comparer des journées de charge équivalente.",
        "Un périmètre de comptage trop large pourrait inclure des auxiliaires. Vérifier le schéma des compteurs.",
        "La consommation unitaire pourrait augmenter hors production. Rapprocher énergie et volumes par créneau.",
        "Des auxiliaires pourraient rester actifs à l’arrêt. Examiner leur puissance durant les pauses.",
        "La veille pourrait se déclencher tardivement. Vérifier les transitions horodatées.",
        "Le délai de veille pourrait dépasser la durée habituelle des pauses. Comparer les paramètres aux pauses.",
        "Le standard pourrait ignorer les arrêts courts. Vérifier les exigences de veille avec les responsables."
    ]),
    (r"cadence|productiv|temps de cycle|takt|attente|rendement|goulot", [
        "Des microarrêts pourraient ralentir le poste. Rapprocher durées de cycle et alarmes.",
        "Des ruptures de composants pourraient entraîner des attentes. Contrôler les heures de livraison.",
        "Des déplacements inutiles pourraient allonger le cycle. Chronométrer les séquences.",
        "La répartition des tâches pourrait déséquilibrer les postes. Comparer les temps par opération à produit identique.",
        "Un accès encombré pourrait ralentir le réassort. Relever les temps de trajet.",
        "Les pauses pourraient être comptées différemment. Aligner les horodatages et les temps utiles.",
        "Le cycle pourrait dépasser le temps disponible. Mesurer le temps par pièce conforme.",
        "Une attente au poste contraignant pourrait prolonger le cycle. Séparer travail et attente.",
        "L’approvisionnement pourrait arriver après épuisement du bac. Rapprocher ruptures et livraisons.",
        "La consommation du bac pourrait être plus rapide que la tournée. Comparer les intervalles réels.",
        "Le standard de réassort pourrait ignorer les variations de cadence. Vérifier le calcul de couverture du bac."
    ])
]
DEFAULT = [
    "Un écart entre consigne et valeur réelle pourrait modifier le procédé. Comparer les relevés de cycles avec et sans écart.",
    "Une caractéristique du lot entrant pourrait varier. Comparer les certificats et les résultats à réglage identique.",
    "Une séquence différente du standard pourrait produire l’écart. Comparer les étapes horodatées sur deux séries.",
    "Une consigne ambiguë pourrait entraîner des gestes différents. Observer le même cycle avec deux opérateurs habilités.",
    "Les conditions du poste pourraient varier selon l’heure. Rapprocher les relevés ambiants des événements.",
    "Un biais de mesure pourrait fausser le classement. Faire mesurer deux fois le même échantillon à l’aveugle.",
    "Un écart pourrait apparaître pendant une opération précise. Localiser la première différence entre entrée et sortie.",
    "La condition de réalisation de cette opération pourrait varier. Comparer deux cycles de même référence.",
    "Un paramètre réel pourrait différer de la consigne. Vérifier les relevés synchronisés aux cycles concernés.",
    "Cette variation pourrait survenir entre deux contrôles. Comparer la durée de la dérive à la fréquence des contrôles.",
    "Le plan de surveillance pourrait ignorer les dérives brèves. Vérifier la règle de détection et les réactions documentées."
]
PATTERNS = [
    r"machine|pression|outill|moule|presse|capabilite|usure|outil|maintenance|visseuse|vibrat|moteur",
    r"matiere|durete|epaisseur|fournisseur|alliage|composant|lot entrant",
    r"methode|procedure|sequence|mode operatoire|standard|parametrage|reglage|temps de maintien",
    r"main.d.?[oœ]e?uvre|operateur|formation|geste|equipe|habilitation",
    r"milieu|ambian|humidite|poussiere|eclairage|environnement",
    r"mesure|comparateur|etalonnage|calibrage|instrument|capteur|gabarit",
]
LABEL = re.compile(r"(?i)(?<!\w)(machine|mati[eè]res?|m[eé]thodes?|main[\s-]*d[’' -]*(?:oe|œ)uvre|milieu|mesures?|pourquoi\s*(?:n[°o]\s*)?[1-5]|why\s*[1-5])\s*[:=：.)–—-]\s*")

def category(answer):
    t = norm(answer)
    return next((m for m, pat in zip(M, PATTERNS) if re.search(pat, t)), "")

def useful(x):
    return bool(x) and norm(x).strip(' .-') not in ('', 'non renseigne', 'non identifie', 'a definir', 'n/a')

def split_answer(text):
    labels = list(LABEL.finditer(text))
    for j, match in enumerate(labels):
        title = norm(match[1])
        key = WHY[int(title[-1])-1] if title[-1].isdigit() else M[3] if title.startswith("main") else category(title)
        value = text[match.end():labels[j+1].start() if j+1 < len(labels) else None].strip(" \t\n;•-")
        if key and useful(value):
            yield key, value

def size(p):
    return 5 if p.get('m_count') == 5 else 6

def hints(p, topic):
    log = [(i, e) for i,e in enumerate(p['log'], 1) if (e['step'] <= 3 or e.get('field') or list(split_answer(e['answer']))) and not e.get('flags')]
    text = norm(' '.join(e['answer'] for _,e in log) + ' ' + topic + ' ' + p['common']['meta']['sujet'])
    model = next((v for pat,v in PROFILES if re.search(pat,text)), DEFAULT)
    base = dict(zip(KEYS, model))
    manual = {}
    inferred = {}
    rank = 0
    for i, e in log:
        answer = e['answer'].strip()
        pairs = list(split_answer(answer))
        if e.get('field') in KEYS and not pairs:
            pairs = [(e['field'],answer)]
        if not pairs and e['step'] == 3:
            for part in answer.splitlines():
                if re.match(r"(?i)^\s*(parce que|pourquoi\b|because\b)",part) and rank < 5:
                    pairs.append((WHY[rank],part.strip()))
                    rank += 1
        for k, val in pairs:
            manual[k] = (f"Réponse {i}",val)
        if pairs or e['step'] != 3 or re.match(r"rejet|si |invalider|ecarter",norm(answer)):
            continue
        k = category(answer)
        if e.get('kind') == "Hypothèse" or "hypothèse" in e.get("hits",[]) or (k and re.search(r'usure|derive|instabl|excessi|insuffis|decalage|variation|manque de|inadapte',norm(answer))):
            if k:
                inferred[k]=(f"Réponse {i}",answer)
            if model is DEFAULT:
                inferred[WHY[0]]=(f"Réponse {i}",answer)
        elif k == 'Mesure' and 'mesure' in e.get('hits',[]):
            inferred[k]=(f"Réponse {i}",answer)
    for i, r in enumerate(p['register']['C'],1):
        h = r.get('Hypothèse','')
        if not useful(h) or re.match('rejet|si |invalider|ecarter',norm(h)):
            continue
        k = r.get('6M') or category(h)
        if k in M:
            if r.get('Statut') == 'Rejetée':
                manual[k] = (f"Registre {i} · rejetée",h)
            elif k not in inferred or r.get('Preuve'):
                inferred[k] = (f"Registre {i} · {r.get('Statut') or 'à vérifier'}",h)
    entries = {**inferred,**manual}
    # Repartir du dernier lien rédigé, même si le profil suggérait une autre piste.
    edits=p.get("chain",{}).get("C", [{},[]])[1]
    previous=None
    for j,key in enumerate(WHY):
        if j<len(edits) and useful(edits[j]):
            previous=edits[j]
        elif key in manual:
            previous=manual[key][1]
        elif previous:
            ref=previous.splitlines()[0][:110]
            base[key]=f"À partir de « {ref} », "+[
                "isoler le premier écart observable.",
                "vérifier quelle condition déclenche cet écart sur les cycles concernés.",
                "comparer la grandeur associée sur une série témoin et une série affectée.",
                "vérifier pourquoi le contrôle en place n’aurait pas détecté cette variation.",
                "rechercher dans le plan de surveillance ce qui permettrait la répétition de l’écart."
            ][j]
    
    rejected = any('rejetée' in src for src,_ in entries.values())
    if rejected:
        for j,key in enumerate(WHY):
            base[key] = "Lien à réexaminer après rejet. " + DEFAULT[len(M)+j]
    if not rejected and model is PROFILES[0][1]:
        for i,e in log:
            val=e['answer']
            if e['step']==3 and 'pression' in norm(val) and 'elastique' in norm(val) and not e.get('field') and not list(split_answer(val)):
                base[WHY[2]]=f"D’après la réponse {i}, le maintien pourrait être insuffisant ou instable. Relier la flèche de chaque pièce à sa courbe de pression."
                break
    out = {}
    for k,t in base.items():
        if k in entries:
            src,val = entries[k]
            test = t.rsplit('. ',1)[-1]
            if k in manual or k in WHY or model is DEFAULT:
                test = "Préciser la mesure qui pourrait réfuter ce lien." if k in WHY else "Comparer les cas avec et sans ce facteur, à périmètre égal."
            out[k] = f"{src} · {val}" + ("" if re.search('preuve|verifier|comparer|mesurer|tester|rejetee',norm(val+' '+src)) else f"\nTest proposé · {test}")
        else:
            out[k] = "Piste · " + t
    if model is DEFAULT and WHY[0] in inferred and WHY[0] not in manual:
        if WHY[1] not in entries:
            out[WHY[1]]="Piste · Une condition particulière pourrait déclencher le mécanisme cité au premier niveau. Comparer un cas avec et un cas sans ce mécanisme."
    return {k:out[k] for k in M[:size(p)]}, [out[k] for k in WHY]

def merge(p, f, chain):
    edits, values = p.get("chain",{}).get('C', [{},[]])
    return ({k: edits[k] if useful(edits.get(k)) else t for k,t in f.items()},
            [values[i] if i<len(values) and useful(values[i]) else t for i,t in enumerate(chain)])

def save_edits(p, f, chain, original):
    old, _ = p['chain'].get('C',[{},[]])
    saved = {k: v for k,v in old.items() if k not in f}
    a,b = original
    saved.update({k:v.strip() for k,v in f.items() if useful(v) and v.strip()!=a[k]})
    p['chain']['C'] = [saved,[v.strip() if useful(v) and v.strip()!=b[i] else '' for i,v in enumerate(chain)]]

def question(key,topic,chain):
    if key in M:
        return f"{key} · Pour « {topic} », {['quel équipement ou paramètre pourrait dériver', 'quelle propriété du lot pourrait varier', 'quelle étape pourrait modifier le résultat', 'quelle différence de geste ou de formation faut-il examiner', 'quelle condition ambiante pourrait intervenir', 'quel biais de mesure pourrait fausser le constat'][M.index(key)]} et comment le vérifier ?"
    j=WHY.index(key)
    previous=topic if not j else chain[j-1].split('\n')[0].split(' · ')[-1]
    return f"{key} · Qu’est-ce qui pourrait expliquer « {previous[:240]} » et quelle preuve permettrait de réfuter ce lien ?"

def effect(p,topic):
    for i,e in enumerate(p.get('log',[]),1):
        val=e['answer']
        if e['step']==0 and not e.get("flags") and re.search(r"courbure|defaut|deform|arret|fuite|ecart|panne|attente|retard|surconsomm|ovalisation",norm(val)):
            return f"Réponse {i} · {val}"
    return topic

def rate_notice(p):
    meta=p["common"]["meta"]
    if meta.get("unite")!="%" or meta.get("initial") is None:
        return ""
    for e in p["log"]:
        if e["step"] not in (0,1) or e.get("flags"): continue
        m=re.search(r"(\d+(?:[.,]\d+)?)\s*%",e["answer"])
        if m and abs(float(m[1].replace(",","."))-float(meta["initial"]))>1e-8:
            return f"Le taux de {m[1]} % cité dans le dialogue diffère du taux initial de {meta['initial']} %. Vérifier le défaut, la période et le dénominateur avant toute comparaison."
    return ""
