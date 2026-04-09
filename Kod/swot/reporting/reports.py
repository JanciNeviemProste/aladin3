"""
ALADIN3 - Report Generation

Functions for generating final processing reports, missing student reports,
CSV exports, and missing document analysis.

Moved from SWOT.py:
- print_final_report              (line ~2946)
- generate_missing_students_report (line ~3008)
- generate_enhanced_missing_report (line ~3056)
- generate_csv_report              (line ~3125)
- analyze_missing_documents        (line ~3156)
- generate_final_reports           (line ~3447)
"""

import os
import logging
from typing import Dict, List
from collections import defaultdict

from swot.config import OUTPUT_ROOT_FOLDER, DEBUG_MODE


def print_final_report(stats: Dict, missing_docs: List[str], missing_students: List[Dict]) -> None:
    """
    Vylepšený finálny report - jednoduchý a jasný.
    """
    logging.info("\n" + "="*70)
    logging.info("FINÁLNY REPORT")
    logging.info("="*70)

    # 1. ÚSPECH
    logging.info("\n[OK] USPESNE SPRACOVANE:")
    logging.info(f"  Celkom dokumentov: {stats['success']}")
    logging.info(f"  - GDPR: {stats.get('gdpr_success', 0)}")
    logging.info(f"  - PP: {stats.get('pp_success', 0)}")

    # 2. ZLYHANIA
    logging.error(f"\n[ERROR] ZLYHALO:")
    logging.error(f"  Celkom: {stats['failed']}")
    if stats['failed'] > 0 and stats['errors']:
        logging.error(f"  Prve 3 chyby:")
        for error in stats['errors'][:3]:
            logging.error(f"    - {error}")
        if len(stats['errors']) > 3:
            logging.error(f"    ... a dalsich {len(stats['errors']) - 3} chyb")

    # 3. CHÝBAJÚCE GDPR
    logging.warning(f"\n[!] CHYBAJUCE GDPR DOKUMENTY:")
    if missing_docs['gdpr']:
        logging.warning(f"  Pocet skupin: {len(missing_docs['gdpr'])}")
        logging.warning(f"  Skupiny: {', '.join(str(g) for g in missing_docs['gdpr'])}")
    else:
        logging.info("  Ziadne - vsetko OK!")

    # 4. CHÝBAJÚCE PP
    logging.warning(f"\n[!] CHYBAJUCE PP DOKUMENTY:")
    if missing_docs['pp']:
        logging.warning(f"  Pocet skupin: {len(missing_docs['pp'])}")
        logging.warning(f"  Skupiny: {', '.join(str(g) for g in missing_docs['pp'])}")
    else:
        logging.info("  Ziadne - vsetko OK!")

    # 5. CHÝBAJÚCE PREZENČKY
    logging.warning(f"\n[!] CHYBAJUCE PREZENKY:")
    if missing_docs['attendance']:
        logging.warning(f"  Pocet skupin: {len(missing_docs['attendance'])}")
        logging.warning(f"  Skupiny: {', '.join(str(g) for g in missing_docs['attendance'])}")
    else:
        logging.info("  Ziadne - vsetko OK!")

    # 6. ŠTUDENTI MIMO PREZENČIEK
    if missing_students:
        logging.warning(f"\n[!] STUDENTI NENAJDENI V PREZENKACH:")
        logging.warning(f"  Pocet: {len(missing_students)}")
        logging.warning(f"  Podrobnosti: NENAJDENI_STUDENTI.txt")

    # 7. CELKOVÁ ÚSPEŠNOSŤ
    total = stats['success'] + stats['failed']
    success_rate = (stats['success'] / total * 100) if total > 0 else 0
    logging.info(f"\n[STATS] CELKOVA USPESNOST:")
    logging.info(f"  {success_rate:.1f}% ({stats['success']}/{total})")

    logging.info("\n" + "="*70)


