# Assistant fiscal AgentIA

Recherchez et analysez des documents fiscaux avec des références aux fichiers et aux pages.
La recherche documentaire s'appuie sur les passages indexés. Le mode conversation IA nécessite
une clé de fournisseur; les modes à gabarits intégrés fonctionnent sans clé API.

## Lancer l'application

```bash
pip install -r requirements.txt
python ingest.py
python app2.py
```

Le dossier `.venv/` est ignoré pour éviter d'inclure un environnement volumineux dans le
workspace. Si tu as besoin d'un environnement virtuel séparé, place-le hors du dossier du
projet.

Ouvrez `http://localhost:7860`. Relancez `python ingest.py` après avoir ajouté ou remplacé des
PDF dans `fisca/`. Vous pouvez aussi ajouter des fichiers PDF depuis l'interface.
L'application et sa tâche VS Code lancent `app2.py`; les fichiers `.env`, les conversations,
la base vectorielle et la bibliothèque PDF sont résolus depuis le dossier du projet.

Dans VS Code, la tâche **Start AgentIA locally** lance l'application à l'ouverture du workspace
et évite de démarrer une seconde copie si le port 7860 répond déjà. Autorisez les tâches
automatiques de dossier dans VS Code si demandé. Dans un Codespace, ouvrez le port 7860 dans
l'onglet **Ports** pour obtenir son URL transférée. L'application n'est disponible que lorsque
le workspace est actif; un Codespace peut s'arrêter automatiquement.

Il n'y a pas de délai maximal de démarrage configuré pour l'application locale. Le délai
d'inactivité d'un Codespace se règle dans **GitHub Settings > Codespaces** (jusqu'à 4 heures),
mais un Codespace ne peut pas rester actif plus de 12 heures d'affilée. En local, l'application
continue de fonctionner tant que l'ordinateur et le processus restent allumés.

## Utiliser l'interface

- Posez des questions et faites des suivis dans une discussion; vous pourrez la reprendre plus tard.
- Choisissez les points essentiels, une explication détaillée, une analyse de situation ou les extraits seuls.
- Laissez l'application retenir le PDF le plus pertinent; le fichier analysé est affiché avec la réponse.
- Comparez des passages de deux PDF à partir d'une question ou d'un sujet.
- Ajoutez ou supprimez des PDF et leurs passages indexés; la suppression demande confirmation.
- Créez un brouillon modifiable avec citations, puis exportez-le ou exportez la discussion en Markdown.

## Réponses fondées sur les documents

La recherche combine la similarité sémantique locale et la recherche textuelle exacte. Elle
retient un seul PDF, celui dont les passages correspondent le mieux à la question, puis affiche
son nom dans la réponse. Si aucun passage n'est suffisamment pertinent, l'assistant le signale
au lieu de présenter un résultat faible. Les citations sont cliquables et ouvrent le PDF à la
page concernée; elles indiquent aussi les lignes du texte extrait pour retrouver le passage.
Ces lignes sont calculées à partir du texte extrait, car les PDF n'ont pas de numérotation de
lignes universelle.

Les modes intégrés utilisent les gabarits de `analysis.py` et uniquement les passages retrouvés
dans les documents. « Points essentiels » résume les éléments principaux; « Tout expliquer »
organise les règles, définitions, taux, dates, références, conditions et exceptions; « Analyser
ma situation » rapproche les faits décrits des conditions citées; « Extraits uniquement » affiche
les passages sans explication. Le mode conversation IA nécessite une clé Gemini ou Anthropic.

Pour activer l'IA, ajoutez `GEMINI_API_KEY` ou `ANTHROPIC_API_KEY` à un fichier `.env` à la
racine du projet. Si les deux clés sont définies, Gemini est utilisé en priorité. Ne partagez
pas ce fichier et ne placez jamais de clé dans le code ou dans un commit.

L'analyse d'une situation ne décide pas de l'éligibilité et ne remplace pas un avis professionnel.
L'application ne vérifie pas si une disposition est à jour : vérifiez les citations et la
disposition complète en vigueur avant de vous y fier. Le modèle d'embeddings multilingue est
téléchargé au premier lancement s'il n'est pas déjà disponible.

Les citations des comparaisons et brouillons renvoient également aux passages indexés.
L'historique est enregistré localement dans `db/conversations.sqlite3`.

L'assistant en ligne de commande est disponible avec `python agent.py`.
