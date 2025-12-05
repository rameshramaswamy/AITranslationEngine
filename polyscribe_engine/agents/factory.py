from crewai import Agent, Task, Crew, Process
from polyscribe_engine.config.settings import settings
from polyscribe_engine.agents.personas import TRANSLATOR_PROMPT, EDITOR_PROMPT, EVALUATOR_PROMPT
from polyscribe_engine.agents.structures import TranslationOutput
from polyscribe_engine.common.logger import setup_logger

logger = setup_logger(__name__)

class AgentFactory:
    def __init__(self, source_lang: str, target_lang: str):
        self.source_lang = source_lang
        self.target_lang = target_lang

    def _create_agent(self, role: str, goal: str, backstory: str, model: str) -> Agent:
        return Agent(
            role=role,
            goal=goal,
            backstory=backstory,
            verbose=(settings.LOG_LEVEL == "DEBUG"),
            allow_delegation=False,
            llm=model,
            max_iter=3, # Prevent infinite loops within the agent
            max_rpm=None # Handled by LiteLLM or API Gateway in Phase 2
        )

    def get_crew(self, context_memory: str, glossary_terms: str, chunk_text: str) -> Crew:
        logger.debug(f"Building Crew for chunk (Length: {len(chunk_text)})")

        #  Strict Token Budgeting for Context
        # Limit context to last 1000 characters to prevent context window overflow
        safe_context = context_memory[-1000:] if context_memory else "Start of text."
        
        # Limit glossary size if it gets too huge
        safe_glossary = glossary_terms[:2000] if len(glossary_terms) > 2000 else glossary_terms

        logger.debug(f"Building Crew. Context Size: {len(safe_context)} chars.")

        # 1. Agents
        translator = self._create_agent(
            role='Lead Translator',
            goal=f'Translate text from {self.source_lang} to {self.target_lang}',
            backstory="A meticulous linguist specializing in literary accuracy.",
            model=settings.MODEL_TRANSLATOR
        )

        editor = self._create_agent(
            role='Senior Editor',
            goal=f'Refine the {self.target_lang} text for flow and tone.',
            backstory="A best-selling editor who ensures native fluency.",
            model=settings.MODEL_EDITOR
        )

        evaluator = self._create_agent(
            role='QA Verifier',
            goal='Validate quality and enforce structured output.',
            backstory="A strict auditor checking for hallucinations and errors.",
            model=settings.MODEL_EVALUATOR
        )

        # 2. Tasks
        task_translate = Task(
            description=f"""
            Translate the text below from {self.source_lang} to {self.target_lang}.
            
            CONTEXT: "{safe_context}"
            GLOSSARY: {safe_glossary}
            
            SOURCE TEXT:
            {chunk_text}
            """,
            expected_output=f"Draft translation in {self.target_lang}.",
            agent=translator
        )

        task_edit = Task(
            description=f"""
            Review the draft. Improve grammar, flow, and cultural nuance.
            Ensure it reads like a high-quality book.
            """,
            expected_output=f"Polished text in {self.target_lang}.",
            agent=editor,
            context=[task_translate]
        )

        task_evaluate = Task(
            description=f"""
            Analyze the Polished Text.
            1. Assign a Score (0-100).
            2. If Score < {settings.MIN_QUALITY_SCORE}, list critical errors.
            3. Populate the TranslationOutput schema completely.
            """,
            expected_output="JSON object matching TranslationOutput.",
            agent=evaluator,
            context=[task_edit],
            output_pydantic=TranslationOutput
        )



        # 3. Crew Assembly
        return Crew(
            agents=[translator, editor, evaluator],
            tasks=[task_translate, task_edit, task_evaluate],
            process=Process.sequential,
            verbose=2 if settings.LOG_LEVEL == "DEBUG" else 0
        )
    
    def get_glossary_crew(self, full_text_summary: str) -> Crew:
        """Creates a lightweight crew to extract proper nouns and terms."""
        
        term_extractor = Agent(
            role='Terminologist',
            goal='Extract proper nouns, character names, and technical terms.',
            backstory="You create glossaries to ensure consistency in translations.",
            verbose=False,
            # Use a cheaper model for this task to save money
            llm="gpt-4o-mini" 
        )

        task_extract = Task(
            description=f"""
            Scan the following text summary. Identify proper names (Characters, Places) 
            and specific terminology that must be consistent.
            
            Return a comma-separated list of terms.
            TEXT: {full_text_summary[:15000]}... (Truncated for analysis)
            """,
            expected_output="A list of terms like: 'Harry Potter, Hogwarts, Muggles'",
            agent=term_extractor
        )

        return Crew(
            agents=[term_extractor],
            tasks=[task_extract],
            process=Process.sequential,
            verbose=True
        )