"""Dialogue court. Navigation et reports sont indépendants des observations."""
import re
from . import causes
from .coach import CHECKS, evaluate, focus, missing
from .semantics import norm
from .analysis import M, STATUS, FIELDS

TITLES = ["Problème", "Situation initiale", "Objectif", "Causes et preuves",
          "Plan d’action", "Vérification", "Standardisation"]
SIMPLE = [
    ["Que voyez-vous sur le terrain ?", "Où l’écart apparaît-il ?", "Quel lot ou quelle date ?", "Qu’avez-vous isolé ou sécurisé ?"],
    ["Quelle valeur avez-vous relevée ?", "Dans quel document l’avez-vous lue ?", "Sur combien de pièces ou de cycles ?"],
    ["Quelle valeur voulez-vous atteindre ?", "Pour quelle date ?", "Pourquoi cet objectif est-il réaliste ?"],
    ["Quelle cause soupçonnez-vous ?", "Qu’avez-vous vu qui va dans ce sens ?", "Que faut-il mesurer ?", "Comment cette cause produit-elle l’écart ?", "Comment tester ce seul facteur ?", "Quel résultat écarterait cette cause ?"],
    ["Que proposez-vous de changer ?", "Qui s’en charge ?", "Pour quand ?", "Avec quels moyens et quel coût ?", "Quand arrêter le test ?", "À quelle condition accepter le résultat ?"],
    ["Que garderez-vous identique avant et après ?", "Combien de pièces ou de cycles ?", "Comment éviter un effet lié au lot ou à l’équipe ?", "Qu’avez-vous mesuré ou que reste-t-il à mesurer ?"],
    ["Quel document faut-il modifier ?", "Comment vérifier que la personne sait faire seule ?", "À quel rythme contrôler ?", "Que faire si l’écart revient ?"]
]
DETAIL = [
    ["Décrivez un défaut ou un incident concret.", "À quel poste et à quel moment du cycle remarquez-vous le premier écart ?", "Quelle période ou quelle référence de lot est concernée ?", "Comment protéger les produits ou les opérations concernés ?"],
    ["Quel chiffre mesure le problème, et dans quelle unité ?", "Quelle pièce justificative permet de retrouver ce chiffre ?", "Quel échantillon a servi au calcul ?"],
    ["Quelle est la cible retenue par l’ingénieur ?", "Quand vérifier l’atteinte de la cible ?", "Quel essai, historique ou moyen rend la cible atteignable ?"],
    ["Quel facteur pourrait expliquer le problème ?", "Quelle observation soutient cette hypothèse ?", "Quelle mesure permettrait de tester cette cause ?", "Comment le facteur suspecté agit-il sur la pièce ou le procédé ?", "Quel essai autorisé comparer à un témoin en changeant un seul facteur ?", "Quelle observation contredirait l’hypothèse ?"],
    ["Si la cause est confirmée, quelle action la traiterait ?", "Qui sera responsable de l’action ?", "Quel délai prévoyez-vous ?", "Quels moyens et quel budget sont nécessaires ?", "Quel risque imposerait l’arrêt du pilote ?", "Quel critère mesurable permettra d’accepter le pilote ?"],
    ["Comment comparer les périodes avant et après l’action ?", "Quels effectifs et références comparerez-vous ?", "Comment isoler l’effet du pilote de celui des équipes ou des lots ?", "Quelles mesures avez-vous obtenues ou attendez-vous encore ?"],
    ["Quelle instruction mettre à jour après validation ?", "Comment vérifier l’autonomie après formation ?", "À quelle fréquence vérifier le standard ?", "Quel plan de réaction appliquer en cas de dérive ?"]
]

def outstanding(p,step):
    todo=[k for k,_ in missing(step,p['log'])]
    meta=p['common']['meta']
    if step==2 and meta.get('cible') is not None and 'cible' in todo:
        todo.remove('cible')
    return todo

def queue(p,step):
    todo=outstanding(p,step)
    later=p.get('later',{}).get(str(step),[])
    return [k for k in todo if k not in later], [k for k in todo if k in later]

def defer(p,step,key,postpone=True):
    items=p.setdefault('later',{}).setdefault(str(step),[])
    if key in items:
        items.remove(key)
    if postpone:
        items.append(key)

def question(p,step,key,short=False):
    idx=next(i for i,(k,_,_) in enumerate(CHECKS[step]) if k==key)
    if short:
        return SIMPLE[step][idx]
    from .expert import question as expert_question
    return expert_question(p,step,key,idx,DETAIL[step][idx])

def intent(text):
    t=norm(text).strip(" .?!")
    if t in ("passer","passe","plus tard","suivant","suivante","je ne sais pas","aucune idee","a voir","jsp","inconnu","a completer"):
        return "later"
    if t in ("reformuler","reformule","plus simple","je ne comprends pas","je n'ai pas compris","pas compris","aide"):
        return "rephrase"
    return "answer"

