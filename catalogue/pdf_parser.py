"""
PDF datasheet parser for Palfinger sensor catalogue.
Extracts pin assignments, electrical data, dimensions, and other specs
from industrial sensor datasheets (supports German + English).
"""
import re
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

# ── Section classification keywords (German + English) ─────────────────

_SECTION_MAP = {
    'pin_assignment': [
        'pin', 'belegung', 'stecker', 'anschluss', 'connector', 'wiring',
        'pinout', 'pin-out', 'kabel', 'cable',
    ],
    'electrical': [
        'spannung', 'voltage', 'strom', 'current', 'power', 'leistung',
        'betriebsspannung', 'versorgung', 'supply', 'schutzart elektrisch',
    ],
    'performance': [
        'messbereich', 'range', 'auflösung', 'resolution', 'genauigkeit',
        'accuracy', 'output', 'ausgang', 'signal', 'frequenz', 'frequency',
        'wiederholgenauigkeit', 'repeatability', 'hysterese', 'hysteresis',
    ],
    'dimensions': [
        'abmessung', 'dimension', 'gewicht', 'weight', 'größe', 'size',
        'länge', 'length', 'ø', 'durchmesser', 'diameter', 'höhe', 'height',
        'breite', 'width', 'tiefe', 'depth', 'maße',
    ],
    'environmental': [
        'temperatur', 'temperature', 'ip', 'schutzklasse', 'protection',
        'schutzgrad', 'schutzart', 'umgebung', 'environment', 'humidity',
        'feuchtigkeit', 'vibration', 'shock', 'schock',
    ],
}

# ── Regex patterns ─────────────────────────────────────────────────────

# Pin patterns — covers "1  +Ub", "Pin 1: +Ub", "1: CAN High", "4  n.c."
_PIN_TEXT = re.compile(
    r'(?:^|Pin\s*)(\d{1,2})\s*[:\-–]?\s+'
    r'([+\-]?(?:Ub|Vcc|GND|CAN[\s_]?High|CAN[\s_]?Low|OUT|IN\s*[+\-]?|Signal|'
    r'Schirm|Shield|SDA|SCL|CLK|n\.?c\.?|PE|Earth|Masse|Analog|Digital|'
    r'RS[\s\-]?485|SSI[\s+\-]|CANopen)[^\n\r]{0,60})',
    re.IGNORECASE | re.MULTILINE,
)

_VOLTAGE = re.compile(
    r'(?:Versorgungsspannung|Supply\s+Voltage|Betriebsspannung|Ub)[^\n]{0,30}?'
    r'([\d,\.]+\s*[\.…\-–]+\s*[\d,\.]+\s*V\s*(?:DC|AC)?)',
    re.IGNORECASE,
)
_CURRENT = re.compile(
    r'(?:Stromaufnahme|Current\s+Consumption|Strom\b)[^\n]{0,30}?'
    r'((?:max\.?\s*)?[\d,\.]+\s*m?A[^\n,]{0,30})',
    re.IGNORECASE,
)
_PROTECTION = re.compile(r'\b(IP\s*\d{2}[A-Z]?)\b', re.IGNORECASE)
_TEMPERATURE = re.compile(
    r'(?:Betriebstemperatur|Operating\s+Temp(?:erature)?|Temperaturbereich)'
    r'[^\n]{0,20}?(-\s*\d+\s*°?\s*C[^\n,]{0,30})',
    re.IGNORECASE,
)
_RANGE = re.compile(
    r'(?:Messbereich|Measuring\s+Range|Meßbereich|Measure\s+Range)'
    r'[^\n]{0,20}?'
    r'([\d,\.]+\s*[\.…\-–]+\s*[\d,\.]+\s*(?:mm|m|bar|°|mbar|N|kg))',
    re.IGNORECASE,
)
_RESOLUTION = re.compile(
    r'(?:Auflösung|Resolution)\s*[:\=]?\s*([^\n,]{3,60})',
    re.IGNORECASE,
)
_DIMENSIONS = re.compile(
    r'(?:Abmessungen|Dimensions?|Maße|Gehäuse(?:maße)?)\s*[:\=]?\s*'
    r'(Ø\s*[\d,\.]+\s*mm[^\n,]{0,40}|[\d,\.]+\s*(?:×|x|X)\s*[\d,\.]+[^\n,]{0,40})',
    re.IGNORECASE,
)
_WEIGHT = re.compile(
    r'(?:Gewicht|Weight)\s*[:\=]?\s*([\d,\.]+\s*(?:g|kg))',
    re.IGNORECASE,
)
_OUTPUT = re.compile(
    r'(?:Ausgangssignal|Output\s+Signal|Ausgang\b)\s*[:\=]?\s*([^\n,]{4,80})',
    re.IGNORECASE,
)

