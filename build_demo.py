"""Write demo/data.js, the numbers behind demo/index.html.

The demo holds totals per zip code and short top lists, not the dataset itself.
"""
import json
from pathlib import Path

import pandas as pd

import analysis

CUISINES = 30   # the most common tags, offered in the demo's menu
TOP = 8         # restaurants kept per cuisine and state


def rounded(value, digits=2):
    return None if pd.isna(value) else round(float(value), digits)


def main():
    places = analysis.load_restaurants()
    menus = analysis.load_menus()
    r = analysis.menu_prices(analysis.add_rating(places[~places["shop"]]), menus)
    r = r.dropna(subset=["state", "zip"])
    r["zip_id"], zip_names = pd.factorize(r["zip"])
    where = r.groupby("zip_id").agg(lat=("lat", "median"), lng=("lng", "median"),
                                    state=("state", lambda s: s.mode().iloc[0]))
    zips = [[z, round(w.lat, 2), round(w.lng, 2), w.state] for z, w in zip(zip_names, where.itertuples())]

    names, name_ids = [], {}

    def top(rows):
        ids = []
        for x in rows.dropna(subset=["weighted"]).nlargest(TOP, "weighted").itertuples():
            if x.id not in name_ids:
                name_ids[x.id] = len(names)
                names.append([x.name, x.state, x.zip, x.score, int(x.ratings), rounded(x.menu_price)])
            ids.append(name_ids[x.id])
        return ids

    tags = r["cuisines"].explode().value_counts().head(CUISINES).index
    cuisines = []
    for tag in [None, *sorted(tags)]:
        rows = r if tag is None else r[r["cuisines"].map(lambda t: isinstance(t, list) and tag in t)]
        cells = rows.assign(good=rows["score"] >= 4.5, rated=rows["score"].notna()).groupby("zip_id").agg(
            n=("id", "size"), rated=("rated", "sum"), good=("good", "sum"))
        states = {}
        for state, group in [("", rows), *rows.groupby("state")]:
            price = group["menu_price"].median() if group["menu_price"].count() >= 10 else None
            states[state] = {"price": rounded(price), "top": top(group)}
        items = analysis.common_items(menus[menus["restaurant_id"].isin(rows["id"])], 18)
        cuisines.append({
            "name": tag or "All cuisines",
            "zips": [[int(i), int(c.n), int(c.rated), int(c.good)] for i, c in zip(cells.index, cells.itertuples())],
            "states": states,
            "items": [[i.Index, int(i.restaurants), rounded(i.price)] for i in items.itertuples()],
        })
    data = {"zips": zips, "restaurants": names, "cuisines": cuisines}
    out = Path(__file__).parent / "demo" / "data.js"
    out.write_text("const DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                   encoding="utf-8")
    print(f"Wrote {len(r):,} restaurants in {len(zips):,} zip codes to {out}")


if __name__ == "__main__":
    main()
