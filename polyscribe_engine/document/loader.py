from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, UnstructuredFileLoader
import os

class DocumentLoader:
    @staticmethod
    def load(file_path: str):
        """
        Factory method to load supported file types.
        Returns a single unified string of text or a list of documents.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = file_path.split('.')[-1].lower()
        
        try:
            if ext == 'pdf':
                loader = PyPDFLoader(file_path)
            elif ext == 'docx':
                loader = Docx2txtLoader(file_path)
            elif ext == 'txt':
                loader = UnstructuredFileLoader(file_path)
            else:
                raise ValueError(f"Unsupported file format: .{ext}")
            
            docs = loader.load()
            # Merge all pages into one raw text for the splitter to handle globally
            # This prevents chunks from breaking awkwardly at page footers
            full_text = "\n\n".join([d.page_content for d in docs])
            return full_text
            
        except Exception as e:
            raise RuntimeError(f"Error loading document: {str(e)}")