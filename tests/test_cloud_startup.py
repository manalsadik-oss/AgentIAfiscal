import unittest
from unittest.mock import patch

import chromadb

import app2


class CloudStartupTests(unittest.TestCase):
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
