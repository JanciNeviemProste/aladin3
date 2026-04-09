#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Splits GDPR-TVR1.pdf and PP-TS2.pdf into individual per-person documents.
Page ranges verified via OCR.
"""

import os
from pathlib import Path
from PyPDF2 import PdfReader, PdfWriter


def sanitize_filename(name: str) -> str:
    for char in '<>:"/\\|?*':
        name = name.replace(char, '_')
    return name.strip()


def split_pdf(input_path: str, output_dir: str, doc_type: str, assignments: list):
    """
    Split a PDF into individual files.

    assignments: list of (name, start_page, end_page) — 1-indexed, inclusive
    """
    reader = PdfReader(input_path)
    total = len(reader.pages)
    print(f"\n{os.path.basename(input_path)} ({total} pages) -> {output_dir}")
    os.makedirs(output_dir, exist_ok=True)

    for name, start, end in assignments:
        writer = PdfWriter()
        for page_idx in range(start - 1, end):
            writer.add_page(reader.pages[page_idx])

        safe = sanitize_filename(name)
        out_path = os.path.join(output_dir, f"{doc_type} - {safe}.pdf")
        counter = 1
        while os.path.exists(out_path):
            out_path = os.path.join(output_dir, f"{doc_type} - {safe}_{counter}.pdf")
            counter += 1

        with open(out_path, "wb") as f:
            writer.write(f)
        print(f"  [OK] strany {start}-{end} -> {doc_type} - {safe}.pdf")

    print(f"  Hotovo: {len(assignments)} dokumentov")


def main():
    base = Path(__file__).parent.parent
    skupiny = base / "Skupiny"

    # GDPR-TVR1.pdf — 16 strán, 8 osôb, každá 2 strany
    split_pdf(
        str(base / "GDPR-TVR1.pdf"),
        str(skupiny / "Skupina TVR1" / "GDPR"),
        "GDPR",
        [
            ("Zdenka Kudzbeľová",       1,  2),
            ("Marta Garajova",          3,  4),
            ("Jarmila Vráková",         5,  6),
            ("Ladislav Vrlak, Ing.",    7,  8),
            ("Elena Brňáková",          9, 10),
            ("Magdaléna Kováčiková",   11, 12),
            ("Eva Horváthová, Mgr.",   13, 14),
            ("Elena Hlušáková",        15, 16),
        ],
    )

    # PP-TS2.pdf — 22 strán, 11 osôb, každá 2 strany
    split_pdf(
        str(base / "PP-TS2.pdf"),
        str(skupiny / "Skupina TS2" / "PP"),
        "PP",
        [
            ("Marta Bednárová",             1,  2),
            ("Mária Kabáčová, Mgr.",        3,  4),
            ("Ján Kadlub",                  5,  6),
            ("Ľubomír Kabáč",               7,  8),
            ("Elena Kadlubová",             9, 10),
            ("Daniela Gallová",            11, 12),
            ("Anna Schifferdeckerová",     13, 14),
            ("Marta Tušárová",             15, 16),
            ("Ján Steinhubl",              17, 18),
            ("Eva Babiaková",              19, 20),
            ("Margita Vajdetková",         21, 22),
        ],
    )


if __name__ == "__main__":
    main()
