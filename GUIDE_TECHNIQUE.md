# Architecture et validité de l’expérience

## Ce qui change depuis Flow 3.0

L’ancien app.py appelait core.lecture_universelle, analyse_flexible, a3, fiche_classique, coach, llm, terrain et import_ui, absents de l’envoi. Le lanceur attendait également une configuration de questions et un vérificateur absents. Les sources ne permettent donc pas de reconstituer la règle exacte qui a rejeté chaque table. Le module engine.py fourni lisait en mode data_only, exigeait A, B, C à partir de la ligne 4 dans son analyse MTTR et dépendait de noms d’onglets. L’interface utilisait par endroits des adresses fixes et des domaines prédéfinis. La condition qui désactivait le lancement en l’absence de candidats bloquait B puis C. Les contrôles d’investigation et du PDF étaient aussi couplés à B.

La nouvelle architecture distingue la transcription historique, le cadrage du préparateur et les entrées communes. La lecture, le dialogue, le registre, les analyses et les exports ne dépendent plus des anciens modules.

| Module | Responsabilité |
|---|---|
| core/reader.py | Lecture en mémoire, empreintes, grilles creuses, métadonnées, diagnostics |
| core/vision.py | Préfiltrage visuel, RapidOCR local et texte EMF |
| core/semantics.py | Normalisation FR/EN, vocabulaire arabe partiel, libellés approchés, KPI et historique A |
| core/tables.py | Segmentation, orientation, rôles, exclusion des totaux, confiance et doublons |
| core/protocol.py | Validation, préparation du sous-ensemble commun, empreinte, transfert C et reprise |
| core/analysis.py | Statistiques, propositions B, SPC, ML et validation des statuts |
| core/coach.py | Grille de couverture, choix de question, connecteurs facultatifs et synthèse C |
| core/evaluation.py | Comparaison, pondération et finance |
| core/reports.py | PDF A3 paysage, classeur, CSV et annexes |
| app.py | Navigation et mémoire Streamlit |

## Lecteurs

- XLSX et XLSM passent par les relations et les XML internes, avec les utilitaires de dates et de coordonnées openpyxl. Les types, formules, valeurs enregistrées, adresses et formats sont distincts. Les dates numériques utilisent l’époque du classeur. Les erreurs et les caches absents restent nuls. Ni VBA ni les liens externes ne sont exécutés. L’import ne modifie pas le document.
- Les plages de tableaux et TCD sont signalées lorsque leurs relations sont lisibles. Seules les valeurs visibles dans la grille et les séries accessibles sont utilisables. Les caches de TCD et le modèle Power Pivot ne sont pas reconstruits. Les graphiques classiques exposent plages et points en cache. ChartEx fournit les noms de plages résolus lorsque présents. Les caches peuvent être obsolètes.
- XLS utilise xlrd. XLSB et ODS utilisent Calamine. La restitution détaillée des formules, formats et objets n’est pas identique à celle de OOXML. Vérifier les dates et pourcentages.
- CSV, TSV, TXT, MD, HTML, JSON tabulaire, JSONL et NDJSON, DOCX, PPTX, PDF, images et sélection d’un membre ZIP complètent l’import. Scan et extraction PDF dépendent de la qualité des pages. L’arabe bénéficie de quelques synonymes, de la prise en charge Unicode, d’un rendu bidirectionnel PDF si police disponible et de Tesseract optionnel.
- Les images exploitables sont converties en aperçu. Pour certains histogrammes horizontaux, les rectangles colorés déclenchent une recherche de texte, puis les pourcentages ou valeurs isolés verticalement sont rapprochés des libellés sur la même ligne. Une barre sans texte lisible garde un identifiant de position. Les valeurs ne proviennent pas d’une estimation de la longueur des barres. Les graphiques complexes et les courbes demandent une vérification manuelle. Les textes EMF sont lus sans exécuter les commandes de dessin.

Limites pratiques par fichier de 40 Mo, 300 000 cellules, 160 Mo décompressés, 6 000 entrées ZIP, 100 pages PDF, 30 aperçus et 10 images candidates OCR. Au-delà, scinder la source. Une macro, un PDF verrouillé ou un classeur chiffré ne sont jamais déverrouillés par le programme.

## Sélection et séparation

Les lignes et colonnes contiguës sont découpées en blocs. Le moteur compare deux orientations, recherche un ou deux niveaux d’en-têtes, les types, catégories, unités et lignes de synthèse. Une colonne d’ordre, de cumul ou de cible n’est pas une mesure primaire. Le score sur 100 additionne jusqu’à 20 points de présence d’en-tête, 20 de volume, 30 de complétude numérique, 15 de rôle du libellé et 15 de mesure reconnue. Le score OCR est plafonné à 75. C’est une heuristique de structure, sans interprétation probabiliste.

L’historique reprend les libellés et les références des cellules et formes. Son classement peut rester partiel. Les objets sans rubrique restent à classer. L’original reste le document de référence. Les valeurs de cible explicites ont priorité sur les fragments narratifs. Les unités usuelles sont des propositions à confirmer, surtout pour les KPI nouveaux.

