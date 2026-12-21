from pydantic import BaseModel, ConfigDict


class PDFSection(BaseModel):
    """A section of a PDF document.
    
    Attributes:
        title: The title of the section.
        section: The content of the section.
    """
    model_config=ConfigDict(frozen=True)

    title: str
    section: str


class ParsedPDF(BaseModel):
    """A parsed PDF document.
    
    Attributes:
        sections: A list of PDF sections.
        raw_text: The raw text of the PDF.
        source: The source of the PDF.
    """
    model_config=ConfigDict(frozen=True)

    sections: list[PDFSection]
    raw_text: str
    source: str