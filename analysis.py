"""Rossmann Store Sales: do promotions create sales or borrow them from next week?

Data: Kaggle "Rossmann Store Sales" (train.csv, store.csv).
Usage: python analysis.py <data_dir> <out_dir>
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

DATA, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- load + checks
raw = pd.read_csv(DATA / "train.csv", parse_dates=["Date"], dtype={"StateHoliday": str})
checks = {
    "rows": len(raw),
    "stores": raw.Store.nunique(),
    "date_min": str(raw.Date.min().date()),
    "date_max": str(raw.Date.max().date()),
    # 180 stores have no rows for 2014-07-01..2014-12-31: we only ever compare
    # a store with itself and only use complete Mon-Fri weeks, so the gap
    # removes weeks but cannot create a fake dip.
    "stores_with_gap": int((raw.groupby("Store").size() < raw.groupby("Store").size().max() - 30).sum()),
    "open_days_zero_sales": int(((raw.Open == 1) & (raw.Sales == 0)).sum()),
}

t = raw[(raw.Open == 1) & (raw.Sales > 0)].copy()
t["wk"] = t.Date - pd.to_timedelta(t.Date.dt.dayofweek, unit="D")  # Monday of week

# ---------------------------------------------------------------- promo calendar
# Promo is chain-wide, Mon-Fri, and (almost) alternates week on / week off.
cal = t.groupby("wk").Promo.max().rename("wp").to_frame()
cal["prev"], cal["next"], cal["prev2"] = cal.wp.shift(1), cal.wp.shift(-1), cal.wp.shift(2)

def week_type(r):
    if r.wp == 1:
        if r.prev == 1:
            return "promo_2nd_week"      # 2nd of two back-to-back promo weeks
        if r.next == 1:
            return "promo_1st_of_double"
        return "promo_single"
    if r.prev == 1 and r.prev2 == 1:
        return "off_after_double"       # off week after a 2-week promo
    if r.prev == 1:
        return "off_after_single"
    return "off_other"                   # only New Year weeks

cal["type"] = cal.apply(week_type, axis=1)
checks["weeks_by_type"] = cal.type.value_counts().to_dict()
t = t.join(cal[["wp", "type"]], on="wk")

# exclusions: public holidays and the Christmas/New Year season
md = t.Date.dt.month * 100 + t.Date.dt.day
t["excl"] = (t.StateHoliday != "0") | (md >= 1215) | (md <= 106)
t = t[~t.excl]

# ---------------------------------------------------------------- 1) day-level lift
# baseline = same store, same weekday, same month, non-promo week
t["ym"] = t.Date.dt.to_period("M")
base = (t[t.wp == 0].groupby(["Store", "DayOfWeek", "ym"])[["Sales", "Customers"]]
        .mean().rename(columns={"Sales": "bS", "Customers": "bC"}))
d = t.join(base, on=["Store", "DayOfWeek", "ym"]).dropna(subset=["bS"])
promo = d[(d.Promo == 1) & (d.DayOfWeek <= 5)]
off = d[(d.Promo == 0) & (d.DayOfWeek <= 5)]
by_day = promo.groupby("DayOfWeek").agg(S=("Sales", "sum"), B=("bS", "sum"),
                                        C=("Customers", "sum"), BC=("bC", "sum"))
by_day["lift"] = by_day.S / by_day.B - 1
by_day["cust_lift"] = by_day.C / by_day.BC - 1
by_day["share_of_extra"] = (by_day.S - by_day.B) / (by_day.S - by_day.B).sum()

res = {
    "promo_day_sales_lift": promo.Sales.sum() / promo.bS.sum() - 1,
    "promo_day_customer_lift": promo.Customers.sum() / promo.bC.sum() - 1,
    "basket_promo": promo.Sales.sum() / promo.Customers.sum(),
    "basket_off": off.Sales.sum() / off.Customers.sum(),
    "by_weekday": by_day[["lift", "cust_lift", "share_of_extra"]].round(4).to_dict("index"),
}
res["basket_lift"] = res["basket_promo"] / res["basket_off"] - 1

# ---------------------------------------------------------------- 2) week-level natural experiment
# store x week Mon-Fri sales, complete weeks only, December excluded
wd = t[t.DayOfWeek <= 5]
sw = (wd.groupby(["Store", "wk"]).agg(S=("Sales", "sum"), C=("Customers", "sum"),
                                       n=("Sales", "size"), wp=("wp", "first"), type=("type", "first"))
        .reset_index())
sw = sw[(sw.n == 5) & (sw.wk.dt.month != 12)]

# leave-one-out baseline: mean of the same store's OFF weeks within +-8 weeks, own week excluded
def add_baseline(g):
    g = g.sort_values("wk")
    offw = g[g.wp == 0]
    for col in ["S", "C"]:
        vals = []
        for wk in g.wk:
            m = offw[(offw.wk >= wk - pd.Timedelta(weeks=8)) & (offw.wk <= wk + pd.Timedelta(weeks=8))
                     & (offw.wk != wk)][col]
            vals.append(m.mean() if len(m) >= 2 else np.nan)
        g["b" + col] = vals
    return g

sw = sw.groupby("Store", group_keys=False).apply(add_baseline).dropna(subset=["bS"])
weekly = (sw.groupby(["wk", "type"]).apply(lambda g: pd.Series({
            "lift": g.S.sum() / g.bS.sum() - 1, "cust_lift": g.C.sum() / g.bC.sum() - 1, "stores": len(g)}))
          .reset_index())
weekly.to_csv(OUT / "weekly_lift.csv", index=False)

summary = weekly.groupby("type").agg(weeks=("lift", "size"), mean_lift=("lift", "mean"),
                                     median_lift=("lift", "median"))
res["week_types"] = summary.round(4).to_dict("index")

rng = np.random.default_rng(42)
def diff_ci(a, b, n=10000):
    A, B = weekly[weekly.type == a].lift.values, weekly[weekly.type == b].lift.values
    boots = [rng.choice(A, len(A)).mean() - rng.choice(B, len(B)).mean() for _ in range(n)]
    return {"diff": A.mean() - B.mean(), "ci95": list(np.percentile(boots, [2.5, 97.5]))}

res["hangover_extra"] = diff_ci("off_after_double", "off_after_single")
res["second_week_vs_single"] = diff_ci("promo_2nd_week", "promo_single")
res["share_of_2nd_week_gain_given_back"] = (
    -res["hangover_extra"]["diff"] / res["week_types"]["promo_2nd_week"]["mean_lift"])

out = {"checks": checks, "results": res}
(OUT / "results.json").write_text(json.dumps(out, indent=2, default=float))
print(json.dumps(out, indent=2, default=float))
