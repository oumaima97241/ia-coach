# Validation de la version 5.0 • 21 décembre 2026

## Bilan de la livraison

| Campagne exécutée | Résultat |
|---|---|
| Tests automatisés sous Linux, Python 3.12.16 | 39 réussis, aucun échec final |
| Parcours Streamlit AppTest depuis le dépôt jusqu’au dossier exporté | 10 sur 10, dont les deux classeurs industriels |
| Vérifications ciblées sur les dossiers industriels | 2 sur 2, avec comparaison des valeurs et ouverture des PDF |
| Dépendances Windows | 72 paquets téléchargés ou construits, dépendances déclarées vérifiées pour CPython 3.12 x64 |
| API Ollama et OpenAI | Réponses simulées et absence de requête sans consentement |
| Essai en usine, évaluation humaine, machine Windows et modèle de dialogue réel | Non exécutés |

Outils principaux de la campagne Linux : Streamlit 1.69.0, pandas 2.2.3, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, openpyxl 3.1.5, Calamine 0.11.0, RapidOCR 1.4.4, ONNX Runtime 1.32.0, ReportLab 4.4.10. Les paquets Windows sont résolus pour leur plateforme et certaines versions diffèrent.

## Comparaison des lecteurs Excel

Chaque lecteur a reçu les mêmes 120 classeurs synthétiques, cas 1200 à 1319. Le second lot utilise des positions, orientations prévues, longueurs, ordres de colonnes et valeurs de mesure générés selon 12 modèles déjà utilisés au développement. Les modèles couvrent notamment les mélanges avant/après, les phases en ligne, les séries à une colonne, les unités composées, les titres décalés, le français, l’anglais et un exemple arabe. Chaque modèle apparaît dix fois.

| Critère | 4.0 | 5.0 |
|---|---:|---:|
| Départ et cible exacts ensemble | 60/120 | 120/120 |
| Unité du KPI | 90/120 | 120/120 |
| Tableau attendu parmi les candidats | 80/120 | 120/120 |
| Tableau attendu en tête | 80/120 | 120/120 |
| Tableau attendu et unité de mesure | 70/120 | 120/120 |
| Marqueurs numériques postérieurs absents des candidats | 120/120 | 120/120 |

La comparaison des tableaux exige la feuille, les adresses et les valeurs de chaque mesure dans l’ordre attendu, ainsi que l’en-tête du libellé s’il existe. La colonne « séparation » vérifie deux marqueurs numériques connus. Les tests ne chiffrent ni toutes les fausses détections, ni la compréhension du métier, ni la fiabilité sur des modèles inconnus. Les fichiers validation/V4.csv et validation/V5.csv donnent le détail. Aucun taux de réussite universel ne peut être déduit de ce banc d’essai.

L’aperçu web a été testé avec le classeur fictif Qualité. Le bouton reste désactivé jusqu’à confirmation. Après lancement, le calcul passe de 2,4 % à 1,2 % comme objectif, soit une baisse visée de 50 %. Les six observations ont une moyenne de 40. La version web effectue uniquement une étude rapide des fichiers importés. La comparaison web porte sur les deux démonstrations.

## Audit des sources et des deux fichiers fournis

Les quatre pages de PO.pdf ont été examinées. La première présente l’import et les méthodes, la deuxième montre le problème de sélection et les 225 erreurs, la troisième le blocage des méthodes et de leur restitution. La quatrième est vide. L’écran de secours proposait la feuille de présentation, avec des colonnes de formulaire. Les modules manquants de l’ancienne version empêchent d’attribuer le défaut à une ligne interne précise.

| Contrôle | Brake MHEV 070 | E-K9 |
|---|---|---|
| Feuilles Excel | 13 | 17 |
| Cellules hors vides et erreurs | 613 | 1 449 |
| Entrées de grille, y compris erreurs et espaces | 840 | 1 675 |
| Erreurs documentées | 216 divisions par zéro et 9 valeurs #N/A | Même répartition |
| Référence STEP1 | A8 = 1,41 %, B8 = 0,30 %, C8 = 0,15 % | A8 = 0,42 %, B8 = 0,15 %, C8 = 0,10 % |
| Réduction projet visée | 1,11 point, soit 78,72 % | 0,27 point, soit 64,29 % |
| Séries et objets visuels | 4 séries, 16 aperçus, 4 objets EMF textuels | 13 séries classiques et 8 références ChartEx, 18 aperçus, 3 objets EMF textuels |
| Pareto prioritaire | Image PNG, 14 valeurs lues | 2 tableaux natifs, 9 et 6 lignes |
| PDF A / B / C / comparatif lors du scénario de test | 18 / 10 / 5 / 2 pages | 24 / 14 / 5 / 2 pages |

