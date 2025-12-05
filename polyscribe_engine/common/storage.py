import json
import os
from typing import List, Dict

class LocalCheckpoint:
    def __init__(self, job_id: str):
        self.filepath = f"data_output/{job_id}_checkpoint.json"
        
    def load(self) -> Dict:
        if os.path.exists(self.filepath):
            with open(self.filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"completed_chunks": [], "context_memory": "Start of book.", "glossary": ""}

    def save(self, completed_chunks: List[str], context_memory: str, glossary: str):
        data = {
            "completed_chunks": completed_chunks,
            "context_memory": context_memory,
            "glossary": glossary
        }
        os.makedirs("data_output", exist_ok=True)
        with open(self.filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)