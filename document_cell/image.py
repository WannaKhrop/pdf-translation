"""
The module describes the PDFImage structure, which contains information about an image block in a PDF-document.

Author: Ivan Khrop
Date: 01.08.2024
"""

import pymupdf
from pathlib import Path
from pdf_processing.constants import IMAGES_PATH


class PDFImage:
    """
    Class represents one image in a document.

    Attributes
    ----------
    page_idx: int
        Number of page in the document
    xref: int
        ID of image in the document
    image: pymupdf.Pixmap
        Content of the image
    bbox: pymupdf.Rect
        Box where image is stored
    """

    def __init__(self, page: int, xref: int, ext: str, bbox: pymupdf.Rect):
        """Initialize new instance of image block."""
        self.page_idx = page
        self.xref = xref
        self.ext = ext
        # some coordinates can be negative, handling this case
        x0 = max(0.0, bbox.top_left.x)
        y0 = max(0.0, bbox.top_left.y)
        x1 = x0 + bbox.width
        y1 = y0 + bbox.height

        self.bbox = pymupdf.Rect(x0, y0, x1, y1)

    def __deepcopy__(self, memo: dict):
        """
        Create a copy of this object.

        Returns
        -------
        PDFImage:
            Copy of the current object.
        """
        return PDFImage(
            page=self.page_idx, xref=self.xref, ext=self.ext, bbox=pymupdf.Rect(self.bbox)
        )

    def __str__(self) -> str:
        """Convert an instance to string."""
        description = f"Page: {self.page_idx}\n"
        description += f"Xref: {self.xref}\n"
        description += f"Box: {self.bbox}\n"
        description += f"Ext: {self.ext}\n"

        return description

    def translate(self, language: str):
        """
        Translate the content of this block to another language.

        Parameters
        ----------
        language: str
            International code of the target language [EN, DE, NL].
        """
        # !!! TODO !!!
        pass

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

    def scale(self, scale_factor: float = 1.0):
        """
        Change size of image with scaling.

        Parameters
        ----------
        scale_factor: float
            Scale factor in (0.0, 1.0]
        """
        assert 0 < scale_factor <= 1.0, "Incorrect scaling"

        # new parameters
        new_width = self.bbox.width * scale_factor
        new_height = self.bbox.height * scale_factor

        # shift a bit
        shift_x = (self.bbox.width - new_width) / 2
        # shift_y = (self.bbox.height - new_height) / 2

        new_box = pymupdf.Rect(
            self.bbox.x0 + shift_x,
            self.bbox.y0,
            self.bbox.x0 + shift_x + new_width,
            self.bbox.y0 + new_height,
        )

        self.update_bbox(new_bbox=new_box)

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
        PDFImage:
            The additional block as a result of split opertion.
        """
        # image can not be split
        return self

    def adjust_with_page(self, page_rect: pymupdf.Rect, shift_x: int, shift_y: int):
        """
        Scale the image and update bounding box so that image can be placed in the rectangle.

        Parameters
        ----------
        page_rect: pymupdf.Rect
            Rectangle that can not be crossed by the image.
        shift_x: int
            Shift from left and right sides in case when some space to border required.
        shift_y: int
            Shift from up and down sides in case when some space to border required.
        """
        # check containment, if image is already contained then no adjustment is required
        if page_rect.contains(self.bbox):
            return

        # if bbox width and height are smaller, then image just will be transfered on another page
        cond1 = self.bbox.height <= page_rect.height - 2 * shift_y
        cond2 = self.bbox.width <= page_rect.width - 2 * shift_x
        if cond1 and cond2:
            return

        # calculate the desired parameters
        desired_width = min(self.bbox.width, page_rect.width - 2 * shift_x)
        desired_height = min(self.bbox.height, page_rect.height - 2 * shift_y)

        # update bounding box
        new_box = pymupdf.Rect(
            self.bbox.top_left.x + shift_x,
            self.bbox.top_left.y + shift_y,
            self.bbox.top_left.x + desired_width,
            self.bbox.top_left.y + desired_height,
        )
        self.update_bbox(new_box)

    def get_filename(self) -> Path:
        """
        Get filename that contains this image.

        Returns
        -------
        str
            Path to file that contains this image.
        """
        file_name = str(self.xref) + "." + self.ext
        path = Path(__file__).parent.parent.joinpath(IMAGES_PATH, file_name)
        return path
