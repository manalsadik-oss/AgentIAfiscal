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

## Déployer sur Streamlit Community Cloud

L'interface Streamlit est dans `streamlit_app.py`; l'interface Gradio `app.py` reste disponible.

1. Poussez ce dépôt sur GitHub.
2. Sur [Streamlit Community Cloud](https://share.streamlit.io/), choisissez **Create app**,
   sélectionnez ce dépôt et indiquez `streamlit_app.py` comme fichier principal.
3. Dans les paramètres avancés de l'application, ajoutez les secrets, par exemple :

   ```toml
   GEMINI_API_KEY = "votre-clé"
   GEMINI_MODEL = "gemini-3.5-flash"
   ```

4. Déployez l'application; Community Cloud installe les paquets de `requirements.txt`.

N'ajoutez jamais les secrets à GitHub. Une application liée à un dépôt public est publique par
défaut : réglez **App settings > Sharing** sur privé avant d'y importer des documents sensibles.
Les PDF importés et l'index sont partagés entre les visiteurs autorisés de la même application.
Les conversations Streamlit sont isolées par session de navigateur; elles ne sont pas garanties
de survivre à sa fermeture ou au redémarrage du service. L'index et les PDF du dépôt sont recréés
au démarrage si nécessaire.

Community Cloud peut mettre en veille une application inactive : elle se réveille lors d'une
visite, mais cela ne garantit pas une disponibilité continue 24/7.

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
