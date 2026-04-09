# AKO FUNGUJE PROGRAM SWOT.py

**Autor:** Jan Stancl
**Datum:** 2026-01-24
**Verzia:** 1.0

---

## CO PROGRAM ROBI

Program SWOT.py **automaticky spracuva PDF dokumenty** (GDPR a PP formulare) a **triedi ich podla studentov** do skupin.

### VSTUP:
1. **Velke PDF subory** s nazvom "Skupina XX.pdf" (obsahuju dokumenty viacerych studentov)
2. **Prezenčky** (PDF subory formatu "XX - Y.pdf", napr. "27 - 1.pdf", "27 - 2.pdf") so zoznamom studentov v kazdej skupine a module

### VYSTUP:
Samostatne PDF subory pre kazdeho studenta, ulozene v priecinku:
```
Skupiny/
├── Skupina 27/
│   ├── GDPR/
│   │   ├── GDPR - Kobclus Jozef.pdf
│   │   ├── GDPR - Tuhovcak Rudolf.pdf
│   │   └── GDPR - Tuhovcakova Maria.pdf
│   └── PP/
│       ├── PP - Kobclus Jozef.pdf
│       ├── PP - Tuhovcak Rudolf.pdf
│       └── PP - Tuhovcakova Maria.pdf
```

---

## AKO TO FUNGUJE - KROK PO KROKU

### KROK 1: Nacitanie prezenčiek

**Ucel:** Vytvorit databazu studentov - kto je v ktorej skupine

**Proces:**
1. Program najde vsetky PDF subory formatu "XX - Y.pdf" (napr. "27 - 1.pdf" pre skupinu 27, modul 1)
2. Pre kazdu prezenčku:
   - Spusti OCR (opticke rozpoznavanie textu)
   - Hlada tabulku s hlavičkou "Meno a priezvisko"
   - Extrahuje vsetky mena zo stlpca
3. Vytvori mapu: `{meno studenta → cislo skupiny}`

**Priklad:**
```
Subory prezenčiek:
  - 27 - 1.pdf (skupina 27, modul 1)
  - 27 - 2.pdf (skupina 27, modul 2)
  - 28 - 1.pdf (skupina 28, modul 1)

Subor "27 - 1.pdf" obsahuje:
  - Kobclus Jozef → skupina 27
  - Tuhovcak Rudolf → skupina 27
  - Tuhovcakova Maria → skupina 27
```

**Vysledok:** Databaza vsetkych studentov a ich skupin

---

### KROK 2: Spracovanie velkych PDF suborov

**Vstup:** Subory typu "Skupina 27.pdf", "Skupina 28.pdf" atd.

**Proces:**
1. Program rozdeli PDF na jednotlive strany
2. Pre kazdu stranu zisti, ci je to:
   - **DATA strana** (obsahuje "Meno a priezvisko:") → prva strana dokumentu
   - **PODPISY strana** (obsahuje "Podpis", "Datum") → druha strana dokumentu
   - **HEADER** (iba hlavička) → preskočit

**Vysledok:** Pary stran (1. strana + 2. strana = kompletny dokument)

---

### KROK 3: Rozpoznanie typu dokumentu (GDPR vs PP)

**Metoda:** Analyza klučovych slov v texte

#### GDPR dokument sa pozna podla keywords:
- "gdpr"
- "osobne udaje"
- "spracovan"
- "ochrana udajov"
- "GDPR -"
- "osobnych udajov"

#### PP dokument sa pozna podla keywords:
- "preberac"
- "protokol"
- "dodavka"
- "prevzat"
- "PP -"
- "preberaci"

**Priklad:**
```
Text obsahuje "GDPR" a "spracovanie osobnych udajov"
→ Program: "Toto je GDPR dokument"

Text obsahuje "preberaci protokol" a "dodavka"
→ Program: "Toto je PP dokument"
```

---

### KROK 4: Extrakcia mena studenta z dokumentu

