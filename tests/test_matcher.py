from shopbot.matcher import find_topic, parse_keywords, score
from shopbot.seed import TOPICS


def test_parse_keywords():
    assert parse_keywords(" Достав, КУРЬЕР,, ёлка ") == ["достав", "курьер", "елка"]
    assert parse_keywords("") == []
    assert parse_keywords(None) == []


def test_word_matches_by_start():
    assert score("Доставите завтра?", ["достав"]) == 1
    assert score("а курьером можно", ["курьер", "достав"]) == 1
    assert score("привет", ["достав"]) == 0


def test_phrase_counts_more():
    assert score("Во сколько вы открываетесь?", ["во сколько"]) == 2
    assert score("сколько стоит", ["во сколько"]) == 0


def test_find_topic_on_seed():
    assert find_topic("Сколько стоит доставка в Казань?", TOPICS)["key"] == "delivery"
    assert find_topic("можно оплатить картой?", TOPICS)["key"] == "payment"
    assert find_topic("хочу вернуть, не подошёл размер", TOPICS)["key"] == "return"
    assert find_topic("во сколько вы работаете в субботу", TOPICS)["key"] == "hours"


def test_no_topic():
    assert find_topic("Есть ли пуэр в наличии?", TOPICS) is None
    assert find_topic("", TOPICS) is None
