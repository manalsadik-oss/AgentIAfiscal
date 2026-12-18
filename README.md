---
title: AgentIA
emoji: "\u2696\uFE0F"
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: "6.33.1"
app_file: app.py
pinned: false
---

# Assistant fiscal AgentIA

Recherchez et analysez des documents fiscaux avec des références aux fichiers et aux pages.
Les réponses sont construites localement à partir des passages retrouvés dans la base
documentaire, sans API ni modèle de génération externe.

## Lancer l'application

```bash
pip install -r requirements.txt
python ingest.py
python app.py
```

Le dossier `.venv/` est ignoré pour éviter d'inclure un environnement volumineux dans le
workspace. Si tu as besoin d'un environnement virtuel séparé, place-le hors du dossier du
projet.

Ouvrez `http://localhost:7860`. Relancez `python ingest.py` après avoir ajouté ou remplacé des
PDF dans `fisca/`. Vous pouvez aussi ajouter des fichiers PDF depuis l'interface.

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

Les modes de réponse utilisent les gabarits intégrés dans `analysis.py` et uniquement les
passages retrouvés dans la base documentaire. « Points essentiels » résume les éléments
principaux; « Tout expliquer » organise les règles, définitions, taux, dates, références,
conditions et exceptions en une explication sourcée; « Analyser ma situation » rapproche les
faits décrits des conditions citées et signale les informations manquantes; « Extraits
uniquement » affiche les passages sans explication. Aucune clé API ni connexion à un modèle de
génération externe n'est requise.

L'analyse d'une situation ne décide pas de l'éligibilité et ne remplace pas un avis professionnel.
L'application ne vérifie pas si une disposition est à jour : vérifiez les citations et la
disposition complète en vigueur avant de vous y fier. Le modèle d'embeddings multilingue est
téléchargé au premier lancement s'il n'est pas déjà disponible.

Les citations des comparaisons et brouillons renvoient également aux passages indexés.
L'historique est enregistré localement dans `db/conversations.sqlite3`.

L'assistant en ligne de commande est disponible avec `python agent.py`.

## Déployer sur Hugging Face

1. Créez un Hugging Face Space avec le SDK **Gradio**.
2. Poussez ce dépôt dans le Space ou activez la synchronisation GitHub depuis les paramètres du Space.
3. Dans **Settings > Variables and secrets**, ajoutez `GEMINI_API_KEY` avec votre clé Gemini.
4. Redémarrez le Space. L'index documentaire est créé automatiquement au premier démarrage.

Le modèle et la base vectorielle sont recalculés au redémarrage si ils ne sont pas présents sur le
stockage du Space. Les historiques restent locaux au service Hugging Face et peuvent être
conservés tant que le Space existe.
