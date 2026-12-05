# Marketing Performance Dashboard: Dummy Data Generator

Synthetic data and dashboard for the Improvado Technical Customer Success assignment: recreate a marketing performance dashboard in Looker Studio using dummy data.

> All data in this repo is synthetic. It does not come from any real company, client, or ad account.

## Links

- Live dashboard (Looker Studio): https://datastudio.google.com/s/nCVHo5yXI08
- Video walkthrough (unlisted): https://www.youtube.com/watch?v=EVxfFxWP8Iw

## What's in this repo

| File | Purpose |
|---|---|
| `generate_data.py` | Generates the dummy dataset (standard library only, no external installs needed) |
| `data/marketing_daily.csv` | Generated daily dataset, ready to load into Looker Studio |

## How to run

```bash
python generate_data.py
```

Requires **Python 3.12+** (uses `random.Random.binomialvariate` from the standard library). The seed is fixed (`42`) with a deterministic iteration order, so every run reproduces the same file and writes output to `data/marketing_daily.csv`.

## Dataset

Daily rows from `2022-01-01` through `2023-12-31` across four channels, nine data sources, thirteen campaigns, and prefixed ad sets (`<Campaign> | <Ad Set>`).

Columns: `Date, Channel, Data Source, Campaign, Ad Set, Impressions, Clicks, Spend, Video Views, Conversions`

- 4 channels: Programmatic, Paid Search, Paid Social, Organic
- 9 data sources: StackAdapt, Amazon Ad Server, Google Display & Video 360, Google Ads, Microsoft Ads, Facebook, LinkedIn Ads, Google Organic, Bing Organic
- 13 campaigns, each split into ad sets

Only raw counts and spend are stored. CTR, CPC, CPM, conversion rate, and CPA are calculated in the dashboard from summed totals (for example, `CTR = total clicks / total impressions`), never by averaging daily rates.

## Approach

The goal was to generate realistic-feeling daily data with clear analytical stories built in rather than pure uniform noise.

**Realistic mechanics**
- Impressions start from a campaign base volume and scale by day-of-week (`DOW`), separate 2022 and 2023 monthly seasonality (`MONTH_2022` and `MONTH_2023`), ad-set share, and log-normal noise (`RNG.lognormvariate(0.0, 0.06)`).
- Clicks and conversions are sampled with `RNG.binomialvariate` using bounded rates (`0.0` to `1.0`), so clicks never exceed impressions and conversions never exceed clicks.
- Spend follows each campaign's pricing model (`cpm` or `cpc`) with small random variance, while organic sources have `0.00` spend.
- Each channel has its own 2022-vs-2023 multipliers (`YEAR_2022`) so year-over-year changes vary across channels rather than using a single flat multiplier.

**Patterns deliberately built in** (so the dashboard has insights to find)
- Brand search campaigns drive strong conversion volume and low CPA.
- A two-week `Awareness Burst` in August 2023 (`Aug 10–23`) drives a sharp impression spike with low CTR.
- `Lookalike - Facebook` experiences a smooth CTR decline across 2023 (`(day - date(2023, 1, 1)).days / 364.0`), modeling creative or audience fatigue.
- Nonbrand search campaigns face higher unit costs in November and December (`1.42x` in 2023, `1.20x` in 2022) with a `0.90` CVR multiplier.
- Organic channels remain relatively steady compared to paid channels.

**Guards**
`generate_data.py` validates its configuration and output with assertions: ad-set shares per campaign sum to `1.0`, `CAMPAIGNS` and `AD_SETS_BY_CAMPAIGN` keys match, ratio bounds stay within `[0.0, 1.0]`, and generated rows have no duplicate `(Date, Campaign, Ad Set)` keys.

## Limitations

- Numbers are synthetic and plausible, not calibrated to a real client or benchmark.
- Behavioral patterns are intentionally modeled into the generator.
- The dashboard reads a single flat CSV table with no multi-touch attribution modeling or external joins.
