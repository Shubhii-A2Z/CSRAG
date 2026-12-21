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