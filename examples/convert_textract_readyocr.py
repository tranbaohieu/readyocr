import argparse
import json
import os

from readyocr.parsers.textract_parser import load


def parse_args():
    parser = argparse.ArgumentParser(description="Parse response from Textract.")
    parser.add_argument("--input", "-i", required=True, help="input file path")
    parser.add_argument(
        "--output", "-o", required=True, type=str, help="output file path"
    )
    args = parser.parse_args()
    return args


def main():
    args = parse_args()

    with open(args.input, "r") as f:
        response = json.load(f)

    document = load(response)

    with open(args.output, "w") as f:
        json.dump(document.export_json(), f, indent=4)


main()

# python convert_textract_readyocr.py --input data/textract.json --output debugs/readyocr.json