Les blocs historiques identifiés sont écartés de B/C. Toute sélection est confirmée par le préparateur. Les entrées de B et du coach sont construites à partir d’une liste explicite de champs et des lignes retenues. Une formule liée à une autre feuille est signalée. Les séries avec des périodes mélangées, les copies partielles, les libellés ambigus et la date réelle d’intervention ne peuvent être certifiés automatiquement. Écarter les champs qui révéleraient les causes, y compris ceux transmis par un opérateur. Une fusion exige des colonnes et unités identiques ainsi qu’un périmètre et une période renseignés. Les empreintes complètes identiques et recouvrements détectés sont refusés, sans garantie contre les agrégats équivalents présentés autrement.

Les empreintes SHA-256 détectent une altération accidentelle. Elles ne signent pas les dossiers. La séparation en aveugle exige un poste participant distinct, sans accès à la source ni à l’historique du préparateur. Ce logiciel local n’implémente ni comptes, ni contrôle réseau des rôles, ni chiffrement des archives.

## Interpréter les calculs

- L’écart signé est la cible moins l’initial. Le relatif est cet écart divisé par la valeur absolue de l’initial, multiplié par 100 lorsque la base est non nulle. La différence de taux s’exprime en points.
- Le MTTR pondéré utilise la somme des durées divisée par la somme des nombres de pannes valides. Vérifier que les durées représentent effectivement les réparations. Les Pareto de coûts et volumes classent des contributions. Les parts de taux ont un sens physique seulement à dénominateur commun.
- Les écarts-types et variances descriptifs sont estimés sur échantillon. Les atypiques IQR emploient le seuil de 1,5 fois l’écart interquartile. Une pente dans l’ordre du fichier exige un tri chronologique correct. Le pas est une observation, sans correction des périodes irrégulières.
- B emploie Spearman à partir de 12 observations complètes. Isolation Forest et K-means nécessitent au moins 30 observations complètes, 80 % de couverture, deux variables numériques non constantes et dix profils distincts. Le plafond est de 25 variables et une variable pour huit lignes. La silhouette sert à filtrer les partitions. Ces seuils sont des conventions exploratoires. Les relations mécaniques entre variables dérivées, l’autocorrélation et les tests multiples limitent toute interprétation. Aucun classifieur supervisé ne prédit un résultat futur.
- Pour la carte I, sigma est la moyenne des étendues mobiles successives divisée par 1,128. Les limites sont la moyenne ± 3 sigma. Cp et Cpk exigent au moins 25 relevés, deux spécifications cohérentes, une dispersion positive, l’absence de point hors limites et la déclaration préalable des conditions par l’ingénieur. Les autres règles de stabilité restent à examiner. Ne pas appliquer cette carte à un Pareto trié ou à des proportions de tailles d’échantillons variables.
- L’IPR AMDEC multiplie gravité, occurrence et détection. Le ROI simple est le bénéfice sur 12 mois divisé par le coût total. Le retour est calculé en mois en supposant des économies uniformes et des coûts regroupés au départ. Il faut isoler les charges récurrentes pour un modèle de trésorerie détaillé.
- Le score est 20 fois la somme des notes multipliées par leur poids divisée par la somme des poids des critères complets et communs. Les extrêmes affichés restent descriptifs. Consigner séparément le temps de calcul, le temps de résolution humaine et le temps terrain. Un seul cas rétrospectif ne permet pas de généraliser une supériorité.

## Évolutions de la version 5

- core/recovery.py recherche notamment les séries isolées, les en-têtes espacés et les phases explicites avant et après. Les blocs récupérés exigent une confirmation humaine. Une étiquette de ligne générée donne la coordonnée source, sans signification métier.
- core/vision.py peut aligner des étiquettes hebdomadaires W ou S sur des pourcentages. Cette lecture géométrique limitée suppose un axe unique. Un conflit avec les graduations ou des lectures concurrentes peut laisser une case vide.
- core/profiles.py conserve, sur demande, les empreintes des intitulés et unités et les deux rôles choisis. Une permutation est admise. Un profil ne certifie jamais la période, le sens du KPI ou le contenu des cellules.
- core/document_ai.py valide les adresses proposées à partir d’un extrait choisi. Le fichier complet reste local. Le modèle sélectionné reçoit le seul extrait en plus de la consigne de lecture.
- Le JSON accepte les sauvegardes compatibles de versions 4 et 5. La clé prepared correspond au dossier validé avant calcul, common aux données partagées après lancement. Une sauvegarde JSON contient les données du dossier en clair. L’empreinte contrôle une altération accidentelle. Elle ne certifie pas la provenance.
- Les CSV de validation sont produits par tests/benchmark.py avec les mêmes structures et indices de cas dans les deux éditions. Les critères vérifient des valeurs et des coordonnées connues. Un nouveau vocabulaire, un autre modèle ou des données désordonnées peuvent dégrader ces résultats.
