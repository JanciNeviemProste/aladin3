#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rozdelí všetky GDPR/PP batch PDF-ká na samostatné per-person dokumenty
a skopíruje prezenčky do správnych priečinkov pre skupiny:
  - Skupina TVR1  (Tvrdošín 1)
  - Skupina TVR3  (Tvrdošín 3)
  - Skupina TVR4  (Tvrdošín 4 — iba prezenčky)
  - Skupina TS1   (Trstená 1)
  - Skupina TS2   (Trstená 2)
  - Skupina TS3   (Trstená 3)

Priradenia strán overené OCR výstupom. Každá osoba = 2 strany.
Idempotentný: ak cieľ už existuje, preskočí.

POZOR: TVR3 má V GDPR a PP súboroch RÔZNE poradie osôb!
"""

import os
import shutil
from pathlib import Path
from PyPDF2 import PdfReader, PdfWriter


BASE = Path(__file__).parent.parent
SKUPINY = BASE / "Skupiny"


# ---------- priradenia strán --------------------------------------------------

TVR1_PEOPLE = [
    ("Zdenka Kudzbeľová",      1,  2),
    ("Marta Garajova",         3,  4),
    ("Jarmila Vrláková",       5,  6),
    ("Ladislav Vrlak, Ing.",   7,  8),
    ("Elena Brňáková",         9, 10),
    ("Magdaléna Kováčiková",  11, 12),
    ("Eva Horváthová, Mgr.",  13, 14),
    ("Elena Hlušáková",       15, 16),
]

TS1_PEOPLE = [
    ("Gabriela Sečanská",      1,  2),
    ("Stanislav Butkovič",     3,  4),
    ("Daniela Butkovičová",    5,  6),
    ("Anna Gejdošová, Mgr.",   7,  8),
    ("Kvetoslav Konupka",      9, 10),
    ("Anna Nejedlíková",      11, 12),
    ("Mária Kendralová",      13, 14),
    ("Mária Bednárová",       15, 16),
    ("Marián Bednár",         17, 18),
    ("Jozef Révaj",           19, 20),
]

TS2_PEOPLE = [
    ("Marta Bednárová",          1,  2),
    ("Mária Kabáčová, Mgr.",     3,  4),
    ("Ján Kadlub",               5,  6),
    ("Ľubomír Kabáč",            7,  8),
    ("Elena Kadlubová",          9, 10),
    ("Daniela Gallová",         11, 12),
    ("Anna Schifferdeckerová",  13, 14),
    ("Marta Tušárová",          15, 16),
    ("Ján Steinhubl",           17, 18),
    ("Eva Babiaková",           19, 20),
    ("Margita Vajdetková",      21, 22),
]

TS3_PEOPLE = [
    ("Štefan Vajdetka",        1,  2),
    ("Anna Floreková",         3,  4),
    ("Jozef Novara",           5,  6),
    ("Veronika Bajzová, Mgr.", 7,  8),
    ("Anna Stolárik",          9, 10),
    ("Ľudmila Chudá",         11, 12),
    ("Helena Prokopová",      13, 14),
    ("Andrej Jesenský",       15, 16),
    ("Anna Kabáčová",         17, 18),
    ("Anna Durišová",         19, 20),
    ("Ján Krátky",            21, 22),
    ("Ľubomír Vnenk",         23, 24),
]

# TVR3 — GDPR a PP majú RÔZNE poradie! Nutné dve samostatné zoznamy.
TVR3_GDPR_PEOPLE = [
    ("Júlia Olešová",              1,  2),
    ("Miroslav Gandi, PaedDr.",    3,  4),
    ("Dezider Kačír",              5,  6),
    ("Anna Štecová",               7,  8),
    ("Klementína Zuberská",        9, 10),
    ("Jana Gazdíková",            11, 12),
    ("Štefan Zuberský",           13, 14),
]

TVR3_PP_PEOPLE = [
    ("Štefan Zuberský",            1,  2),
    ("Klementína Zuberská",        3,  4),
    ("Anna Štecová",               5,  6),
    ("Júlia Olešová",              7,  8),
    ("Miroslav Gandi, PaedDr.",    9, 10),
    ("Dezider Kačír",             11, 12),
    ("Jana Gazdíková",            13, 14),
]


# ---------- helpers -----------------------------------------------------------

def sanitize(name: str) -> str:
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "_")
    return name.strip()


def split_pdf(input_pdf: Path, out_dir: Path, doc_type: str, people: list) -> tuple[int, int]:
    """Vráti (vytvorené, preskočené)."""
    if not input_pdf.exists():
        print(f"  [SKIP] vstup neexistuje: {input_pdf.name}")
        return 0, 0

    reader = PdfReader(str(input_pdf))
    total = len(reader.pages)
    print(f"\n{input_pdf.name} ({total} strán) -> {out_dir.relative_to(BASE)}")
    out_dir.mkdir(parents=True, exist_ok=True)

    created = 0
    skipped = 0
    for name, start, end in people:
        safe = sanitize(name)
        target = out_dir / f"{doc_type} - {safe}.pdf"
        if target.exists():
            print(f"  [=]  existuje: {target.name}")
            skipped += 1
            continue

        writer = PdfWriter()
        for idx in range(start - 1, end):
            writer.add_page(reader.pages[idx])
        with open(target, "wb") as f:
            writer.write(f)
        print(f"  [OK] str {start}-{end} -> {target.name}")
        created += 1

    return created, skipped


def copy_prezencky(pattern_prefix: str, dest_dir: Path) -> int:
    """Skopíruje všetky Prezenčka-<prefix>*.pdf z BASE do dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for src in sorted(BASE.glob(f"Prezenčka-{pattern_prefix}*.pdf")):
        target = dest_dir / src.name
        if target.exists():
            print(f"  [=]  existuje: {target.name}")
            continue
        shutil.copy2(src, target)
        print(f"  [OK] skopírované: {target.name}")
        count += 1
    return count


