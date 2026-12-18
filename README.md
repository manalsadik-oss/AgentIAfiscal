---
title: AgentIA Fiscal
emoji: "⚖️"
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: "6.33.1"
python_version: "3.12.12"
app_file: app.py
startup_duration_timeout: "1h"
pinned: false
---

# Assistant fiscal AgentIA

Recherchez et analysez des documents fiscaux avec des références aux fichiers et aux pages.
La recherche documentaire s'appuie sur les passages indexés. Le mode conversation IA nécessite
une clé de fournisseur; les modes à gabarits intégrés fonctionnent sans clé API.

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

Dans VS Code, la tâche **Start AgentIA locally** lance l'application à l'ouverture du workspace
et évite de démarrer une seconde copie si le port 7860 répond déjà. Autorisez les tâches
automatiques de dossier dans VS Code si demandé. Dans un Codespace, ouvrez le port 7860 dans
l'onglet **Ports** pour obtenir son URL transférée. L'application n'est disponible que lorsque
le workspace est actif; un Codespace peut s'arrêter automatiquement.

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

L'analyse d'une situation ne décide pas de l'éligibilité et ne remplace pas un avis professionnel.
L'application ne vérifie pas si une disposition est à jour : vérifiez les citations et la
disposition complète en vigueur avant de vous y fier. Le modèle d'embeddings multilingue est
téléchargé au premier lancement s'il n'est pas déjà disponible.

Les citations des comparaisons et brouillons renvoient également aux passages indexés.
L'historique est enregistré localement dans `db/conversations.sqlite3`.

L'assistant en ligne de commande est disponible avec `python agent.py`.

## Hébergement recommandé sans frais : Hugging Face ZeroGPU

Ce dépôt est configuré pour lancer l'application Gradio sur Hugging Face Spaces. Les comptes
personnels gratuits peuvent héberger jusqu'à deux Spaces ZeroGPU s'ils sont vérifiés et ont
plus de 30 jours. Lors de la création, choisissez **Gradio** et le matériel **ZeroGPU** — pas
**CPU Basic**, qui peut demander un abonnement Pro. L'application utilise les calculs CPU et ne
consomme pas le quota GPU ZeroGPU.

1. Créez un Space depuis [Hugging Face Spaces](https://huggingface.co/new-space) avec ces options.
2. Poussez les fichiers de ce dépôt vers le dépôt Git du Space.
3. Dans **Settings > Variables and secrets**, configurez `GEMINI_API_KEY` si vous souhaitez le
   mode conversation IA.
4. Partagez l'URL `*.hf.space` du Space avec votre professeure.

Le Space peut être mis en veille après une période d'inactivité puis redémarre quand on le visite;
le premier démarrage peut être long car le modèle et l'index des PDF sont préparés. Le stockage
gratuit n'est pas persistant : les discussions et PDF ajoutés depuis l'interface peuvent être
perdus après un redémarrage. Pour une disponibilité permanente sans mise en veille, il faut un
hébergement payant.

## Hébergement gratuit avec réveil à la demande

Le fichier `render.yaml` permet de créer un service Render gratuit depuis ce dépôt :

1. Connectez-vous à Render et ouvrez [New Blueprint](https://dashboard.render.com/blueprint/new).
2. Connectez le dépôt GitHub `manalsadik-oss/AgentIAfiscal` et déployez le Blueprint.
3. Saisissez `GEMINI_API_KEY` dans Render lorsque demandé. Ne mettez jamais la clé dans le dépôt.
4. Render fournit une URL publique `*.onrender.com`; le service démarre automatiquement lors
   d'une visite et les mises à jour du dépôt sont déployées automatiquement.

Limites importantes du plan gratuit : le service s'endort après 15 minutes sans visite et le
réveil peut prendre environ une minute. Son système de fichiers est temporaire, donc les
conversations, PDF importés et index créés sur le serveur peuvent disparaître au redémarrage.
Le plan gratuit fournit 512 Mo de mémoire; le modèle multilingue actuel peut dépasser cette
limite et empêcher le service de démarrer. Cette option ne garantit donc pas que toutes les
fonctions tourneront sur le plan gratuit.