def parse(p,step,text,key=None,field=None,prior=None):
    text=text.strip()
    t=norm(text)
    e=evaluate(step,text,p["log"] if prior is None else prior,p["common"])
    if not text or not re.search(r"\w",t) or t in ("oui","non","ok","ras","test","?") or intent(t)!="answer":
        e["flags"]=["Réponse à préciser"]
        e['hits']=[]
        return e
    if e["flags"]==["Réponse à préciser"] and (key or field) and not re.search("inconnu|aucune idee|on verra|pas compris|je ne sais",t):
        e["flags"]=[]
        e["hits"]=[k for k,pat,_ in CHECKS[step] if re.search(pat,t)]
    if field:
        e["field"]=field
    if key:
        e["asked"]=key
        if key in ("cible","mesure") and step in (1,2) and not re.search(r"\d",t):
            e["flags"]=["Précisez une valeur chiffrée ou choisissez « Plus tard »."]
        if key=="cible" and p["common"]["meta"].get("cible") is not None:
            m=re.search(r"\d+(?:[.,]\d+)?\s*%",t) if "%" in str(p["common"]["meta"].get("unite","")) else re.search(r"\d+(?:[.,]\d+)?",t)
            if m and abs(float(m[0].strip(" %").replace(",","."))-float(p["common"]["meta"]["cible"]))>1e-6:
                e["flags"]=["Cible différente du cadrage"]
        if not e['flags'] and key not in e["hits"]:
            e["hits"].append(key)
        if key=='hypothèse':
            e['kind']='Hypothèse'
        if step==4 and key!='pilote' and not re.search(r"responsable|ingenieur|technicien|chef|pilote par",t):
            e["hits"]=[x for x in e["hits"] if x!="pilote"]
        if step==3 and key!='critère' and not re.search(r"rejet|infirme|ecarter|seuil|invalide|critere",t):
            e["hits"]=[x for x in e["hits"] if x!="critère"]
    if step==6:
        for name,pat in [('formation','autonom|seul|sans aide|sans assistance|competence|formation'),('surveillance','jour|semaine|mois|audit|frequence|annuel|trimestre|quotidien')]:
            if name not in e["hits"] and re.search(pat,t):
                e['hits'].append(name)
    if e["flags"]:
        e["hits"]=[]
    return e

def record(p,e,q,mode="local",replace=None):
    if e['flags']:
        raise ValueError(e['flags'][0])
    step=e["step"]
    text=e['answer']
    field=e.get('field')
    e.update(question=q,mode=mode)
    if replace is None:
        p['log'].append(e)
    else:
        old=p["log"][replace]
        p["log"][replace]=e
        prev=old["answer"]
        for r in p["register"]["C"]:
            if r.get("Hypothèse")==prev:
                r.update({"Hypothèse":text,"6M":causes.category(text),"Preuve":"","Résultat":"","Décision":"","Statut":STATUS[0]})
        for r in p.get("extra",{}).get("Suivi C",[]):
            if r.get("Déclaration")==prev:
                r["Déclaration"]=text
        for r in p['actions'].get("C",[]):
            for k in ("Action","Pilote","Échéance","Ressources","Arrêt du pilote","Acceptation"):
                if r.get(k)==prev:
                    r[k]=text
    if field and p["chain"].get("C"):
        manual,links=p["chain"]["C"]
        if field in M:
            manual.pop(field,None)
        elif len(links)>causes.WHY.index(field):
            links[causes.WHY.index(field)]=""
    if replace is None:
        if step==3 and e["kind"]=="Hypothèse" and not field and not list(causes.split_answer(text)) and not norm(text).startswith(("rejet","si ","invalider")):
            r=dict.fromkeys(FIELDS,"")
            r.update({"Hypothèse":text,"Phénomène":focus(p["common"]),"Statut":STATUS[0],"6M":causes.category(text)})
            p["register"]["C"].append(r)
        if step==4 and not field:
            col={"pilote":"Pilote","délai":"Échéance","budget":"Ressources","sécurité":"Arrêt du pilote","acceptation":"Acceptation"}.get(e.get("asked"),"Action")
            actions=p["actions"].setdefault("C",[])
            if not actions or actions[-1].get(col) or actions[-1].get("Statut")!="Proposée":
                actions.append({"Statut":"Proposée"})
            actions[-1][col]=text
        if step==5 and not field:
            p.setdefault("extra",{}).setdefault("Suivi C",[]).append({"Déclaration":text,"Statut":"À vérifier"})
    p["complete"]=[s for s in p["complete"] if s!=step]
    for hit in e["hits"]:
        defer(p,step,hit,False)
