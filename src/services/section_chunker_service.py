from configs import get_settings
from chonkie import MarkdownChef, TableChunker, OverlapRefinery, RecursiveLevel, RecursiveChunker, RecursiveRules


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