def generate_missing_students_report(missing_students: List[Dict]) -> None:
    """
    Vytvorí textový súbor so zoznamom študentov nenájdených v prezenčkách.
    """
    if not missing_students:
        return  # Žiadni nenájdení študenti, netvorme súbor

    report_filename = "NENAJDENI_STUDENTI.txt"

    # Zoskupíme študentov podle skupín
    by_group = defaultdict(list)

    for student in missing_students:
        by_group[student['assigned_group']].append(student)

    # Vytvoríme report
    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("ŠTUDENTI NENÁJDENÍ V PREZENČKÁCH\n")
        f.write("=" * 70 + "\n\n")

        f.write(f"Celkový počet nenájdených študentov: {len(missing_students)}\n")
        f.write(f"Počet dotknutých skupín: {len(by_group)}\n\n")

        f.write("POZNÁMKA:\n")
        f.write("Títo študenti boli priradení do skupín na základe názvu súboru,\n")
        f.write("NIE na základe prezenčných listín. Skontrolujte prosím manuálne,\n")
        f.write("či sú správne zaradení.\n\n")

        f.write("=" * 70 + "\n\n")

        # Pre každú skupinu vypíšeme študentov
        for group in sorted(by_group.keys(), key=lambda x: int(x) if x.isdigit() else 999):
            students = by_group[group]
            f.write(f"SKUPINA {group} ({len(students)} študentov)\n")
            f.write("-" * 70 + "\n")

            for student in students:
                f.write(f"  \u2022 {student['name']}\n")
                f.write(f"    Typ dokumentu: {student['doc_type']}\n")
                f.write(f"    Zdrojový súbor: {student['source_file']}\n")
                f.write("\n")

            f.write("\n")

    logging.warning(f"\n[!] Vytvorený report: {report_filename}")
    logging.warning(f"[!] Počet nenájdených študentov: {len(missing_students)}")


def generate_enhanced_missing_report(missing_students: List[Dict]) -> None:
    """
    Vytvorí ENHANCED report s OCR debug informáciami a severity levels.
    """
    if not missing_students:
        return

    report_filename = "NENAJDENI_STUDENTI_ENHANCED.txt"

    # Zoskupíme študentov podle severity
    unknown_unknown = [s for s in missing_students if s['name'] == 'Unknown Unknown']
    known_names = [s for s in missing_students if s['name'] != 'Unknown Unknown']

    # Vytvoríme report
    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("ENHANCED REPORT - NENÁJDENÍ ŠTUDENTI S DEBUG INFO\n")
        f.write("=" * 70 + "\n\n")

        f.write(f"Celkový počet: {len(missing_students)}\n")
        f.write(f"  \u2022 CRITICAL (Unknown Unknown): {len(unknown_unknown)}\n")
        f.write(f"  \u2022 WARNING (Known names): {len(known_names)}\n\n")

        f.write("=" * 70 + "\n\n")

        # CRITICAL: Unknown Unknown s OCR debug
        if unknown_unknown:
            f.write(f"CRITICAL - UNKNOWN UNKNOWN ({len(unknown_unknown)} študentov)\n")
            f.write("-" * 70 + "\n\n")

            by_group = defaultdict(list)
            for s in unknown_unknown:
                by_group[s['assigned_group']].append(s)

            for group in sorted(by_group.keys(), key=lambda x: int(x) if x.isdigit() else 999):
                students = by_group[group]
                f.write(f"Skupina {group} ({len(students)} študentov):\n")

                for student in students:
                    f.write(f"  \u2022 {student['doc_type']} - {student['source_file']}\n")
                    if student.get('ocr_sample'):
                        f.write(f"    OCR vzorka: {student['ocr_sample'][:200]}...\n")
                    f.write("\n")

                f.write("\n")

        # WARNING: Known names
        if known_names:
            f.write(f"WARNING - ZNÁME MENÁ ({len(known_names)} študentov)\n")
            f.write("-" * 70 + "\n\n")

            by_group = defaultdict(list)
            for s in known_names:
                by_group[s['assigned_group']].append(s)

            for group in sorted(by_group.keys(), key=lambda x: int(x) if x.isdigit() else 999):
                students = by_group[group]
                f.write(f"Skupina {group} ({len(students)} študentov):\n")

                for student in students:
                    match_level = student.get('match_level', 'UNKNOWN')
                    f.write(f"  \u2022 {student['name']} ({student['doc_type']}) - Match: {match_level}\n")
                    f.write(f"    Súbor: {student['source_file']}\n")
                    f.write("\n")

                f.write("\n")

    logging.info(f"\n[OK] Enhanced report: {report_filename}")


