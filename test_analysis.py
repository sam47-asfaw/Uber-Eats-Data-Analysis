import pandas as pd
import pytest

import analysis


@pytest.fixture
def data(tmp_path):
    pd.DataFrame({
        "id": [1, 2, 3, 4], "position": 1, "name": ["Berries &amp; Bowls", "One Vote", "Diner", "New Place"],
        "score": [4.8, 5.0, 4.0, None], "ratings": [200, 1, 100, None],
        "category": ["Healthy, Vegan", "Vegan", "American", None], "price_range": ["$", "$$", "$", None],
        "full_address": ["1 Main St, Arlington, VA, 22201", "2 Elm St, Austin, TX, 78701-1234",
                         "3 Oak Ave, Arlington, VA 22201", None],
        "zip_code": ["22201", "78701-1234", "22201", None], "lat": 0.0, "lng": 0.0,
    }).to_csv(tmp_path / "r.csv", index=False)
    pd.DataFrame({
        "restaurant_id": [1, 1, 1, 2, 3], "category": "Food", "description": "",
        "name": ["Mac &amp;  Cheese", "mac &amp; cheese", "Fork", "Mac &amp; Cheese", "Soup"],
        "price": ["5.0 USD", "7.0 USD", "0.0 USD", "9.0 USD", "4.0 USD"],
    }).to_csv(tmp_path / "m.csv", index=False)
    return analysis.load_restaurants(tmp_path / "r.csv"), analysis.load_menus(tmp_path / "m.csv")


def test_restaurant_cleaning(data):
    r = data[0]
    assert r["name"][0] == "Berries & Bowls"
    assert r["state"].tolist()[:3] == ["VA", "TX", "VA"]
    assert r["zip"].tolist()[:3] == ["22201", "78701", "22201"]
    assert r["price_level"].tolist()[:3] == [1, 2, 1]


def test_free_items_have_no_price(data):
    assert data[1]["price"].isna().tolist() == [False, False, True, False, False]


def test_common_items_count_each_restaurant_once(data):
    top = analysis.common_items(data[1], 1)
    assert top.index[0] == "Mac & Cheese"
    assert top["restaurants"].iloc[0] == 2


def test_weighted_score_is_not_won_by_one_vote(data):
    assert analysis.add_rating(data[0]).nlargest(1, "weighted")["name"].iloc[0] == "Berries & Bowls"


def test_cuisines_and_zips(data):
    assert analysis.by_cuisine(data[0], "score", 1).loc["Vegan", "size"] == 2
    top = analysis.by_zip(data[0], min_rated=1).loc["22201"]
    assert (top["rated"], top["highly_rated"], top["share"]) == (2, 1, 0.5)


def test_menu_prices_need_enough_items(data):
    assert analysis.menu_prices(*data, min_items=2)["menu_price"].tolist()[0] == 6
    assert analysis.menu_prices(*data, min_items=3)["menu_price"].isna().all()


def test_cuisine_tags_are_tidied_and_not_repeated():
    assert analysis._tags("pizza, Pizza, Coffee & Tea, Burger") == ["Pizza", "Coffee and Tea", "Burgers"]


def test_shops_are_told_apart_from_restaurants(data):
    r = data[0]
    assert r["shop"].tolist() == [False] * 4
    assert not analysis.SHOP_TAGS.isdisjoint(analysis._tags("Snacks, Home & Personal Care"))
