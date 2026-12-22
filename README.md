# Uber Eats data analysis

What do Uber Eats restaurants sell, and which are rated best? This project explores 59,000 restaurants and 5 million menu items.

**What it finds**

1. **Menu items:** bottled water, Sprite and french fries are on the most menus.
2. **How many restaurants:** the data holds 59,064, but it can't give a US total. Almost half are in Texas, and states such as California and New York are missing.
3. **Highest rated:** cafes, bakeries and coffee shops score best.
4. **Price and popularity:** there is no meaningful link. The typical score is 4.6 at `$`, `$$` and `$$$` alike.
5. **Most expensive menus:** Indian, Thai and Italian, at about $12 for a typical item.
6. **Zip codes:** 75034 (Frisco, Texas) has the most highly rated restaurants. By share, Seattle zip codes do better.

## Try the demo

Open `demo/index.html` in a browser. Pick a cuisine or click a state to see the best places, zip codes and prices.

## Run the analysis

```
pip install -r requirements.txt
python download.py
jupyter notebook uber_eats.ipynb
```

The download is about 200 MB, unpacks to 900 MB and needs no Kaggle account. Git ignores it.

| File | What it is |
|---|---|
| `uber_eats.ipynb` | The analysis, with explanations and charts |
| `analysis.py` | Loading, cleaning and ranking functions |
| `download.py` | Downloads the data from Kaggle |
| `build_demo.py` | Rebuilds `demo/data.js` |
| `test_analysis.py` | Tests, run with `pytest` |

Data: [Uber Eats USA Restaurants and Menus](https://www.kaggle.com/datasets/ahmedshahriarsakib/uber-eats-usa-restaurants-menus), shared for educational use. This project isn't affiliated with Uber.
