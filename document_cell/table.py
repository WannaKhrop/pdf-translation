"""
The module describes the PDFTable structure, which contains information about a table block in a PDF-document.

Author: Ivan Khrop
Date: 01.08.2024
"""

import pymupdf
from translator.translator import query


class PDFTable:
    """
    Class represents one table in a document.

    Attributes
    ----------
    n_rows: int
         Number of rows
    n_cols: int
         Number of columns
    bbox: pymupdf.Rect
        Box where table is stored
    cells: list[pymupdf.Rect]
        All cells of the table
    content: list[str]
        Content of each cell in the table
    """

    def __init__(
        self,
        n_rows: int = 0,
        n_cols: int = 0,
        box: pymupdf.Rect | None = None,
        cells: list[pymupdf.Rect] | None = None,
        content: list[str] | None = None,
        table: pymupdf.table.Table | None = None,
    ):
        """Create a new instance."""
        if table is not None:
            table_content = table.extract()

            self.n_rows = table.row_count
            self.n_cols = table.col_count
            self.bbox = pymupdf.Rect(table.bbox)
            self.cells = []

            # because cells are stored as columns
            for i in range(self.n_rows):
                for j in range(self.n_cols):
                    index = j * self.n_rows + i
                    self.cells.append(pymupdf.Rect(table.cells[index]))

            self.content = [
                table_content[i][j] for i in range(self.n_rows) for j in range(self.n_cols)
            ]

        else:
            self.n_rows = n_rows
            self.n_cols = n_cols
            self.bbox = pymupdf.Rect(box) if box is not None else pymupdf.Rect(0, 0, 0, 0)
            self.cells = [pymupdf.Rect(cell) for cell in cells] if cells is not None else list()
            self.content = content.copy() if content is not None else list()

    def __deepcopy__(self, memo: dict):
        """
        Create a copy of this object.

        Returns
        -------
        PDFTable:
            Copy of the current object.
        """
        return PDFTable(
            n_rows=self.n_rows,
            n_cols=self.n_cols,
            box=self.bbox,
            cells=self.cells,
            content=self.content,
        )

    def __str__(self) -> str:
        """Convert an instance to string."""
        description = f"Table with {self.n_rows} rows and {self.n_cols} columns\n"
        description += f"Box: {self.bbox}\n"
        description += f"Content: {self.content}\n"
        description += f"Cells: {self.cells}\n"

        return description

    def translate(self, language: str):
        """
        Translate the content of this block to another language.

        Parameters
        ----------
        language: str
            International code of the target language [EN, DE, NL].
        """
        # here we need to translate every cell separately
        self.content = [query(text, language) for text in self.content]

    def update_bbox(self, new_bbox: pymupdf.Rect):
        """
        Update bbox field of the instance.

        This update means only vertical shift.

        Parameters
        ----------
        new_bbox: pymupdf.Rect
            New value of bounding box for this block.
        """
        delta_y = new_bbox.top_left.y - self.bbox.top_left.y

        self.bbox = pymupdf.Rect(new_bbox)
        # fill the created table
        for i, cell in enumerate(self.cells):
            # update cell adding delta_y
            self.cells[i] = pymupdf.Rect(
                cell.top_left.x,
                cell.top_left.y + delta_y,
                cell.bottom_right.x,
                cell.bottom_right.y + delta_y,
            )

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
        PDFTable :
            The additional block as a result of split opertion.
        """
        # if border does not actually split the block
        if border > self.bbox.bottom_right.y or border < self.bbox.top_left.y:
            return self

        # define a generator that returns the index of the first element for each row
        idxs = range(0, self.n_rows * self.n_cols, self.n_cols)

        # go over all lines and identify which line is
        for idx in idxs:
            if self.cells[idx].top_left.y <= border and border <= self.cells[idx].bottom_right.y:
                break

        # if it's the first line then move the whole table
        if idx == 0:
            return self

        # create a new PDFTable instance:
        new_table_block = PDFTable(
            n_rows=self.n_rows - (idx // self.n_cols),
            n_cols=self.n_cols,
            box=pymupdf.Rect(self.cells[idx].top_left, self.bbox.bottom_right),
            cells=self.cells[idx:],
            content=self.content[idx:],
        )

        # update the current block
        self.bbox = pymupdf.Rect(
            self.bbox.top_left.x,
            self.bbox.top_left.y,
            self.bbox.top_left.x + self.bbox.width,
            self.cells[idx].top_left.y,
        )

        # cut off the content
        self.cells = self.cells[:idx]
        self.content = self.content[:idx]
        self.n_rows = idx // self.n_cols

        return new_table_block
