import unittest
from types import SimpleNamespace
from unittest.mock import patch

import app2


class UploadTests(unittest.TestCase):
    def test_one_bad_upload_does_not_discard_successful_uploads(self):
        files = [
            SimpleNamespace(name="/tmp/good.pdf"),
            SimpleNamespace(name="/tmp/bad.pdf"),
        ]
        with (
            patch(
                "app2.ingest_pdf",
                side_effect=[("good.pdf", 2), ValueError("Invalid PDF")],
            ),
            patch("app2.source_names", return_value=["good.pdf"]),
            patch("app2.document_library", return_value="<div>library</div>"),
            self.assertLogs(level="ERROR"),
        ):
            status, library, update, remove_update, compare_a, compare_b = app2.upload_pdf(
                files,
                ["good.pdf", "stale.pdf"],
                "good.pdf",
                "stale.pdf",
            )

        self.assertIn("1 document ajouté · 2 passages indexés", status)
        self.assertIn("bad.pdf", status)
        self.assertIn("Invalid PDF", status)
        self.assertEqual(library, "<div>library</div>")
        self.assertEqual(update["value"], ["good.pdf"])
        self.assertEqual(remove_update["value"], None)
        self.assertEqual(compare_a["value"], "good.pdf")
        self.assertEqual(compare_b["value"], None)

    def test_removal_confirmation_keeps_all_library_selectors_synchronized(self):
        with (
            patch("app2.get_embedding_and_collection") as get_collection,
            patch("app2.source_names", return_value=["remove.pdf", "keep.pdf"]),
            patch("app2.document_library", return_value="<div>library</div>"),
        ):
            result = app2.remove_pdf(
                "remove.pdf",
                False,
                ["remove.pdf", "keep.pdf"],
                "remove.pdf",
                "keep.pdf",
            )

        self.assertIn("Confirmez la suppression", result[0])
        self.assertEqual(result[2]["value"], "remove.pdf")
        self.assertEqual(result[3]["value"], ["remove.pdf", "keep.pdf"])
        self.assertEqual(result[5]["value"], "remove.pdf")
        self.assertEqual(result[6]["value"], "keep.pdf")
        get_collection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
