"""
Module to translate the whole PDF-document.

Author: Ivan Khrop
Date: 12.08.2024
"""
import pymupdf
from pdf_processing.page_processor import PageProcessor
from pdf_processing.utils import create_document, clear_images
from time import time

import argparse
from pathlib import Path

# ERRORS TO FIX !!! TODO !!!
# 1) Adjust blovk using pymupdf fake insertion. If there is an exception, then block must be larger and we need to extend hight !!!


def main():
    """Translate the whole document from arguments."""
    # get arguments
    parser = argparse.ArgumentParser(description="Arguments for translation.")
    parser.add_argument("-path", type=str, help="Path to .pdf document")
    parser.add_argument("-lang", type=str, help="Target language")

    args = parser.parse_args()

    # document name
    path_to_doc = args.path
    lang = args.lang

    # checks
    assert lang in ["EN", "DE", "NL", "RU"]

    # load document
    doc = pymupdf.open(path_to_doc)

    all_pages = dict()
    for page_id in range(doc.page_count):
        # load page
        page = doc.load_page(page_id)

        # process page
        start_time = time()
        redactor = PageProcessor(doc, page)
        redactor.translate_all(language=lang)
        # report
        print(f"Page {page_id} is finished. Time = {round(time() - start_time, 3)} sec.")
        print(50 * "=")
        print()
        # update dict
        all_pages.update(redactor.to_dict())

    # create a new document
    new_document = create_document(all_pages)

    # save new document
    path_to_save = path_to_doc.rstrip(".pdf") + "_translated_" + lang + ".pdf"
    new_document.save(path_to_save)

    # detele images
    path_to_main = Path(__file__).parent
    clear_images(path_to_main=path_to_main)


if __name__ == "__main__":
    main()
