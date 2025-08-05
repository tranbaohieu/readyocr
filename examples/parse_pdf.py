import argparse
import json
import os
from uuid import uuid4
from tqdm import tqdm

from readyocr.entities import Character, Line
from readyocr.parsers.pdf_parser import load
from readyocr.utils.visualize import draw_bbox, draw_textbox


def parse_args():
    parser = argparse.ArgumentParser(description="Parse response from ReadyOCR.")
    parser.add_argument("--input", "-i", required=True, help="document file path")
    parser.add_argument(
        "--output",
        "-o",
        default="debugs/",
        required=False,
        help="output visualize directory",
    )
    args = parser.parse_args()
    return args


def main():
    args = parse_args()

    saved_dir = os.path.join(args.output, str(uuid4()))
    os.makedirs(saved_dir, exist_ok=True)

    with open(args.input, "rb") as fp:
        document = load(fp.read(), last_page=1, load_image=True, remove_text=False)

    for idx, page in enumerate(document.pages):
        image = page.image.copy()
        if image:
            for item in tqdm(page.descendants.filter_by_class(Character)):
                if item.metadata is not None and item.metadata.get("invisible"):
                    image = draw_bbox(
                        image=image,
                        bbox=item,
                        fill_color=[128, 0, 0],
                        outline_color=[128, 0, 0],
                    )
                    # image = draw_textbox(
                    #     image=image,
                    #     textbox=item,
                    #     padding=1,
                    #     # true_font_path="../fonts/arial.ttf",
                    #     outline_color=(0, 128, 0),
                    # )
                else:
                    image = draw_bbox(
                        image=image,
                        bbox=item,
                        fill_color=[0, 128, 0],
                        outline_color=[0, 128, 0],
                    )
                    # image = draw_textbox(
                    #     image=image,
                    #     textbox=item,
                    #     padding=1,
                    #     true_font_path="../fonts/arial.ttf",
                    #     outline_color=(0, 0, 128),
                    # )

            saved_image_path = f"{saved_dir}/{idx+1}.png"
            print("Saved image:", saved_image_path)
            image.save(saved_image_path)

    saved_json_path = f"{saved_dir}/document.json"
    print("Saved json:", saved_json_path)
    with open(saved_json_path, "w") as fp:
        json.dump(document.export_json(), fp, indent=4)


if __name__ == "__main__":
    main()

# python parse_pdf.py -i 'data/invoice.pdf'
