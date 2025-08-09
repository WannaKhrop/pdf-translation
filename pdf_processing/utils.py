"""
Module contains functions that create and fill new document.

Author: Ivan Khrop
Date: 12.08.2024
"""
# pymupdf and additional structures
import pymupdf
import copy
from document_cell.image import PDFImage
from document_cell.table import PDFTable
from document_cell.text_block import PDFTextBlock

# hull to put text back
from hull.hull import Hull

# some useful contants
from pdf_processing.constants import (
    DEFAULT_FONT_SIZE,
    BASIC_SHIFT_BETWEEN_LINES,
    DEFAULT_FONT,
    IMAGES_PATH,
)
import os


def create_new_blank_page(document: pymupdf.Document, width: int, height: int) -> pymupdf.Page:
    """
    Create a new blank page for a document.

    Parameters
    ----------
    document: pymupdf.Document
        Document to add a new page
    width: int
        Width of a new page
    height: int
        Height of a new page

    Returns
    -------
    pymupdf.Page:
        A new created page
    """
    return document.new_page(width=width, height=height)


def is_line_intersected(
    line1: tuple[float, float], line2: tuple[float, float], percentage: float = 0.5
) -> bool:
    """
    Check if two lines have intersection.

    Parameters
    ----------
    line1: tuple[float, float]
        Line presented by 2 points (start, finish). Start < Finish.
    line2: tuple[float, float]
        Line presented by 2 points (start, finish). Start < Finish.
    percentage: float
        Percantage rate [0, 1] to chech how large the intersection area is
        with respect to the area of the smalles line.
    """
    # unpack
    s1, f1 = line1
    s2, f2 = line2

    # smallest_length
    smallest_length = min(f2 - s2, f1 - s1)

    # find intersection length considering cases
    intersection_length = 0.0
    if max(s1, s2) <= min(f1, f2):
        intersection_length = min(f1, f2) - max(s1, s2)

    return (intersection_length / smallest_length) >= percentage


def is_intersected(boxes: list[pymupdf.Rect], box: pymupdf.Rect, percentage: float = 0.5) -> bool:
    """
    Check if block is actually contained by any of blocks in the list.

    Parameters
    ----------
    boxes: list[pymupdf.Rect]
        List of boxes for check
    box:
        Box that is supposed to be contained
    percentage: float
        Percantage rate [0, 1] to chech how large the intersection area is
        with respect to the area of the target box.

    Returns
    -------
    bool:
        Returns True if intersection of the box with any other box in boxes list
        is larger than percentage.
        Otherwise, returns False
    """
    # https://pymupdf.readthedocs.io/en/latest/rect.html#
    target_area = box.get_area()
    for listed_box in boxes:
        # copy because intersect-function changes original objects
        box_copy, target_copy = pymupdf.Rect(listed_box), pymupdf.Rect(box)
        # get area of intersection
        intersection_area = box_copy.intersect(target_copy).get_area()

        if intersection_area / target_area > percentage:
            return True

    return False


