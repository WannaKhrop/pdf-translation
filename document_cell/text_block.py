"""
The module describes the PDFTextBlock structure that contains information about a block of text in a PDF-document.

Author: Ivan Khrop
Date: 01.08.2024
"""

import pymupdf
import numpy as np
from math import ceil, trunc
import copy
import re

from translator.translator import query
from pdf_processing.constants import DEFAULT_COLOR, WHITE_COLOR, MIN_FONT_SIZE, CONTROL_WIDTH


class PDFTextBlock:
    """
    Class represents one block of a plain text in a document.

    Attributes
    ----------
    page_idx: int
        Number of page in a document
    text: str
        Content of a document
    block_id: int
        ID of the original block on the page
    block_box: pymupdf.Rect
        Box that contains this text
    font: pymupdf.Font
        Font of the text
    font_size: int
        Size of the font
    space_margin: int
        Distance between lines in the text
    color: int
        Color of text in the document
    """

    def __init__(
        self,
        page: int,
        text: str,
        block_id: int,
        box: pymupdf.Rect,
        font: pymupdf.Font,
        font_size: int,
        space_margin: int,
        color: int,
    ):
        """Initialize new instance of textual block."""
        self.page_idx = page
        self.text = text
        self.block_id = block_id
        self.bbox = pymupdf.Rect(box)
        self.font = copy.copy(font)
        self.font_size = font_size
        self.space_margin = space_margin
        self.color = color if color != WHITE_COLOR else DEFAULT_COLOR

        self.cut()

    def cut(self):
        """Process text to make it shorter and delete useless symbols."""
        # delete long sequences of dots
        self.text = re.sub(r"\.{10,}", 10 * ".", self.text)

        # delete long sequences of lower dash
        self.text = re.sub(r"\_{10,}", 10 * "_", self.text)

        # delete long sequences of lower dash
        self.text = re.sub(r" {10,}", " ", self.text)

        # replace " with ' becaue it ruins the structure of .json
        self.text = re.sub(r'[«»“”"]', "'", self.text)

        # replace bytes because it ruins structure of .json
        self.text = re.sub(r"\\x[0-9A-Fa-f]{0,}", "", self.text)

        # replace tabulars
        self.text = re.sub(r"[\r\n\t\f\v]", "", self.text)

    def adjust_font(self):
        """Chanage font size so that text can be placed in the box."""
        # if current size is lower than minimal, then just return
        if self.font_size <= MIN_FONT_SIZE:
            return

        # number of lines
        n_lines = ceil(self.bbox.height / (self.font_size + self.space_margin))

        # total box length
        total_length = n_lines * self.bbox.width

        # adjust font size in binary search
        min_font_size, max_font_size = MIN_FONT_SIZE, self.font_size
        while min_font_size <= max_font_size:
            self.font_size = (min_font_size + max_font_size) // 2

            if self.font.text_length(self.text + CONTROL_WIDTH, self.font_size) > total_length:
                max_font_size = self.font_size - 1
            elif self.font.text_length(self.text + CONTROL_WIDTH, self.font_size) < total_length:
                min_font_size = self.font_size + 1
            else:
                max_font_size = self.font_size
                break

        self.font_size = max(max_font_size, MIN_FONT_SIZE)

    def adjust_bbox(self):
        """Chanage box height so that text can be placed in the box."""
        # total box length
        text_length = self.font.text_length(self.text, self.font_size)

        # if we need to extend bbox then adjust it
        required_n_lines = ceil(text_length / self.bbox.width)
        required_height = required_n_lines * (self.font_size + self.space_margin)

        self.bbox = pymupdf.Rect(
            self.bbox.top_left.x,
            self.bbox.top_left.y,
            self.bbox.bottom_right.x,
            self.bbox.top_left.y + required_height,
        )

    def __deepcopy__(self, memo: dict):
        """
        Create a copy of this object.

        Returns
        -------
        PDFTextBlock:
            Copy of the current object.
        """
        return PDFTextBlock(
            page=self.page_idx,
            text=self.text,
            block_id=self.block_id,
            box=self.bbox,
            font=self.font,
            font_size=self.font_size,
            space_margin=self.space_margin,
            color=self.color,
        )

    def __str__(self) -> str:
        """Convert an instance to string."""
        description = f"Page: {self.page_idx}\n"
        description += f"Block: {self.block_id}\n"
        description += f"Font: {self.font}\n"
        description += f"Font Size: {self.font_size}\n"
        description += f"Space margin: {self.space_margin}\n"
        description += f"Content: {self.text}\n"
        description += f"Box: {self.bbox}\n"

        return description

    def is_empty(self) -> bool:
        """
        Check if the current block contains any text.

        Returns
        -------
        bool:
            Returns True if there is some text
            Otherwise returns False
        """
        # Just empy symbols
        text = "".join(self.text.split())
        if len(text) == 0:
            return True

        return False

    def translate(self, language: str):
        """
        Translate the content of this block to another language.

        Parameters
        ----------
        language: str
            International code of the target language [EN, DE, NL].
        """
        # translate text
        self.text = query(self.text, language)

        # change bbox if it's required
        self.adjust_bbox()
        self.adjust_font()

    def update_bbox(self, new_bbox: pymupdf.Rect):
        """
        Update bbox field of the instance.

        This update means only vertical shift.

        Parameters
        ----------
        new_bbox: pymupdf.Rect
            New value of bounding box for this block.
        """
        self.bbox = pymupdf.Rect(new_bbox)

    def split(self, border: float):
        """
        Split the current block in two blocks using the provided border.

        Current block will be updted. Returns the same object if there is no need to split.

        Parameters
        ----------
        border: float
            Border in axis-y where split must be done.

        Returns
        -------
        PDFTextBlock :
            The additional block as a result of split opertion.
        """
        # if border does not actually split the block
        if border > self.bbox.bottom_right.y or border < self.bbox.top_left.y:
            return self

        # define the number of lines
        n_lines = ceil(self.bbox.height / (self.font_size + self.space_margin))
        # define height of each line
        height_seq = np.arange(
            start=self.bbox.top_left.y,
            stop=(self.bbox.bottom_right.y + 1.0),
            step=(self.space_margin + self.font_size),
            dtype=float,
        )

        # define a splitting line
        line_to_split = -1
        for line_to_split in range(1, len(height_seq)):
            if height_seq[line_to_split - 1] <= border and border <= height_seq[line_to_split]:
                line_to_split -= 1
                break

        # if it's a first line, then no need to split
        if line_to_split == 0:
            return self

        # otherwise split the page
        symbols_for_line = trunc(len(self.text) / n_lines)
        idx_of_content_split = symbols_for_line * (line_to_split)
        while idx_of_content_split > 0 and self.text[idx_of_content_split] != " ":
            idx_of_content_split -= 1

        # create a new block
        new_text_block = PDFTextBlock(
            page=self.page_idx,
            text=self.text[idx_of_content_split + 1 :],
            block_id=self.block_id,
            box=pymupdf.Rect(
                self.bbox.top_left.x,
                height_seq[line_to_split],
                self.bbox.bottom_right.x,
                self.bbox.bottom_right.y,
            ),
            font=self.font,
            font_size=self.font_size,
            space_margin=self.space_margin,
            color=self.color,
        )

        # update current block
        self.text = self.text[:idx_of_content_split]
        self.bbox = pymupdf.Rect(
            self.bbox.top_left.x,
            self.bbox.top_left.y,
            self.bbox.bottom_right.x,
            height_seq[line_to_split],
        )

        return new_text_block

    def create_from_template(self, lines: list[tuple[str, float]], point: pymupdf.Point):
        """
        Create a PDFTextBlock for list of lines using style of the current block.

        Parameters
        ----------
        lines: list[tuple[str, float]]
            Lines that must be included in the new PDFTextBlock
            Each element is tuple of (text of this line, length of this line)
        point: pymupdf.Point
            Point where a new block must start from.

        Returns
        -------
        PDFTextBlock
            Block that was created for these lines
        """
        # Possible extentions = sometimes we have to extend the width because of very long word
        # It means that we have to keep in mind left and right border of a page !!!
        # This behavior can also be implemented here.
        block_width = self.bbox.width
        block_height = len(lines) * (self.font_size + self.space_margin)

        text = " ".join(map(lambda line: line[0], lines))
        # here probably we have to make like block_width = max(block_width, length)

        return PDFTextBlock(
            page=self.page_idx,
            text=text,
            block_id=self.block_id,
            box=pymupdf.Rect(point.x, point.y, point.x + block_width, point.y + block_height),
            font=self.font,
            font_size=self.font_size,
            space_margin=self.space_margin,
            color=self.color,
        )

    def get_color_as_seq(self) -> tuple[float, float, float]:
        """Get color as RGB sequence."""
        BASIC_COLOR_CONST = 255.0

        seq = pymupdf.sRGB_to_rgb(self.color)

        return (seq[0] / BASIC_COLOR_CONST, seq[1] / BASIC_COLOR_CONST, seq[2] / BASIC_COLOR_CONST)
