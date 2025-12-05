import time
import hashlib
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from polyscribe_engine.document.loader import DocumentLoader
from polyscribe_engine.document.chunker import DocumentChunker
from polyscribe_engine.agents.factory import AgentFactory
from polyscribe_engine.config.settings import settings
from polyscribe_engine.agents.structures import TranslationOutput
from polyscribe_engine.common.logger import setup_logger
from polyscribe_engine.common.exceptions import DocumentLoadError, AgentExecutionError
from polyscribe_engine.common.storage import LocalCheckpoint # <--- NEW IMPORT
from typing import Callable, Optional

logger = setup_logger(__name__)

class TranslationPipeline:
    def __init__(self, source_lang: str, target_lang: str):
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.agent_factory = AgentFactory(source_lang, target_lang)

    def _sanity_check_draft(self, source_text: str, translated_text: str) -> bool:
        """
        Fast heuristic check to see if translation is completely broken.
        Returns True if passed, False if failed.
        """
        src_len = len(source_text)
        trans_len = len(translated_text)
        
        # 1. Length Check: Translation shouldn't be < 50% or > 200% of source
        # (Allows for some variance, but catches empty outputs or loops)
        if trans_len < (src_len * 0.5) or trans_len > (src_len * 2.0):
            logger.warning(f"Sanity Check Failed: Length mismatch (Src: {src_len}, Trans: {trans_len})")
            return False
            
        # 2. Safety Check: Ensure no error messages from the LLM itself leaked in
        forbidden_phrases = ["I cannot translate", "I am an AI model", "content policy"]
        if any(phrase in translated_text for phrase in forbidden_phrases):
            logger.warning("Sanity Check Failed: LLM Refusal detected.")
            return False
            
        return True
    
    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=settings.RETRY_MIN_WAIT, max=settings.RETRY_MAX_WAIT),
        retry=retry_if_exception_type(AgentExecutionError),
        reraise=True
    )
    def _process_chunk_with_retry(self, chunk_text: str, context_memory: str, glossary_terms: str) -> TranslationOutput:
        try:
            crew = self.agent_factory.get_crew(context_memory, glossary_terms, chunk_text)
            result = crew.kickoff()
            
            if hasattr(result, 'pydantic') and result.pydantic:
                output = result.pydantic
            elif isinstance(result, TranslationOutput):
                output = result
            else:
                raise AgentExecutionError("Crew returned unstructured data.")

            # --- Post-Process Sanity Check ---
            if not self._sanity_check_draft(chunk_text, output.final_text):
                # We force a failure here to trigger the Retry loop
                raise AgentExecutionError("Draft failed heuristic sanity check (Length/Content).")
            
            if output.quality_score < settings.MIN_QUALITY_SCORE:
                logger.warning(f"Quality Score {output.quality_score} low. Retrying...")
                raise AgentExecutionError(f"Quality too low: {output.critical_errors}")
            
            return output
        except Exception as e:
            logger.error(f"Chunk processing failed: {str(e)}")
            raise AgentExecutionError(str(e))

    def run(self, 
            file_path: str, 
            progress_callback: Optional[Callable[[int, str], None]] = None,
            context_retriever: Optional[Callable[[str], str]] = None # <--- NEW
           ) -> str:
        # 1. Generate Job ID (Hash of filename)
        file_hash = hashlib.md5(file_path.encode()).hexdigest()
        checkpoint_manager = LocalCheckpoint(job_id=file_hash)
        
        # 2. Load Checkpoint (Resume capability)
        state = checkpoint_manager.load()
        completed_chunks = state["completed_chunks"]
        context_memory = state["context_memory"]
        glossary_terms = state["glossary"]

        logger.info(f"Starting pipeline for {file_path}. Completed previously: {len(completed_chunks)}")

        # 3. Load & Chunk Document
        try:
            loader = DocumentLoader()
            raw_text = loader.load(file_path)
            chunker = DocumentChunker(chunk_size=settings.CHUNK_SIZE, overlap=settings.CHUNK_OVERLAP)
            chunks = chunker.split_text(raw_text)
        except Exception as e:
            raise DocumentLoadError(f"Failed to load document: {e}")

        # 4. Glossary Extraction (Only if not already done)
        if not glossary_terms:
            logger.info("Generating Glossary...")
            try:
                # We send a summary of the text to save tokens
                glossary_crew = self.agent_factory.get_glossary_crew(raw_text)
                glossary_result = glossary_crew.kickoff()
                glossary_terms = str(glossary_result)
                logger.info(f"Glossary Generated: {glossary_terms[:100]}...")
            except Exception as e:
                logger.warning(f"Glossary extraction failed ({e}). Proceeding without it.")
                glossary_terms = "None"

        total_chunks = len(chunks)
        # 5. Execution Loop (Skipping completed chunks)
        for i, chunk in enumerate(chunks):
            # Optimization: Skip if index is less than number of completed chunks
            if i < len(completed_chunks):
                logger.info(f"Skipping Chunk {i+1} (Already restored from checkpoint)")
                continue
            
            glossary_terms = "None"
            if context_retriever:
                # Ask the Vector DB for terms relevant to THIS chunk
                glossary_terms = context_retriever(raw_text)

            logger.info(f"Processing Chunk {i+1}/{len(chunks)}...")
            
            try:
                result = self._process_chunk_with_retry(
                    chunk_text=chunk.page_content,
                    context_memory=context_memory,
                    glossary_terms=glossary_terms
                )
                
                # Append result
                completed_chunks.append(result.final_text)
                context_memory = result.final_text[-500:] # Update Sliding Window
                # --- OPTIMIZATION: Trigger Callback ---
                if progress_callback:
                    # Calculate percentage (10% to 90% range reserved for translation)
                    percent = 10 + int((i + 1) / total_chunks * 80)
                    message = f"Translated Chunk {i+1}/{total_chunks} (Score: {score})"
                    progress_callback(percent, message)

                # Save Checkpoint immediately
                checkpoint_manager.save(completed_chunks, context_memory, glossary_terms)

            except AgentExecutionError as e:
                logger.critical(f"Chunk {i+1} Failed permanently: {e}")
                completed_chunks.append(f"[FAILED CHUNK {i+1}]")
                checkpoint_manager.save(completed_chunks, context_memory, glossary_terms)
                
            if progress_callback:
                progress_callback(percent, f"Translating Chunk {i+1}...")
        return "\n\n".join(completed_chunks)