def generate_csv_report(missing_students: List[Dict]) -> None:
    """
    Vytvorí CSV report pre lepšiu analýzu v Exceli.
    """
    if not missing_students:
        return

    import csv

    report_filename = "NENAJDENI_STUDENTI.csv"

    with open(report_filename, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'Skupina', 'Meno', 'Typ dokumentu', 'Match Level', 'Severity', 'Zdrojový súbor'
        ])
        writer.writeheader()

        for student in missing_students:
            severity = "CRITICAL" if student['name'] == "Unknown Unknown" else "WARNING"

            writer.writerow({
                'Skupina': student['assigned_group'],
                'Meno': student['name'],
                'Typ dokumentu': student['doc_type'],
                'Match Level': student.get('match_level', 'N/A'),
                'Severity': severity,
                'Zdrojový súbor': student['source_file']
            })

    logging.info(f"\n[OK] CSV report: {report_filename}")


def analyze_missing_documents(expected_groups: List[str]) -> Dict[str, List[str]]:
    """
    Zistí ktoré GDPR/PP/prezenčky chýbajú.
    expected_groups: zoznam čísel skupín, ktoré by mali existovať (13-24).
    Vracia: dictionary s chýbajúcimi súbormi.
    """
    missing = {
        'gdpr': [],
        'pp': [],
        'attendance': []
    }

    for group in expected_groups:
        # Kontrola GDPR
        gdpr_file = f"GDPR - {group}.pdf"
        if not os.path.exists(gdpr_file):
            missing['gdpr'].append(group)

        # Kontrola PP
        pp_file = f"PP - {group}.pdf"
        if not os.path.exists(pp_file):
            missing['pp'].append(group)

        # Kontrola prezenčiek (hľadáme oba varianty)
        attendance_found = False
        for variant in [f"Prezenčky - {group}.pdf", f"Prezencky - {group}.pdf"]:
            if os.path.exists(variant):
                attendance_found = True
                break

        # Alternatívne: kontrola rozdelenej prezenčky
        if not attendance_found:
            group_folder = os.path.join(OUTPUT_ROOT_FOLDER, f"Skupina {group}")
            if os.path.exists(group_folder):
                # Skontroluj či má moduly 1-5
                modules = []
                for m in range(1, 6):
                    if os.path.exists(os.path.join(group_folder, f"{group} - {m}.pdf")):
                        modules.append(m)
                if len(modules) >= 1:  # Aspoň jeden modul = OK
                    attendance_found = True

        if not attendance_found:
            missing['attendance'].append(group)

    return missing


def generate_final_reports(
    stats: Dict,
    missing_docs: List[str],
    missing_students: List[Dict]
) -> None:
    """
    Generate final reports and print statistics.

    Args:
        stats: Processing statistics
        missing_docs: List of missing documents
        missing_students: List of students not found in attendance
    """
    # Finálny report
    logging.info("\n" + "="*70)
    logging.info("FINÁLNY REPORT")
    logging.info("="*70)
    print_final_report(stats, missing_docs, missing_students)

    # Generovanie reportu nenájdených študentov
    if missing_students:
        generate_missing_students_report(missing_students)
        generate_enhanced_missing_report(missing_students)
        generate_csv_report(missing_students)
        logging.info(f"\n[OK] Reports: TXT + ENHANCED + CSV")

    # Koniec
    logging.info("="*70)
    logging.info("SPRACOVANIE PDF DOKUMENTOV - KONIEC")
    logging.info("="*70)

    logging.info("\n" + "="*70)
    logging.info("SPRACOVANIE DOKONČENÉ")
    logging.info("="*70)
