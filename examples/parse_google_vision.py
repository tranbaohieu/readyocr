import argparse
import json
import os
from uuid import uuid4

from PIL import Image

from readyocr.entities import Character, Word
from readyocr.parsers.google_vision_parser import load
from readyocr.utils.visualize import draw_bbox, draw_textbox

COLOR_DICT = {Character: [192, 192, 192], Word: [0, 255, 0]}


def parse_args():
    parser = argparse.ArgumentParser(description="Parse response from ReadyOCR.")
    parser.add_argument(
        "--document", default="data/paystub.jpg", help="document file path"
    )
    parser.add_argument(
        "--json",
        default="data/google-vision.json",
        type=str,
        help="ReadyOCR response json file path",
    )
    parser.add_argument(
        "--visualize", default='debugs', help="output visualize directory"
    )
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

    # TODO: add visualize
    if args.document is None:
        image = None
    elif args.document.endswith(".jpg") or args.document.endswith(".png"):
        image = Image.open(args.document)

    document = load(response=response)
    for idx, page in enumerate(document.pages):
        page.image = image
        width, height = page.width, page.height
        bbox_image = page.image.convert("RGBA")
        text_image = page.image.convert("RGBA")

        print("Number of word\t", len(page.descendants.filter_by_class(Word)))
        print("Number of line\t", len(page.descendants.filter_by_class(Character)))
        print(f"width {width}, height {height}")

        for item in page.descendants.filter_by_class(Word):
            if item.__class__ in COLOR_DICT:
                bbox_image = draw_bbox(
                    image=bbox_image,
                    bbox=item,
                    fill_color=COLOR_DICT[item.__class__],
                    outline_color=COLOR_DICT[item.__class__],
                    opacity=0.2,
                )

        for item in page.descendants.filter_by_class(Word):
            text_image = draw_textbox(
                image=text_image,
                textbox=item,
                padding=1,
                # true_font_path="../fonts/arial.ttf",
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


# python parse_google_vision.py --document data/23LA46.png --json data/23LA46.json --visualize debugs/