**Ciel:** Zistit, ktoremu studentovi patri tento dokument

**Proces:**
1. Program hlada riadok s textom "Meno a priezvisko:"
2. Extrahuje text za dvojbodkou
3. Vyčisti meno:
   - Odstrani tituly (Ing., Mgr., PhD., ...)
   - Odstrani čiarky a nadbytočne medzery
   - Odstrani diakritiku (ľščťžýáíé → lstzzyaie)
4. Prehodi poradie: "Jozef Kobclus" → "Kobclus Jozef"

**Priklad:**
```
V PDF je text: "Meno a priezvisko: Ing. Jozef Kobclus, PhD."

Program extrahuje:
1. "Ing. Jozef Kobclus, PhD."
2. Odstrani tituly: "Jozef Kobclus"
3. Prehodi: "Kobclus Jozef"
4. Odstrani diakritiku: "Kobclus Jozef" (uz bez diakritiky)
```

**Problem OCR:** Ak OCR zle prečita text (napr. "Kobclus" → "Kobclųs"), program to moze pokazit.

---

### KROK 5: Fuzzy matching (parovanie s prezenčkami)

**Problem:** OCR nie je perfektny, moze urobit chyby (napr. "Kobclus" → "Kobclųs")

**Riesenie:** Program pouziva "fuzzy matching" - hlada najlepsiu zhodu aj pri preklepoch

**Ako to funguje:**
1. Program ma databazu z prezenčiek: ["Kobclus Jozef", "Tuhovcak Rudolf", ...]
2. Z dokumentu extrahuje: "Kobclųs Jozef" (s chybou)
3. Porovna s kazdym menom v databaze a vypočita podobnost (0.0 - 1.0)
4. Ak podobnost ≥ 80%, povazuje to za zhodu

#### Urovne fuzzy matchingu:
- **STANDARD** (80%): Bezne OCR chyby
- **RELAXED** (75%): Vačsie OCR chyby
- **LENIENT** (70%): Este vačsie chyby

**Priklad:**
```
Extrahovane meno: "Kobclųs Jozef" (s chybou)
Prezenčka ma: "Kobclus Jozef"

Podobnost: 95% ✓ → ZHODA!
→ Program: "Tento dokument patri studentovi Kobclus Jozef zo skupiny 27"
```

**Ak nenajde zhodu:** Vytvori subor "GDPR - Unknown Unknown.pdf"

---

### KROK 6: Automaticka korekcia orientacie (deskew)

**Problem:** Niektore naskenovane dokumenty su nakrivo (rotovane o 90°)

**Riesenie:** Program automaticky deteguje uhol a vyrowna dokument

**Proces:**
1. Detekuje uhol natočenia textu pomocou OpenCV
2. Ak uhol > 0.5°, otoči dokument
3. Ulozi spravne orientovany dokument

**Priklad:**
```
Program deteguje: uhol = -89.92° (dokument je otočeny o 90°)
→ Automaticky otoči dokument na spravnu orientaciu (na vysku)
```

---

### KROK 7: Ulozenie vysledkov

**Struktura vystupu:**
```
Skupiny/
├── Skupina 27/
│   ├── GDPR/
│   │   ├── GDPR - Kobclus Jozef.pdf
│   │   ├── GDPR - Tuhovcak Rudolf.pdf
│   │   └── GDPR - Tuhovcakova Maria.pdf
│   └── PP/
│       ├── PP - Kobclus Jozef.pdf
│       ├── PP - Tuhovcak Rudolf.pdf
│       └── PP - Tuhovcakova Maria.pdf
├── Skupina 28/
│   ├── GDPR/
│   └── PP/
...
```

**Kazdy subor obsahuje:**
- 1. strana: Formular s udajmi ("Meno a priezvisko:", atd.)
- 2. strana: Podpisy a datumy

---

## STATISTIKY A REPORTY

Po spracovani program vytvori:

