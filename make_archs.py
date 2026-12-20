#!/usr/bin/env python3
"""Make the architecture files for Parts 1 and 2 of the study.

It copies the two given architecture files and changes only:
  - the length of the single wire type (and its sb / cb switch patterns), and
  - the Fc values of the logic block (clb). The io block keeps Fc = 0.15.

Usage:
  python3 make_archs.py --src <folder with the two given .xml files> --out archs
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

FULL_XML = "k6_N10_40nm.xml"
SPARSE_XML = "k6_N10_sparse_crossbar_40nm.xml"

WIRE_LENGTHS = [1, 2, 4, 8, 16]                       # Part 1
FC_VALUES = [("fc015", 0.15), ("fc050", 0.5), ("fc100", 1.0)]  # Part 2


def set_wire_length(text, length):
    """Set the length of the only <segment> and switch at every point it passes."""
    segments = re.findall(r"<segment\b.*?</segment>", text, flags=re.S)
    if len(segments) != 1:
        sys.exit(f"Expected 1 <segment>, found {len(segments)}")
    old = segments[0]
    new = re.sub(r'length="\d+"', f'length="{length}"', old, count=1)
    # A wire of length L passes L+1 switch blocks and L connection blocks.
    sb = " ".join(["1"] * (length + 1))
    cb = " ".join(["1"] * length)
    new = re.sub(r'(<sb type="pattern">).*?(</sb>)', rf"\g<1>{sb}\g<2>", new)
    new = re.sub(r'(<cb type="pattern">).*?(</cb>)', rf"\g<1>{cb}\g<2>", new)
    return text.replace(old, new)


def set_clb_fc(text, fc_in, fc_out):
    """Set Fc of the clb tile only (the io tile keeps its own Fc)."""
    tiles = re.findall(r'<tile name="clb".*?</tile>', text, flags=re.S)
    if len(tiles) != 1:
        sys.exit(f"Expected 1 clb <tile>, found {len(tiles)}")
    old_tile = tiles[0]
    fc_lines = re.findall(r"<fc\b[^>]*/>", old_tile)
    if len(fc_lines) != 1:
        sys.exit(f"Expected 1 <fc> in the clb tile, found {len(fc_lines)}")
    new_fc = f'<fc in_type="frac" in_val="{fc_in}" out_type="frac" out_val="{fc_out}"/>'
    new_tile = old_tile.replace(fc_lines[0], new_fc)
    return text.replace(old_tile, new_tile)


def update_header(text, length, fc):
    """Keep the summary line at the top of the file true."""
    return re.sub(
        r"Routing architecture: L = \d+, fc_in = [\d.]+, fc_out = [\d.]+",
        f"Routing architecture: L = {length}, fc_in = {fc}, fc_out = {fc}",
        text,
        count=1,
    )


def make_variant(base_text, length, fc):
    text = set_wire_length(base_text, length)
    text = set_clb_fc(text, fc, fc)
    text = update_header(text, length, fc)
    ET.fromstring(text)  # stops with an error if the XML is broken
    return text


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    print("wrote", path)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", default=".", help="folder with the two given .xml files")
    parser.add_argument("--out", default="archs", help="output folder")
    args = parser.parse_args()

    with open(os.path.join(args.src, FULL_XML)) as f:
        full = f.read()
    with open(os.path.join(args.src, SPARSE_XML)) as f:
        sparse = f.read()

    # The two given files, unchanged, to check VPR against the handout's frisc example.
    write(os.path.join(args.out, "given", FULL_XML), full)
    write(os.path.join(args.out, "given", SPARSE_XML), sparse)

    # Part 1: sparse crossbar, one wire type, length 1 to 16, Fc = 0.15.
    for length in WIRE_LENGTHS:
        write(os.path.join(args.out, "part1", f"sparse_L{length}.xml"),
              make_variant(sparse, length, 0.15))

    # Part 2(a): full crossbar, length 4. Part 2(b): sparse crossbar, length 4.
    for tag, fc in FC_VALUES:
        write(os.path.join(args.out, "part2a", f"full_L4_{tag}.xml"),
              make_variant(full, 4, fc))
        write(os.path.join(args.out, "part2b", f"sparse_L4_{tag}.xml"),
              make_variant(sparse, 4, fc))

    print("\nNote: part1/sparse_L4.xml and part2b/sparse_L4_fc015.xml are the same "
          "architecture. run_sweep.py runs it only once and reuses the result.")


if __name__ == "__main__":
    main()
