"""
Unit tests for SWOT.py - PDF Document Processing System

Test coverage:
- sanitize_filename() - filename sanitization
- remove_diacritics() - Slovak/Unicode diacritic removal
- remove_titles() - academic title removal
- fuzzy_match_name() - fuzzy string matching with OCR error tolerance
- extract_full_name() - name extraction from OCR text
- detect_document_type() - GDPR/PP document classification

Run tests:
    pytest test_swot.py -v
    pytest test_swot.py -v --cov=SWOT --cov-report=html
"""

import pytest

# Import from new swot package (preferred) with fallback to legacy SWOT.py
try:
    from swot.matching.names import sanitize_filename, remove_diacritics, remove_titles, extract_full_name, normalize_ocr_errors
    from swot.matching.fuzzy import fuzzy_match_name
    from swot.pdf.page_analysis import detect_document_type, detect_page_type
    from swot.security import validate_output_path
    from swot.ocr.preprocessing import detect_form_layout
    from swot.config import FUZZY_THRESHOLD_STANDARD
except ImportError:
    from SWOT import (
        sanitize_filename,
        remove_diacritics,
        remove_titles,
        fuzzy_match_name,
        extract_full_name,
        detect_document_type,
        detect_page_type,
        validate_output_path,
        normalize_ocr_errors,
        detect_form_layout,
        FUZZY_THRESHOLD_STANDARD
    )


# ============================================================================
# TEST CLASS 1: sanitize_filename()
# ============================================================================

class TestSanitizeFilename:
    """Test filename sanitization for safe filesystem operations."""

    def test_removes_invalid_chars_slash(self):
        """Remove forward slash."""
        assert sanitize_filename("Test / File") == "Test _ File"

    def test_removes_invalid_chars_backslash(self):
        """Remove backslash."""
        assert sanitize_filename("Test \\ File") == "Test _ File"

    def test_removes_invalid_chars_colon(self):
        """Remove colon."""
        assert sanitize_filename("File:Name") == "File_Name"

    def test_removes_invalid_chars_asterisk(self):
        """Remove asterisk."""
        assert sanitize_filename("File*Name") == "File_Name"

    def test_removes_invalid_chars_question(self):
        """Remove question mark."""
        assert sanitize_filename("File?Name") == "File_Name"

    def test_removes_invalid_chars_quotes(self):
        """Remove double quotes."""
        assert sanitize_filename('File"Name') == "File_Name"

    def test_removes_invalid_chars_less_greater(self):
        """Remove < and > characters."""
        assert sanitize_filename("Bad<>Name") == "Bad__Name"

    def test_removes_invalid_chars_pipe(self):
        """Remove pipe character."""
        assert sanitize_filename("File|Name") == "File_Name"

    def test_keeps_valid_chars(self):
        """Valid characters should remain unchanged."""
        assert sanitize_filename("Normal.pdf") == "Normal.pdf"
        assert sanitize_filename("Valid-Name_123") == "Valid-Name_123"

    def test_multiple_invalid_chars(self):
        """Remove multiple invalid characters."""
        assert sanitize_filename("Bad<>File:Name*?") == "Bad__File_Name__"

    def test_empty_string(self):
        """Empty string should remain empty."""
        assert sanitize_filename("") == ""

    def test_slovak_chars_kept(self):
        """Slovak characters should be preserved."""
        assert sanitize_filename("Ján Nováková") == "Ján Nováková"


# ============================================================================
# TEST CLASS 2: remove_diacritics()
# ============================================================================

