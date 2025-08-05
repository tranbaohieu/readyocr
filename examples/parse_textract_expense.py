import argparse
import json
import os
from uuid import uuid4

import fitz
from PIL import Image

from readyocr.entities import Field, Invoice, LineItem, LineItemGroup
from readyocr.parsers.textract_parser import load_expense
from readyocr.utils.visualize import draw_bbox, draw_textbox

COLOR_DICT = {
    Field: [0, 255, 0],
}


def parse_args():
    parser = argparse.ArgumentParser(description="Parse response from Textract.")
    parser.add_argument("--document", default=None, help="document file path")
    parser.add_argument(
        "--json", required=True, type=str, help="textract response json file path"
    )
    parser.add_argument("--visualize", default=None, help="output visualize directory")
    args = parser.parse_args()
    return args


def main():
    args = parse_args()

    if args.visualize is not None:
        saved_dir = os.path.join(args.visualize, str(uuid4()))
        os.makedirs(saved_dir, exist_ok=True)

    with open(args.json, "r") as f:
        response = json.load(f)

    document = load_expense(response)

    images = None
    if args.document.endswith(".pdf"):
        pdf_doc = fitz.open(args.document)
        images = []
        for page in pdf_doc:  # iterate through the pages
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False)
            images.append(Image.frombytes("RGB", [pix.width, pix.height], pix.samples))
    else:
        images = [Image.open(args.document)]

    bbox_images = [x.copy() for x in images]
    text_images = [x.copy() for x in images]

    for page in document.pages:
        page.width = images[page.page_number - 1].width
        page.height = images[page.page_number - 1].height

    for invoice in document.invoices:
        for field in invoice.fields:
            page_number = field.page_number

            bbox_images[page_number - 1] = draw_bbox(
                image=bbox_images[page_number - 1],
                bbox=field,
                fill_color=COLOR_DICT[field.__class__],
                outline_color=COLOR_DICT[field.__class__],
                opacity=0.2,
            )

            text_images[page_number - 1] = draw_textbox(
                image=text_images[page_number - 1],
                textbox=field,
                custom_text=field.type,
                padding=1,
                true_font_path="../fonts/arial.ttf",
                font_size=20,
            )

        for line_item_group in invoice.line_item_groups:
            for line_item in line_item_group:
                for field in line_item:
                    page_number = field.page_number

                    bbox_images[page_number - 1] = draw_bbox(
                        image=bbox_images[page_number - 1],
                        bbox=field,
                        fill_color=COLOR_DICT[field.__class__],
                        outline_color=COLOR_DICT[field.__class__],
                        opacity=0.2,
                    )

                    text_images[page_number - 1] = draw_textbox(
                        image=text_images[page_number - 1],
                        textbox=field,
                        custom_text=field.type,
                        padding=1,
                        true_font_path="../fonts/arial.ttf",
                    )

    if args.visualize is not None:
        for idx, (bbox_image, text_image) in enumerate(zip(bbox_images, text_images)):
            bbox_image.save(os.path.join(saved_dir, f"bbox_{idx}.png"))
            text_image.save(os.path.join(saved_dir, f"text_{idx}.png"))
            print(f"Saved visualize to {saved_dir}")

    print(document)
    print(len(document.invoices))
    with open(os.path.join(saved_dir, "output.json"), "w") as f:
        json.dump(document.export_json(), f, indent=4)


main()

# python parse_textract_expense.py --document data/textract_invoice.png --json data/textract_invoice.json --visualize debugs/
# python parse_textract_expense.py --document data/textract_receipt.jpeg --json data/textract_receipt.json --visualize debugs/
