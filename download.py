"""Download the dataset from Kaggle into data/. No account is needed."""
import io
import zipfile
from pathlib import Path

import requests

URL = ("https://www.kaggle.com/api/v1/datasets/download/"
       "ahmedshahriarsakib/uber-eats-usa-restaurants-menus")
FILES = ["restaurants.csv", "restaurant-menus.csv"]


def main():
    folder = Path(__file__).parent / "data"
    folder.mkdir(exist_ok=True)
    print("Downloading about 200 MB...")
    response = requests.get(URL, timeout=600)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        for name in FILES:
            archive.extract(name, folder)
            print(f"Saved {folder / name}")


if __name__ == "__main__":
    main()