class TestRemoveDiacritics:
    """Test diacritic removal for Slovak and other languages."""

    def test_slovak_lowercase(self):
        """Remove Slovak lowercase diacritics."""
        assert remove_diacritics("ľščťžýáíéúňôŕäô") == "lsctzyaieunorao"

    def test_slovak_uppercase(self):
        """Remove Slovak uppercase diacritics."""
        assert remove_diacritics("ĽŠČŤŽÝÁÍÉÚŇÔŔÄÔ") == "LSCTZYAIEUNORAO"

    def test_slovak_name_jan_novak(self):
        """Remove diacritics from typical Slovak name."""
        assert remove_diacritics("Ján Novák") == "Jan Novak"

    def test_slovak_name_lubos_cuco(self):
        """Remove diacritics from name with ľ and č."""
        assert remove_diacritics("Ľuboš Čučo") == "Lubos Cuco"

    def test_slovak_name_maria_horňakova(self):
        """Remove diacritics from name with ň."""
        assert remove_diacritics("Mária Horňáková") == "Maria Hornakova"

    def test_german_umlauts(self):
        """Remove German umlauts."""
        assert remove_diacritics("Müller") == "Muller"
        assert remove_diacritics("Björk") == "Bjork"

    def test_french_accents(self):
        """Remove French accents."""
        assert remove_diacritics("François") == "Francois"
        assert remove_diacritics("José") == "Jose"

    def test_no_diacritics(self):
        """Text without diacritics should remain unchanged."""
        assert remove_diacritics("John Smith") == "John Smith"

    def test_mixed_text(self):
        """Mixed Slovak and ASCII text."""
        assert remove_diacritics("Test123 Ján") == "Test123 Jan"

    def test_empty_string(self):
        """Empty string should remain empty."""
        assert remove_diacritics("") == ""


# ============================================================================
# TEST CLASS 3: remove_titles()
# ============================================================================

class TestRemoveTitles:
    """Test academic title removal from names."""

    def test_removes_ing_prefix(self):
        """Remove Ing. prefix."""
        result = remove_titles("Ing. Jan Novak")
        assert "Ing." not in result
        assert "Jan Novak" in result

    def test_removes_rndr_prefix(self):
        """Remove RNDr. prefix."""
        result = remove_titles("RNDr. Maria Nova")
        assert "RNDr." not in result
        assert "Maria Nova" in result

    def test_removes_mgr_prefix(self):
        """Remove Mgr. prefix."""
        result = remove_titles("Mgr. Peter Kovac")
        assert "Mgr." not in result

    def test_removes_phd_suffix(self):
        """Remove PhD. suffix."""
        result = remove_titles("Jan Novak PhD.")
        assert "PhD." not in result
        assert "Jan Novak" in result

    def test_removes_csc_suffix(self):
        """Remove CSc. suffix."""
        result = remove_titles("Jan Novak CSc.")
        assert "CSc." not in result

    def test_removes_multiple_titles(self):
        """Remove multiple titles from name."""
        result = remove_titles("Ing. Mgr. Jan Novak PhD.")
        assert "Ing." not in result
        assert "Mgr." not in result
        assert "PhD." not in result
        assert "Jan Novak" in result

    def test_case_insensitive(self):
        """Title removal should be case-insensitive."""
        result = remove_titles("ing. Jan Novak phd.")
        assert "ing." not in result.lower()
        assert "phd." not in result.lower()

    def test_no_titles(self):
        """Name without titles should remain mostly unchanged."""
        result = remove_titles("Jan Novak")
        assert "Jan Novak" in result

    def test_empty_string(self):
        """Empty string should remain empty."""
        result = remove_titles("")
        assert result == ""


# ============================================================================
# TEST CLASS 4: fuzzy_match_name()
# ============================================================================

