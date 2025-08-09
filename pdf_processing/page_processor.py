"""
Module contains funcitons that are used for structured filling of a PDF-document.

There is also a class that is used to memorize the whole content of a PDF-document's page.

Author: Ivan Khrop
Date: 01.08.2024
"""
# pymupdf and additional structures
import pymupdf
from document_cell.image import PDFImage
from document_cell.table import PDFTable
from document_cell.text_block import PDFTextBlock

# time check
from time import time

# translator
from translator.translator import query_blocks

# clusterizer
from clustering.cluster_builder import cluster_text

# some useful contants
from pdf_processing.constants import (
    DEFAULT_FONT_SIZE,
    DEFAULT_SPACE_MARGIN,
    DEFAULT_COLOR,
    BASIC_SHIFT_BETWEEN_LINES,
    DEFAULT_FONT,
    IMAGE_SCALE_FACTOR,
)

# functions
from pdf_processing.utils import is_line_intersected


class PageProcessor:
    """
    Class is aimed to process one page of a document.

    Attributes
    ----------
    page_number: int
        Number of page in the document
    tables: list[pymupdf.Table]
        List of all tables on the page
    images: list[PDFImage]
        List of all images on the page
    texts: list[PDFTextBlock]
        Represents all textual blocks on the page
    page_width: int
        Width of a page
    page_height: int
        Height of a page
    """

    # fields
    texts: list[PDFTextBlock]
    images: list[PDFImage]
    tables: list[PDFTable]

    # define sequence to assign id for each textual block
    id_seq = (i for i in range(2**32))

    def __init__(self, doc: pymupdf.Document, page: pymupdf.Page):
        """
        Identify all blocks in page that must be translated or processed.

        Parameters
        ----------
        doc: pymupdf.Document
            Document that contains pages.
        page: pymupdf.Page
            Page that currently processed.
        """
        # start timer
        start_time = time()

        # get basic attributes
        self.page_number = page.number
        self.page_width = page.rect.width
        self.page_height = page.rect.height

        # all textual blocks in pymupdf have type 0, images with type 1
        TEXT_BLOCK_TYPE: int = 0

        # extract all the tables
        self.tables = []
        """
        reserved_blocks = []
        for table in page.find_tables().tables:
            # try to create a table block
            try:
                table_block = PDFTable(table=table)
                self.tables.append(table_block)
                reserved_blocks.append(pymupdf.Rect(table.bbox))
            except Exception as error:
                # ok fine, table can not be created, we will process it as text
                pass
        """

        # extract all images at this page
        self.images = []
        for img in page.get_images(full=True):
            # extract an image from a document and its extention
            ext = doc.extract_image(img[0])["ext"]
            pixmap = pymupdf.Pixmap(doc, img[0])

            # extract bounding box on the page
            img_box = page.get_image_bbox(img[-3])  # extract by name

            # create block and adjust it so that image can be placed on page
            image_block = PDFImage(page=page.number, xref=img[0], ext=ext, bbox=img_box)
            image_block.adjust_with_page(
                page_rect=page.rect, shift_x=10, shift_y=BASIC_SHIFT_BETWEEN_LINES
            )
            image_block.scale(scale_factor=IMAGE_SCALE_FACTOR)

            # save image to read it later
            try:
                pixmap.save(image_block.get_filename())
            except ValueError:
                image_block.ext = "jpeg"
                pixmap.save(image_block.get_filename())

            self.images.append(image_block)

        # get the first font
        # https://pymupdf.readthedocs.io/en/latest/document.html#Document.get_page_fonts
        font = pymupdf.Font(DEFAULT_FONT)

        # extract textual block
        self.texts = []
        for block in page.get_text("dict")["blocks"]:
            # textual blocks always have type = 0
            if block["type"] != TEXT_BLOCK_TYPE:
                continue

            """
            # if this text in table then do not process it
            if is_intersected(reserved_blocks, pymupdf.Rect(block["bbox"])):
                continue

            # extract data from textual block
            text_block = self.extract_text_from_block(block, page.number, font)
            if not text_block.is_empty():
                self.texts.append(text_block)
            """
            self.extract_all_text_from_block(block=block, page_number=page.number, font=font)

        # compress text blocks because pymupdf sometimes identifies different lines of one paragraph as different blocks
        # self.compress_text_blocks()

        # identify spots of text
        if len(self.texts) > 0:
            self.texts = cluster_text(self.texts)

        # time of procesing
        print(f"Page reading: {round(time() - start_time, 3)} sec.")

    def extract_text_from_block(
        self, block: dict, page_number: int, font: pymupdf.Font
    ) -> PDFTextBlock:
        """
        Extract pure text from one textual block.

        Parameteres
        -----------
        block: dict
            PYMUPDF block of textual type
        page_number: int
            Number of page
        font: pymupdf.Font
            Font for text

        Returns
        -------
        PDFTextBlock:
            Extracted text in form of PDFTextBlock
        """
        # get id of this block
        id = block["number"]
        text = ""
        box = pymupdf.Rect(block["bbox"])

        # here we create a textual block
        for line in block["lines"]:
            # get font and font size
            if len(line["spans"]) > 0:
                # get font size
                if "size" in line["spans"][0]:
                    font_size = int(line["spans"][0]["size"])
                    span_box = pymupdf.Rect(line["spans"][0]["bbox"])
                    space_margin = int(span_box.height - font_size)
                    color = int(line["spans"][0]["color"])
                else:
                    font_size = DEFAULT_FONT_SIZE
                    space_margin = DEFAULT_SPACE_MARGIN
                    color = DEFAULT_COLOR

            for span in line["spans"]:
                text += span["text"] + " "

        # format the text in one line
        text = " ".join(text.split())

        return PDFTextBlock(
            page=page_number,
            text=text,
            block_id=id,
            box=box,
            font=font,
            font_size=font_size,
            space_margin=space_margin,
            color=color,
        )

    def extract_all_text_from_block(
        self, block: dict, page_number: int, font: pymupdf.Font
    ) -> PDFTextBlock:
        """
        Extract pure text from one textual block.

        Parameteres
        -----------
        block: dict
            PYMUPDF block of textual type
        page_number: int
            Number of page
        font: pymupdf.Font
            Font for text

        Returns
        -------
        PDFTextBlock:
            Extracted text in form of PDFTextBlock
        """
        # here we create a textual block
        for line in block["lines"]:
            # some default values
            font_size = DEFAULT_FONT_SIZE
            space_margin = DEFAULT_SPACE_MARGIN
            # go over each span and make is a a text block.
            for span in line["spans"]:
                id = next(PageProcessor.id_seq)
                font_size = int(span["size"])
                span_box = pymupdf.Rect(span["bbox"])
                space_margin = max(int(span_box.height - font_size), DEFAULT_SPACE_MARGIN)
                text = span["text"]
                color = span["color"]

                # check that bbox does not exceed tha borders of a page !!!
                if span_box.bottom_right.x >= self.page_width:
                    span_box = pymupdf.Rect(
                        span_box.top_left.x,
                        span_box.top_left.y,
                        self.page_width - 1.0,
                        span_box.bottom_right.y,
                    )

                # create text block
                text_block = PDFTextBlock(
                    page=page_number,
                    text=text,
                    block_id=id,
                    box=span_box,
                    font=font,
                    font_size=font_size,
                    space_margin=space_margin,
                    color=color,
                )

                # if span is not empty then adjust font so that span can be written back in one line
                if not text_block.is_empty():
                    # adjust font only because changing of bbox will affect clustering !!!
                    text_block.adjust_font()
                    # save block
                    self.texts.append(text_block)

    def to_dict(
        self,
    ) -> dict[int, tuple[int, int, list[pymupdf.table.Table], list[PDFImage], list[PDFTextBlock]]]:
        """
        Create a dictionary from a page content.

        Returns
        -------
        dict[int, tuple[int,
                        int,
                        list[pymupdf.table.Table],
                        list[PDFImage],
                        list[PDFTextBlock]
                    ]
            ]:
            Dictionary that contains all the information about this page
        """
        page = {}
        page[self.page_number] = (
            self.page_width,
            self.page_height,
            self.tables,
            self.images,
            self.texts,
        )
        return page

    def translate(self, language: str):
        """
        Translate each block at this page.

        Parameters
        ----------
        language: str
            Target language for translation
        """
        for block in self.tables + self.images + self.texts:
            block.translate(language)

    def translate_all(self, language: str):
        """
        Translate all textual blocks at this page.

        Parameters
        ----------
        language: str
            Target language for translation
        """
        # set up timer
        start_time = time()

        # fill the structure and create a dict with refs
        blocks: list[dict[str, str]] = list()
        kv_map: dict[str, PDFTextBlock] = dict()
        for block in self.texts:
            blocks.append({str(block.block_id): block.text})
            kv_map[str(block.block_id)] = block

        # translate and save the results with adjustment
        translated_blocks = query_blocks(blocks=blocks, language=language)

        # go over all blocks and get infomation back
        for block_as_dict in translated_blocks:
            for key in block_as_dict:
                if key in kv_map:
                    kv_map[key].text = block_as_dict[key]
                    kv_map[key].adjust_font()
                    kv_map[key].adjust_bbox()

        # time report
        print(f"Page translation: {round(time() - start_time, 3)} sec.")

    def compress_text_blocks(self):
        """Check all the textual blocks and compress some of them so that each block presents one paragraph."""
        # if we do not have texts, then just return
        if len(self.texts) == 0:
            return

        # sort all the boxes.
        self.texts.sort(key=lambda elem: (elem.bbox.top_left.y, elem.bbox.top_left.x))

        # constant delta that defines height of a space line between two rows of one paragraph.
        DELTA_LINE_SPACE = BASIC_SHIFT_BETWEEN_LINES // 2

        # start merging
        updated_list: list[PDFTextBlock] = list()
        for block in self.texts:
            # flag that block must be added separately
            block_attached = False

            # go over all blocks and see if there is something close
            for listed_block in updated_list:
                # check if this block is very close to the previous one and there is intersection in width
                close_row = (
                    abs(block.bbox.top_left.y - listed_block.bbox.bottom_right.y) < DELTA_LINE_SPACE
                )  # close or the same line

                close_col = (
                    abs(listed_block.bbox.bottom_right.x - block.bbox.top_left.x)
                    < 2 * listed_block.font_size
                )

                intersection = is_line_intersected(
                    line1=(listed_block.bbox.top_left.x, listed_block.bbox.bottom_right.x),
                    line2=(block.bbox.top_left.x, block.bbox.bottom_right.x),
                )

                if (close_row and intersection) or (close_col and not intersection):
                    # in this case we need to make a new block merging these two
                    new_box = pymupdf.Rect(
                        min(listed_block.bbox.top_left.x, block.bbox.top_left.x),
                        listed_block.bbox.top_left.y,
                        max(listed_block.bbox.bottom_right.x, block.bbox.bottom_right.x),
                        block.bbox.bottom_right.y,
                    )

                    # update block
                    listed_block.text += " " + block.text
                    listed_block.update_bbox(new_box)

                    # save flag and break loop
                    block_attached = True
                    break

            if not block_attached:
                updated_list.append(block)

        # update the attribute
        self.texts = updated_list
