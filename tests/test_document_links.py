import os
import tempfile
import unittest
from unittest.mock import patch

from document_links import DEFAULT_LIBRARY_DIR, line_range, linkify_citations


class FakePage:
    def extract_text(self):
        return "Titre de page\nLa règle s'applique aux revenus inférieurs à 40 000 MAD.\n"


class FakeReader:
    pages = [FakePage()]


class DocumentLinkTests(unittest.TestCase):
    def test_default_library_path_is_absolute(self):
        self.assertTrue(os.path.isabs(DEFAULT_LIBRARY_DIR))

    def test_maps_passage_to_extracted_page_lines(self):
        page_text = (
            "Titre de page\n"
            "La règle s'applique aux revenus inférieurs\n"
            "à 40 000 MAD.\n"
        )

        self.assertEqual(
            line_range(
                page_text,
                "La règle s'applique aux revenus inférieurs à 40 000 MAD.",
            ),
            (2, 3),
        )

    def test_links_citation_to_pdf_page_and_shows_line_range(self):
        with tempfile.TemporaryDirectory() as library:
            pdf_path = os.path.join(library, "tax.pdf")
            with open(pdf_path, "wb") as pdf:
                pdf.write(b"test")
            hits = [
                (
                    "La règle s'applique aux revenus inférieurs à 40 000 MAD.",
                    "tax.pdf",
                    "1",
                    0.1,
                )
            ]
            with patch("document_links.PdfReader", return_value=FakeReader()):
                linked = linkify_citations("(tax.pdf, p. 1)", hits, library)

        self.assertIn("[tax.pdf, p. 1, ligne 2]", linked)
        self.assertIn("#page=1", linked)
        self.assertIn("/gradio_api/file=", linked)

    def test_leaves_uncited_or_unretrieved_documents_unlinked(self):
        answer = "(other.pdf, p. 1)"
        hits = [("Text.", "tax.pdf", "1", 0.1)]

        self.assertEqual(linkify_citations(answer, hits), answer)


if __name__ == "__main__":
    unittest.main()
