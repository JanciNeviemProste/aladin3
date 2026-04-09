# ALADIN3 - PDF Document Processing System

Automatizované spracovanie GDPR súhlasov a preberacích protokolov (PP) pomocou OCR technológie.

## 📂 Štruktúra projektu

```
ALADIN3/
├── Kod/                       # Zdrojový kód (commitovať do GIT)
│   ├── SWOT.py               # Hlavný spracovací skript
│   ├── create_student_map.py # Pomocný skript - generovanie CSV
│   ├── test_swot.py          # Unit testy
│   ├── requirements.txt      # Python závislosti
│   └── student_groups.csv    # Mapa študent → skupina
│
├── Skupiny/                   # Výstupy programu (NECOMMITOVAŤ - osobné údaje!)
│   ├── Skupina 27/           # Roztriedené PDF podľa skupín
│   │   ├── GDPR/             # GDPR súhlasy jednotlivých študentov
│   │   └── PP/               # Preberacie protokoly
│   ├── Skupina 28/
│   ├── ...
│   ├── *.log                 # Processing logy (pdf_processing.log, ...)
│   ├── NENAJDENI_STUDENTI.*  # Reporty nenájdených študentov
│   └── *.md                  # Dokumentácia výsledkov
│
└── Skupina *.pdf              # Vstupné PDF súbory (zostávajú v root)
```

---

## 🚀 Rýchly štart

### 1. Inštalácia závislostí

```bash
cd Kod/
pip install -r requirements.txt
```

### 2. Konfigurácia (prvé spustenie)

**Nainštaluj externé nástroje:**
- **Tesseract OCR:** https://github.com/UB-Mannheim/tesseract/wiki
- **Poppler:** https://github.com/oschwartz10612/poppler-windows/releases

**Uprav cesty v `Kod/SWOT.py` (riadky ~24-28):**
```python
POPPLER_PATH = r"C:\cesta\k\poppler\Library\bin"
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

### 3. Spustenie

```bash
cd Kod/
python SWOT.py
```

**Čo program robí:**
1. Načíta vstupné PDF súbory z `../` (Skupina 27.pdf, Skupina 28.pdf, ...)
2. Extrahuje mená študentov pomocou OCR (Tesseract)
3. Roztriedí dokumenty do `../Skupiny/Skupina XX/GDPR/` a `../Skupiny/Skupina XX/PP/`
4. Vytvorí reporty nenájdených študentov

---

## 📋 Výstupy

Po spracovaní sa vytvorí:

- **`../Skupiny/Skupina XX/GDPR/`** - GDPR súhlasy jednotlivých študentov (GDPR - Meno Priezvisko.pdf)
- **`../Skupiny/Skupina XX/PP/`** - Preberacie protokoly (PP - Meno Priezvisko.pdf)
- **`../Skupiny/NENAJDENI_STUDENTI.txt`** - Report nenájdených študentov (3 formáty: TXT, ENHANCED, CSV)
- **`../Skupiny/pdf_processing.log`** - Detailný log spracovania

---

## 🧪 Testovanie

```bash
cd Kod/

# Unit testy
pytest test_swot.py -v

# Test page order detekcie
python test_page_order.py
```

---

## 📚 Dokumentácia

- **Hlavný skript:** `Kod/SWOT.py` - kompletná dokumentácia funkcií
- **Analýza kvality:** `Skupiny/CODE_QUALITY_ANALYSIS.md` (81/100 - DOBRÁ kategória)
- **Výsledky deskew:** `Skupiny/DESKEW_VYSLEDKY.md` (zlepšenie OCR z 55.7% na 68%)
- **Výsledky spracovania:** `Skupiny/README_VYSLEDKY.md`

---

## ⚙️ Konfigurácia (pokročilé)

**OCR nastavenia** (`Kod/SWOT.py`):
```python
OCR_DPI = 300                  # DPI pre konverziu PDF → obrázky
OCR_DPI_AGGRESSIVE = 400       # Aggressive retry (vyššie DPI)
ENABLE_DESKEW = True           # Automatické vyrovnanie nakrivených skenov
```

**Fuzzy matching prahy:**
```python
FUZZY_THRESHOLD_STANDARD = 0.80  # Základné párovanie
FUZZY_THRESHOLD_RELAXED = 0.75   # Zachytí OCR chyby
FUZZY_THRESHOLD_LENIENT = 0.70   # Zachytí väčšie preklepy
```

---

## 🔧 Riešenie problémov

### Problém: "Tesseract nenájdený"
**Riešenie:** Skontroluj cestu v `SWOT.py` (riadok ~28):
```python
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

### Problém: "Poppler nenájdený"
**Riešenie:** Skontroluj cestu v `SWOT.py` (riadok ~24):
```python
POPPLER_PATH = r"C:\cesta\k\poppler\Library\bin"
```

### Problém: "CSV súbor nenájdený"
**Riešenie:** Vygeneruj CSV zo spracovaných PDF:
```bash
cd Kod/
python create_student_map.py
```

### Problém: Nízka úspešnosť OCR
**Riešenie:**
1. Zapni deskew: `ENABLE_DESKEW = True`
2. Zvýš aggressive DPI: `OCR_DPI_AGGRESSIVE = 500`
3. Skontroluj kvalitu vstupných PDF skenov

---

## ⚠️ Upozornenia

- **Vstupné PDF zostávajú v root** - ľahký prístup bez navigácie do podpriečinkov
- **Výstupy idú do Skupiny/** - NECOMMITOVAŤ do GIT! (obsahujú osobné údaje GDPR)
- **Kód je v Kod/** - commitovať len zmeny v tomto priečinku
- **Spúšťaj z Kod/** - program očakáva working directory = Kod/

---

## 📊 Štatistiky

- **Celková úspešnosť OCR:** ~68% (68/100 PDF súborov)
- **GDPR úspešnosť:** ~75% (lepšia kvalita dokumentov)
- **PP úspešnosť:** ~55% (menej textu, horšia kvalita)
- **Zlepšenie deskew:** +12.3% (z 55.7% na 68%)

---

## 📄 Licencia

Interné použitie pre ALADIN3 projekt.

---

**Verzia:** 2.0.0 | **Posledná aktualizácia:** 2026-01-24 | **Autor:** ALADIN3 Team
