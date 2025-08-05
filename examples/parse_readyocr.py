import argparse
import json
import os
from uuid import uuid4

import fitz
from PIL import Image

from readyocr.entities import Cell, Key, Line, MergedCell, Table, Value, Word
from readyocr.parsers.readyocr_parser import load
from readyocr.utils.visualize import draw_bbox, draw_textbox

COLOR_DICT = {
    Line: [192, 192, 192],
    Cell: [0, 255, 0],
    Key: [0, 0, 255],
    Value: [255, 0, 0],
}


def parse_args():
    parser = argparse.ArgumentParser(description="Parse response from ReadyOCR.")
    parser.add_argument("--document", default=None, help="document file path")
    parser.add_argument(
        "--json", required=True, type=str, help="ReadyOCR response json file path"
    )
    parser.add_argument("--visualize", default=None, help="output visualize directory")
    args = parser.parse_args()
    return args


def main():
    args = parse_args()
    print(args)

    if args.visualize is not None:
        saved_dir = os.path.join(args.visualize, str(uuid4()))
        os.makedirs(saved_dir, exist_ok=True)

    with open(args.json, "r") as f:
        response = json.load(f)

    # TODO: finish load function, please refer to Textract Package
    document = load(response)

    # TODO: add visualize
    if args.document is None:
        images = [None]
    elif args.document.endswith(".pdf"):
        pdf_doc = fitz.open(args.document)
        images = []
        for page in pdf_doc:  # iterate through the pages
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False)
            images.append(Image.frombytes("RGB", [pix.width, pix.height], pix.samples))
    elif args.document.endswith(".jpg") or args.document.endswith(".png"):
        images = [Image.open(args.document)]

    for idx, page in enumerate(document.pages):
        if images[idx] is None:
            if page.height is None or page.width is None:
                normalized_width = max(
                    (item.bbox.x + item.bbox.width for item in page.descendants)
                )
                normalized_height = max(
                    (item.bbox.y + item.bbox.height for item in page.descendants)
                )
                width = 1000
                height = int(normalized_height / normalized_width * width)
            else:
                width = page.width
                height = page.height
            bbox_image = Image.new("RGB", (height, width), (255, 255, 255))
            text_image = Image.new("RGB", (height, width), (255, 255, 255))
        else:
            width, height = images[idx].size
            bbox_image = images[idx]
            text_image = images[idx]

        print("Number of word\t", len(page.descendants.filter_by_class(Word)))
        print("Number of line\t", len(page.descendants.filter_by_class(Line)))
        print("Number of table\t", len(page.descendants.filter_by_class(Table)))
        print("Number of cell\t", len(page.descendants.filter_by_class(Cell)))
        print(
            "Number of merged cell\t", len(page.descendants.filter_by_class(MergedCell))
        )
        print("Number of key\t", len(page.descendants.filter_by_class(Key)))
        print("Number of value\t", len(page.descendants.filter_by_class(Value)))

        print(f"width {width}, height {height}")

        for item in page.descendants:
            if item.__class__ in COLOR_DICT:
                bbox_image = draw_bbox(
                    image=bbox_image,
                    bbox=item,
                    fill_color=COLOR_DICT[item.__class__],
                    outline_color=COLOR_DICT[item.__class__],
                    opacity=0.2,
                )

        for item in page.descendants.filter_by_class(Line):
            text_image = draw_textbox(
                image=text_image,
                textbox=item,
                padding=1,
                true_font_path="../fonts/arial.ttf",
            )

        if args.visualize is not None:
            bbox_image.save(f"{saved_dir}/{idx}_bbox.png")
            text_image.save(f"{saved_dir}/{idx}_text.png")

            print(f"Saved visualize to {saved_dir}")

    saved_result_path = os.path.join(saved_dir, "output.json")
    print(f"Saved result to {saved_result_path}")
    with open(saved_result_path, "w") as f:
        json.dump(document.export_json(), f, indent=4)


if __name__ == "__main__":
    main()


# python parse_readyocr.py --document data/paystub.jpg --json data/readyocr.json --visualize debugs/
# python parse_readyocr.py --document data/textract_invoice.png --json data/readyocr_invoice.json --visualize debugs/
