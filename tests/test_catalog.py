import pytest

from shopbot.catalog import CatalogError, decode_upload, export_catalog, parse_catalog


def test_semicolon_and_bom():
    items = parse_catalog("﻿sku;title;price;description\ntea-1;Пуэр;1 290;вкусный\n")
    assert items == [{"sku": "tea-1", "title": "Пуэр", "price": 1290, "description": "вкусный"}]


def test_comma_and_float_price():
    items = parse_catalog('sku,title,price,description\na,"Чай, зелёный","499,90",\n')
    assert items[0]["title"] == "Чай, зелёный"
    assert items[0]["price"] == 499


@pytest.mark.parametrize("text, error", [
    ("", "нет колонок"),
    ("sku;title\n1;2\n", "нет колонок"),
    ("sku;title;price;description\n", "нет товаров"),
    ("sku;title;price;description\n;Чай;1;\n", "строка 2"),
    ("sku;title;price;description\na;Чай;дорого;\n", "не число"),
])
def test_errors(text, error):
    with pytest.raises(CatalogError, match=error):
        parse_catalog(text)


def test_export_roundtrip():
    items = parse_catalog(open("catalog.csv", encoding="utf-8").read())
    assert len(items) == 8
    assert parse_catalog(export_catalog(items)) == items


def test_decode_cp1251():
    assert decode_upload("цена".encode("cp1251")) == "цена"
    assert decode_upload("﻿цена".encode("utf-8")) == "цена"
