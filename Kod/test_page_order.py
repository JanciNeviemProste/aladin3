"""
Test skript pre verifikaciu page ordering detekcie
"""
import os
import sys
from PyPDF2 import PdfReader

# Import detect_page_order from SWOT.py
sys.path.insert(0, os.path.dirname(__file__))
from SWOT import detect_page_order

def test_page_ordering():
    """Test page ordering detection on all PDF files"""
    print("=" * 70)
    print("TEST PAGE ORDERING DETECTION")
    print("=" * 70)

    # Find all "Skupina X.pdf" files
    pdf_files = [f for f in os.listdir('.') if f.startswith('Skupina ') and f.endswith('.pdf')]

    if not pdf_files:
        print("Nenasiel som ziadne 'Skupina X.pdf' subory!")
        return

    print(f"\nNasiel som {len(pdf_files)} skupinovych PDF suborov:\n")

    results = {}
    for pdf_file in sorted(pdf_files):
        try:
            reader = PdfReader(pdf_file)
            offset = detect_page_order(reader, pdf_file)
            results[pdf_file] = offset

            status = "DATA-FIRST (0,2,4...)" if offset == 0 else "HEADER-FIRST (1,3,5...) [FIX!]"
            print(f"  {pdf_file:20s} = offset={offset} ({status})")

        except Exception as e:
            print(f"  {pdf_file:20s} = ERROR: {e}")

    # Summary
    print("\n" + "=" * 70)
    print("ZHRNUTIE:")
    print("=" * 70)

    offset_0 = sum(1 for v in results.values() if v == 0)
    offset_1 = sum(1 for v in results.values() if v == 1)

    print(f"\nStandard layout (offset=0): {offset_0} suborov")
    print(f"Header-first layout (offset=1): {offset_1} suborov [FIX!]")

    if offset_1 > 0:
        print(f"\n[!] KRITICKE ZISTENIE: {offset_1} subor(ov) potrebuje offset 1!")
        print("    Tieto subory by predtym mali 100% failure rate!")
        print("    Po oprave by mali fungovat spravne!")

    print("\n" + "=" * 70)

if __name__ == "__main__":
    test_page_ordering()
