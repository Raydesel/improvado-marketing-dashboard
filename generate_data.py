"""Dummy daily marketing data for the Looker Studio recreation.

Grain: one row per day, ad set, campaign, and data source (2022-01-01 through 2023-12-31).
2022 exists so a 2023 date range can show a previous-period comparison.

Raw counts only. Looker Studio should calculate CTR, CPC, CPM, conversion rate,
and CPA from sums. Pre-averaged rates would be wrong if Looker summed them.

The 2023 shape is deliberate:
- Programmatic impressions peak in March, May, and especially August.
- Paid search peaks in March and October.
- Paid social rises into August, then drops in September.
- Organic stays almost flat.
- A two-week August display burst and an always-on video campaign buy a lot of
  impressions and relatively few conversions.
- Brand search produces the bulk of conversions and achieves a very low CPA
  (especially when filtered to brand search campaigns).
- Facebook lookalike click-through fades smoothly from January to December.
- Nonbrand search gets more expensive in November and December.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

RNG = random.Random(42)

# Monday=0 ... Sunday=6.
DOW = {
    "Paid Search": [1.08, 1.10, 1.12, 1.10, 1.06, 0.72, 0.64],
    "Paid Social": [0.90, 0.94, 0.98, 1.00, 1.06, 1.18, 1.22],
    "Programmatic": [0.96, 1.00, 1.02, 1.02, 1.04, 1.08, 1.06],
    "Organic": [1.04, 1.08, 1.08, 1.06, 1.02, 0.84, 0.78],
}

MONTH_2023 = {
    "Programmatic": [0.85, 0.62, 1.18, 0.70, 1.22, 0.78, 0.96, 1.55, 1.12, 0.74, 0.90, 0.96],
    "Paid Search": [0.70, 0.95, 1.35, 0.82, 1.10, 0.72, 0.84, 0.92, 0.58, 1.25, 0.88, 1.02],
    "Paid Social": [0.85, 0.78, 0.82, 0.95, 1.02, 1.10, 1.18, 1.22, 0.70, 1.05, 0.88, 0.98],
    "Organic": [0.96, 0.97, 1.02, 0.98, 1.01, 0.99, 1.03, 1.05, 0.98, 1.02, 0.97, 1.00],
}

# Distinct 2022 monthly seasonality so 2022 is not a scaled copy of 2023.
MONTH_2022 = {
    "Programmatic": [0.90, 0.74, 1.04, 0.88, 1.08, 0.92, 1.02, 1.14, 0.95, 0.86, 0.98, 1.05],
    "Paid Search": [0.78, 0.88, 1.15, 0.94, 1.02, 0.85, 0.90, 0.96, 0.76, 1.12, 0.95, 1.06],
    "Paid Social": [0.92, 0.86, 0.90, 0.88, 0.96, 1.04, 1.08, 1.02, 0.84, 0.97, 0.93, 1.01],
    "Organic": [0.98, 0.95, 1.00, 1.01, 0.97, 1.02, 0.99, 1.01, 1.00, 0.98, 1.01, 0.99],
}

# Per-channel 2022 vs 2023 multipliers: (impressions, ctr, price, cvr)
YEAR_2022 = {
    "Programmatic": (0.80, 1.04, 0.95, 1.00),
    "Paid Search": (0.92, 1.00, 0.88, 1.08),
    "Paid Social": (0.70, 1.12, 0.85, 1.03),
    "Organic": (0.97, 1.00, 1.00, 1.00),
}

# Pricing is "cpc" or "cpm". Search is bought on clicks. The rest is bought on impressions.
# name, channel, source, base daily impressions, ctr, price model, price, cvr, video rate
CAMPAIGNS = [
    ("Prospecting - Display", "Programmatic", "StackAdapt", 26000, 0.0016, "cpm", 4.80, 0.008, 0.00),
    ("Retargeting - Display", "Programmatic", "Amazon Ad Server", 14000, 0.0038, "cpm", 8.50, 0.022, 0.00),
    ("Video - Product Launch", "Programmatic", "Google Display & Video 360", 24000, 0.0032, "cpm", 14.00, 0.005, 0.62),
    ("Awareness Burst", "Programmatic", "StackAdapt", 18000, 0.0009, "cpm", 6.50, 0.003, 0.04),
    ("Brand - Google", "Paid Search", "Google Ads", 4200, 0.092, "cpc", 1.85, 0.078, 0.00),
    ("Nonbrand - Google", "Paid Search", "Google Ads", 6800, 0.038, "cpc", 3.40, 0.024, 0.00),
    ("Brand - Microsoft", "Paid Search", "Microsoft Ads", 1600, 0.084, "cpc", 1.55, 0.071, 0.00),
    ("Nonbrand - Microsoft", "Paid Search", "Microsoft Ads", 2400, 0.034, "cpc", 2.70, 0.021, 0.00),
    ("Lookalike - Facebook", "Paid Social", "Facebook", 26000, 0.0110, "cpm", 6.20, 0.014, 0.10),
    ("Retargeting - Facebook", "Paid Social", "Facebook", 7000, 0.0170, "cpm", 7.40, 0.015, 0.05),
    ("ABM - LinkedIn", "Paid Social", "LinkedIn Ads", 1900, 0.0052, "cpc", 8.40, 0.042, 0.02),
    ("Content Hub - Google", "Organic", "Google Organic", 3500, 0.046, "cpc", 0.00, 0.032, 0.00),
    ("Content Hub - Bing", "Organic", "Bing Organic", 900, 0.041, "cpc", 0.00, 0.028, 0.00),
]

# For each campaign: list of (ad_set_name, impr_share, ctr_mult, price_mult, cvr_mult)
# impr_share values per campaign must sum to 1.0.
AD_SETS_BY_CAMPAIGN: dict[str, list[tuple[str, float, float, float, float]]] = {
    "Prospecting - Display": [
        ("Interest - Tech & SaaS", 0.45, 1.05, 0.96, 1.05),
        ("Contextual - Business News", 0.35, 0.95, 1.00, 0.95),
        ("Broad - Open Exchange", 0.20, 0.90, 1.08, 0.90),
    ],
    "Retargeting - Display": [
        ("Site Visitors - 14d", 0.60, 1.12, 1.04, 1.15),
        ("Cart / Pricing Abandoners", 0.40, 0.82, 0.94, 0.78),
    ],
    "Video - Product Launch": [
        ("15s Bumper - Pre-Roll", 0.55, 0.92, 0.92, 0.85),
        ("30s Feature Spot - In-Stream", 0.45, 1.10, 1.10, 1.18),
    ],
    "Awareness Burst": [
        ("High-Reach - Tier 1 Cities", 0.65, 1.04, 1.02, 1.05),
        ("Frequency Cap - Broad", 0.35, 0.92, 0.96, 0.90),
    ],
    "Brand - Google": [
        ("Exact Match - Core Brand", 0.70, 1.14, 0.95, 1.18),
        ("Phrase Match - Brand + Terms", 0.30, 0.67, 1.12, 0.58),
    ],
    "Nonbrand - Google": [
        ("High-Intent - Solutions", 0.45, 1.15, 1.12, 1.25),
        ("Category - Comparison", 0.35, 0.92, 0.95, 0.85),
        ("Broad Mod - Discovery", 0.20, 0.78, 0.82, 0.68),
    ],
    "Brand - Microsoft": [
        ("Exact Match - Core Brand", 0.72, 1.10, 0.96, 1.12),
        ("Phrase Match - Brand", 0.28, 0.74, 1.10, 0.69),
    ],
    "Nonbrand - Microsoft": [
        ("Enterprise - Desktop", 0.55, 1.08, 1.06, 1.14),
        ("General - Nonbrand", 0.45, 0.90, 0.93, 0.83),
    ],
    "Lookalike - Facebook": [
        ("1% Purchasers LAL", 0.45, 1.15, 1.08, 1.22),
        ("2%-5% Converters LAL", 0.35, 0.94, 0.96, 0.88),
        ("Engagement LAL - 90d", 0.20, 0.78, 0.90, 0.70),
    ],
    "Retargeting - Facebook": [
        ("High-Intent Engaged - 7d", 0.55, 1.12, 1.05, 1.18),
        ("Video Viewers - 50%+", 0.45, 0.85, 0.94, 0.78),
    ],
    "ABM - LinkedIn": [
        ("VP & C-Level - Target Accounts", 0.50, 1.10, 1.15, 1.20),
        ("Managers & Leads - Target Accounts", 0.50, 0.90, 0.85, 0.80),
    ],
    "Content Hub - Google": [
        ("Guides & Tutorials", 0.60, 1.06, 1.00, 1.08),
        ("Blog & Industry Notes", 0.40, 0.91, 1.00, 0.88),
    ],
    "Content Hub - Bing": [
        ("Guides & Tutorials", 0.60, 1.05, 1.00, 1.05),
        ("Blog & Industry Notes", 0.40, 0.92, 1.00, 0.92),
    ],
}

# Import-time guards.
for camp, sets in AD_SETS_BY_CAMPAIGN.items():
    assert abs(sum(s[1] for s in sets) - 1.0) < 1e-9, f"Ad set shares do not sum to 1.0 for {camp}"
assert {c[0] for c in CAMPAIGNS} == set(AD_SETS_BY_CAMPAIGN), "CAMPAIGNS and AD_SETS_BY_CAMPAIGN keys mismatch"


def daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def rand_count(expected: float, cap: int | None = None) -> int:
    expected = max(0.0, expected)
    whole = int(expected)
    if RNG.random() < expected - whole:
        whole += 1
    if cap is not None:
        whole = min(whole, cap)
    return whole


def rows_for(day: date, spec: tuple) -> list[dict]:
    name, channel, source, base_impr, base_ctr, model, price, base_cvr, video_rate = spec
    month_i = day.month - 1
    month_table = MONTH_2023 if day.year == 2023 else MONTH_2022
    y_impr, y_ctr, y_price, y_cvr = YEAR_2022[channel] if day.year == 2022 else (1.0, 1.0, 1.0, 1.0)

    impr_mult = month_table[channel][month_i] * DOW[channel][day.weekday()] * y_impr
    if name == "Awareness Burst":
        if day.year == 2023 and date(2023, 8, 10) <= day <= date(2023, 8, 23):
            impr_mult *= 5.2
        elif day.year == 2023 and day.month == 8:
            impr_mult *= 1.35
        elif day.year == 2023 and day.month in (7, 9):
            impr_mult *= 1.20
        elif day.year == 2022 and day.month == 8:
            impr_mult *= 1.10

    campaign_ctr_mult = y_ctr
    campaign_cvr_mult = y_cvr
    campaign_price_mult = y_price

    if source == "Facebook" and name.startswith("Lookalike") and day.year == 2023:
        fade = (day - date(2023, 1, 1)).days / 364.0
        campaign_ctr_mult *= 1.05 - 0.40 * fade

    if "Nonbrand" in name and day.month in (11, 12):
        campaign_price_mult *= 1.42 if day.year == 2023 else 1.20
        campaign_cvr_mult *= 0.90

    ad_sets = AD_SETS_BY_CAMPAIGN[name]
    out_rows: list[dict] = []

    for raw_ad_set_name, share, as_ctr_mult, as_price_mult, as_cvr_mult in ad_sets:
        prefixed_ad_set = f"{name} | {raw_ad_set_name}"
        impressions = max(0, round(base_impr * impr_mult * share * RNG.lognormvariate(0.0, 0.06)))

        ctr = min(max(base_ctr * campaign_ctr_mult * as_ctr_mult, 0.0), 1.0)
        clicks = RNG.binomialvariate(impressions, ctr)

        cvr = min(max(base_cvr * campaign_cvr_mult * as_cvr_mult, 0.0), 1.0)
        conversions = RNG.binomialvariate(clicks, cvr)

        unit_price = price * campaign_price_mult * as_price_mult
        if model == "cpm":
            spend = round(impressions / 1000 * unit_price * RNG.uniform(0.97, 1.03), 2)
        else:
            spend = 0.0 if unit_price == 0 else round(clicks * unit_price * RNG.uniform(0.97, 1.03), 2)

        video_views = rand_count(impressions * video_rate * RNG.uniform(0.94, 1.06), cap=impressions)

        out_rows.append(
            {
                "Date": day.isoformat(),
                "Channel": channel,
                "Data Source": source,
                "Campaign": name,
                "Ad Set": prefixed_ad_set,
                "Impressions": impressions,
                "Clicks": clicks,
                "Spend": f"{spend:.2f}",
                "Video Views": video_views,
                "Conversions": conversions,
            }
        )

    return out_rows


def main() -> None:
    out = Path(__file__).resolve().parent / "data" / "marketing_daily.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "Date",
        "Channel",
        "Data Source",
        "Campaign",
        "Ad Set",
        "Impressions",
        "Clicks",
        "Spend",
        "Video Views",
        "Conversions",
    ]
    rows = []
    for day in daterange(date(2022, 1, 1), date(2023, 12, 31)):
        for spec in CAMPAIGNS:
            rows.extend(rows_for(day, spec))

    # Post-generation uniqueness guard.
    assert len({(r["Date"], r["Campaign"], r["Ad Set"]) for r in rows}) == len(rows), "Duplicate grain rows detected"

    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()