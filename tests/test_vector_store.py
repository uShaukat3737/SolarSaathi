from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from genai.kb import KNOWLEDGE_BASE
from genai.vector_store import VectorKnowledgeBase


class VectorStoreTest(unittest.TestCase):
    def test_persists_passages_and_retrieves_case_relevant_sources(self):
        with TemporaryDirectory() as directory:
            store = VectorKnowledgeBase(Path(directory) / "knowledge.sqlite3")
            results = store.search("visible damaged glass electrical hazard qualified technician", limit=3)

            self.assertTrue((Path(directory) / "knowledge.sqlite3").is_file())
            self.assertEqual(len(results), 3)
            self.assertEqual(results[0].id, "damaged-glass")
            self.assertTrue(all(item.id in {passage.id for passage in KNOWLEDGE_BASE} for item in results))

