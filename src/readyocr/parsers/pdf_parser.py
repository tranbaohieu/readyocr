import io
import pathlib
from collections.abc import Iterable
from typing import Union
from uuid import uuid4


import fitz
from PIL import Image as PILImage
from PIL import ImageChops
from pypdf import PdfReader, PdfWriter

from readyocr.entities import (
    Block,
    BoundingBox,
    Document,
    Line,
    Character,
    Page,
)


MINIMUM_SIZE = 1600


class PDFData:
    def __init__(self, pdf_content, last_page, load_image, remove_text):
        self.load_image = load_image
        self.pdf_content = pdf_content
        self.last_page = last_page
        self.remove_text = remove_text

        pdf_writer = PdfWriter()
        pdf_reader = PdfReader(io.BytesIO(self.pdf_content))
        for page_number, page in enumerate(pdf_reader.pages, start=1):
            if self.last_page and page_number > self.last_page:
                break
            pdf_writer.add_page(page)
        pdf_writer.remove_text()
        # Save the modified PDF content to a new BytesIO object
        pdf_output = io.BytesIO()
        pdf_writer.write(pdf_output)
        pdf_output.seek(0)  # Reset the stream position to the beginning
        self.none_pdf_content = pdf_output.getvalue()

        self.document = self._gen_document()

    def _gen_document(self):
        document = Document()
        pdf_doc = fitz.open(stream=self.pdf_content)
        none_pdf_doc = fitz.open(stream=self.none_pdf_content)

        for page_number, (pdf_page, none_pdf_page) in enumerate(zip(pdf_doc, none_pdf_doc), start=1):
            if self.last_page and page_number > self.last_page:
                break
            
            fonts = pdf_page.get_fonts()
            error_font = False
            for font in fonts:
                # check miss information font
                for attr in font:
                    if attr == '':
                        error_font = True
                        break
            
            rawdict = pdf_page.get_text('rawdict')
            page = Page(
                page_number=page_number, width=rawdict.get('width'), height=rawdict.get('height')
            )

            zoom = max(1, int(MINIMUM_SIZE / min(rawdict.get('width'), rawdict.get('height'))))
            mat = fitz.Matrix(zoom, zoom)
            
            image = None
            none_image = None
            if self.load_image:
                pix = pdf_page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
                image = PILImage.frombytes("RGB", [pix.width, pix.height], pix.samples)

                none_pix = none_pdf_page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
                none_image = PILImage.frombytes("RGB", [none_pix.width, none_pix.height], none_pix.samples)

                if self.remove_text and not error_font:
                    if none_image:
                        page.image = none_image
                        page.width = none_image.size[0]
                        page.height = none_image.size[1]
                else:
                    if image:
                        page.image = image
                        page.width = image.size[0]
                        page.height = image.size[1]
                    
            if not self.remove_text and not error_font:
                pdf_blocks = rawdict.get('blocks')
                for pdf_block in pdf_blocks:
                    if pdf_block is not None:
                        pdf_lines = pdf_block.get('lines', [])
                        for pdf_line in pdf_lines:
                            pdf_spans = pdf_line.get('spans', [])
                            for pdf_span in pdf_spans:
                                bbox = self._parse_bbox(pdf_span, page, zoom)
                                if bbox is None:
                                    continue
                                line = Line(
                                    id=str(uuid4()),
                                    bbox=self._parse_bbox(pdf_span, page, zoom),
                                    text="",
                                    confidence=1,
                                )
                                pdf_chars = pdf_span.get('chars', [])
                                for pdf_char in pdf_chars:
                                    bbox = self._parse_bbox(pdf_char, page, zoom)
                                    if bbox is None:
                                        continue

                                    character = Character(
                                        id=str(uuid4()),
                                        bbox=self._parse_bbox(pdf_char, page, zoom),
                                        text=pdf_char.get('c'),
                                        confidence=1,
                                    )
                                    
                                    line.add(character)
                                line.text = ''.join([i.text for i in sorted(line.children.filter_by_class(Character), key=lambda i: i.bbox.x)])
                                page.add(line)

                if image and none_image:
                    self.check_invisible_character(page, image, none_image)
            
            document.add(page)

        return document
    
    def check_invisible_character(self, page, image, non_text_image):
        # check different image between image and non_text_image
        diff_image = ImageChops.difference(image, non_text_image).convert("L")
        for character in page.descendants.filter_by_class(Character):
            character.metadata["invisible"] = self._is_invisible(character, diff_image)

    def _is_invisible(self, character, diff_image):
        xmin = int(character.bbox.xmin * diff_image.size[0])
        ymin = int(character.bbox.ymin * diff_image.size[1])
        xmax = int(character.bbox.xmax * diff_image.size[0])
        ymax = int(character.bbox.ymax * diff_image.size[1])
        
        cropped_diff_image = diff_image.crop((xmin, ymin, xmax, ymax))
        return cropped_diff_image.getbbox() is None

    def _parse_bbox(self, item, page, zoom):
        bbox = item.get('bbox') 
        if bbox is None:
            return None
        
        xmin = float(bbox[0] * zoom / page.width)
        ymin = float(bbox[1] * zoom / page.height)
        xmax = float(bbox[2] * zoom / page.width)
        ymax = float(bbox[3] * zoom / page.height)
        width = xmax - xmin
        height = ymax - ymin

        # check if bbox outside of page
        if xmin > 1 or xmin < 0:
            return None
        if ymin > 1 or ymin < 0:
            return None
        if xmax > 1 or xmax < 0:
            return None
        if ymax > 1 or ymax < 0:
            return None

        return BoundingBox(
            x=min(1, max(0, xmin)),
            y=min(1, max(0, ymin)),
            width=min(1, max(0, width)),
            height=min(1, max(0, height)),
        )
    

def load(
    pdf_file: Union[pathlib.PurePath, str, bytes],
    last_page: int = None,
    load_image=False,
    remove_text=False,
) -> Document:
    """
    Load a PDF file into a Document object.

    :param pdf_file: Either a file path or a bytes object for the PDF file to be worked on.
    :type pdf_file: Union[pathlib.PurePath, str, bytes]
    :param last_page: The last page to be loaded, defaults to None
    :type last_page: int, optional
    :param load_image: if the image is loaded, defaults to False
    :type load_image: bool, optional
    :param remove_text: if the text is removed, defaults to False
    :type remove_text: bool, optional
    :return: A Document object
    :rtype: Document
    """
    if isinstance(pdf_file, pathlib.PurePath):
        pdf_file = str(pdf_file)

    if isinstance(pdf_file, str):
        with open(pdf_file, "rb") as fp:
            pdf_content = fp.read()
    elif isinstance(pdf_file, bytes):
        pdf_content = pdf_file
    else:
        raise TypeError("pdf_file must be a file path or a file-like object.")

    pdf_data = PDFData(pdf_content, last_page, load_image, remove_text)

    document = pdf_data.document 
    return document
