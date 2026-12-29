from configs import get_settings
from pypdf import PdfReader
from pathlib import Path
from schemas import PDFSection, ParsedPDF
from pypdf.errors import PdfReadError


_HEADINGS={"title", "section_header"}

# Assuming that page_header and page_footer do not contain important information, we will skip them.
_SKIPPED={"page_header", "page_footer"}

_ACCEPTED_STATUS={"success", "partial_success"}

_PDF_HEADER=b"%PDF-"


class PDFParserService:
    """Validate a PDF, then convert it with Docling"""


    def __init__(self, *, max_pages: int, max_file_size_mb: int, do_ocr: bool, converter: object)->None:
        self.max_pages: int=max_pages
        self.max_bytes=max_file_size_mb*1024*1024
        self.do_ocr: bool=do_ocr
        self.converter: object=converter


    @classmethod
    def from_settings(cls)->PDFParserService:
        settings=get_settings()
        return cls(
            max_pages=settings.pdf_max_pages,
            max_file_size_mb=settings.pdf_max_file_size_mb,
            do_ocr=settings.pdf_do_ocr,
            converter=None
        )


    def validate(self, pdf_path: Path)->None:
        """
        Validating a pdf.
        """

        # checking if the file exists
        if not pdf_path.is_file():
            raise FileNotFoundError(f"PDF file was not found: {pdf_path}")
        
        # checking if the file is not empty and not larger than the max file size
        size=pdf_path.stat().st_size
        if size<=0:
            raise ValueError(f"PDF file size must be greater than 0")
        if size>self.max_bytes:
            raise ValueError(f"PDF file size {size} exceeds the maximum of {self.max_bytes} bytes")
        
        # checking if the file is a valid pdf
        with pdf_path.open("rb") as handle:
            # reading just the header of the pdf
            header=handle.read(len(_PDF_HEADER))
        if header!=_PDF_HEADER:
            raise ValueError(f"File is not a valid PDF")
        
        # checking the number of pages
        try:
            reader=PdfReader(pdf_path)
            pages=len(reader.pages)
        except (PdfReadError, OSError, ValueError) as e:
            raise ValueError("File is not a valid PDF")
        
        if pages<1:
            raise ValueError(f"PDF file must contain at least 1 page")
        if pages>self.max_pages:
            raise ValueError(f"PDF file has {pages} pages, which exceeds the maximum of {self.max_pages} pages")


    def parse(self, pdf_path: Path)->ParsedPDF:
        """
        Parses the given PDF document.
        1. validates the PDF document
        2. converts the PDF document to Docling's Document object
        3. extracts sections from the Document object in reading order
        4. returns the ParsedPDF object
        """

        path=Path(pdf_path)
        self.validate(pdf_path=path)

        converter=self._open_converter()
        result=converter.convert(path, raises_on_error=False)

        status=getattr(result, "status", None)
        status_value=str(getattr(status, "value", status) or "").strip().lower()
        if status_value not in _ACCEPTED_STATUS:
            raise ValueError("Docling has failed to parse")
        
        document=getattr(result, "document", None)
        sections: list[PDFSection]=[]
        if callable(getattr(document, "iterate_items", None)):
            sections=self._sections_in_reading_order(document=document)
        
        raw_text=""
        export_to_markdown=getattr(document, "export_to_markdown", None)
        if callable(export_to_markdown):
            raw_text=str(export_to_markdown() or "").strip()
        
        return ParsedPDF(raw_text=raw_text, sections=sections, source=str(path))


    def _open_converter(self)->object:
        if self.converter is None:
            self.converter=self._build_docling_converter(self.do_ocr)
        return self.converter


    def _page_number(self, item: object)->int | None:
        """
        Utility function to extract page number from an item.
        1. item.prov is a list of ProvenanceItem objects.
        2. item.prov[0] is the first ProvenanceItem.
        3. item.prov[0].page_number is the page number.
        """

        prov=getattr(item, "prov", None)
        if not prov:
            return None
        
        page_number=getattr(prov[0], "page_no", None)
        if isinstance(page_number, int) and not isinstance(page_number, bool):
            return page_number

        return None


    def _label(self, item: object)->str:
        """
        Utility function to extract the label from an item. e.g. SECTION_HEADER, TITLE, etc.
        1. item.label is DocItemLabel enum that tells what kind of structured element the extracted item is. e.g. a paragraph, a heading, etc.
        2. item.label gives the enum.
        3. item.label.value gives the plain string
        """

        label=getattr(item, "label", None)
        if label is None:
            return ""

        value=getattr(label, "value", label)
        return str(value).strip().lower()


    def _figure_text(self, item: object, document: object)->str:
        """
        Utility function to extract caption from image.
        """

        caption=""
        extract_caption=getattr(item, "caption_text", None)

        if callable(extract_caption):
            # Retrieve the resolved caption text (returns an empty string if no caption is found)
            raw_caption=extract_caption(document)

            if raw_caption:
                caption=str(raw_caption).strip()
        
        # Get page number and label
        page=self._page_number(item)
        is_image: bool=self._label(item) in {"picture", "image"}

        if caption and page is not None:
            return f"Figure ({page}): {caption}"
        elif caption:
            return f"Figure: {caption}"
        elif is_image and page is not None:
            return f"Figure on page {page}"
        elif is_image:
            return f"Figure"
        
        return ""


    def _table_markdown(self, item: object, document: object)->str:
        """
        Utility function to extract table in markdown format
        """

        export_to_markdown=getattr(item, "export_to_markdown", None)
        if not callable(export_to_markdown):
            return ""

        markdown=export_to_markdown(document)
        if markdown is None:
            return ""

        return str(markdown).strip()


    def _item_text(self, item: object)->str:
        return getattr(item, "text", "").strip()


    def _sections_in_reading_order(self, document: object)->list[PDFSection]:
        """
        Utility function to extract sections in reading order.
        """

        sections: list[PDFSection]=[]
        title=self._item_text(item)
        content: list[str]

        # Helper function to flush the current section to the list of sections
        def flush()->None:
            if title or content:
                sections.append(PDFSection(title=title, content="\n\n".join(content)))
        
        for item, _level in document.iterate_items():
            # Get the label of the current item
            label=self._label(item)

            # If the label is in _SKIPPED, skip the item
            if label in _SKIPPED:
                continue
            
            # If the label is in _HEADINGS, flush the current section and start a new section
            if label in _HEADINGS:
                flush()
                title=self._item_text(item)
                content=[]
                continue
            
            # Get the chunk based on the label
            if label=="table":
                chunk=self._table_markdown(item, document)
            elif label=="picture":
                chunk=self._figure_text(item, document)
            else:
                chunk=self._item_text(item)
            
            if chunk:
                content.append(chunk)
        
        # Flush the last section
        flush()
        return sections
    

    def _build_docling_converter(self, do_ocr: bool)->object:
        """
        Utility function to build Docling converter.
        """

        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, TableStructureOptions

        pipeline_options=PdfPipelineOptions(
            do_ocr=do_ocr, # Runs OCR for scanned pdfs or image of text
            do_table_structure=True, # enable table structure detection
            generate_picture_images=True, # enable to generate picture images
            table_structure_options=TableStructureOptions(do_cell_matching=True) # Enable cell matching in tables
        )

        return DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )