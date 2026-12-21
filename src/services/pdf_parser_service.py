from schemas import PDFSection


_HEADINGS={"title", "section_header"}

# Assuming that page_header and page_footer do not contain important information, we will skip them.
_SKIPPED={"page_header", "page_footer"}

_ACCEPTED_STATUS={"success", "partial_success"}


class PDFParserService:


    def __init__(self):
        pass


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
        
        page_number=getattr(prov[0], "page_number", None)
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
            do_ocr=do_ocr, # E
            do_table_structure=True,
            generate_picture_images=True,
            table_structure_options=TableStructureOptions(do_cell_matching=True)
        )

        return DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )