import logging
import re
import tempfile
import uuid
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Assistant Fiscal",
    page_icon="⚖️",
    layout="wide",
)

import app2
from conversation_store import list_conversations, load_conversation, save_conversation


GRADIO_FILE_LINK = re.compile(r"\[([^\]]+)\]\(/gradio_api/file=[^)]+\)")


@st.cache_resource(show_spinner="Indexation des documents fiscaux…")
def initialize_document_index():
    app2.ensure_document_index()
    return True


def remove_gradio_file_links(text):
    return GRADIO_FILE_LINK.sub(r"\1", text)


def ai_response_stream(message, history, selected_sources):
    hits = app2.retrieve_all_docs(message, history, selected_sources)
    if not hits:
        yield (
            "Je n'ai trouvé aucun passage correspondant dans vos documents. "
            "Essayez de reformuler la question ou de retirer le filtre de documents."
        )
        return

    prompt = app2.build_ai_prompt(message, history, hits)
    yield from app2.stream_ai(prompt)
    yield app2.sources_footer(hits)


def local_response(message, history, selected_sources, answer_style):
    hits = app2.retrieve(message, history, selected_sources)
    if answer_style == "Analyser ma situation (gabarit intégré)":
        answer = app2.analyze_situation(message, hits, language="fr")
    else:
        answer = app2.analyze_documents(
            message,
            hits,
            app2.search_terms(message),
            explain=answer_style == app2.LOCAL_STYLE,
            concise=answer_style == "Points essentiels",
            language="fr",
        )
    if hits:
        answer = f"**Document analysé :** {hits[0][1]}\n\n{answer}"
        answer = app2.linkify_citations(answer, hits)
    return remove_gradio_file_links(answer)


def conversation_markdown(history):
    lines = ["# Discussion sur les documents fiscaux", ""]
    for role, content in app2.normalize_history(history):
        heading = "Vous" if role == "user" else "Assistant fiscal"
        lines.extend([f"## {heading}", "", content, ""])
    return "\n".join(lines)


def conversation_store_path():
    if "conversation_session_id" not in st.session_state:
        st.session_state.conversation_session_id = uuid.uuid4().hex
    directory = Path(tempfile.gettempdir()) / "agentia-streamlit-sessions"
    directory.mkdir(parents=True, exist_ok=True)
    return str(directory / f"{st.session_state.conversation_session_id}.sqlite3")


