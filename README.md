# A3 NEXUS Flow — Lean 5.0

Consultez **RAPPORT_VALIDATION_LEAN_5_0.md** pour les modifications, tests effectivement réalisés et la recette entreprise avant déploiement.

## Démarrage sous Windows

1. Installez Python 3.12 x64 si nécessaire. Fermez la version précédente avec Ctrl+C.
2. Utilisez **Extraire tout** dans un nouveau dossier.
3. Ouvrez **LANCER_A3.cmd**. Gardez la fenêtre ouverte. Si le navigateur ne s’ouvre pas, utilisez l’adresse indiquée dans la fenêtre.

Dans VS Code, ouvrez le dossier contenant app.py et lancez cette commande dans PowerShell.

```powershell
.\LANCER_A3.cmd
```

Le lanceur réutilise les bibliothèques compatibles de la version 5.1 ou les installe dans le profil Windows, sans créer de dossier .venv dans Documents. Il démarre Streamlit en mode normal sur le premier port libre à partir de 8501. L’édition Windows comprend les dépendances Python pour une installation hors ligne sur PC x64. L’édition GitHub demande une connexion au premier lancement.

## Obtenir les trois fiches

1. **Importer une fiche A3**. Choisissez la fiche humaine, puis les documents complémentaires du même cas. Cliquez sur **Lire les documents**.
2. **Ouvrir le dossier industriel**. Vérifiez la situation initiale, l’objectif et les tableaux sélectionnés. Confirmez la provenance des mesures demandées dans les tableaux. Cliquez sur **Valider le dossier**, puis **Lancer l’étude**.
3. **A · Expert humain**. Vérifiez la transcription. Si un texte est mal classé, choisissez sa rubrique, rectifiez-le et enregistrez. Les corrections manuelles restent séparées du document initial.
4. **B · IA classique**. Relisez l’analyse des mesures et ses propositions. **C · IA coach** présente une question à la fois. Cliquez sur **Reformuler**, **Plus tard** ou **Mes réponses** selon vos besoins.
5. **Exports A3 → Télécharger les 3 A3**. Le ZIP contient les trois PDF A3 paysage. Vous pouvez aussi télécharger chaque fiche séparément. Aucune clôture préalable n’est nécessaire. Relisez les points en attente avant diffusion.

Pour enregistrer votre travail et le reprendre demain, utilisez **Sauvegarder le projet**, puis **Historique → Restaurer le JSON**.

## Déployer sur Streamlit Community Cloud

Extrayez l’édition GitHub. Placez le contenu du ZIP à la racine de la branche main. Vérifiez la présence de app.py, requirements.txt, packages.txt, du dossier core entier et du dossier exemples. Ajoutez .streamlit/config.toml pour le thème. Choisissez app.py et Python 3.12 dans Streamlit. Gardez NEXUS_LOCAL désactivé sur serveur partagé. Ne publiez aucune donnée industrielle confidentielle ni sauvegarde ou clé d’API. Réservez l’application publique aux documents dont la diffusion est autorisée.

## Import et limites

| Famille | Lecture |
|---|---|
| Excel | XLSX, XLSM, XLTX, XLTM, XLS et XLT. XLSB via Calamine. Les macros et liens externes ne sont pas exécutés. Les formules sans résultat en cache sont signalées. |
| OpenDocument | ODS, ODT, ODP, variantes modèles et XML plat FODS, FODT, FODP. Vérifier styles, objets et cellules fusionnées. |
| Tableaux et texte | CSV, TSV, TAB, PSV, TXT, LOG, MD, JSON, JSONL, NDJSON, XML simple, HTML, RTF simple. Vérifier séparateurs, champs imbriqués et unités. |
| Documents Office | DOCX et PPTX avec tableaux et images accessibles. Les anciens DOC et PPT exigent respectivement antiword et catppt pour le texte. Les convertir en DOCX, PPTX ou PDF sur Windows si les utilitaires manquent. |
| PDF et images | PDF texte et tableaux, scans, PNG, JPG, BMP, WebP, GIF, TIFF. SVG et EMF avec texte extractible. Contrôler systématiquement les chiffres et virgules reconnus par OCR. |
| ZIP | Sélection multiple de fichiers internes compatibles. Aucun ZIP imbriqué. |

Le premier fichier définit la référence. Un complément illisible est signalé. Une référence illisible exige une correction. Limites par dépôt de 25 documents, 40 Mo chacun, 100 Mo cumulés et 300 000 cellules. Les archives chiffrées et les fichiers endommagés nécessitent une copie lisible. Les PDF sont limités à 100 pages et au plus dix pages scannées, les images multipages à dix vues. La détection automatique peut manquer une image intégrée. Essayez OCR étendu ou la langue Tesseract appropriée. Tesseract et ses langues s’installent séparément sur Windows.


## Version Expert Light
Le moteur local adapte les questions au procédé Bulbing et aux hypothèses de fixation, pression, usure et jeu. Pour les autres procédés, le mode local reste une aide à règles, non un modèle génératif. Pour une investigation générative, sélectionner OpenAI ou Ollama dans Paramètres, renseigner le modèle et autoriser chaque transmission dans le dialogue. Ne transmettre que des données autorisées. Ollama local n'est pas accessible depuis Streamlit Cloud sauf infrastructure adaptée. Les PDF ajoutent une comparaison graphique initial/cible et une chaîne 5 Pourquoi fléchée. Les résultats et preuves absents restent non documentés. Les modèles PDF originaux sont conservés.
