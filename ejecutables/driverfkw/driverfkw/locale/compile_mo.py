"""Compile .po files to binary .mo files without requiring gettext binaries."""

import struct
from pathlib import Path


def unescape_po_string(s: str) -> str:
    return s.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')


def parse_po(po_path: Path) -> dict[str, str]:
    translations = {}
    content = po_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    msgid = None
    msgstr = None
    reading_msgid = False
    reading_msgstr = False

    for line in lines:
        line_str = line.strip()
        if line_str.startswith("#") or not line_str:
            if msgid is not None and msgstr is not None:
                translations[msgid] = msgstr
                msgid, msgstr = None, None
            reading_msgid = False
            reading_msgstr = False
            continue

        if line_str.startswith('msgid "'):
            if msgid is not None and msgstr is not None:
                translations[msgid] = msgstr
            msgid = unescape_po_string(line_str[7:-1])
            reading_msgid = True
            reading_msgstr = False
        elif line_str.startswith('msgstr "'):
            msgstr = unescape_po_string(line_str[8:-1])
            reading_msgid = False
            reading_msgstr = True
        elif line_str.startswith('"') and line_str.endswith('"'):
            val = unescape_po_string(line_str[1:-1])
            if reading_msgid and msgid is not None:
                msgid += val
            elif reading_msgstr and msgstr is not None:
                msgstr += val

    if msgid is not None and msgstr is not None:
        translations[msgid] = msgstr

    return translations


def generate_mo(translations: dict[str, str]) -> bytes:
    """Generate GNU .mo binary format."""
    keys = sorted(translations.keys())
    num_strings = len(keys)

    # Magic number 0x950412de
    magic = 0x950412DE
    format_revision = 0
    # Header size: 7 ints of 4 bytes = 28 bytes
    offset_orig = 28
    offset_trans = offset_orig + num_strings * 8

    orig_data = b""
    trans_data = b""

    orig_indices = []
    trans_indices = []

    pos_orig = offset_trans + num_strings * 8

    # Build original strings block
    for k in keys:
        b_k = k.encode("utf-8") + b"\x00"
        orig_indices.append((len(b_k) - 1, pos_orig + len(orig_data)))
        orig_data += b_k

    pos_trans = pos_orig + len(orig_data)
    # Build translated strings block
    for k in keys:
        b_v = translations[k].encode("utf-8") + b"\x00"
        trans_indices.append((len(b_v) - 1, pos_trans + len(trans_data)))
        trans_data += b_v

    # Construct binary header
    header = struct.pack(
        "Iiiiiii",
        magic,
        format_revision,
        num_strings,
        offset_orig,
        offset_trans,
        0,  # hash table size
        0,  # hash table offset
    )

    indices_orig_bytes = b"".join(struct.pack("ii", length, offset) for length, offset in orig_indices)
    indices_trans_bytes = b"".join(struct.pack("ii", length, offset) for length, offset in trans_indices)

    return header + indices_orig_bytes + indices_trans_bytes + orig_data + trans_data


def compile_all():
    base_dir = Path(__file__).resolve().parent
    for lang in ("es", "en"):
        po_file = base_dir / lang / "LC_MESSAGES" / "driverfkw.po"
        mo_file = base_dir / lang / "LC_MESSAGES" / "driverfkw.mo"
        if po_file.is_file():
            trans = parse_po(po_file)
            mo_bytes = generate_mo(trans)
            mo_file.write_bytes(mo_bytes)
            print(f"Compiled {po_file} -> {mo_file} ({len(trans)} strings)")


if __name__ == "__main__":
    compile_all()
