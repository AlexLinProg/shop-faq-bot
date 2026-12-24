import csv
import io

FIELDS = ("sku", "title", "price", "description")


class CatalogError(ValueError):
    pass


def parse_catalog(text):
    """CSV с колонками sku, title, price, description. Разделитель ; или ,"""
    text = text.lstrip("﻿")
    first = text.splitlines()[0] if text.strip() else ""
    delimiter = ";" if ";" in first else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    missing = [f for f in FIELDS if f not in (reader.fieldnames or [])]
    if missing:
        raise CatalogError("нет колонок: " + ", ".join(missing))

    items = []
    for n, row in enumerate(reader, start=2):
        sku = (row["sku"] or "").strip()
        title = (row["title"] or "").strip()
        if not sku or not title:
            raise CatalogError(f"строка {n}: пустой sku или название")
        price = (row["price"] or "").replace(" ", "").replace("\xa0", "")
        try:
            price = int(float(price.replace(",", "."))) if price else 0
        except ValueError:
            raise CatalogError(f"строка {n}: цена «{row['price']}» не число")
        items.append({
            "sku": sku,
            "title": title,
            "price": price,
            "description": (row["description"] or "").strip(),
        })
    if not items:
        raise CatalogError("в файле нет товаров")
    return items


def export_catalog(products):
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\n")
    writer.writerow(FIELDS)
    for p in products:
        writer.writerow([p["sku"], p["title"], p["price"], p["description"]])
    return out.getvalue()


def decode_upload(data: bytes):
    # excel у нас часто сохраняет csv в cp1251
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise CatalogError("не получилось прочитать файл, сохраните его в UTF-8")
