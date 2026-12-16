#!/usr/bin/env python3
"""
Μετατρέπει ένα Skroutz XML feed σε αρχείο προϊόντων για το ChatGPT Business Hub
(JSONL συμπιεσμένο με gzip). Τρέχει καθημερινά μέσω GitHub Actions.

ΠΡΙΝ ΤΟ ΤΡΕΞΕΙΣ: άλλαξε τις 3 γραμμές παρακάτω (XML_URL, SELLER_NAME).
"""
import gzip
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation
from pathlib import Path

# ================= ΡΥΘΜΙΣΕΙΣ — ΑΛΛΑΞΕ ΑΥΤΕΣ ΤΙΣ ΓΡΑΜΜΕΣ =================
XML_URL = "https://www.example.gr/feeder/skroutz.xml"   # <-- το URL του Skroutz XML σου
SELLER_NAME = "Το Κατάστημά Μου"                        # <-- το όνομα του καταστήματός σου
STORE_COUNTRY = "GR"                                    # χώρα καταστήματος
TARGET_COUNTRIES = ["GR"]                               # χώρες πώλησης
CURRENCY = "EUR"
# =========================================================================

OUTPUT = Path("chatgpt-products.jsonl.gz")
REPORT = Path("report.json")


def text(product, tag):
    el = product.find(tag)
    return (el.text or "").strip() if el is not None and el.text else ""


def clean_description(raw):
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:5000]


def map_availability(product):
    avail = text(product, "availability").lower()
    if "προπαραγγελ" in avail:
        return "pre_order"
    if "κατόπιν παραγγελ" in avail or "κατοπιν παραγγελ" in avail:
        return "backorder"
    if "εξαντλ" in avail:
        return "out_of_stock"
    if "διαθέσιμ" in avail or "διαθεσιμ" in avail:
        return "in_stock"
    return "in_stock" if text(product, "in_stock").upper() == "Y" else "out_of_stock"


def format_price(raw):
    try:
        value = Decimal(raw.replace(",", "."))
    except (InvalidOperation, AttributeError):
        return None
    if value <= 0:
        return None
    return f"{value:.2f} {CURRENCY}"


def previous_row_count():
    """Διαβάζει το προηγούμενο δημοσιευμένο αρχείο (αν υπάρχει) για τον έλεγχο ασφαλείας."""
    if not OUTPUT.exists():
        return None
    try:
        with gzip.open(OUTPUT, "rt", encoding="utf-8") as fh:
            return sum(1 for line in fh if line.strip())
    except Exception:
        return None


def main():
    print(f"Κατεβάζω το XML από: {XML_URL}")
    req = urllib.request.Request(XML_URL, headers={"User-Agent": "Mozilla/5.0"})
    xml_bytes = urllib.request.urlopen(req, timeout=120).read()
    root = ET.fromstring(xml_bytes)
    products = root.findall(".//product")
    print(f"Προϊόντα στο XML: {len(products)}")

    rows = []
    dropped = {"no_brand": 0, "no_image": 0, "no_price": 0, "no_url": 0, "no_id": 0}
    for p in products:
        item_id = text(p, "id")
        if not item_id:
            dropped["no_id"] += 1
            continue
        brand = text(p, "manufacturer")
        if not brand:
            dropped["no_brand"] += 1
            continue
        image = text(p, "image")
        if not image:
            dropped["no_image"] += 1
            continue
        price = format_price(text(p, "price_with_vat"))
        if not price:
            dropped["no_price"] += 1
            continue
        url = text(p, "link")
        if not url:
            dropped["no_url"] += 1
            continue

        title = text(p, "name")[:150]
        description = clean_description(text(p, "description")) or title
        additional = [
            (e.text or "").strip()
            for e in p.findall("additional_imageurl")
            if e.text and e.text.strip()
        ]

        row = {
            "item_id": item_id,
            "title": title,
            "description": description,
            "url": url,
            "brand": brand,
            "seller_name": SELLER_NAME,
            "image_url": image,
            "availability": map_availability(p),
            "price": price,
            "target_countries": TARGET_COUNTRIES,
            "store_country": STORE_COUNTRY,
        }
        if additional:
            row["additional_image_urls"] = additional
        category = text(p, "category").strip(" >")
        if category:
            row["category"] = category
        mpn = text(p, "mpn")
        if mpn:
            row["mpn"] = mpn
        rows.append(row)

    print(f"Έγκυρες γραμμές: {len(rows)} | Απορρίφθηκαν: {dropped}")

    # Έλεγχος ασφαλείας: αν οι γραμμές έπεσαν >20% από την προηγούμενη έκδοση,
    # κάτι πήγε στραβά με το XML — κρατάμε το παλιό αρχείο και σταματάμε με σφάλμα.
    prev = previous_row_count()
    if prev and len(rows) < prev * 0.8:
        print(f"ΣΦΑΛΜΑ: οι γραμμές έπεσαν από {prev} σε {len(rows)} (>20%). "
              "Το προηγούμενο αρχείο παραμένει live.")
        sys.exit(2)

    tmp = OUTPUT.with_suffix(".gz.new")
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    tmp.replace(OUTPUT)

    availability = {}
    for r in rows:
        availability[r["availability"]] = availability.get(r["availability"], 0) + 1
    report = {
        "xml_products": len(products),
        "valid_rows": len(rows),
        "dropped": dropped,
        "availability": availability,
        "description_equals_title": sum(1 for r in rows if r["description"] == r["title"]),
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