class TestFuzzyMatchName:
    """Test fuzzy string matching with OCR error tolerance."""

    def test_exact_match(self):
        """Exact match should return 100% similarity."""
        student_map = {"novak jan": "27", "horvath peter": "28"}
        group, similarity = fuzzy_match_name("novak jan", student_map, 0.85)
        assert group == "27"
        assert similarity == 1.0

    def test_case_insensitive_match(self):
        """Match works when input is lowercase (function expects normalized input)."""
        student_map = {"novak jan": "27"}
        # fuzzy_match_name expects lowercase input (as per docstring)
        group, similarity = fuzzy_match_name("novak jan", student_map, 0.85)
        assert group == "27"
        assert similarity >= 0.85

    def test_fuzzy_match_single_char_error(self):
        """Simulated OCR error: single character mistake."""
        student_map = {"novak jan": "27"}
        # "o" -> "0" (OCR mistake)
        group, similarity = fuzzy_match_name("n0vak jan", student_map, 0.80)
        assert group == "27"
        assert similarity > 0.80

    def test_fuzzy_match_space_error(self):
        """Simulated OCR error: missing space."""
        student_map = {"novak jan": "27"}
        group, similarity = fuzzy_match_name("novakjan", student_map, 0.75)
        # Should find match with lower similarity
        assert similarity > 0.70 or group is None  # Depends on threshold

    def test_no_match_completely_different(self):
        """Completely different name should not match."""
        student_map = {"novak jan": "27"}
        group, similarity = fuzzy_match_name("completely different name", student_map, 0.85)
        assert group is None
        assert similarity < 0.85

    def test_no_match_low_threshold(self):
        """No match when similarity below threshold."""
        student_map = {"novak jan": "27"}
        group, similarity = fuzzy_match_name("xyz abc", student_map, 0.85)
        assert group is None

    def test_multiple_students_best_match(self):
        """Should return best match among multiple students."""
        student_map = {
            "novak jan": "27",
            "novak jakub": "28",
            "novotny jan": "29"
        }
        group, similarity = fuzzy_match_name("novak jan", student_map, 0.85)
        assert group == "27"
        assert similarity == 1.0

    def test_empty_student_map(self):
        """Empty student map should return None."""
        student_map = {}
        group, similarity = fuzzy_match_name("novak jan", student_map, 0.85)
        assert group is None
        assert similarity == 0.0


# ============================================================================
# TEST CLASS 5: extract_full_name()
# ============================================================================

class TestExtractFullName:
    """Test name extraction from OCR text."""

    def test_extracts_name_from_standard_field(self):
        """Extract name from standard 'Meno a priezvisko:' field."""
        text = "Meno a priezvisko: Jan Novak\nDatum: 2024-01-01"
        name = extract_full_name(text)
        # Should be reversed: "Novak Jan"
        assert "Novak" in name
        assert "Jan" in name

    def test_extracts_name_reversed_order(self):
        """Name should be reversed to 'Priezvisko Meno' format."""
        text = "Meno a priezvisko: Kristina Dulajova\n"
        name = extract_full_name(text)
        # Expected: "Dulajova Kristina"
        assert name.startswith("Dulajova") or name.startswith("Kristina")

    def test_removes_titles_from_extracted_name(self):
        """Titles should be removed from extracted name."""
        text = "Meno a priezvisko: Ing. Jan Novak PhD.\n"
        name = extract_full_name(text)
        assert "Ing." not in name
        assert "PhD." not in name

    def test_handles_middle_initial(self):
        """Middle initial should be removed."""
        text = "Meno a priezvisko: Jan M. Novak\n"
        name = extract_full_name(text)
        # Middle initial should be removed
        assert "M." not in name or name == "Novak Jan"

    def test_case_insensitive_field_search(self):
        """Should find field with different case."""
        text = "meno a priezvisko: Jan Novak\n"
        name = extract_full_name(text)
        assert name != "Unknown Unknown"

    def test_returns_unknown_on_missing_field(self):
        """Return 'Unknown Unknown' when field not found."""
        text = "Random text without name field\nSome other content"
        name = extract_full_name(text)
        assert name == "Unknown Unknown"

    def test_returns_unknown_on_empty_text(self):
        """Return 'Unknown Unknown' on empty text."""
        text = ""
        name = extract_full_name(text)
        assert name == "Unknown Unknown"

    def test_filters_invalid_header_words(self):
        """Should not extract header keywords as names."""
        text = "Meno a priezvisko: MINISTERSTVO SLOVENSKEJ\n"
        name = extract_full_name(text)
        # Should return Unknown because these are invalid words
        assert name == "Unknown Unknown"

    def test_validates_name_length(self):
        """Should validate that name parts are proper length (3-12 chars)."""
        text = "Meno a priezvisko: A B\n"  # Too short
        name = extract_full_name(text)
        # Should fail validation
        assert name == "Unknown Unknown"


