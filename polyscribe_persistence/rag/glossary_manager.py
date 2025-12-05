from crewai import Agent, Task, Crew, Process
from polyscribe_persistence.vector.store import VectorMemory
from polyscribe_persistence.config.settings import settings

class GlossaryManager:
    def __init__(self):
        self.vector_store = VectorMemory()

    def extract_and_store(self, job_id: str, full_text_summary: str):
        """
        1. Uses a cheap LLM to extract proper nouns/terms.
        2. Clean the list.
        3. Stores in Vector DB.
        """
        # 1. Define the Extractor Agent
        extractor = Agent(
            role='Terminologist',
            goal='Extract a list of proper nouns, technical terms, and unique entities.',
            backstory="You are building a consistency database for a novel.",
            verbose=True,
            llm="gpt-4o-mini", # Use cheaper model
            allow_delegation=False
        )

        task = Task(
            description=f"""
            Analyze the text below. Extract a list of:
            1. Character Names (e.g., "Harry Potter")
            2. Location Names (e.g., "Hogwarts")
            3. Fictional Terminology (e.g., "Muggles")
            
            Output format: A simple comma-separated list. Nothing else.
            
            TEXT SUMMARY:
            {full_text_summary[:15000]}... (Truncated)
            """,
            expected_output="Term1, Term2, Term3",
            agent=extractor
        )

        # 2. Run Extraction
        crew = Crew(agents=[extractor], tasks=[task], process=Process.sequential)
        result = crew.kickoff()
        
        # 3. Parse & Store
        raw_terms = str(result).split(',')
        clean_terms = [t.strip() for t in raw_terms if len(t.strip()) > 2]
        
        # Deduplicate
        clean_terms = list(set(clean_terms))
        
        # Persist to Vector DB
        self.vector_store.add_glossary_terms(job_id, clean_terms)
        
        return clean_terms

    def get_relevant_context(self, job_id: str, chunk_text: str) -> str:
        """
        Called by the Translation Pipeline before processing a chunk.
        Returns a string of relevant terms found in the vector DB.
        """
        return self.vector_store.search_context(job_id, chunk_text)