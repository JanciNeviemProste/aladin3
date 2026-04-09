#!/usr/bin/env python
# -*- coding: utf-8 -*-
import PyPDF2
import re
import sys
from pdf2image import convert_from_path
import pytesseract

pdf_path = r"C:\Users\janst\OneDrive\Počítač\ALADIN3\Skupina 28.pdf"

try:
    reader = PyPDF2.PdfReader(pdf_path)
    print(f"Total pages: {len(reader.pages)}\n")
    print("=" * 80)
    print("PAGE ANALYSIS: pages 17-24 (indices 16-23)")
    print("=" * 80)
    
    for idx in range(16, min(24, len(reader.pages))):
        print(f"\nPAGE {idx+1} (index {idx}):")
        print("-" * 80)
        
        # Extract text using PyPDF2
        text = reader.pages[idx].extract_text() or ""
        
        # Detect page type
        text_lower = text.lower()
        
        # Check for DATA pattern
        meno_pattern = re.compile(r'meno\s*:?\s*a?\s*priezvisko\s*:?', re.IGNORECASE)
        
        # Check for keywords
        has_meno = bool(meno_pattern.search(text))
        has_podpisy = any(kw in text_lower for kw in ['podpis', 'datum', 'dátum', 'preberajuci', 'odovzdavajuci'])
        has_header = sum(1 for kw in ['ministerstvo', 'investicii', 'regionalneho rozvoja', 'informatizacie', 'slovenskej republiky', 'financovany', 'europskou uniou', 'plan obnovy'] if kw in text_lower)
        
        # Determine type
        if has_meno:
            page_type = "DATA"
        elif has_podpisy:
            page_type = "PODPISY"
        elif has_header >= 3:
            page_type = "HEADER"
        else:
            page_type = "UNKNOWN"
        
        print(f"TYPE: {page_type}")
        print(f"Has 'Meno a priezvisko': {has_meno}")
        print(f"Has podpisy keywords: {has_podpisy}")
        print(f"Has header keywords: {has_header}/8")
        print(f"Text length: {len(text)}")
        print(f"\nFirst 300 chars of text:")
        print(text[:300] if text else "[EMPTY TEXT]")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