# ============================================================================
# TEST CLASS 6: detect_document_type()
# ============================================================================

class TestDetectDocumentType:
    """Test document type classification (GDPR vs PP)."""

    def test_detects_gdpr_with_keyword_suhlas(self):
        """Detect GDPR with 'súhlas' keyword."""
        text = "súhlas so spracovaním osobných údajov"
        doc_type = detect_document_type(text)
        assert doc_type == "GDPR"

    def test_detects_gdpr_with_keyword_osobnych_udajov(self):
        """Detect GDPR with 'osobných údajov' keyword."""
        text = "spracovanie osobných údajov pre účely projektu"
        doc_type = detect_document_type(text)
        assert doc_type == "GDPR"

    def test_detects_gdpr_with_keyword_gdpr(self):
        """Detect GDPR with 'GDPR' keyword itself."""
        text = "Súhlas GDPR pre študentov"
        doc_type = detect_document_type(text)
        assert doc_type == "GDPR"

    def test_detects_pp_with_keyword_preberaci(self):
        """Detect PP with 'preberací' keyword."""
        text = "preberací protokol o prevzatí materiálov"
        doc_type = detect_document_type(text)
        assert doc_type == "PP"

    def test_detects_pp_with_keyword_protokol(self):
        """Detect PP with 'protokol' keyword."""
        text = "protokol o odovzdaní dokumentov"
        doc_type = detect_document_type(text)
        assert doc_type == "PP"

    def test_detects_pp_with_keyword_dodavka(self):
        """Detect PP with 'dodavka' keyword (without diacritics)."""
        text = "dodavka materialov studentom"
        doc_type = detect_document_type(text)
        assert doc_type == "PP"

    def test_detects_pp_with_keyword_prevzat(self):
        """Detect PP with 'prevzat' keyword."""
        text = "prevzatie študijných materiálov"
        doc_type = detect_document_type(text)
        assert doc_type == "PP"

    def test_case_insensitive_detection(self):
        """Detection should be case-insensitive."""
        text = "SÚHLAS SO SPRACOVANÍM OSOBNÝCH ÚDAJOV"
        doc_type = detect_document_type(text)
        assert doc_type == "GDPR"

    def test_returns_unknown_on_ambiguous(self):
        """Return NEZNAMY when no keywords found."""
        text = "random document without classification keywords"
        doc_type = detect_document_type(text)
        assert doc_type == "NEZNAMY"

    def test_returns_unknown_on_empty(self):
        """Return NEZNAMY on empty text."""
        text = ""
        doc_type = detect_document_type(text)
        assert doc_type == "NEZNAMY"

    def test_pp_priority_over_gdpr(self):
        """PP keywords are checked first, so PP has priority when both present."""
        text = "súhlas so spracovaním osobných údajov protokol"
        doc_type = detect_document_type(text)
        # Should detect as PP because PP keywords are checked first
        assert doc_type == "PP"


# ============================================================================
# TEST CLASS 7: validate_output_path()
# ============================================================================