_TEXT_PATTERNS: List[tuple] = [
    ('electrical',   'Supply Voltage',   _VOLTAGE),
    ('electrical',   'Current Consumption', _CURRENT),
    ('environmental','Protection Degree', _PROTECTION),
    ('environmental','Temperature Range', _TEMPERATURE),
    ('performance',  'Measuring Range',  _RANGE),
    ('performance',  'Resolution',       _RESOLUTION),
    ('performance',  'Output Signal',    _OUTPUT),
    ('dimensions',   'Dimensions',       _DIMENSIONS),
    ('dimensions',   'Weight',           _WEIGHT),
]


# ── Helpers ────────────────────────────────────────────────────────────

def _clean(text: str) -> str:
    return re.sub(r'\s+', ' ', (text or '')).strip()


def _classify_key(key: str) -> str:
    kl = key.lower()
    for section, keywords in _SECTION_MAP.items():
        if any(kw in kl for kw in keywords):
            return section
    return 'general'


def _looks_like_pin_table(table: list) -> bool:
    if not table or len(table) < 2:
        return False
    digit_rows = sum(
        1 for row in table
        if row and row[0] and str(row[0]).strip().lstrip('Pin').strip().isdigit()
    )
    return digit_rows >= 2


def _row_to_kv(row: list) -> tuple:
    """Return (key, value) from a table row, collapsing None cells."""
    cells = [_clean(str(c)) for c in row if c is not None]
    if len(cells) >= 2:
        return cells[0], ' | '.join(cells[1:])
    return '', ''


# ── Main parser ────────────────────────────────────────────────────────

def parse_pdf_datasheet(file_path: str) -> List[Dict]:
    """
    Parse an industrial sensor PDF datasheet.
    Returns list of dicts: {section, key, value, order}
    """
    try:
        import pdfplumber
    except ImportError:
        logger.error('pdfplumber not installed. Run: pip install pdfplumber')
        return []

    results: List[Dict] = []
    order = 0
    full_text = ''
    found_pins: set = set()

    def _add(section: str, key: str, value: str):
        nonlocal order
        key, value = _clean(key), _clean(value)
        if key and value and len(key) < 300 and len(value) < 1000:
            results.append({'section': section, 'key': key, 'value': value, 'order': order})
            order += 1

    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ''
                full_text += '\n' + text

                for table in page.extract_tables():
                    if not table:
                        continue

                    if _looks_like_pin_table(table):
                        for row in table:
                            if not row or len(row) < 2:
                                continue
                            # Normalize: "Pin 3" → "3", "3" → "3"
                            raw_pin = _clean(str(row[0])).lstrip('Pin').strip()
                            if not raw_pin.isdigit():
                                continue
                            signal = _clean(' '.join(str(c) for c in row[1:] if c))
                            if signal and raw_pin not in found_pins:
                                found_pins.add(raw_pin)
                                _add('pin_assignment', f'Pin {raw_pin}', signal)
                    else:
                        # Generic table → classify each row
                        for row in table:
                            k, v = _row_to_kv(row)
                            if k and v:
                                _add(_classify_key(k), k, v)

    except Exception:
        logger.exception('PDF parsing failed for %s', file_path)
        return results

    # ── Fallback: extract pins from raw text ───────────────────────────
    if not found_pins:
        for match in _PIN_TEXT.finditer(full_text):
            raw_pin = match.group(1)
            signal = _clean(match.group(2))
            if raw_pin not in found_pins and signal:
                found_pins.add(raw_pin)
                _add('pin_assignment', f'Pin {raw_pin}', signal)

    # ── Regex extraction from full text ───────────────────────────────
    already_found_keys = {r['key'] for r in results}
    for section, key, pattern in _TEXT_PATTERNS:
        if key in already_found_keys:
            continue
        match = pattern.search(full_text)
        if match:
            value = _clean(match.group(1))
            if value:
                _add(section, key, value)

    return results