def put_block_at_page_new(
    text_writer: pymupdf.TextWriter,
    block: PDFTable | PDFImage | PDFTextBlock,
    blocks_to_transpose: list[PDFTable | PDFImage | PDFTextBlock],
    page: pymupdf.Page,
    convex_hull: Hull,
    as_new_paragraph: bool,
) -> bool:
    """
    Put a block in text writer that later will add at a page.

    Parameters
    ----------
    textwriter: pymupdf.TextWriter
        Text Writer that memorize the written text
    block: PDFTable | PDFImage | PDFTextBlock
        Block that we try to add at a page.
    blocks_to_transpose: list[PDFTable | PDFImage | PDFTextBlock]
        Blocks that could not be placed at a page and must be moved to another one.
        Will be changed inside this method.
    page: pymupdf.Page
        Page that contains block to be added.
    convex_hull: Hull
        Hull to maintain the ordering of text at the page.
    as_new_paragraph: bool
        True, if we add a new paragraph
        False, if we want to add the resting part of the previous paragraph.

    Returns
    -------
    bool
        Returns True if block was placed in the text writer at least partially
        Returns False if block was not added in the text writer at all
    """
    # define a flag
    can_be_added_at_page = False
    block_to_transpose = None

    # find the highest point
    max_y_pos = convex_hull.find_segment_highest_point(block.bbox.x0, block.bbox.x1)

    if as_new_paragraph and max_y_pos <= max(
        block.bbox.top_left.y - BASIC_SHIFT_BETWEEN_LINES, 0.0
    ):
        # can be added freely because new paragraph is far enough
        box_to_fill = pymupdf.Rect(block.bbox)
        can_be_added_at_page = True

    elif not as_new_paragraph and max_y_pos < block.bbox.top_left.y:
        # can be added because new paragraph is not required
        box_to_fill = pymupdf.Rect(block.bbox)
        can_be_added_at_page = True

    else:
        # need to be shifted down
        # update position to write
        last_point = pymupdf.Point(0.0, 0.0)

        last_point.x = block.bbox.top_left.x
        last_point.y = max_y_pos + BASIC_SHIFT_BETWEEN_LINES

        # update box that will be filled.
        box_to_fill = pymupdf.Rect(
            last_point.x,
            last_point.y,
            block.bbox.width + last_point.x,
            block.bbox.height + last_point.y,
        )

        # update information about box inside the block
        block.update_bbox(pymupdf.Rect(box_to_fill))

    # check if we are out of page borders
    if box_to_fill.bottom_right.y > page.rect.height - BASIC_SHIFT_BETWEEN_LINES:
        # split the current block
        block_to_transpose = block.split(border=(page.rect.height - BASIC_SHIFT_BETWEEN_LINES))
        # check if we have something to save on this page
        can_be_added_at_page = block_to_transpose != block
        # update box_to_fill because original block could change.
        box_to_fill = pymupdf.Rect(block.bbox)
    else:
        # otherwise there is no border violation and we can add a block at the page
        can_be_added_at_page = True

    # if we have something to add, then just do that (Shia)
    if can_be_added_at_page:
        # check what is a type
        if type(block) is PDFTextBlock:
            # if it's a text
            # write text
            lines_left = text_writer.fill_textbox(
                rect=box_to_fill, text=block.text, font=block.font, fontsize=block.font_size
            )

            # adjust box_to_fill because we could write not the whole text or stop earlier
            box_to_fill = pymupdf.Rect(
                box_to_fill.top_left.x,
                box_to_fill.top_left.y,
                box_to_fill.bottom_right.x,
                text_writer.last_point.y,
            )
            # update convex hull
            convex_hull.insert_segment(box_to_fill.x0, box_to_fill.x1, box_to_fill.y1)

            # some lines are left
            if len(lines_left) > 0 and block_to_transpose is not None:
                # attach the rest of text to block that will be transposed
                extra_text = " ".join([elem[0] for elem in lines_left])
                block_to_transpose.text = extra_text + " " + block_to_transpose.text
                block_to_transpose.adjust_bbox()
            elif len(lines_left) > 0:
                # create a new block and recursively add it !!!
                # find the last written character
                point_to_start = pymupdf.Point(
                    box_to_fill.top_left.x, text_writer.last_point.y + block.space_margin
                )
                # create a new block
                extra_block = block.create_from_template(lines_left, point=point_to_start)

                # ENDLESS RECURSION POSSIBLE ????
                put_block_at_page_new(
                    text_writer=text_writer,
                    block=extra_block,
                    blocks_to_transpose=blocks_to_transpose,
                    page=page,
                    convex_hull=convex_hull,
                    as_new_paragraph=False,
                )

        elif type(block) is PDFTable:
            # fill the created table
            for cell, cell_text in zip(block.cells, block.content, strict=True):
                # write text
                lines_left = text_writer.fill_textbox(
                    rect=cell,
                    text=cell_text,
                    font=pymupdf.Font(DEFAULT_FONT),
                    fontsize=DEFAULT_FONT_SIZE,
                )
                print(lines_left)
                # assert len(lines_left) == 0, "Some lines were not added to the document"

            # adjust box_to_fill because we could write not the whole text or stop earlier
            box_to_fill = pymupdf.Rect(
                box_to_fill.top_left.x,
                box_to_fill.top_left.y,
                box_to_fill.bottom_right.x,
                text_writer.last_point.y,
            )
            # update convex hull
            convex_hull.insert_segment(box_to_fill.x0, box_to_fill.x1, box_to_fill.y1)

        elif type(block) is PDFImage:
            # if it's an image then we do not use TextWriter but put it directly at the page
            page.insert_image(rect=box_to_fill, filename=block.get_filename(), keep_proportion=True)

            # update convex hull
            convex_hull.insert_segment(box_to_fill.x0, box_to_fill.x1, box_to_fill.y1)

    else:
        # update convex hull
        convex_hull.insert_segment(box_to_fill.x0, box_to_fill.x1, box_to_fill.y1)

    # update position in convex hull for the transposing block !!!
    if block_to_transpose is not None:
        blocks_to_transpose.append(block_to_transpose)
        # update convex hull
        convex_hull.insert_segment(
            block_to_transpose.bbox.x0, block_to_transpose.bbox.x1, block_to_transpose.bbox.y1
        )

    return can_be_added_at_page


