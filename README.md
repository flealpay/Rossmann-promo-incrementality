# Rossmann promotions: new sales or borrowed sales?

Do retail promotions create incremental sales, or do they just pull next week's sales forward?
Analysis of the public Kaggle dataset **Rossmann Store Sales** (1,017,209 store-days, 1,115 German drugstores, Jan 2013 – Jul 2015).

<img src="assets/carousel_1.png" width="60%">

## Key results
| Question | Result |
|---|---|
| Sales lift on a promo day (vs same store, weekday, month without promo) | **+39%** |
| …of which more customers / bigger baskets | +20% / +16% (€8.38 → €9.71 per customer) |
| Share of the promo-week uplift on Mon + Tue | 56% (Mon +64% → Fri +21%) |
| Lift in the 2nd of two back-to-back promo weeks | **+37%** (normal promo week +39%; diff 95% CI −6 to +1 pts) |
| Off-week after a 2-week promo vs after a 1-week promo | −0.6% vs +0.4% (diff −1 pt, 95% CI −4 to +2) |

## Method
Promos are chain-wide, Mon–Fri, nearly every other week, so every off-week follows a promo and there is no clean control week.
The 11 times the chain ran **two promo weeks back-to-back** serve as a natural experiment: if promos mostly pull demand forward, the 2nd week should fade and the week after should dip harder. Neither shows a detectable effect.

- Baseline (weekly test): each store's own off-weeks within ±8 weeks, the tested week left out.
- Only complete Mon–Fri store-weeks; public holidays, Dec 15 – Jan 6 and all December weeks removed.
- Data check: 180 stores have no rows for Jul–Dec 2014. Stores are only compared with themselves, so the gap removes weeks but cannot create a fake dip.
- Week-level bootstrap (10,000 draws) for confidence intervals.

## Limits
- Revenue, not margin: no product, price or cost data.
- Observational: the chain chose when to run double promos.
- The absolute pull-forward of a normal 1-week promo cannot be measured (no off-week without a promo before it); only the *extra* week's effect.
- Small sample: 11 double-promo events, 7–8 usable per comparison.

## Visuals
<img src="assets/carousel_2.png" width="32%"> <img src="assets/carousel_3.png" width="32%"> <img src="assets/carousel_4.png" width="32%">

Full 5-page LinkedIn carousel: [assets/rossmann_promo_carousel.pdf](assets/rossmann_promo_carousel.pdf)

## Run
```bash
pip install -r requirements.txt
# put train.csv and store.csv from https://www.kaggle.com/c/rossmann-store-sales/data in ./data
python analysis.py data output      # writes output/results.json, output/weekly_lift.csv
# carousel: open carousel/carousel.html in Chrome and print to PDF (1080x1350 pages)
```
Or open `rossmann_promo_analysis.ipynb`.

## Repo
- `analysis.py`: full analysis, writes `results.json` and `weekly_lift.csv`
- `rossmann_promo_analysis.ipynb`: same analysis as a notebook, with outputs
- `carousel/carousel.html`: the LinkedIn carousel in HTML/CSS (numbers from `results/results.json`; fonts: Bricolage Grotesque, Anton, Space Mono, DM Sans from Google Fonts)
- `results/`: outputs from the run used in the post

Data is not included (Kaggle terms). Not affiliated with Rossmann.
