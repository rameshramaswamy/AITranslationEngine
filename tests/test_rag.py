
import unittest
import uuid
from polyscribe_persistence.vector.store import VectorMemory
from polyscribe_persistence.rag.glossary_manager import GlossaryManager

class TestRAGSystem(unittest.TestCase):
    
    def setUp(self):
        self.job_id = str(uuid.uuid4())
        self.vector_store = VectorMemory()
        
    def test_vector_storage_and_retrieval(self):
        print(f"\n[TEST] Testing Vector DB for Job: {self.job_id}")
        
        # 1. Store specific terms
        terms = ["Artemis Fowl", "The Lower Elements", "Commander Root"]
        self.vector_store.add_glossary_terms(self.job_id, terms)
        
        # 2. Search using a sentence that mentions the concepts conceptually or directly
        query = "The fairy commander was angry at the human boy."
        
        # Should retrieve "Commander Root" and maybe "Artemis Fowl"
        result = self.vector_store.search_context(self.job_id, query)
        
        print(f"Query: '{query}'")
        print(f"Retrieved Context: '{result}'")
        
        self.assertIn("Commander Root", result)

    def test_isolation(self):
        """Ensure Job A cannot see Job B's terms"""
        job_b = str(uuid.uuid4())
        self.vector_store.add_glossary_terms(job_b, ["Secret Project X"])
        
        # Search in Job A context
        result = self.vector_store.search_context(self.job_id, "Secret Project")
        self.assertNotIn("Secret Project X", result)
        print("[TEST] Multi-tenancy isolation confirmed.")

if __name__ == '__main__':
    unittest.main()