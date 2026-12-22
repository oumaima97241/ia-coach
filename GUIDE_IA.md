# Configuration du coach

## Règles locales

Aucune clé requise. Le moteur cherche des informations manquantes par étape, détecte certains conflits avec la cible, reformule des réponses brèves et applique des questions métier. Il ne sait pas valider le raisonnement physique, authentifier une pièce justificative ni comprendre toutes les paraphrases. La fiche C utilise les déclarations du participant et les corrections humaines. Une réponse du modèle ne devient pas une preuve.

## Ollama

Installer Ollama sur le même ordinateur, disposer d’un modèle conversationnel local et démarrer le service. Dans Paramètres, sélectionner Ollama et saisir le nom exact du modèle installé. Le programme adresse une requête au service local sur 127.0.0.1, port 11434, chemin /api/chat. Choisir un modèle réellement local si les données doivent rester sur le poste.

## OpenAI

Utiliser uniquement des exemples fictifs ou des données dont le transfert est autorisé. Sélectionner OpenAI dans Paramètres. Entrer le nom d’un modèle compatible Chat Completions accessible au compte et une clé API de session. Un abonnement ChatGPT ne configure pas une clé dans l’application. Les appels peuvent être facturés. Les variables système OPENAI_MODEL et OPENAI_API_KEY sont également lues au lancement. Le fichier .env.example est un aide-mémoire, sans chargement automatique.

## Autoriser une question

Dans IA coach, vérifier le JSON proposé. Il contient le cadrage, le phénomène prioritaire, l’étape, les informations manquantes, la question locale et au plus 22 échanges. Masquer les noms, références ou détails sensibles avant saisie. Le bouton d’autorisation déclenche un seul appel et propose une question. Une nouvelle demande requiert un nouveau clic. Le modèle ne reçoit pas le classeur original ni la synthèse B. Les mots du participant peuvent eux-mêmes contenir des informations confidentielles.

En cas d’échec ou de réponse hors format, l’application conserve la question locale. Le délai réseau configuré est de 45 secondes. Les réponses sont des pistes d’entretien. Ne jamais agir sur un équipement, un paramètre ou une protection en se fondant uniquement sur une suggestion du coach.

## Deuxième lecture des cellules

L’assistance documentaire est facultative et indépendante du coach. Dans Diagnostic de lecture, choisir une feuille, puis entre 2 et 64 cellules. Sélectionner à la fois les intitulés et leurs valeurs. Le filtre écarte des lignes comportant certains marqueurs personnels ou historiques et les valeurs issues de formules. Il ne garantit aucune anonymisation. Vérifier le JSON avant d’autoriser la demande.

Le modèle propose des adresses pour cinq champs au maximum. L’application reprend les valeurs du document aux adresses sélectionnées. Elle ignore toute adresse étrangère à la sélection et toute valeur numérique inventée par le modèle. Une adresse admissible peut être mal interprétée. Contrôler les propositions avant de les reprendre. En cas d’indisponibilité, poursuivre avec le dossier local. Le modèle ne reçoit pas les images du document. Les deux connecteurs ont été testés avec des réponses simulées.
