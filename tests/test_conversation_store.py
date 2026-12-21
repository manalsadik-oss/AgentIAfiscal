import os
import tempfile
import unittest
from pathlib import Path

from conversation_store import (
    DEFAULT_PATH,
    list_conversations,
    load_conversation,
    save_conversation,
)


class ConversationStoreTests(unittest.TestCase):
    def test_default_storage_path_is_absolute(self):
        self.assertTrue(os.path.isabs(DEFAULT_PATH))

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = str(Path(self.temp_dir.name) / "conversations.sqlite3")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_saves_and_resumes_a_discussion(self):
        history = [
            {"role": "user", "content": "Explain the exemption"},
            {"role": "assistant", "content": "The cited rule says ... (cgi.pdf, p. 12)"},
        ]

        conversation_id = save_conversation(history, path=self.database_path)

        self.assertEqual(load_conversation(conversation_id, self.database_path), history)
        self.assertEqual(list_conversations(self.database_path)[0][0], conversation_id)

    def test_updates_existing_discussion_without_duplicating_it(self):
        conversation_id = save_conversation(
            [{"role": "user", "content": "First question"}],
            path=self.database_path,
        )
        updated_history = [
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "Answer"},
            {"role": "user", "content": "And the deadline?"},
            {"role": "assistant", "content": "It is listed on page 9."},
        ]

        save_conversation(updated_history, conversation_id, self.database_path)

        self.assertEqual(load_conversation(conversation_id, self.database_path), updated_history)
        self.assertEqual(len(list_conversations(self.database_path)), 1)

    def test_missing_discussion_is_reported(self):
        with self.assertRaises(KeyError):
            load_conversation("unknown", self.database_path)


if __name__ == "__main__":
    unittest.main()