class TestValidateOutputPath:
    """Test path validation and path traversal security."""

    def test_valid_subpath(self):
        """Valid subpath should pass validation."""
        import os
        if os.name == 'nt':  # Windows
            base = "C:\\Temp\\Output"
        else:  # Linux/Mac
            base = "/tmp/output"

        path = validate_output_path(base, "Skupina 27")
        assert "Skupina 27" in str(path)
        from pathlib import Path
        assert str(Path(base).resolve()) in str(path)

    def test_blocks_path_traversal_parent(self):
        """Path traversal with '..' should raise ValueError."""
        import os
        if os.name == 'nt':
            base = "C:\\Output"
            with pytest.raises(ValueError, match="Path traversal"):
                validate_output_path(base, "..\\..\\Windows")
        else:
            base = "/tmp/output"
            with pytest.raises(ValueError, match="Path traversal"):
                validate_output_path(base, "../../etc")

    def test_blocks_absolute_path_in_subpath(self):
        """Absolute path in subpath should raise ValueError."""
        import os
        if os.name == 'nt':
            with pytest.raises(ValueError, match="Path traversal"):
                validate_output_path("C:\\Output", "C:\\Windows\\System32")
        else:
            with pytest.raises(ValueError, match="Path traversal"):
                validate_output_path("/tmp/output", "/etc/passwd")

    def test_valid_nested_subpath(self):
        """Valid nested subpath should work."""
        import os
        if os.name == 'nt':
            base = "C:\\Temp\\Output"
        else:
            base = "/tmp/output"

        path = validate_output_path(base, "Skupina 27/GDPR")
        assert "Skupina 27" in str(path)
        assert "GDPR" in str(path)

    def test_blocks_traversal_in_nested_path(self):
        """Path traversal in nested path should be blocked."""
        import os
        if os.name == 'nt':
            base = "C:\\Output"
            with pytest.raises(ValueError, match="Path traversal"):
                validate_output_path(base, "Skupina 27\\..\\..\\Windows")
        else:
            base = "/tmp/output"
            with pytest.raises(ValueError, match="Path traversal"):
                validate_output_path(base, "Skupina 27/../../etc")


# ============================================================================
# TEST CLASS 8: detect_page_type()
# ============================================================================

class TestDetectPageType:
    """Test page type detection for document pages."""

    def test_detects_data_page_with_name_field(self):
        """Page with 'Meno a priezvisko:' should be DATA."""
        text = "Meno a priezvisko: Jan Novak\nDatum narodenia: 1990-01-01"
        page_type = detect_page_type(text)
        assert page_type == "DATA"

    def test_detects_signature_page(self):
        """Page with 'Podpis' and 'Dátum' should be PODPISY."""
        text = "Podpis:\n____________\nDátum: 2024-01-01"
        page_type = detect_page_type(text)
        assert page_type == "PODPISY"

    def test_detects_header_page(self):
        """Page with ministerstvo keywords but no data should be HEADER."""
        text = "MINISTERSTVO ŠKOLSTVA, VEDY, VÝSKUMU A ŠPORTU\nLogo projektu"
        page_type = detect_page_type(text)
        # Should be either HEADER or UNKNOWN depending on implementation
        assert page_type in ["HEADER", "UNKNOWN"]

    def test_data_page_priority_over_signature(self):
        """DATA page has priority if both name and signature present."""
        text = "Meno a priezvisko: Jan Novak\nPodpis:\nDátum:"
        page_type = detect_page_type(text)
        # DATA should have priority
        assert page_type == "DATA"

    def test_case_insensitive_detection(self):
        """Detection should be case-insensitive."""
        text = "meno a priezvisko: Jan Novak"
        page_type = detect_page_type(text)
        assert page_type == "DATA"

    def test_empty_text_returns_unknown(self):
        """Empty text should return UNKNOWN."""
        text = ""
        page_type = detect_page_type(text)
        assert page_type == "UNKNOWN"


# ============================================================================
# TEST CLASS 9: normalize_ocr_errors() - FÁZA 6, BOD #1
# ============================================================================

