# A3 NEXUS Flow — édition Lean 5.0
## Changements de cette révision
- Le contrôle du cadrage commun ne bloque plus des mots isolés comme « réalisé », « après », « standard », « plan » ou « amélioration » lorsqu'ils font partie d'une formule ou d'une description initiale. Il signale des formulations historiques explicites champ par champ.
- La formule « Réalisé / prévu × 100 » est acceptée sans modification. Le consentement reste indispensable. Le filtre conservateur des sources A, la provenance, les vérifications de tableaux et la séparation des trois méthodes sont conservés.
- Les saisies du cadrage et les sélections sont conservées durant les interactions ; les erreurs de sélection de tableau sont signalées au niveau du tableau.
- Reconnaissance des cibles explicites avec ≤/≥, y compris les formes Excel. Les décimales françaises d'une phrase TXT ne sont plus interprétées comme séparateurs de colonnes dans le cas testé.
- Interface claire : ivoire, bleu encre, vert industriel et laiton ; accueil présentant le flux des trois méthodes ; cohérence graphique du coach et des indicateurs.
- Contrôle automatique de régression GitHub Actions lors des mises à jour.

## Vérifications réalisées dans l'environnement de préparation
| Vérification | Résultat |
|---|---|
| Compilation de app.py et core/ | Réussie |
| Suite autonome tests.test_framing | 8 tests réussis |
| Cas synthétiques inclus | 8 classeurs : import, validation, sauvegarde/restauration, démarrage de l'analyse réussis |
| A3 Efficiency increase - Copie.xlsx | Import sans OCR, efficacité 65 % → 80 %, cadrage sans tableau et lancement de l'analyse réussis |
| 4-A3 Reduce Scrap gluing.xlsx | Import sans OCR, taux de rebut 2,74 % → 0,30 %, cadrage sans tableau et lancement de l'analyse réussis |
| Vérification du consentement, des doublons et valeurs non finies | Réussie |
| Contrôle de données historiques explicitement formulées | Réussi sur les expressions de test |
| Interface Streamlit, navigateur, exports PDF complets et connexion IA | Non retestés dans cette révision : Streamlit et plusieurs dépendances non disponibles localement, dépôt de paquets inaccessible |

Les deux classeurs de terrain ne sont pas inclus dans cette archive. Ils ont été utilisés uniquement pour le contrôle de régression local. Les huit exemples existants sont conservés. Les rapports précédents concernent les versions antérieures.

## Recette avant mise en service entreprise
1. Installer les dépendances dans un environnement Python 3.12 dédié. Lancer les tests : `python -m unittest tests.test_framing -v`, puis `python -m unittest discover -s tests -p test_*.py -v`.
2. Sur l'interface, importer un cas réel autorisé, valider le dossier, lancer l'étude, répondre aux sept étapes du coach et exporter les trois PDF. Contrôler les unités, calculs, preuves, citations de cellules, permissions et la non-divulgation des résultats A à B/C.
3. Faire valider la recette par Méthodes, Qualité et Informatique ; tester le multi-utilisateur, les volumes maximaux, les documents atypiques, le mode OCR et les indisponibilités du fournisseur IA.
4. Pour des données industrielles confidentielles, utiliser une infrastructure approuvée avec contrôle d'accès, authentification, stockage et sauvegarde adaptés. Streamlit Community Cloud public n'est pas un environnement de production confidentiel. Ne jamais mettre les fichiers industriels ni les clés dans GitHub public.
5. Avant chaque mise à jour, vérifier les résultats de GitHub Actions sur une branche de recette.

## Limites
Le filtre est un outil d'aide et non une garantie sémantique : aucun contrôle par mots ou motifs ne peut garantir l'absence de toute information historique dans un texte libre. Les données partagées doivent être relues. Les sources ambiguës restent exclues ou en attente de validation. Les indicateurs proposés, notamment l'efficacité, exigent la confirmation de leur définition locale. Une cible de pourcentage supérieure à 100 peut être légitime pour certains KPI ; les décisions de faisabilité restent industrielles. Les données manquantes ne sont pas inventées. L'OCR et l'IA générative peuvent faire des erreurs. Cette livraison n'est ni certifiée ni garantie sans défaut futur.
