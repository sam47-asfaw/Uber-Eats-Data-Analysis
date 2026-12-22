"""Load and query the Uber Eats restaurants and menus dataset."""
import html
import re
from pathlib import Path

import pandas as pd

DATA = Path(__file__).with_name("data")

STATES = set(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH "
    "NJ NM NY NC ND OH OK OR PA PR RI SC SD TN TX UT VT VA WA WV WI WY".split())
# Uber Eats also delivers from shops. A place with any of these tags isn't a restaurant.
SHOP_TAGS = {"Convenience", "Everyday Essentials", "Grocery", "Home and Personal Care", "Pharmacy",
             "Baby", "Gift Store", "Liquor Stores", "Retail", "Beauty Supply", "Personal Care",
             "Flowers", "Florist", "Pet Supplies"}
# The same cuisine under two names.
SAME_TAG = {"Burger": "Burgers", "Sandwich": "Sandwiches", "Salad": "Salads",
            "Ice Cream + Frozen Yogurt": "Ice Cream and Frozen Yogurt"}
STATE_AND_ZIP = r",\s*([A-Z]{2})\b(?:,?\s*\d{5}(?:-\d{4})?)?\s*$"


def _tags(category):
    """Split "pizza, Coffee &amp; Tea" into tidy tags, each listed once."""
    tags = [t.strip().replace(" & ", " and ") for t in category.split(",")]
    tags = [t[:1].upper() + t[1:] for t in tags if t]
    return list(dict.fromkeys(SAME_TAG.get(t, t) for t in tags))


def load_restaurants(path=DATA / "restaurants.csv"):
    """Return one row per restaurant, with clean text and a state taken from the address."""
    r = pd.read_csv(path, dtype={"zip_code": str})
    for column in ("name", "category", "full_address"):
        r[column] = r[column].map(html.unescape, na_action="ignore")
    # One listing is across the border in Mexico, with prices in pesos.
    r = r[~r["full_address"].str.contains("Reynosa", na=False)].reset_index(drop=True)
    r["zip"] = r["zip_code"].str.extract(r"^\s*(\d{5})", expand=False)
    r["state"] = r["full_address"].str.extract(STATE_AND_ZIP, expand=False)
    r["state"] = r["state"].where(r["state"].isin(STATES))
    # One row has a price range of 17 dollar signs. Uber Eats only goes up to four.
    r["price_range"] = r["price_range"].where(r["price_range"].str.len() <= 4)
    r["price_level"] = r["price_range"].str.len()
    r["cuisines"] = r["category"].map(_tags, na_action="ignore")
    r["shop"] = r["cuisines"].map(lambda t: isinstance(t, list) and not SHOP_TAGS.isdisjoint(t))
    return r


def load_menus(path=DATA / "restaurant-menus.csv"):
    """Return one row per menu item, with the price as a number of dollars."""
    m = pd.read_csv(path, usecols=["restaurant_id", "category", "name", "price"])
    m["price"] = pd.to_numeric(m["price"].str.replace(" USD", "", regex=False), errors="coerce")
    # Items priced 0 are options and notes, not things you can buy on their own.
    m.loc[m["price"] <= 0, "price"] = float("nan")
    names = m["name"].astype("category")
    clean = {c: re.sub(r"[®™]", "", re.sub(r"\s+", " ", html.unescape(c))).strip() for c in names.cat.categories}
    m["name"] = names.map(clean).astype(object)
    return m


def common_items(menus, n=20):
    """Items offered by the most restaurants, ignoring upper and lower case."""
    unique = menus.assign(key=menus["name"].str.lower()).drop_duplicates(["restaurant_id", "key"])
    top = unique["key"].value_counts().head(n).index
    unique = unique[unique["key"].isin(top)]
    out = unique.groupby("key").agg(restaurants=("restaurant_id", "size"), price=("price", "median"),
                                    name=("name", lambda s: s.mode().iloc[0]))
    return out.sort_values("restaurants", ascending=False).set_index("name")


def add_rating(restaurants, prior=50):
    """Add a weighted score that pulls restaurants with few ratings toward the average."""
    rated = restaurants.dropna(subset=["score", "ratings"])
    mean = (rated["score"] * rated["ratings"]).sum() / rated["ratings"].sum()
    weighted = (rated["score"] * rated["ratings"] + mean * prior) / (rated["ratings"] + prior)
    return restaurants.assign(weighted=weighted)


def by_price_level(restaurants):
    """Ratings for each price level, $ to $$$$."""
    g = restaurants.dropna(subset=["price_level"]).groupby("price_range")
    return pd.DataFrame({"restaurants": g.size(), "share rated": g["score"].apply(lambda s: s.notna().mean()),
                         "median score": g["score"].median(), "median ratings": g["ratings"].median()})


def menu_prices(restaurants, menus, min_items=10):
    """Add each restaurant's median item price, for menus with at least min_items priced items."""
    g = menus.dropna(subset=["price"]).groupby("restaurant_id")["price"].agg(["size", "median"])
    typical = g.loc[g["size"] >= min_items, "median"]
    return restaurants.assign(menu_price=restaurants["id"].map(typical))


def by_cuisine(restaurants, column, min_restaurants=200):
    """Median of a column for each cuisine tag. A restaurant counts once for each of its tags."""
    tags = restaurants.explode("cuisines").rename(columns={"cuisines": "cuisine"})
    tags = tags.dropna(subset=["cuisine", column])
    out = tags.groupby("cuisine")[column].agg(["size", "median"])
    return out[out["size"] >= min_restaurants].sort_values("median", ascending=False)


def by_zip(restaurants, min_rated=20, good=4.5):
    """Zip codes by how many restaurants score at least `good`, with the share for context."""
    rated = restaurants.dropna(subset=["score", "zip"])
    out = rated.assign(good=rated["score"] >= good).groupby("zip").agg(
        rated=("good", "size"), highly_rated=("good", "sum"), share=("good", "mean"),
        state=("state", lambda s: s.mode().iloc[0] if s.notna().any() else None))
    return out[out["rated"] >= min_rated].sort_values(["highly_rated", "share"], ascending=False)
