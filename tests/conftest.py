import pytest

from shopbot.catalog import parse_catalog
from shopbot.db import Storage


@pytest.fixture
def db():
    storage = Storage(":memory:")
    with open("catalog.csv", encoding="utf-8") as f:
        storage.replace_catalog(parse_catalog(f.read()))
    return storage
