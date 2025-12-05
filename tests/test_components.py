import unittest
from polyscribe_engine.document.chunker import DocumentChunker
from polyscribe_engine.agents.structures import TranslationOutput

class TestPolyScribeCore(unittest.TestCase):

    def test_chunking_logic(self):
        """Test if the splitter respects size limits."""
        text = "Word " * 1000 # Create long text
        chunker = DocumentChunker(chunk_size=100, overlap=10)
        chunks = chunker.split_text(text)
        
        self.assertTrue(len(chunks) > 1)
        self.assertTrue(len(chunks[0].page_content) <= 100)
        print(f"\n[TEST] Chunking passed. Split into {len(chunks)} parts.")

    def test_output_structure_validation(self):
        """Test if the Pydantic model catches bad data."""
        # Valid case
        valid_data = {
            "final_text": "Hola Mundo", 
            "quality_score": 95, 
            "critical_errors": []
        }
        model = TranslationOutput(**valid_data)
        self.assertEqual(model.quality_score, 95)

        # Invalid case (missing required field)
        with self.assertRaises(ValueError):
            TranslationOutput(quality_score=90) # Missing final_text
            
        print("[TEST] Pydantic validation passed.")

if __name__ == '__main__':
    unittest.main()