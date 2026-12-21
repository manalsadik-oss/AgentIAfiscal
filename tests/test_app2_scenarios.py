import unittest
from unittest.mock import patch

import app2


class ConversationScenarioTests(unittest.TestCase):
    def test_detailed_local_mode_is_the_default_answer_style(self):
        self.assertEqual(app2.DEFAULT_ANSWER_STYLE, app2.LOCAL_STYLE)

    def run_turn(self, message, history, source_filter, conversation_id):
        events = list(
            app2.respond(
                message,
                history,
                source_filter,
                app2.AI_STYLE,
                conversation_id,
            )
        )
        return events[-1]

    def test_ai_mode_shows_instant_search_feedback_before_generation(self):
        def fake_answer(message, history, selected_sources):
            yield "Une réponse déjà prête."

        with (
            patch("app2.ai_available", return_value=True),
            patch("app2.ai_answer_stream", side_effect=fake_answer),
            patch("app2.save_conversation", return_value="conversation-1"),
            patch("app2.conversation_choices", return_value=[]),
        ):
            events = list(app2.respond(
                "Question test",
                [],
                None,
                app2.AI_STYLE,
                None,
            ))

        self.assertIn("Je recherche", events[0][0][-1]["content"])

    def test_multi_turn_conversation_keeps_context_and_source_filter(self):
        source_filter = ["cgi.pdf"]
        generated = []

        def fake_answer(message, history, selected_sources):
            generated.append((message, history, selected_sources))
            yield f"Réponse à {message}. " * 12

        with (
            patch("app2.ai_available", return_value=True),
            patch("app2.ai_answer_stream", side_effect=fake_answer),
            patch("app2.save_conversation", side_effect=["conversation-1", "conversation-1"]),
            patch("app2.conversation_choices", return_value=[]),
        ):
            first = self.run_turn("Explique le taux cité", [], source_filter, None)
            second = self.run_turn(
                "Et pour les PME ?",
                first[0],
                source_filter,
                first[2],
            )

        self.assertEqual(first[2], "conversation-1")
        self.assertEqual(second[2], "conversation-1")
        self.assertEqual(
            generated[1],
            ("Et pour les PME ?", first[0], source_filter),
        )
        self.assertEqual(second[0][-2]["content"], "Et pour les PME ?")
        self.assertIn("Réponse à Et pour les PME ?", second[0][-1]["content"])

    def test_missing_api_falls_back_to_local_answer(self):
        with (
            patch("app2.ai_available", return_value=False),
            patch("app2.chat", return_value="Réponse locale avec source.") as local_chat,
            patch("app2.save_conversation", return_value="conversation-local"),
            patch("app2.conversation_choices", return_value=[]),
        ):
            result = self.run_turn("Question test", [], ["cgi.pdf"], None)

        local_chat.assert_called_once_with(
            "Question test",
            [],
            ["cgi.pdf"],
            answer_style=app2.LOCAL_STYLE,
        )
        self.assertIn("mode local", result[0][-1]["content"])
        self.assertIn("Réponse locale avec source.", result[0][-1]["content"])

    def test_model_failure_is_shown_and_turn_is_still_saved(self):
        with (
            patch("app2.ai_available", return_value=True),
            patch("app2.ai_answer_stream", side_effect=RuntimeError("provider unavailable")),
            patch("app2.save_conversation", return_value="conversation-error") as save,
            patch("app2.conversation_choices", return_value=[]),
            self.assertLogs(level="ERROR"),
        ):
            result = self.run_turn("Question test", [], None, None)

        self.assertIn("service du modèle IA n'a pas pu répondre", result[0][-1]["content"])
        self.assertEqual(result[2], "conversation-error")
        save.assert_called_once()

    def test_answer_remains_visible_when_conversation_save_fails(self):
        with (
            patch("app2.ai_available", return_value=False),
            patch("app2.chat", return_value="Réponse locale."),
            patch("app2.save_conversation", side_effect=OSError("disk full")),
            patch("app2.conversation_choices", return_value=[]),
            self.assertLogs(level="ERROR"),
        ):
            result = self.run_turn("Question test", [], None, None)

        self.assertIn("Réponse locale.", result[0][-1]["content"])
        self.assertIn("n'a pas pu être enregistrée", result[0][-1]["content"])
        self.assertIsNone(result[2])


if __name__ == "__main__":
    unittest.main()
