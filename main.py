import sys
import os
from polyscribe_engine.workflow.pipeline import TranslationPipeline
from polyscribe_engine.config.settings import settings
from polyscribe_engine.common.logger import setup_logger

logger = setup_logger("PolyScribe-CLI")

def main():
    if len(sys.argv) < 2:
        logger.error("Usage: python main.py <path_to_document>")
        sys.exit(1)
        
    file_path = sys.argv[1]
    
    if not os.path.exists(file_path):
        logger.error(f"File '{file_path}' not found.")
        sys.exit(1)

    logger.info(f"Initializing Engine. Env: {settings.ENV}")
    
    # Instantiate Pipeline
    pipeline = TranslationPipeline(source_lang="English", target_lang="Spanish")
    
    try:
        translated_text = pipeline.run(file_path)
        
        # Ensure output directory exists
        os.makedirs("data_output", exist_ok=True)
        
        filename = os.path.basename(file_path)
        output_path = f"data_output/translated_{filename}.txt"
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(translated_text)
            
        logger.info(f"Job Complete. Output saved to: {output_path}")
        
    except Exception as e:
        logger.critical(f"Unhandled Application Error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()