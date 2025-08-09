"""
Streamlit app to translate PDF-documents to another languages.

Author: Ivan Khrop
Date: 14.08.2024
"""
# imports
import streamlit as st
from streamlit_pdf_viewer import pdf_viewer
import pymupdf
from pdf_processing.page_processor import PageProcessor
from pdf_processing.utils import create_document


# in case of processing the same document within one run of streamlit
# function to process pdf-pages
@st.cache_resource
def translate_document(
    doc_name: str, lang: str, page_id: int, _doc: pymupdf.Document
) -> pymupdf.Document:
    """
    Process the provided document according to the prompt.

    Parameters
    ----------
    doc_name: str
        Name to hash the current state.
    doc: pymupdf.Document
        Document to process.
    lang: str
        Language for translation.
    page: int
        Page to translate.

    Returns
    -------
    pymupdf.Document
        Translated page as document.
    """
    # load page
    page = _doc.load_page(page_id)

    # process page
    redactor = PageProcessor(_doc, page)
    redactor.translate_all(language=lang)

    # create a document
    new_doc = create_document(pages_with_content=redactor.to_dict())

    return new_doc


# set the title and some initial information
st.set_page_config(layout="wide")
st.title("PDF-Translation using LLAMA3")
st.write(
    "This app uses LLAMA3 model to translate document to another language."
    "More information about LLAMA3 can be found [here](https://ai.meta.com/blog/meta-llama-3/)"
)

# upload a pdf file
st.write("Upload a PDF file that you want to translate.")
uploaded_file = st.file_uploader("Choose a PDF document...", type=["pdf"])

# option to select a prompt from the list
languages = {"English": "EN", "German": "DE", "Dutch": "NL"}
lang = st.selectbox(
    label="Select language the document must be translated to", options=languages, index=None
)

# run the demo
if uploaded_file is not None and lang is not None:
    # session state update
    if "file_name" not in st.session_state or st.session_state.file_name != uploaded_file.name:
        st.session_state.file_name = uploaded_file.name
        st.session_state.original_page_idx = 1

    # create a document
    # uploaded_file.seek(0,0)
    uploaded_file_bytes = uploaded_file.read()
    document = pymupdf.Document(stream=uploaded_file_bytes, filetype="pdf")
    n_pages = document.page_count

    # translate document
    translated_doc = translate_document(
        doc_name=st.session_state.file_name,
        _doc=document,
        lang=languages[lang],
        page_id=st.session_state.original_page_idx - 1,
    )

    # current page of document
    st.write(f"Page {st.session_state.original_page_idx} / {n_pages}")

    # create buttons for navigation
    button_left_original, button_right_original = st.columns(2)
    with button_left_original:
        go_left_original = st.button(label="<<", key="go left original", use_container_width=False)

    with button_right_original:
        go_right_original = st.button(
            label=r"\>>", key="go right original", use_container_width=False
        )

    # go left or go right
    if go_left_original:
        # switch page
        st.session_state.original_page_idx -= 1
        st.session_state.original_page_idx = (
            1 if st.session_state.original_page_idx < 1 else st.session_state.original_page_idx
        )
        # new page -> count from 1
        st.session_state.translated_page_idx = 1
        st.rerun()
    elif go_right_original:
        # switch page
        st.session_state.original_page_idx += 1
        st.session_state.original_page_idx = (
            n_pages
            if st.session_state.original_page_idx > n_pages
            else st.session_state.original_page_idx
        )
        # new page -> count from 1
        st.session_state.translated_page_idx = 1
        st.rerun()

    # translated page
    st.header("Translated Page")
    pdf_viewer(input=translated_doc.tobytes())