def render_sidebar():
    st.sidebar.title("Assistant Fiscal")
    st.sidebar.caption("Analyse sourcée de vos documents")

    sources = app2.source_names()
    st.sidebar.subheader(f"Bibliothèque · {len(sources)} PDF")
    if sources:
        for source in sources:
            st.sidebar.write(f"📄 {source}")
        download_source = st.sidebar.selectbox(
            "Télécharger un PDF",
            options=[""] + sources,
            format_func=lambda item: item or "Choisir un document",
            key="download_source",
        )
        if download_source:
            path = Path("fisca") / download_source
            st.sidebar.download_button(
                "Télécharger le PDF",
                data=path.read_bytes(),
                file_name=download_source,
                mime="application/pdf",
                key="download_pdf",
            )
    else:
        st.sidebar.info("Aucun PDF indexé.")

    with st.sidebar.expander("Ajouter des PDF"):
        uploaded_files = st.file_uploader(
            "Sélectionner des PDF",
            type=["pdf"],
            accept_multiple_files=True,
            key="pdf_upload",
        )
        if st.button("Indexer les PDF sélectionnés", disabled=not uploaded_files):
            indexed = []
            with st.spinner("Extraction et indexation des PDF…"):
                for uploaded_file in uploaded_files:
                    safe_name = Path(uploaded_file.name).name
                    with tempfile.TemporaryDirectory() as temporary_directory:
                        temporary_path = Path(temporary_directory) / safe_name
                        temporary_path.write_bytes(uploaded_file.getvalue())
                        name, chunk_count = app2.ingest_pdf(str(temporary_path))
                    indexed.append(f"{name} · {chunk_count} passages")
            st.success("PDF indexés : " + "; ".join(indexed))
            st.rerun()

    if sources:
        with st.sidebar.expander("Supprimer un PDF"):
            source_to_remove = st.selectbox(
                "PDF",
                options=sources,
                key="remove_source",
            )
            confirmed = st.checkbox(
                "Je confirme la suppression du PDF et de ses passages indexés",
                key="confirm_remove",
            )
            if st.button("Supprimer le PDF", disabled=not confirmed):
                status, _, _, _, _ = app2.remove_pdf(
                    source_to_remove,
                    confirmed=True,
                    selected_sources=st.session_state.get("selected_sources", []),
                )
                if "ont été supprimés" in status:
                    st.success(status)
                    st.rerun()
                else:
                    st.error(status)

    selected_sources = st.sidebar.multiselect(
        "Limiter la recherche à ces documents",
        options=app2.source_names(),
        key="selected_sources",
        help=(
            "Laissez vide pour chercher partout. Le mode IA peut utiliser plusieurs PDF; "
            "les autres modes retiennent le document le plus pertinent."
        ),
    )
    answer_style = st.sidebar.radio(
        "Type de réponse",
        options=[
            app2.AI_STYLE,
            "Points essentiels",
            app2.LOCAL_STYLE,
            "Analyser ma situation (gabarit intégré)",
            "Extraits uniquement",
        ],
        key="answer_style",
    )
    st.sidebar.caption(
        "En mode IA, la question et les passages pertinents sont envoyés au fournisseur "
        "configuré. Vérifiez toujours les textes officiels cités."
    )

    session_store = conversation_store_path()
    conversations = [
        (f"{title} · {updated_at[:10]}", conversation_id)
        for conversation_id, title, updated_at in list_conversations(
            path=session_store
        )
    ]
    if conversations:
        with st.sidebar.expander("Reprendre une discussion"):
            labels = {conversation_id: label for label, conversation_id in conversations}
            selected_id = st.selectbox(
                "Discussions enregistrées",
                options=[""] + list(labels),
                format_func=lambda item: labels.get(item, "Choisir une discussion"),
                key="resume_conversation",
            )
            if st.button("Reprendre", disabled=not selected_id):
                history = load_conversation(selected_id, path=session_store)
                st.session_state.messages = history
                st.session_state.conversation_id = selected_id
                st.rerun()

    if st.sidebar.button("＋ Nouvelle discussion", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_id = None
        st.rerun()

    return selected_sources, answer_style


def main():
    initialize_document_index()
    st.title("Que souhaitez-vous comprendre ?")
    st.caption(
        "Assistant fiscal · réponses sourcées à partir de vos documents "
        "et références aux pages."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = None

    selected_sources, answer_style = render_sidebar()

    for item in st.session_state.messages:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    message = st.chat_input(
        "Posez une question ou décrivez votre situation avec les faits utiles…"
    )
    if message:
        prior_history = list(st.session_state.messages)
        st.session_state.messages.append({"role": "user", "content": message})
        with st.chat_message("user"):
            st.markdown(message)

        with st.chat_message("assistant"):
            if answer_style == app2.AI_STYLE and app2.ai_available():
                try:
                    answer = st.write_stream(
                        ai_response_stream(message, prior_history, selected_sources)
                    )
                except Exception:
                    logging.exception("Erreur du mode IA Streamlit")
                    answer = (
                        "❌ Le service IA n'a pas pu répondre. Vérifiez la clé API, "
                        "le modèle et le quota dans les secrets de l'application."
                    )
                    st.error(answer)
            else:
                effective_style = answer_style
                notice = ""
                if answer_style == app2.AI_STYLE:
                    effective_style = app2.LOCAL_STYLE
                    notice = (
                        "ℹ️ Aucune clé API configurée : réponse en mode local "
                        "(gabarits intégrés).\n\n"
                    )
                try:
                    answer = notice + local_response(
                        message,
                        prior_history,
                        selected_sources,
                        effective_style,
                    )
                    st.markdown(answer)
                except Exception:
                    logging.exception("Erreur de recherche documentaire Streamlit")
                    answer = (
                        "❌ La recherche documentaire a échoué. Vérifiez l'index et "
                        "consultez les journaux de l'application."
                    )
                    st.error(answer)

        st.session_state.messages.append(
            {"role": "assistant", "content": answer or ""}
        )
        st.session_state.conversation_id = save_conversation(
            st.session_state.messages,
            st.session_state.conversation_id,
            path=conversation_store_path(),
        )

    if st.session_state.messages:
        with st.expander("Exporter la discussion"):
            st.download_button(
                "Télécharger la discussion en Markdown",
                data=conversation_markdown(st.session_state.messages),
                file_name="discussion-fiscale.md",
                mime="text/markdown",
            )

    with st.expander("Comparer deux PDF"):
        sources = app2.source_names()
        if len(sources) < 2:
            st.info("Ajoutez au moins deux PDF pour les comparer.")
        else:
            with st.form("compare_documents"):
                source_a = st.selectbox("Premier PDF", options=sources)
                source_b = st.selectbox(
                    "Deuxième PDF",
                    options=sources,
                    index=1 if len(sources) > 1 else 0,
                )
                compare_question = st.text_input(
                    "Que souhaitez-vous comparer ?",
                    placeholder="Par exemple : taux, délais ou exonérations",
                )
                compare_submitted = st.form_submit_button("Comparer")
            if compare_submitted:
                st.session_state.comparison = remove_gradio_file_links(
                    app2.compare_documents(compare_question, source_a, source_b)
                )
            if st.session_state.get("comparison"):
                st.markdown(st.session_state.comparison)

    with st.expander("Créer ou modifier un brouillon sourcé"):
        draft_question = st.text_input(
            "Sujet du brouillon",
            placeholder="Décrivez le point à expliquer",
        )
        if st.button("Créer un brouillon avec sources"):
            st.session_state.draft_text = remove_gradio_file_links(
                app2.create_cited_draft(
                    draft_question,
                    selected_sources=selected_sources,
                )
            )
        draft = st.text_area(
            "Brouillon modifiable",
            key="draft_text",
            height=260,
        )
        if draft.strip():
            st.download_button(
                "Télécharger le brouillon",
                data=draft,
                file_name="brouillon-fiscal.md",
                mime="text/markdown",
            )

    st.caption(
        "L'analyse ne remplace pas un avis professionnel et ne vérifie pas si une "
        "disposition est à jour. Consultez le texte officiel complet."
    )


if __name__ == "__main__":
    main()
