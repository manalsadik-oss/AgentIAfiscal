import unittest

from analysis import analyze_documents, analyze_situation


class AnalysisTests(unittest.TestCase):
    def test_plain_language_answer_starts_with_direct_cited_facts(self):
        report = analyze_documents(
            "Quel est le taux normal de l'impôt sur les sociétés ?",
            [
                (
                    "L'article 19 prévoit un taux normal de 30% pour les sociétés.",
                    "cgi.pdf",
                    "213",
                    0.1,
                ),
            ],
            language="fr",
        )

        self.assertIn("répondent directement", report)
        self.assertIn("30%", report)
        self.assertIn("article 19", report.lower())
        self.assertIn("(cgi.pdf, p. 213)", report)

    def test_detailled_answer_keeps_all_relevant_source_excerpts(self):
        hits = [
            (
                f"Le passage fiscal numéro {index} contient une condition applicable.",
                "cgi.pdf",
                str(index),
                0.1,
            )
            for index in range(1, 9)
        ]

        report = analyze_documents("Explique les conditions.", hits, language="fr")

        self.assertIn("### Explication simple", report)
        self.assertIn("### Ce que disent les documents", report)
        self.assertGreaterEqual(report.count("(cgi.pdf, p."), 8)

    def test_analysis_quotes_evidence_and_detects_key_details(self):
        hits = [
            (
                "Le taux applicable est de 20 %. La règle est prévue à l'article 42. "
                "Elle s'applique à compter du 1 janvier 2024, sauf exception.",
                "cgi.pdf",
                "17",
                0.1,
            ),
        ]

        report = analyze_documents("Quel est le taux ?", hits, ["taux"])

        self.assertIn("20 %", report)
        self.assertIn("2024", report)
        self.assertIn("article 42", report)
        self.assertIn("sauf exception", report)
        self.assertIn("(cgi.pdf, p. 17)", report)

    def test_empty_search_does_not_invent_an_answer(self):
        report = analyze_documents("Quel est le taux ?", [])
        self.assertIn("Aucun passage correspondant trouvé", report)
        self.assertNotIn("%", report)

    def test_duplicate_facts_are_reported_once(self):
        passage = "Le taux applicable est de 20 %."
        hits = [
            (passage, "cgi.pdf", "17", 0.1),
            (passage, "cgi.pdf", "17", 0.2),
        ]

        report = analyze_documents("tax rate", hits)

        details = report.split("### Rates, amounts, and periods\n", 1)[1]
        self.assertEqual(details.count("Le taux applicable est de 20 %."), 1)

    def test_french_question_gets_french_analysis_labels(self):
        report = analyze_documents(
            "Quel est le taux ?", [("Le taux est de 20 %.", "cgi.pdf", "17", 0.1)]
        )
        self.assertIn("## Ce que j'ai trouvé", report)
        self.assertIn("### Taux, montants et périodes", report)

    def test_ui_can_force_french_for_an_english_query(self):
        report = analyze_documents(
            "What is the tax rate?",
            [("The tax rate is 20%.", "cgi.pdf", "17", 0.1)],
            concise=True,
            language="fr",
        )

        self.assertIn("## En bref", report)
        self.assertIn("J'ai trouvé", report)
        self.assertNotIn("Key points", report)

    def test_explanation_highlights_only_details_found_in_source_text(self):
        hits = [
            (
                "The exemption applies subject to the stated conditions. "
                "A rate of 20% is mentioned in another rule.",
                "cgi.pdf",
                "12",
                0.1,
            )
        ]
        report = analyze_documents("Explain this exemption", hits)
        self.assertIn("Plain-language explanation", report)
        self.assertIn("contains conditions or qualifications", report)
        self.assertIn("The passages contain a rate, amount, or time period", report)
        self.assertIn("(cgi.pdf, p. 12)", report)

    def test_integrated_explanation_uses_cited_document_evidence(self):
        hits = [
            (
                "Le taux est de 20 % à condition que l'activité respecte l'article 42.",
                "cgi.pdf",
                "17",
                0.1,
            )
        ]

        report = analyze_documents(
            "Explique le taux et ses conditions.",
            hits,
            explain=True,
            language="fr",
        )

        self.assertIn("### Explication simple", report)
        self.assertIn("Les passages contiennent un taux", report)
        self.assertIn("conditions ou réserves", report)
        self.assertIn("(cgi.pdf, p. 17)", report)

    def test_evidence_only_mode_omits_explanation(self):
        report = analyze_documents(
            "tax rate", [("The tax rate is 20%.", "cgi.pdf", "17", 0.1)],
            explain=False,
        )
        self.assertNotIn("Plain-language explanation", report)
        self.assertIn("What the documents say", report)

    def test_key_points_mode_keeps_the_answer_short(self):
        hits = [
            (
                "The exemption applies only if the total revenue is below 40,000 MAD.",
                "cgi.pdf",
                "12",
                0.1,
            ),
            ("Article 42 covers the filing deadline.", "cgi.pdf", "13", 0.2),
            ("The rate is 20%.", "fisc.pdf", "8", 0.3),
            ("A fourth unrelated passage.", "fisc.pdf", "9", 0.4),
        ]

        report = analyze_documents("tax exemption", hits, concise=True)

        self.assertIn("## Key points", report)
        self.assertIn("Important conditions", report)
        self.assertNotIn("### Limits", report)
        self.assertNotIn("### Rates, amounts, and periods", report)
        self.assertLess(len(report), 1200)

    def test_situation_analysis_maps_user_facts_to_source_conditions(self):
        situation = "I earned 50,000 MAD in 2024. Does the exemption apply?"
        hits = [
            (
                "The exemption applies only if the total revenue is below 40,000 MAD.",
                "cgi.pdf",
                "12",
                0.1,
            )
        ]

        report = analyze_situation(situation, hits)

        self.assertIn("50,000 MAD", report)
        self.assertIn("2024", report)
        self.assertIn("40,000 MAD", report)
        self.assertIn("only if", report)
        self.assertIn("(cgi.pdf, p. 12)", report)
        self.assertIn("not enough on their own to confirm", report)

    def test_integrated_situation_analysis_uses_french_source_facts(self):
        situation = "J'ai gagné 50 000 MAD en 2024. L'exonération s'applique-t-elle ?"
        hits = [
            (
                "L'exonération s'applique si le revenu reste inférieur à 40 000 MAD.",
                "cgi.pdf",
                "12",
                0.1,
            )
        ]

        report = analyze_situation(situation, hits, language="fr")

        self.assertIn("50 000 MAD", report)
        self.assertIn("2024", report)
        self.assertIn("40 000 MAD", report)
        self.assertIn("(cgi.pdf, p. 12)", report)
        self.assertIn("ne suffisent pas", report)


if __name__ == "__main__":
    unittest.main()