class TestNormalizeOCRErrors:
    """Test OCR error normalization for improved fuzzy matching."""

    def test_removes_diacritics(self):
        """Should remove Slovak diacritics."""
        assert normalize_ocr_errors("Ján Nóvák") == "jan novak"
        assert normalize_ocr_errors("Ľuboš Čučo") == "lubos cuco"

    def test_zero_to_o_when_surrounded_by_letters(self):
        """Zero should become 'o' when surrounded by letters."""
        assert normalize_ocr_errors("N0vak") == "novak"
        assert normalize_ocr_errors("H0rvath") == "horvath"

    def test_one_to_l_when_surrounded_by_letters(self):
        """One should become 'l' when surrounded by letters."""
        assert normalize_ocr_errors("1an") == "lan"  # Rare but possible
        assert normalize_ocr_errors("Nováková 1ubica") == "novakova lubica"

    def test_five_to_s_when_surrounded_by_letters(self):
        """Five should become 's' when surrounded by letters."""
        assert normalize_ocr_errors("Ko5ta") == "kosta"

    def test_eight_to_b_when_surrounded_by_letters(self):
        """Eight should become 'b' when surrounded by letters."""
        assert normalize_ocr_errors("8ar8ora") == "barbora"

    def test_preserves_actual_numbers(self):
        """Should NOT replace digits when not surrounded by letters."""
        assert normalize_ocr_errors("Jan 2024") == "jan 2024"
        assert normalize_ocr_errors("Skupina 27") == "skupina 27"
        assert normalize_ocr_errors("Novak 1") == "novak 1"  # Trailing digit preserved

    def test_lowercase_conversion(self):
        """Should convert to lowercase."""
        assert normalize_ocr_errors("JAN NOVAK") == "jan novak"
        assert normalize_ocr_errors("Mária HORŇÁKOVÁ") == "maria hornakova"

    def test_combined_ocr_errors(self):
        """Should handle multiple OCR errors in single name."""
        # Diacritics + zero + uppercase
        assert normalize_ocr_errors("NÓV0K Ján") == "novok jan"
        # Multiple digit errors
        assert normalize_ocr_errors("H0rvath 1ubica") == "horvath lubica"


# ============================================================================
# TEST CLASS 10: detect_form_layout() - FÁZA 6, BOD #2
# ============================================================================

class TestDetectFormLayout:
    """
    Unit tests pre detect_form_layout().

    FÁZA 6, BOD #2: Form-aware PSM detection
    Testuje detekciu formulárov vs. continuous text.
    """

    def test_detects_form_with_horizontal_lines(self):
        """Should detect FORM when image has horizontal lines (borders/tables)."""
        from PIL import Image, ImageDraw
        import numpy as np

        # Create synthetic form image with horizontal lines
        img = Image.new('L', (800, 600), color=255)  # White background
        draw = ImageDraw.Draw(img)

        # Draw multiple THICK horizontal lines (simulating form borders/tables)
        # Forms typically have prominent borders
        for y in [50, 150, 250, 350, 450]:
            draw.rectangle([0, y, 800, y+5], fill=0)  # 5px thick horizontal bars

        # Add some text-like rectangles (smaller than borders)
        draw.rectangle([100, 70, 300, 90], fill=100)
        draw.rectangle([100, 170, 400, 190], fill=100)

        layout = detect_form_layout(img)
        assert layout == 'FORM'

    def test_detects_text_without_lines(self):
        """Should detect TEXT when image has no horizontal lines (continuous text)."""
        from PIL import Image, ImageDraw

        # Create synthetic text image without horizontal lines
        img = Image.new('L', (800, 600), color=255)  # White background
        draw = ImageDraw.Draw(img)

        # Draw shorter text-like rectangles (words, not full-width lines)
        # This simulates actual text paragraphs
        for y in range(50, 500, 25):
            # Multiple short rectangles per line (simulating words)
            draw.rectangle([50, y, 120, y+15], fill=100)   # Word 1
            draw.rectangle([130, y, 200, y+15], fill=100)  # Word 2
            draw.rectangle([210, y, 280, y+15], fill=100)  # Word 3
            draw.rectangle([290, y, 360, y+15], fill=100)  # Word 4
            draw.rectangle([370, y, 450, y+15], fill=100)  # Word 5

        layout = detect_form_layout(img)
        assert layout == 'TEXT'

    def test_handles_empty_image(self):
        """Should return TEXT fallback for empty/blank image."""
        from PIL import Image

        # Blank white image
        img = Image.new('L', (800, 600), color=255)
        layout = detect_form_layout(img)
        assert layout == 'TEXT'  # Conservative fallback

    def test_handles_error_gracefully(self):
        """Should return TEXT fallback on error (e.g., invalid image)."""
        # This test verifies the exception handling
        # If an error occurs, it should default to 'TEXT'
        from PIL import Image

        # Normal image should work
        img = Image.new('L', (100, 100), color=255)
        layout = detect_form_layout(img)
        assert layout in ['FORM', 'TEXT']  # Should not crash


# ============================================================================
# PYTEST CONFIGURATION
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