def create_page(
    document: pymupdf.Document,
    page: pymupdf.Page,
    all_blocks: list[PDFTable | PDFImage | PDFTextBlock],
):
    """
    Create a PDF-Page from blocks.

    Parameters
    ----------
    document: pymupdf.Document
        Document where page is added
    page: pymupdf.Page
        Page that must be filled
    all_blocks: list[PDFTable | PDFImage | PDFTextBlock]
        All content blocks that must be pu in this page
    """
    # We have a list of blocks that are sorted according to the following order (y-coord, x-coord)
    # for top left corner of the block.
    # We will place them at a new page(s) accoring to the following algorithm. Translation can cause
    # longer text than they originally were. Sometimes we have to insert additional pages !!!
    #
    # hull - list of all blocks that are already placed at the page. Empty at start.
    # blocks_to_transpose = [] - blocks that must be transposed to another page
    #
    # for each block in blocks:
    #   1) check if there is any intersection with hull
    #       1.1) No intersection - block can be places at the page !!!
    #       1.2) There is an intersection block must be shifted down. Calculate the shift and apply it.
    #            At this point there is no guarantee that block can be placed at the page
    #
    #   2) check if the block crosses the lower border of the page
    #       2.1) No violations of the lower border - block can be placed !!!
    #       2.2) There is a violation of the lower border. In this case block must be split
    #            in two blocks (call split method). If there is still something to add on the page,
    #            then we add it. The cut-off part is put to blocks_to_transpose.
    #
    #   3) If there is somethin for page placement => place it deending on the block type.
    #       3.1) Place TextBlock
    #
    #            Add block to hull to maintin the dynamics. We add all the time to shift other blocks.
    #
    #            Here some lines can be left uninserted because of mistakes in size estimation.
    #            In this case make a new block of them and put it recursively
    #
    #       3.2) Place TableBlock
    #            NOT USED
    #       3.3) Place ImageBlock
    #            Add block to hull to maintin the dynamics. We add all the time to shift other blocks.
    #
    # Save changes on this page.
    #
    # Check if we have something to transpose to another page (blocks_to_transpose):
    #   for each block in blocks_to_transpose:
    #       Shift this block up so that it can be placed at a new page starting from the upper border.
    #       => Raise the block up substracting a constant.
    #
    #   Create a new blank page in the document
    #
    #   Make a recursive call of this algorithm with (document, new_page, blocks_to_transpose)
    #   BE AWARE OF ENDLESS RECURSION !!! must not happen but keep this case in mind !!!

    # sort blocks according to their y-coordinate on the page
    all_blocks.sort(key=lambda elem: (elem.bbox.top_left.y, elem.bbox.top_left.x))

    # write first block to maintain position
    blocks_to_transpose: list[PDFTable | PDFImage | PDFTextBlock] = []

    # define convex hull
    hull = Hull(start=page.rect.x0, end=page.rect.x1)

    for block in all_blocks:
        # make a copy because we do not want to change an original block
        block = copy.deepcopy(block)

        # initialize a text writer
        text_writer = pymupdf.TextWriter(page_rect=page.rect)

        # put block at page
        try:
            put_block_at_page_new(
                text_writer=text_writer,
                block=block,
                blocks_to_transpose=blocks_to_transpose,
                page=page,
                convex_hull=hull,
                as_new_paragraph=True,
            )
        except Exception as error:
            print(block)
            print(error)
            print(50 * "=")

        # write changes to page
        if type(block) is PDFTextBlock:
            color = block.get_color_as_seq()
            text_writer.write_text(page, color=color)
        else:
            text_writer.write_text(page)

        # for debugging
        # hull.draw()

        """
        save = input('Write save to save: ')
        if save == "save":
            break
        """

    # if we have something to move on another page
    if len(blocks_to_transpose) > 0:
        # shift all the blocks up
        # go over all the resting blocks and copy them + shift them
        delta_y = page.rect.height

        # find the shift
        for block in blocks_to_transpose:
            delta_y = min(delta_y, block.bbox.top_left.y - BASIC_SHIFT_BETWEEN_LINES)

        # update all blocks
        for block in blocks_to_transpose:
            new_box = pymupdf.Rect(
                block.bbox.top_left.x,
                block.bbox.top_left.y - delta_y,
                block.bbox.bottom_right.x,
                block.bbox.bottom_right.y - delta_y,
            )
            block.update_bbox(new_box)

        # create a new page
        new_page = create_new_blank_page(
            document=document, width=page.rect.width, height=page.rect.height
        )

        # recursive call
        create_page(document=document, page=new_page, all_blocks=blocks_to_transpose)


def create_document(
    pages_with_content: dict[
        int, tuple[int, int, list[PDFTable], list[PDFImage], list[PDFTextBlock]]
    ],
) -> pymupdf.Document:
    """
    Create a new document from pages with content.

    Parameters
    ----------
    pages_with_content: dict[int, tuple[int, int, list[PDFTable], list[PDFImage], list[PDFTextBlock]]]
        Dictionary where each page has width and height and additionally own blocks with tables, pictures and texts
    """
    new_document = pymupdf.open()

    # go over all pages
    for page_id in pages_with_content.keys():
        # get content
        width, height, tables, images, texts = pages_with_content[page_id]

        # create new page
        new_page = create_new_blank_page(document=new_document, width=width, height=height)

        # place all blocks in one list and sort it according to the position on the page
        all_blocks = []
        all_blocks.extend(tables)
        all_blocks.extend(images)
        all_blocks.extend(texts)

        # create a new page
        create_page(document=new_document, page=new_page, all_blocks=all_blocks)

    return new_document


def clear_images(path_to_main: str):
    """
    Delete all files in images directory.

    Parameters
    ----------
    path_to_main: str
        Path to main.py because images are located in the same directory
    """
    path = os.path.join(path_to_main, IMAGES_PATH)
    all_files = [file for file in os.listdir(path=path)]
    for file in all_files:
        os.remove(os.path.join(path, file))
