from schemas import PDFSection
from configs import get_settings
from chonkie import MarkdownChef, TableChunker, OverlapRefinery, RecursiveLevel, RecursiveChunker, RecursiveRules
from langchain_core.documents import Document


_SECTION_WORD_COUNT=800

# Split rules, define delimiters to split the text
_RULES=RecursiveRules(
    levels=[
        RecursiveLevel(delimiters=["\n\n", "\n"]),
        RecursiveLevel(delimiters=[".", "!", "?"]),
        RecursiveLevel(whitespace=True),
        RecursiveLevel()
    ]
)


class SectionChunkerService:
    """Keep each section intact unless it is too long to store in one chunk"""

    def __init__(self, *, chunk_size: int, chunk_overlap: int):
        self.chunk_size=chunk_size
        self.chunk_overlap=chunk_overlap

        self.chef=MarkdownChef(tokenizer="word")
        self.text_chunker=RecursiveChunker(tokenizer="word", rules=_RULES, chunk_size=chunk_size)
        self.table_chunker=TableChunker(tokenizer="word", chunk_size=chunk_size)

        # OverlapRefinery is a separate "post-processing" step you can plug in after any chunker to add overlap to the finished chunks.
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


    def split_text(self, text: str)->list[str]:
        """Splitting the text into chunks and returning them as list"""

        text=self._remove_padding(text=text)
        if self._word_count(text=text) <= self.chunk_size:
            return [text]
        
        # Add overlap in chunks
        chunks=self.overlap.refine(self.text_chunker.chunk(text=text))
        
        # Merge context from overlap chunks
        parts: list[str]=[]
        for chunk in chunks:
            piece=chunk.text
            context=getattr(piece, "context", None)
            if context:
                piece=f"{context} {piece}"
            parts.append(piece.strip())
        
        return parts


    def split(self, content: str)->list[str]:
        """Splits markdown content into chunks while preserving section structure"""

        # Use markdown chef to split the content into chunks
        parsed_doc=self.chef.parse(text=content)

        # Store text chunks
        blocks=[(chunk.start_index, False, chunk.text) for chunk in parsed_doc.chunks]

        # Store table chunks
        blocks.extend((table.start_index, True, table.content) for table in parsed_doc.tables)

        # Sort blocks by start_index to maintain original order
        blocks.sort(key=lambda block: block[0])

        parts: list[str]= []
        for _, is_table, block in blocks:
            if is_table:
                chunks=self.split_table(table=block)
            else:
                chunks=self.split_text(text=block)
            parts.extend(chunks)
        
        return parts


    def _document(self, text: str, title: str, source: str)->Document:
        """Wrap content in a LangChain Document with section metadata"""

        return Document(
            page_content=text,
            metadata={
                "section_title": title,
                "source": source
            }
        )


    def _create_document(self, content: str, title: str, source: str)->list[Document]:
        """Build langchain document from content"""

        section_content=f"Section: {title}\n\n{content}"
        if self._word_count(section_content)<=_SECTION_WORD_COUNT:
            return [self._document(text=section_content, title=title, source=source)]
        
        # Split large section into smaller chunks, and add title to each chunk before creating langchain document
        return [
            self._document(text=self._with_title(content=chunk, title=title), title=title, source=source)
            for chunk in self.split(content=section_content)
        ]


    def chunk_sections(self, sections: list[PDFSection], source: str)->list[Document]:
        """Takes all sections from pdf parser and create chunks"""
        chunks: list[Document]=[]
        for section in sections:
            content=section.content.strip()
            if content:
                chunks.extend(self._create_document(content=content, title=section.title, source=source))
        
        return chunks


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