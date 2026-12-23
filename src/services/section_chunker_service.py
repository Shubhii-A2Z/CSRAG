from configs import get_settings
from chonkie import MarkdownChef, TableChunker, OverlapRefinery, RecursiveLevel, RecursiveChunker, RecursiveRules
from langchain_core.documents import Document


class SectionChunkerService:
    """Keep each section intact unless it is too long to store in one chunk"""

    def __init__(self, *, chunk_size: int, chunk_overlap: int):
        self.chunk_size=chunk_size
        self.chunk_overlap=chunk_overlap

        self.chef=MarkdownChef(tokenizer="word")
        self.text_chunker=RecursiveChunker(tokenizer="word", rules=[], chunk_size=chunk_size)
        self.table_chunker=TableChunker(tokenizer="word", chunk_size=chunk_size)
        self.overlap=OverlapRefinery(tokenizer="word", context_size=chunk_overlap, method="prefix", merge=False, inplace=False)
    

    @classmethod # class method not an instance method
    def from_settings(cls)->SectionChunkerService:
        """Load chunker from configuration settings like: SectionChunkerService.from_settings()"""

        settings=get_settings()
        return cls(
            chunk_size=settings.chunk_size_words,
            chunk_overlap=settings.chunk_overlap_words
        )
    

    def split_table(self, table: str)->list[str]:
        """Splitting the table into chunks and returning them as list"""

        table=self._remove_padding(text=table)
        return [chunk.text.strip() for chunk in self.table_chunker.chunk(text=table) if chunk.text.strip()]


    def _document(self, text: str, title: str, source: str)->Document:
        """Wrap content in a LangChain Document with section metadata"""

        return Document(
            page_content=text,
            metadata={
                "section_title": title,
                "source": source
            }
        )


    def _with_title(self, content: str, title: str)->str:
        """Ensure content starts with its section title, so that chunks doesnt loose context."""

        prefix=f"Section: {title}"
        if content.startswith(prefix):
            return content

        return f"{prefix}\n\n{content}"


    def _remove_padding(self, text: str)->str:
        """Remove leading/trailing whitespace from each line and merge, to avoid any extra token usage"""

        return "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())


    def _word_count(self, text: str)->int:
        return len(text.split())