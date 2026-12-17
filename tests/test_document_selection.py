import unittest

from document_selection import select_best_source


class DocumentSelectionTests(unittest.TestCase):
    def test_keeps_only_the_source_with_the_strongest_matching_evidence(self):
        scored_hits = [
            (0.62, ("Strong match.", "cgi.pdf", "12", 0.1)),
            (0.51, ("Other document match.", "ldf.pdf", "4", 0.2)),
            (0.44, ("Second passage.", "cgi.pdf", "13", 0.15)),
        ]

        selected = select_best_source(scored_hits, max_results=8)

        self.assertEqual({hit[1] for hit in selected}, {"cgi.pdf"})
        self.assertEqual(len(selected), 2)

    def test_returns_no_source_when_all_matches_are_too_weak(self):
        selected = select_best_source(
            [(0.079, ("Weak match.", "cgi.pdf", "12", 0.8))],
            max_results=8,
        )

        self.assertEqual(selected, [])

    def test_respects_the_evidence_limit_for_the_selected_source(self):
        scored_hits = [
            (0.8 - index / 100, (f"Passage {index}.", "cgi.pdf", str(index), 0.1))
            for index in range(5)
        ]

        selected = select_best_source(scored_hits, max_results=2)

        self.assertEqual(len(selected), 2)


if __name__ == "__main__":
    unittest.main()