1. **SPRAVNE_SUBORY_NA_NAHRATIE.txt** - zoznam vsetkych suborov
2. **FINALNE_VYSLEDKY.md** - statistiky uspesnosti
3. **Konzolovy vypis:**
   ```
   Celkova uspesnost: 69.6% (71/102 suborov)
   - GDPR: 34 spravnych z 49 (69.4%)
   - PP: 38 spravnych z 53 (71.7%)
   - Unknown Unknown: 31 (nenasli sa v prezenčkach)
   ```

---

## PREČO NIEKTORE ZLYHAJU (Unknown Unknown)?

### Dovody:
1. **OCR chyba** - Tesseract zle prečital meno (napr. "I" namiesto "l")
2. **Zla kvalita skenu** - Rozmazany text, nizky kontrast
3. **Student nie je v prezenčke** - Meno v dokumente sa nezhoduje s prezenčkou
4. **Zla orientacia** - Dokument je otočeny prilis nakrivo
5. **Header namiesto mena** - Program extrahoval text z hlavičky namiesto mena

### Riesenie:
- Manualne skontrolovat povodne PDF
- Ak je dokument zly, znovu oskenovat
- Ak je OCR chyba, opravit ručne

---

## KRITICKE SUBORY

### Vstupne subory:
1. **Skupina XX.pdf** - Velke PDF so vsetkymi dokumentmi v skupine
2. **XX - Y.pdf** - Prezenčky (napr. "27 - 1.pdf" = skupina 27, modul 1) so zoznamom studentov

### Vystupne priecinky:
1. **Skupiny/Skupina XX/GDPR/** - GDPR dokumenty studentov
2. **Skupiny/Skupina XX/PP/** - PP dokumenty studentov

### Konfiguračne konstanty (v kode):
- `OCR_DPI = 300` - Kvalita OCR
- `FUZZY_THRESHOLD_STANDARD = 0.80` - Podobnost pre matching (80%)
- `ENABLE_DESKEW = True` - Automaticka korekcia orientacie

---

## ZAVER

### Program SWOT.py automatizuje:

1. ✓ Nacitanie prezenčiek → databaza studentov
2. ✓ Rozdelenie velkych PDF → jednotlive dokumenty
3. ✓ Rozpoznanie typu (GDPR vs PP) → podla keywords
4. ✓ Extrakcia mena → z "Meno a priezvisko:"
5. ✓ Fuzzy matching → aj s OCR chybami
6. ✓ Korekcia orientacie → automaticky deskew
7. ✓ Ulozenie → Skupiny/Skupina XX/GDPR|PP/

### Vysledok:
Kazdy student ma svoje dokumenty v samostatnych suboroch, pripravene na nahratie do systemu.

---

## PRIKLAD POUZIVANIA

### 1. Priprav vstupne subory:
```
Kod/
├── SWOT.py
├── 27 - 1.pdf      (prezenčka skupiny 27, modul 1)
├── 27 - 2.pdf      (prezenčka skupiny 27, modul 2)
├── Skupina 27.pdf  (velke PDF s dokumentmi)
├── Skupina 28.pdf
...
```

### 2. Spusti program:
```bash
cd Kod
python SWOT.py
```

### 3. Program vytvori vystup:
```
Skupiny/
├── Skupina 27/
│   ├── GDPR/
│   │   ├── GDPR - Kobclus Jozef.pdf
│   │   ├── GDPR - Tuhovcak Rudolf.pdf
│   │   └── ...
│   └── PP/
│       ├── PP - Kobclus Jozef.pdf
│       └── ...
```

### 4. Skontroluj vysledky:
- Otvor `Skupiny/SPRAVNE_SUBORY_NA_NAHRATIE.txt`
- Pozri si statistiky uspesnosti
- Nahraj subory z priecinku `nahravanie/` (iba 100% uspesne skupiny)

---

**Poznamka:** Pre otazky alebo problemy kontaktuj autora.