def rename_file(old: Path, new: Path, label: str):
    if old.exists() and not new.exists():
        old.rename(new)
        print(f"  [OK] {label}: {old.name} -> {new.name}")
    elif new.exists() and not old.exists():
        print(f"  [=]  {label}: už premenované")
    elif old.exists() and new.exists():
        print(f"  [!]  {label}: existujú OBA súbory, vyžaduje ručný zásah")
    else:
        print(f"  [SKIP] {label}: ani pôvodný ani nový súbor neexistuje")


def fix_existing_renames():
    """Opravy z predošlých behov (chyby v rozpoznaní mien)."""
    # TVR1 GDPR: Vráková -> Vrláková (manželka Ladislava Vrlaka)
    rename_file(
        SKUPINY / "Skupina TVR1" / "GDPR" / "GDPR - Jarmila Vráková.pdf",
        SKUPINY / "Skupina TVR1" / "GDPR" / "GDPR - Jarmila Vrláková.pdf",
        "TVR1/GDPR Vráková->Vrláková",
    )
    # TS3 PP: Ďurigová -> Durišová (potvrdené pri 300 DPI OCR oboch GDPR-TS3 a PP-TS3)
    rename_file(
        SKUPINY / "Skupina TS3" / "PP" / "PP - Anna Ďurigová.pdf",
        SKUPINY / "Skupina TS3" / "PP" / "PP - Anna Durišová.pdf",
        "TS3/PP Ďurigová->Durišová",
    )


# ---------- main --------------------------------------------------------------

def main():
    print("=== Opravy existujúcich súborov ===")
    fix_existing_renames()

    print("\n=== Skupina TVR1 ===")
    split_pdf(BASE / "GDPR-TVR1.pdf", SKUPINY / "Skupina TVR1" / "GDPR", "GDPR", TVR1_PEOPLE)
    split_pdf(BASE / "PP-TVR1.pdf",   SKUPINY / "Skupina TVR1" / "PP",   "PP",   TVR1_PEOPLE)
    print(f"\nPrezenčky TVR1 -> {(SKUPINY / 'Skupina TVR1' / 'Prezenčky').relative_to(BASE)}")
    copy_prezencky("TVR1", SKUPINY / "Skupina TVR1" / "Prezenčky")

    print("\n=== Skupina TVR3 ===")
    split_pdf(BASE / "GDPR-TVR3.pdf", SKUPINY / "Skupina TVR3" / "GDPR", "GDPR", TVR3_GDPR_PEOPLE)
    split_pdf(BASE / "PP-TVR3.pdf",   SKUPINY / "Skupina TVR3" / "PP",   "PP",   TVR3_PP_PEOPLE)
    print(f"\nPrezenčky TVR3 -> {(SKUPINY / 'Skupina TVR3' / 'Prezenčky').relative_to(BASE)}")
    copy_prezencky("TVR3", SKUPINY / "Skupina TVR3" / "Prezenčky")

    print("\n=== Skupina TVR4 (iba prezenčky) ===")
    print(f"Prezenčky TVR4 -> {(SKUPINY / 'Skupina TVR4' / 'Prezenčky').relative_to(BASE)}")
    copy_prezencky("TVR4", SKUPINY / "Skupina TVR4" / "Prezenčky")

    print("\n=== Skupina TS1 ===")
    split_pdf(BASE / "GDPR-TS1.pdf", SKUPINY / "Skupina TS1" / "GDPR", "GDPR", TS1_PEOPLE)
    split_pdf(BASE / "PP-TS1.pdf",   SKUPINY / "Skupina TS1" / "PP",   "PP",   TS1_PEOPLE)
    print(f"\nPrezenčky TS1 -> {(SKUPINY / 'Skupina TS1' / 'Prezenčky').relative_to(BASE)}")
    copy_prezencky("TS1", SKUPINY / "Skupina TS1" / "Prezenčky")

    print("\n=== Skupina TS2 ===")
    split_pdf(BASE / "GDPR-TS2.pdf", SKUPINY / "Skupina TS2" / "GDPR", "GDPR", TS2_PEOPLE)
    split_pdf(BASE / "PP-TS2.pdf",   SKUPINY / "Skupina TS2" / "PP",   "PP",   TS2_PEOPLE)
    print(f"\nPrezenčky TS2 -> {(SKUPINY / 'Skupina TS2' / 'Prezenčky').relative_to(BASE)}")
    copy_prezencky("TS2", SKUPINY / "Skupina TS2" / "Prezenčky")

    print("\n=== Skupina TS3 ===")
    split_pdf(BASE / "GDPR-TS3.pdf", SKUPINY / "Skupina TS3" / "GDPR", "GDPR", TS3_PEOPLE)
    split_pdf(BASE / "PP-TS3.pdf",   SKUPINY / "Skupina TS3" / "PP",   "PP",   TS3_PEOPLE)

    print("\nHotovo.")


if __name__ == "__main__":
    main()