Les erreurs se situent dans Saving SCRAP et Saving SCRAP F1. Les valeurs C8 de STEP1 expriment l’objectif ultime. Les prendre comme objectif opérationnel fausserait la comparaison.

### Brake MHEV

Le Pareto de coût de scrap sur ventes est intégré dans xl/media/image7.png, sur le formulaire. Les 14 pourcentages lus par RapidOCR ont été comparés à l’image. De haut en bas, l’extraction donne 0,317 %, 0,120 %, 0,105 %, 0,071 %, 0,052 %, 0,010 %, 0,009 %, 0,009 %, 0,004 %, 0,003 %, 0,003 %, 0,002 %, 0,002 % et 0,001 %. Sept barres ne portent pas de libellé visible. La première est Shape/Form Defect. Ces 14 contributions représentent 0,708 % au total. Ne pas les assimiler automatiquement aux 1,41 % de STEP1. L’image hebdomadaire distincte n’est pas une série de mesures validée. La lecture hebdomadaire facultative de image6.png retrouve les étiquettes W34 à W41. Sept pourcentages sont proposés. Le dernier est laissé vide car la lecture brute de 41 % dépasse l’axe gradué. La lecture du Pareto déclenche un contrôle humain avant la transmission.

### E-K9

Les onglets STEP2 - Pareto 178140 S23 et STEP2 - Pareto 177926 S23 ont été détectés en A2:E12 et A2:E9, avec les libellés B et les mesures C. Les totaux, rangs et cumuls sont écartés. Shape/Form Defect arrive en tête avec 0,2394 % et environ 0,143715 %. Les sommes 0,6603 % et environ 0,454324 % restent propres à chaque référence. Vérifier les dénominateurs et la cohérence avec la base globale. La deuxième source porte des formules liées. Le test accepte explicitement les données pour contrôler le chemin de calcul. Il ne certifie pas leur période industrielle. Le SVG image10 du diagramme de causes n’a pas été rendu. Les autres images et textes accessibles restent consultables.

## Couverture et résultats des essais

Les tests incluent les blocs décalés et fusionnés, l’orientation horizontale, les en-têtes à deux niveaux, les sources multifeuilles, les formats mixtes de pourcentage, les totaux, les caches de formules présents ou absents, les erreurs, les graphiques, le rejet d’un faux XLSX, les mini-fichiers XLS, ODS, CSV, TSV, DOCX et PPTX. L’essai XLSM emploie un conteneur OOXML renommé, sans projet VBA. La suite teste également les statistiques, le MTTR, les seuils ML, une anomalie injectée, le SPC, les preuves, la finance, la pondération, les doublons, la fusion, l’isolement du participant et le contrôle d’intégrité. Un texte long est recherché en fin d’annexe après réouverture du PDF. Excel et CSV sont rouverts. Les PDF A3 ont été contrôlés par lecture et la synthèse ainsi que le diagramme du cas qualité ont été examinés visuellement.

Deux anomalies ont été observées durant le développement puis corrigées. Des graphiques en double dans la référence A partageaient le même identifiant Streamlit. La sauvegarde JSON convertissait les couples de provenance en listes. Les essais concernés ont été rejoués avec succès.

AppTest a simulé le dépôt, la validation, une réponse au coach, la navigation, la clôture et la préparation des exports. Les essais réels supplémentaires contrôlent le premier phénomène, les valeurs OCR, l’absence de marqueurs historiques dans les entrées et les PDF B/C, la restauration et l’ouverture du classeur exporté. Ces vérifications par marqueurs ne démontrent pas l’absence de toute fuite sémantique possible.

## Limites de la validation

Pas d’exécution du lanceur sur Windows, de session réelle OpenAI ou Ollama, de test XLSB authentique, de classeur chiffré réel, de fichier contenant des macros actives, de TCD complexe, de validation approfondie de l’arabe ni d’essai de charge maximal. Le dialogue complet à sept étapes et la grille remplie par un jury restent à évaluer. Aucun gain, score industriel ou bénéfice pédagogique n’est déduit des tests logiciels.

## Reproduire

Depuis la racine, utiliser l’interpréteur de l’environnement virtuel. Sous Windows, remplacer python par .\.venv\Scripts\python.exe.

```text
python -m unittest discover -s tests -v
python verifier_interface.py
python -m tests.benchmark 1200 verification.csv
python -m tests.real_cases "chemin vers les deux originaux"
python verifier_interface.py "chemin complet du classeur.xlsx"
```

Les deux dernières commandes nécessitent les originaux, conservés séparément. Les quatre premiers classeurs synthétiques proviennent de tests/examples.py. Les exemples 05 à 08 utilisent la fonction build de tests/benchmark.py avec les indices 3, 7, 8 et 4.
