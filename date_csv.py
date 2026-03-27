import pandas as pd
import requests
import time
from tqdm import tqdm

MANUAL_RELEASE_DATES = {
    901583: "2015-04-14",
}
parse_dt = pd.Timestamp("2026-03-25")
start_dt = parse_dt - pd.Timedelta(weeks=2)

dates = pd.DataFrame([
    {"id": 0, "date": parse_dt},
    {"id": 1, "date": start_dt},
])
dates = dates.set_index("id")

games = pd.read_csv("top100forever.csv")


def fetch_release_date(appid: int) -> pd.Timestamp | None:
    if appid in MANUAL_RELEASE_DATES:
        print(
            f"  [manual] appid={appid} → {MANUAL_RELEASE_DATES[appid]}")
        return pd.to_datetime(MANUAL_RELEASE_DATES[appid])

    url = f"https://store.steampowered.com/api/appdetails?appids={appid}&filters=release_date"
    
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json()
        raw = data[str(appid)]["data"]["release_date"]["date"]
        if not raw:
            print(f"  [!] appid={appid}: empty date")
            return None
        return pd.to_datetime(raw, dayfirst=False, errors="coerce")
    except Exception as e:
        print(f"  [!] appid={appid}: {e}")
        return None


mask = games["start_dt_id"] == 2
unique_appids = games.loc[mask, "appid"].unique()

appid_to_dt_id = {}
duplicates = {}

for appid in tqdm(unique_appids, 'Processing games'):
    appid = int(appid)
    release_date = fetch_release_date(appid)
    
    if release_date is None or pd.isna(release_date):
        print(f"  [skip] appid={appid}: date undefined")
        continue
    
    if release_date in dates.date.values:
        duplicates[appid] = int(
            dates[dates.date == release_date].index.values[0])
    else:
        new_id = len(dates)
        dates.loc[new_id] = {"date": release_date}
        appid_to_dt_id[appid] = new_id
    
    time.sleep(0.3)


def resolve_start_dt_id(row):
    if row["start_dt_id"] != 2:
        return row["start_dt_id"]
    
    appid = int(row["appid"])
    if appid in appid_to_dt_id:
        return appid_to_dt_id[appid]
    if appid in duplicates:
        return duplicates[appid]
    return 2


games["start_dt_id"] = games.apply(resolve_start_dt_id, axis=1)

full_range = pd.date_range(dates["date"].min(), dates["date"].max(), freq="D")
missing = full_range.difference(dates["date"])
next_id = dates.index.max() + 1
gap_rows = pd.DataFrame({"date": missing}, index=range(next_id, next_id + len(missing)))
dates = pd.concat([dates, gap_rows]).sort_values("date")
dates.index.name = "id"

dates.to_csv("dates.csv", index=True)
games.to_csv("top100forever_updated.csv", index=False)
