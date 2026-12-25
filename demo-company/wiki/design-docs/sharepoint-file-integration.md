# Design doc: SharePoint file integration

*Fictional company document for the Newsroom demo.*

| | |
|---|---|
| Status | Built and tested. Go-live date to be confirmed |
| Owner | Theo Ramaswamy, Data Engineer |
| Team | Data & Analytics |
| Ticket | Epic: SharePoint file integration |

## Summary

Spreadsheets saved in two SharePoint folders now load into the data warehouse automatically every night, so the numbers show up in dashboards the next morning without anyone emailing files to the data team.

## Problem

Finance and Procurement email monthly spreadsheets (budgets, supplier rate cards) to the data team, who load them by hand. Loads are late when someone is on holiday, and files are sometimes overwritten with the wrong version.

## What changes for users

- Save the spreadsheet to the right SharePoint folder; it appears in dashboards the next morning
- No more emailing files to the data team
- If a file can't be loaded (wrong columns, wrong format), the owner gets an email saying what to fix

## How it works

- A nightly pipeline at 02:00 reads new and changed files from two SharePoint folders through the Microsoft Graph API
- Files are validated against a template, then loaded into warehouse tables
- Failed files are moved to a `needs-fixing` subfolder and the uploader is emailed

## Folders

| SharePoint folder | Contents | Classification |
|---|---|---|
| `Finance/Budgets` | Department budget spreadsheets | Internal |
| `Procurement/Supplier Rates` | Supplier rate cards and contract prices | Restricted (Procurement and Finance only) |

## Limitations

- Loads run once a night; files saved after 02:00 appear the following day
- Only `.xlsx` files that match the template are loaded
- Files over 20 MB are skipped

## Access

*To be confirmed.*

## Who uses this

- **Finance:** budget spreadsheets, monthly reports
- **Procurement:** supplier contracts and rate cards
- **Executive:** monthly reports built from these files

## Rollout

Testing complete with sample files from Finance.
