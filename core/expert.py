"""Questions techniques locales : hypothèses, jamais constatations inventées."""
from .semantics import norm
from .coach import focus
import re

BULB = [
['Le tube présente-t-il un pincement, une ovalisation ou une trace de contact à la sortie du formage ?', 'À quelle opération apparaît le premier écart : positionnement, serrage, formage ou éjection ?', 'Quels lots de tubes et changements de série correspondent aux arrêts relevés ?', 'Comment la qualité peut-elle isoler les tubes suspects et contrôler la première pièce sans modifier les protections ?'],
['Combien de minutes d’arrêt et de pannes sont enregistrées sur le même périmètre pour calculer le MTTR ?', 'Quel historique GMAO permet de rapprocher chaque durée du motif de panne et de la référence du tube ?', 'Combien de cycles, de pannes et de références couvre le relevé ?'],
['Quel MTTR cible retenez-vous en minutes par panne ?', 'À quelle semaine du pilote maintenance comparerez-vous le MTTR à la cible ?', 'Quelle part du temps de diagnostic, d’attente ou de réglage peut être réduite sans supprimer de contrôle ?'],
['Le défaut apparaît-il après un changement de série, après plusieurs cycles ou indépendamment du set-up ?', 'Quelles traces de déplacement, marques de contact ou écarts de cote distinguent les cycles affectés des cycles conformes ?', 'Quelle mesure de jeu, de positionnement ou de couple prescrite permettrait de départager les mécanismes ?', 'Comment le mécanisme suspecté modifie-t-il la position du tube au moment du formage ?', 'Quel essai validé par maintenance et qualité isolerait ce facteur à référence et cadence constantes ?', 'Si le défaut persiste malgré la conformité du facteur testé, quelle autre piste mécanique ou matière examinerez-vous ?'],
['Si le mécanisme est confirmé, quelle solution de calibration, de maintien ou de remplacement répond directement à la preuve ?', 'Quel responsable maintenance ou méthodes validera la solution et les tolérances constructeur ?', 'Quand le pilote pourra-t-il être réalisé sur une série représentative ?', 'Quel coût de pièces, de main-d’œuvre et d’immobilisation faut-il chiffrer ?', 'Quel écart de géométrie, de sécurité ou de fonctionnement imposera l’arrêt du pilote ?', 'Quel seuil de MTTR et de conformité des tubes conditionnera la validation ?'],
['Comment conserver la même référence, cadence et durée d’exposition avant et après le pilote ?', 'Combien de pannes et de cycles comparables permettront de calculer MTTR et fréquence ?', 'Comment séparer l’effet du changement de série, de l’équipe et du pilote ?', 'Quels relevés après pilote permettent de distinguer baisse du MTTR et baisse de fréquence des pannes ?'],
['Quelle gamme de calibration, de changement de série ou de maintenance faut-il mettre à jour ?', 'Comment vérifier qu’un opérateur habilité réalise seul un changement de série conforme ?', 'À quelle fréquence contrôler les repères, le jeu et les paramètres prescrits ?', 'En cas de dérive des cotes ou de retour des arrêts, quel circuit de blocage et d’escalade appliquer ?']]

def metric_kind(meta):
    # Le KPI validé prime sur le procédé, le Pareto et le dialogue.
    k=norm(str(meta.get('indicateur') or ''))
    u=norm(str(meta.get('unite') or ''))
    if re.search(r'scrap|rebut|defaut|defect|non.conform|reject|ppm|yield|qualit',k): return 'quality'
    if re.search(r'mttr|temps moyen de repar|mean time to repair',k): return 'mttr'
    if not k and re.search(r'scrap|rebut|defaut|defect',norm(str(meta.get('sujet') or ''))): return 'quality'
    return 'other'

