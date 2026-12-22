# Vérification de Flow 5.2

Les 62 tests automatisés ont réussi avec Python 3.12 sous Linux. Les essais comprennent les contrôles des versions précédentes, la navigation entre sept étapes, les réponses courtes, la correction, le report, les liens de causalité, la séparation des sessions et l’export des trois PDF avant clôture.

Deux classeurs industriels ont été parcourus séparément dans Streamlit AppTest jusqu’à la préparation du dossier complet. Le test de reprise d’un PDF C avec 43 réponses a vérifié les modes 5M et 6M, la correction et la production du PDF. Les fichiers industriels utilisés pour ces essais restent hors de la distribution.

Les tests d’interface ont utilisé le moteur Streamlit AppTest et le mode de secours pour les tableaux faute de PyArrow natif sur la machine de test. L’algorithme Python de bidi a été utilisé. L’affichage dans un navigateur graphique, le lanceur sur un poste Windows réel, RapidOCR natif, les formats binaires XLSB, DOC et PPT, les API externes et le déploiement Streamlit Cloud restent à vérifier sur les environnements concernés. Les contrôles de l’édition Windows comprennent l’intégrité des 72 paquets et la résolution hors ligne de leurs dépendances. Les résultats du dossier validation concernent les anciennes versions.

## Reproduire les essais depuis un environnement avec les dépendances du projet

```powershell
python -m unittest discover -s tests -v
python verifier_interface.py
python -m tests.verifier_coach "C:\chemin\Nexus_C.pdf"
```

Le dernier essai demande un PDF C NEXUS 5 avec journal. L’essai de reconnaissance optique par Tesseract est conditionné à la présence du moteur et d’une police Linux.
