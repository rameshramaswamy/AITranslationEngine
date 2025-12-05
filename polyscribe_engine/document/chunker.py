from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document
from typing import List

class DocumentChunker:
    def __init__(self, chunk_size=2000, overlap=200):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def split_text(self, text: str) -> List[Document]:
        """Splits raw text into LangChain Document objects."""
        # We create a generic document wrapper
        doc = Document(page_content=text)
        return self.splitter.split_documents([doc])