QUALITY = [
['Quelle déformation ou non-conformité est visible sur la pièce rejetée ?', 'À quelle opération apparaît le premier écart géométrique ?', 'Quels lots et changements de série correspondent aux pièces rebutées ?', 'Comment isoler les pièces suspectes et contrôler la première pièce sans neutraliser les protections ?'],
['Combien de pièces rebutées et de pièces produites sur le même périmètre permettent de calculer le taux de scrap ?', 'Quel rapport qualité ou relevé de production confirme ces deux effectifs ?', 'Quels lots, références et volumes sont inclus dans le calcul du taux de défaut ?'],
['Quel taux de défaut cible retenez-vous ?', 'À quelle semaine du pilote vérifierez-vous le taux de défaut par rapport à la cible validée ?', 'Quel historique de lots conformes ou essai permet de justifier la faisabilité de cette réduction du scrap ?'],
['Quel mécanisme physique pourrait produire le défaut sur la pièce ?', 'Quelles marques ou écarts dimensionnels distinguent les pièces rebutées des pièces conformes ?', 'Quelle cote ou grandeur physique mesurerez-vous avec un instrument étalonné ?', 'Comment le facteur suspecté modifie-t-il la géométrie de la pièce ?', 'Quel essai autorisé à lot et cadence constants isolerait ce facteur ?', 'Quel résultat dimensionnel ou taux de défaut réfuterait cette hypothèse ?'],
['Quelle contremesure traiterait le mécanisme confirmé du défaut ?', 'Quel responsable qualité ou méthodes validera le pilote ?', 'Quand réaliserez-vous le pilote sur un lot représentatif ?', 'Quel coût de matériel, contrôle et main-d’œuvre faut-il prévoir ?', 'Quelle non-conformité ou situation dangereuse imposera l’arrêt du pilote ?', 'Quel taux de scrap et quel contrôle dimensionnel conditionneront l’acceptation du pilote ?'],
['Comment conserver les mêmes références, critères de rejet et conditions de production avant et après ?', 'Combien de pièces produites et rebutées comparerez-vous dans chaque groupe ?', 'Comment isoler l’effet du pilote de celui des lots et équipes ?', 'Quels effectifs avant et après permettent de calculer le taux de scrap et son évolution ?'],
['Quelle instruction de réglage ou de contrôle qualité mettre à jour ?', 'Comment vérifier qu’un opérateur réalise seul le contrôle de première pièce ?', 'À quelle fréquence auditer les cotes et le taux de scrap ?', 'Quel plan de blocage et de réaction appliquer si le taux de défaut dépasse la cible ?']]

def question(p, step, key, idx, default):
    c=p['common']; log=p.get('log',[])
    topic=focus(c); subject=c['meta'].get('sujet','') or ''
    text=norm(subject+' '+topic+' '+' '.join(e['answer'] for e in log))
    hyp=next((e['answer'] for e in reversed(log) if e.get('step')==3 and e.get('asked')=='hypothèse'), '')
    h=norm(hyp)
    if step==3 and hyp:
        for pat, questions in [
          ('desserr|couple|fixation', ['Quelles marques de déplacement ou mesures de couple résiduel distinguent les fixations suspectes des fixations conformes ?', 'Avec quel instrument étalonné comparerez-vous le couple ou le jeu aux spécifications constructeur ?', 'Comment le déplacement des contreparties pourrait-il modifier la géométrie du tube ?', 'Quel essai autorisé compare le maintien conforme au témoin sans changer la référence du tube ?', 'Si les fixations restent conformes mais que le pincement persiste, quelle mesure permettrait de tester une autre cause ?']),
          ('pression|verin', ['Les relevés de pression ou de course montrent-ils un écart au moment précis du défaut ?', 'Quel relevé synchronisé de pression et de course comparer aux cycles conformes ?', 'Comment une variation de course ou de pression affecterait-elle la géométrie ?', 'Quel essai autorisé permet de comparer des cycles à paramètres prescrits et lot constant ?', 'Quel résultat sur les courbes de pression et de course réfuterait cette piste ?']),
          ('usure|jeu|vibr', ['Quelles traces d’usure ou mesures de jeu distinguent les cycles affectés ?', 'Quel contrôle dimensionnel ou relevé vibratoire comparer aux limites constructeur ?', 'Comment le jeu ou l’usure pourrait-il transmettre un déplacement à la pièce ?', 'Quel essai autorisé compare un composant conforme au témoin à conditions identiques ?', 'Si le défaut persiste avec un composant conforme, quelle autre piste examinerez-vous ?'])]:
            if re.search(pat,h) and 1<=idx<=5: return questions[idx-1]
    kind=metric_kind(c['meta'])
    if kind=='quality': return QUALITY[step][idx]
    if kind=='mttr' and re.search(r'bulbing|contrepart|formage|pincement|set.up',text): return BULB[step][idx]
    if step==3 and hyp:
        anchor=hyp.splitlines()[0][:150]
        return {1:f'Quel relevé terrain distingue les cas avec et sans le mécanisme « {anchor} » ?',2:f'Quelle grandeur physique ou donnée horodatée permet de tester « {anchor} » ?',3:f'Par quel mécanisme physique « {anchor} » produit-il le défaut ?',4:f'Quel essai autorisé isole « {anchor} » avec un témoin comparable ?',5:f'Quel résultat réfuterait « {anchor} » ?'}.get(idx,default)
    return f'Concernant {topic[:110]} : '+default[0].lower()+default[1:]
