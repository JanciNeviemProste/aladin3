#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GDPR Manual Processor - Rozdeľuje GDPR PDF súbory s manuálne zadanými menami
Použitie: python process_gdpr_manual.py
"""

import os
from pathlib import Path
from PyPDF2 import PdfReader, PdfWriter

def sanitize_filename(name: str) -> str:
    """Odstráni nepovolené znaky z názvu súboru"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        name = name.replace(char, '_')
    return name.strip()

def split_gdpr_pdf(input_file: str, output_folder: str, student_names: list):
    """
    Rozdelí GDPR PDF súbor na jednotlivé 2-stránkové dokumenty

    Args:
        input_file: Cesta k vstupnému PDF súboru
        output_folder: Cesta k výstupnému priečinku
        student_names: Zoznam mien študentov v poradí
    """
    if not os.path.exists(input_file):
        print(f"[ERROR] Súbor nenájdený: {input_file}")
        return 0

    # Načítaj PDF
    reader = PdfReader(input_file)
    total_pages = len(reader.pages)
    expected_pages = len(student_names) * 2

    print(f"\n{'='*70}")
    print(f"Spracovávam: {os.path.basename(input_file)}")
    print(f"  Celkom strán: {total_pages}")
    print(f"  Očakávaných strán: {expected_pages} ({len(student_names)} študentov × 2)")
    print(f"  Výstupný priečinok: {output_folder}")
    print(f"{'='*70}")

    if total_pages != expected_pages:
        print(f"[WARNING] Nesedí počet strán! Očakávané: {expected_pages}, Skutočné: {total_pages}")

    # Vytvor výstupný priečinok
    os.makedirs(output_folder, exist_ok=True)

    # Rozdeľ na 2-stránkové páry
    success_count = 0
    for i, student_name in enumerate(student_names):
        page_index = i * 2

        # Kontrola, či existujú obe strany
        if page_index + 1 >= total_pages:
            print(f"[ERROR] Chybajúce strany pre: {student_name} (index {page_index})")
            break

        # Vytvor nový PDF s 2 stranami
        writer = PdfWriter()
        writer.add_page(reader.pages[page_index])
        writer.add_page(reader.pages[page_index + 1])

        # Ulož súbor
        safe_name = sanitize_filename(student_name)
        output_path = os.path.join(output_folder, f"{safe_name}.pdf")

        # Ak súbor už existuje, pridaj suffix
        counter = 1
        while os.path.exists(output_path):
            output_path = os.path.join(output_folder, f"{safe_name}_{counter}.pdf")
            counter += 1

        with open(output_path, 'wb') as f:
            writer.write(f)

        print(f"  [{i+1}/{len(student_names)}] OK {safe_name}.pdf (strany {page_index+1}-{page_index+2})")
        success_count += 1

    print(f"\n[OK] Úspešne spracovaných: {success_count}/{len(student_names)}")
    return success_count

def main():
    """Hlavná funkcia"""

    # Základný adresár
    base_dir = Path(__file__).parent.parent
    output_base = base_dir / "Skupiny"

    # Definícia GDPR súborov a mien študentov
    gdpr_data = [
        {
            'input_file': base_dir / 'GDPR - 1.pdf',
            'output_folder': output_base / 'GDPR 1' / 'GDPR',
            'students': [
                'GDPR - Balabanova Zofia',
                'GDPR - Vnucakova Jarmila',
                'GDPR - Kytkova Zofia',
                'GDPR - Bakalova Juliana',
                'GDPR - Simurdova Anna',
                'GDPR - Prozbikova Magdalena',
                'GDPR - Jadronova Marta',
                'GDPR - Kanderka Vendelin',
                'GDPR - Vernickova Agnesa'
            ]
        },
        {
            'input_file': base_dir / 'GDPR - 2.pdf',
            'output_folder': output_base / 'GDPR 2' / 'GDPR',
            'students': [
                'GDPR - Kusova Maria',
                'GDPR - Payderova Angela',
                'GDPR - Brezonakova Irena',
                'GDPR - Surinova Antonia',
                'GDPR - Surin Stefan',
                'GDPR - Balaban Jozef',
                'GDPR - Bulak Karol',
                'GDPR - Jurigova Margita',
                'GDPR - Veselovska Stefania',
                'GDPR - Roncakova Maria'
            ]
        },
        {
            'input_file': base_dir / 'GDPR - 3.pdf',
            'output_folder': output_base / 'GDPR 3' / 'GDPR',
            'students': [
                'GDPR - Ustanikova Terezia',
                'GDPR - Hrubiakova Maria',
                'GDPR - Snovakova Viera',
                'GDPR - Vlzakova Viera',
                'GDPR - Fejova Margita',
                'GDPR - Lukasak Ferdinand',
                'GDPR - Lukasakova Otilia',
                'GDPR - Pilakova Irena',
                'GDPR - Binckova Maria'
            ]
        }
    ]

    print("="*70)
    print("GDPR MANUAL PROCESSOR - START")
    print("="*70)

    total_success = 0
    total_expected = 0

    # Spracuj každý GDPR súbor
    for gdpr in gdpr_data:
        success = split_gdpr_pdf(
            str(gdpr['input_file']),
            str(gdpr['output_folder']),
            gdpr['students']
        )
        total_success += success
        total_expected += len(gdpr['students'])

    # Finálny report
    print("\n" + "="*70)
    print("FINÁLNY REPORT")
    print("="*70)
    print(f"Celkom spracovaných: {total_success}/{total_expected} študentov")
    print(f"  GDPR 1: {len(gdpr_data[0]['students'])} študentov")
    print(f"  GDPR 2: {len(gdpr_data[1]['students'])} študentov")
    print(f"  GDPR 3: {len(gdpr_data[2]['students'])} študentov")
    print("="*70)

    return 0

if __name__ == '__main__':
    exit(main())
