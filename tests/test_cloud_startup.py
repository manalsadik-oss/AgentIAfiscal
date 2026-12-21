import unittest
import os
from unittest.mock import patch

import chromadb

import app2


class CloudStartupTests(unittest.TestCase):
    def test_codespaces_launch_requests_public_gradio_share(self):
        with (
            patch.dict(os.environ, {"CODESPACES": "true"}, clear=False),
            patch("app2.ensure_document_index"),
            patch("app2.warmup_embedding_model"),
            patch("app2.main") as main,
        ):
            app2.run()

        main.return_value.launch.assert_called_once()
        self.assertTrue(
            main.return_value.launch.call_args.kwargs["share"]
        )

    def test_warmup_runs_embedding_initialization_in_a_daemon_thread(self):
        with patch("app2.threading.Thread") as thread_type:
            thread = warmup_thread = app2.warmup_embedding_model()

        thread_type.assert_called_once()
        kwargs = thread_type.call_args.kwargs
        self.assertEqual(kwargs["name"], "agentia-embedding-warmup")
        self.assertTrue(kwargs["daemon"])
        self.assertIs(thread, warmup_thread)
        thread_type.return_value.start.assert_called_once()

    def test_builds_missing_index_without_loading_embedding_model_first(self):
        with (
            patch("app2.chromadb.PersistentClient") as persistent_client,
            patch("app2.subprocess.run") as run,
            patch.object(
                app2.embedding_functions,
                "SentenceTransformerEmbeddingFunction",
            ) as model,
        ):
            persistent_client.return_value.get_collection.side_effect = (
                chromadb.errors.NotFoundError("missing collection")
            )
            app2.ensure_document_index()

        run.assert_called_once()
        model.assert_not_called()

    def test_skips_indexing_when_documents_are_already_indexed(self):
        with (
            patch("app2.chromadb.PersistentClient") as persistent_client,
            patch("app2.subprocess.run") as run,
        ):
            persistent_client.return_value.get_collection.return_value.count.return_value = 1
            app2.ensure_document_index()

        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
