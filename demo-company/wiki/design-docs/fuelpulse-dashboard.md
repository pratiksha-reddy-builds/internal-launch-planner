# Design doc: FuelPulse dashboard

*Fictional company document for the Newsroom demo.*

| | |
|---|---|
| Status | Live since 2026-11-18 (announced) |
| Owner | Ngozi Eze, Analytics Engineer |
| Team | Data & Analytics |
| Ticket | Epic: FuelPulse dashboard |
| Source code | https://github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump |

## Summary

FuelPulse is an internal web dashboard that shows how fuel prices move from a barrel of crude oil to the price at the pump, using public data from the U.S. Energy Information Administration (EIA).

## Problem

Fleet, Finance and Procurement each tracked fuel prices in their own spreadsheets, copied by hand from the EIA website. Numbers disagreed between teams and were often a week or two out of date.

## What changes for users

- One place to see crude oil, wholesale and pump prices side by side
- Five tabs: **Overview**, **Explorer**, **Pump Anatomy** (what makes up the price of a gallon), **Trip & Fleet Lab** (fuel cost of a trip or a fleet) and **Fuel 101** (plain-English explainer)
- No more copying numbers from the EIA website

## How it works

- Python ETL downloads EIA files, cleans them and writes Parquet files
- FastAPI backend queries the Parquet files with DuckDB
- React frontend with charts
- Crude prices (WTI and Brent) are daily spot prices; retail and wholesale prices are EIA weekly series; state fuel taxes are approximate

## Data sources and classification

| Data | Source | Classification |
|---|---|---|
| Crude, wholesale and retail fuel prices | EIA public data | Public |
| State fuel tax rates | Public sources, approximate | Public |

No customer, driver or fuel card data is used.

## Limitations

- Retail and wholesale prices update **weekly**, not in real time
- State taxes are approximate
- Trip & Fleet Lab estimates are for planning, not for invoicing

## Access

Open to all staff at the FuelPulse link on the intranet. No access request needed.

## Who uses this

- **Fleet Operations:** fuel prices and fuel costs for trip planning
- **Finance:** fuel costs for budgets and monthly reports
- **Procurement:** fuel prices when buying fuel
- **Executive:** fuel costs as a company KPI

## Rollout

Announced 2026-11-18 by all-staff email and `#company-news`. Walkthrough session held 2026-11-21.
