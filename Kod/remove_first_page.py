#!/usr/bin/env python3
"""
Odstráni prvú stranu z PDF súboru.

Použitie:
    python remove_first_page.py ../Skupina\ 27.pdf
"""

import sys
from PyPDF2 import PdfReader, PdfWriter

def remove_first_page(input_pdf: str, output_pdf: str = None) -> None:
    """
    Odstráni prvú stranu z PDF súboru.

    Args:
        input_pdf: Cesta k vstupnému PDF
        output_pdf: Cesta k výstupnému PDF (ak nie je zadané, použije sa input_pdf)
    """
    # Načítaj PDF
    reader = PdfReader(input_pdf)
    total_pages = len(reader.pages)

    print(f"Vstupný PDF: {input_pdf}")
    print(f"Celkový počet strán: {total_pages}")

    if total_pages <= 1:
        print("CHYBA: PDF má len 1 stranu, nemožno odstrániť prvú stranu!")
        return

    # Vytvor nový PDF writer
    writer = PdfWriter()

    # Pridaj všetky strany okrem prvej (index 1 až koniec)
    for page_num in range(1, total_pages):
        page = reader.pages[page_num]
        writer.add_page(page)
        print(f"  Pridaná strana {page_num + 1}/{total_pages}")

    # Určenie výstupného súboru
    if output_pdf is None:
        output_pdf = input_pdf.replace('.pdf', '_no_first_page.pdf')

    # Zápis výstupu
    with open(output_pdf, 'wb') as f:
        writer.write(f)

    print(f"\n[OK] Vytvoreny novy PDF: {output_pdf}")
    print(f"[OK] Novy pocet stran: {len(writer.pages)}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Použitie: python remove_first_page.py <input.pdf> [output.pdf]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    remove_first_page(input_file, output_file)
