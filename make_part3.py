#!/usr/bin/env python3
"""Make the Part 3 (optimization study) candidate architectures.

Every candidate starts from the given sparse-crossbar file and changes only what
the handout allows: Fc, wire types (lengths and their share of the tracks), where
along a wire there are switches (sb / cb patterns), the switch block type, and the
wire R / C options:
  narrow (ii):  Rmetal x 2,    Cmetal x 0.6
  wide (i):     Rmetal x 0.4,  Cmetal x 1.2
  upper (iii):  Rmetal x 0.25, Cmetal x 1.0   (at most 15% of the tracks)

Usage:
  python3 make_part3.py --src archs/given --out archs/part3
Also writes archs/part3/CANDIDATES.md (one line per candidate, for the report).
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

from make_archs import SPARSE_XML, set_clb_fc

BASE_R, BASE_C = 101.0, 22.5e-15
WIRES = {
    "base": (BASE_R, BASE_C),
    "narrow": (BASE_R * 2.0, BASE_C * 0.6),
    "wide": (BASE_R * 0.4, BASE_C * 1.2),
    "upper": (BASE_R * 0.25, BASE_C),
}
UPPER_LIMIT = 0.15


def every(step, count):
    """A pattern of `count` entries with a switch every `step` positions (and at the end)."""
    return " ".join("1" if i % step == 0 or i == count - 1 else "0" for i in range(count))


def seg(share, length, wire, sb=None, cb=None):
    return dict(share=share, length=length, wire=wire, sb=sb, cb=cb)


# id, description, wire types, (Fc_in, Fc_out), switch block type
CANDIDATES = [
    # A: Fc only (one L4 wire type, as given)
    ("A1_fc010_010", "Fc_in 0.10, Fc_out 0.10", [seg(1.0, 4, "base")], (0.10, 0.10), "wilton"),
    ("A2_fc015_010", "Fc_in 0.15, Fc_out 0.10", [seg(1.0, 4, "base")], (0.15, 0.10), "wilton"),
    ("A3_fc025_010", "Fc_in 0.25, Fc_out 0.10", [seg(1.0, 4, "base")], (0.25, 0.10), "wilton"),
    ("A4_fc025_015", "Fc_in 0.25, Fc_out 0.15", [seg(1.0, 4, "base")], (0.25, 0.15), "wilton"),
    ("A5_fc025_025", "Fc_in 0.25, Fc_out 0.25", [seg(1.0, 4, "base")], (0.25, 0.25), "wilton"),
    # B: wire R / C on L4
    ("B1_L4narrow", "all L4 narrow", [seg(1.0, 4, "narrow")], (0.15, 0.15), "wilton"),
    ("B2_L4wide", "all L4 wide", [seg(1.0, 4, "wide")], (0.15, 0.15), "wilton"),
    ("B3_L4narrow85_L4upper15", "85% L4 narrow + 15% L4 upper metal",
     [seg(0.85, 4, "narrow"), seg(0.15, 4, "upper")], (0.15, 0.15), "wilton"),
    ("B4_L4base85_L4upper15", "85% L4 + 15% L4 upper metal",
     [seg(0.85, 4, "base"), seg(0.15, 4, "upper")], (0.15, 0.15), "wilton"),
    # C: mixed lengths
    ("C1_L4narrow85_L8upper15", "85% L4 narrow + 15% L8 upper metal",
     [seg(0.85, 4, "narrow"), seg(0.15, 8, "upper")], (0.15, 0.15), "wilton"),
    ("C2_L4narrow85_L16upper15", "85% L4 narrow + 15% L16 upper metal",
     [seg(0.85, 4, "narrow"), seg(0.15, 16, "upper")], (0.15, 0.15), "wilton"),
    ("C3_L4narrow70_L8wide15_L16upper15", "70% L4 narrow + 15% L8 wide + 15% L16 upper metal",
     [seg(0.70, 4, "narrow"), seg(0.15, 8, "wide"), seg(0.15, 16, "upper")], (0.15, 0.15), "wilton"),
    ("C4_L2narrow50_L4narrow50", "50% L2 narrow + 50% L4 narrow",
     [seg(0.50, 2, "narrow"), seg(0.50, 4, "narrow")], (0.15, 0.15), "wilton"),
    ("C5_L4narrow70_L8wide30", "70% L4 narrow + 30% L8 wide",
     [seg(0.70, 4, "narrow"), seg(0.30, 8, "wide")], (0.15, 0.15), "wilton"),
    # D: fewer switches along the long wires
    ("D1_C2_L16sb4", "as C2, L16 wires switch to other wires only every 4 tiles",
     [seg(0.85, 4, "narrow"), seg(0.15, 16, "upper", sb=every(4, 17))], (0.15, 0.15), "wilton"),
    ("D2_C2_L16sb4cb4", "as C2, L16 wires have switches and pin connections every 4 tiles",
     [seg(0.85, 4, "narrow"), seg(0.15, 16, "upper", sb=every(4, 17), cb=every(4, 16))],
     (0.15, 0.15), "wilton"),
    ("D3_C1_L8sb4cb4", "as C1, L8 wires have switches and pin connections every 4 tiles",
     [seg(0.85, 4, "narrow"), seg(0.15, 8, "upper", sb=every(4, 9), cb=every(4, 8))],
     (0.15, 0.15), "wilton"),
    # E: switch block type
    ("E1_universal", "universal switch block", [seg(1.0, 4, "base")], (0.15, 0.15), "universal"),
    ("E2_subset", "subset (disjoint) switch block", [seg(1.0, 4, "base")], (0.15, 0.15), "subset"),
    # R: round 2, combining the round-1 winners C4 (L2 + L4 narrow), D3 (sparse L8 upper), B3
    ("R1_L2n45_L4n40_L8u15sb4cb4", "45% L2 narrow + 40% L4 narrow + 15% L8 upper metal, "
     "L8 switches and pin connections every 4 tiles",
     [seg(0.45, 2, "narrow"), seg(0.40, 4, "narrow"),
      seg(0.15, 8, "upper", sb=every(4, 9), cb=every(4, 8))], (0.15, 0.15), "wilton"),
    ("R2_L2n50_L4n35_L4u15", "50% L2 narrow + 35% L4 narrow + 15% L4 upper metal",
     [seg(0.50, 2, "narrow"), seg(0.35, 4, "narrow"), seg(0.15, 4, "upper")],
     (0.15, 0.15), "wilton"),
    ("R3_L2n35_L4n50_L8u15sb4cb4", "35% L2 narrow + 50% L4 narrow + 15% L8 upper metal, "
     "L8 switches and pin connections every 4 tiles",
     [seg(0.35, 2, "narrow"), seg(0.50, 4, "narrow"),
      seg(0.15, 8, "upper", sb=every(4, 9), cb=every(4, 8))], (0.15, 0.15), "wilton"),
    ("R4_L2n60_L4n25_L8u15sb4cb4", "60% L2 narrow + 25% L4 narrow + 15% L8 upper metal, "
     "L8 switches and pin connections every 4 tiles",
     [seg(0.60, 2, "narrow"), seg(0.25, 4, "narrow"),
      seg(0.15, 8, "upper", sb=every(4, 9), cb=every(4, 8))], (0.15, 0.15), "wilton"),
    ("R5_L2n45_L4n40_L8u15", "as R1, but the L8 wires have switches at every tile",
     [seg(0.45, 2, "narrow"), seg(0.40, 4, "narrow"), seg(0.15, 8, "upper")],
     (0.15, 0.15), "wilton"),
    ("R6_L2n45_L4n40_L8u15sb4", "as R1, but the L8 wires connect to pins at every tile",
     [seg(0.45, 2, "narrow"), seg(0.40, 4, "narrow"), seg(0.15, 8, "upper", sb=every(4, 9))],
     (0.15, 0.15), "wilton"),
]

# Round 3: the same wires as R2, plus per-wire-type Fc (fc_override) or a custom switch block.
R2_WIRES = [seg(0.50, 2, "narrow"), seg(0.35, 4, "narrow"), seg(0.15, 4, "upper")]
INPUTS = ["I0", "I1", "I2", "I3", "I4", "I5"]
# extra options per candidate: fc_override = list of (port, wire index, Fc), custom_sb = variant name
EXTRA = {}
def add(cid, desc, fc_override=None, custom_sb=None):
    CANDIDATES.append((cid, desc, R2_WIRES, (0.15, 0.15), "custom" if custom_sb else "wilton"))
    EXTRA[cid] = dict(fc_override=fc_override or [], custom_sb=custom_sb)

# F: fc_override
add("F1_R2_out_upper030", "as R2, logic block outputs reach 30% of the upper-metal wires (Fc_out 0.30 for L4u)",
    fc_override=[("O", 2, 0.30)])
add("F2_R2_in_L2_010", "as R2, logic block inputs reach only 10% of the L2 wires (Fc_in 0.10 for L2n)",
    fc_override=[(p, 0, 0.10) for p in INPUTS])
add("F3_R2_inout_upper030", "as R2, outputs and inputs reach 30% of the upper-metal wires (Fc 0.30 for L4u)",
    fc_override=[("O", 2, 0.30)] + [(p, 2, 0.30) for p in INPUTS])
# G: custom switch blocks (Wilton-style turns and straight connections, Fs = 3)
add("G0_R2_customSB", "as R2, custom switch block: every wire type can drive every wire type", custom_sb="all")
add("G1_R2_customSB_upper_from_L4", "as R2, custom switch block: upper-metal wires are driven only by L4 wires",
    custom_sb="upper_from_L4")
add("G2_R2_customSB_upper_2x", "as R2, custom switch block: upper-metal wires get 2 inputs per side",
    custom_sb="upper_2x")


def segment_xml(index, s):
    r, c = WIRES[s["wire"]]
    sb = s["sb"] or " ".join(["1"] * (s["length"] + 1))
    cb = s["cb"] or " ".join(["1"] * s["length"])
    if len(sb.split()) != s["length"] + 1 or len(cb.split()) != s["length"]:
        sys.exit(f"bad sb/cb pattern length for L{s['length']}")
    return (f'<segment name="{seg_name(index, s)}" freq="{s["share"]:.6f}" '
            f'length="{s["length"]}" type="unidir" Rmetal="{r:g}" Cmetal="{c:g}">\n'
            f'      <mux name="0"/>\n'
            f'      <sb type="pattern">{sb}</sb>\n'
            f'      <cb type="pattern">{cb}</cb>\n'
            f'    </segment>')


def seg_name(index, s):
    return f"L{s['length']}_{s['wire']}_{index}"


def add_fc_overrides(text, segments, overrides):
    """Replace the clb <fc .../> with <fc ...> plus one <fc_override> per (port, wire, Fc)."""
    if not overrides:
        return text
    lines = "".join(f'\n          <fc_override port_name="{port}" segment_name="{seg_name(i, segments[i])}" '
                    f'fc_type="frac" fc_val="{val:g}"/>' for port, i, val in overrides)
    clb = text.index('<tile name="clb"')
    m = re.compile(r'(<fc in_type="frac" in_val="[\d.]+" out_type="frac" out_val="[\d.]+")/>').search(text, clb)
    if not m:
        sys.exit("clb <fc> line not found")
    return text[:m.start()] + m.group(1) + ">" + lines + "\n        </fc>" + text[m.end():]


TURNS_CW = [("tl", "W-t"), ("rt", "t+1"), ("br", "2*W-2-t"), ("lb", "t+1")]
TURNS_CCW = [("lt", "W-t"), ("tr", "t+1"), ("rb", "2*W-2-t"), ("bl", "t+1")]
STRAIGHT = [("lr", "t"), ("rl", "t"), ("tb", "t"), ("bt", "t")]


def custom_switchblocks(segments, variant):
    """Wilton-style unidirectional switch block (Fs = 3) written with <switchblocklist>.
    variant 'all': every wire type drives every wire type (one input per side, like Wilton);
    'upper_from_L4': upper-metal wires are driven only by L4 wires;
    'upper_2x': upper-metal wires get two inputs per side (a larger driver mux)."""
    names = [seg_name(i, s) for i, s in enumerate(segments)]
    blocks = []
    for bname, funcs in (("turn_cw", TURNS_CW), ("turn_ccw", TURNS_CCW), ("straight", STRAIGHT)):
        out = [f'    <switchblock name="{bname}" type="unidir">',
               '      <switchblock_location type="EVERYWHERE"/>', "      <switchfuncs>"]
        out += [f'        <func type="{t}" formula="{f}"/>' for t, f in funcs]
        out.append("      </switchfuncs>")
        for di, dest in enumerate(segments):
            upper = dest["wire"] == "upper"
            sources = [i for i, s in enumerate(segments)
                       if not (variant == "upper_from_L4" and upper and s["length"] != 4)]
            n = "2*to" if (variant == "upper_2x" and upper) else "to"
            out.append(f'      <wireconn num_conns="{n}" from_order="shuffled">')
            for si in sources:
                points = ",".join(str(p) for p in range(segments[si]["length"]))
                out.append(f'        <from type="{names[si]}" switchpoint="{points}"/>')
            out.append(f'        <to type="{names[di]}" switchpoint="0"/>')
            out.append("      </wireconn>")
        out.append("    </switchblock>")
        blocks.append("\n".join(out))
    return "  <switchblocklist>\n" + "\n".join(blocks) + "\n  </switchblocklist>"


def make_candidate(base_text, cid, desc, segments, fc, sb_type):
    if abs(sum(s["share"] for s in segments) - 1.0) > 1e-9:
        sys.exit(f"{cid}: track shares do not add up to 1")
    if sum(s["share"] for s in segments if s["wire"] == "upper") > UPPER_LIMIT + 1e-9:
        sys.exit(f"{cid}: more than 15% of the tracks on the upper metal layer")
    old = re.findall(r"<segment\b.*?</segment>", base_text, flags=re.S)
    if len(old) != 1:
        sys.exit("expected one <segment> in the base file")
    text = base_text.replace(old[0], "\n    ".join(segment_xml(i, s) for i, s in enumerate(segments)))
    text = set_clb_fc(text, *fc)
    text, n = re.subn(r'<switch_block type="\w+" fs="3"/>', f'<switch_block type="{sb_type}" fs="3"/>',
                      text)
    if n != 1:
        sys.exit("expected one <switch_block> line")
    text, n = re.subn(r"Routing architecture: L = \d+, fc_in = [\d.]+, fc_out = [\d.]+",
                      f"Routing architecture (Part 3 candidate {cid}): {desc}; "
                      f"fc_in = {fc[0]}, fc_out = {fc[1]}; {sb_type} switch block", text, count=1)
    extra = EXTRA.get(cid, {})
    text = add_fc_overrides(text, segments, extra.get("fc_override", []))
    if extra.get("custom_sb"):
        text = text.replace("</segmentlist>", "</segmentlist>\n" + custom_switchblocks(segments, extra["custom_sb"]), 1)
    ET.fromstring(text)  # stops with an error if the XML is broken
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", default="archs/given", help="folder with the given sparse file")
    parser.add_argument("--out", default="archs/part3", help="output folder")
    args = parser.parse_args()

    with open(os.path.join(args.src, SPARSE_XML)) as f:
        base = f.read()
    os.makedirs(args.out, exist_ok=True)

    # The baseline is the given file unchanged, so its results are shared with part1/sparse_L4.
    with open(os.path.join(args.out, "P0_baseline.xml"), "w") as f:
        f.write(base)
    lines = ["| id | change from the baseline (sparse crossbar, 100% L4, Fc 0.15, Wilton) |",
             "|---|---|", "| P0_baseline | none |"]
    for cid, desc, segments, fc, sb_type in CANDIDATES:
        with open(os.path.join(args.out, cid + ".xml"), "w") as f:
            f.write(make_candidate(base, cid, desc, segments, fc, sb_type))
        lines.append(f"| {cid} | {desc}" + (f"; Fc_in {fc[0]}, Fc_out {fc[1]}"
                                            if fc != (0.15, 0.15) and not cid.startswith("A")
                                            else "") + " |")
    with open(os.path.join(args.out, "CANDIDATES.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {len(CANDIDATES) + 1} files and CANDIDATES.md to {args.out}")


if __name__ == "__main__":
    main()
