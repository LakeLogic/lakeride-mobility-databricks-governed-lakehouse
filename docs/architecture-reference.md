# Architecture and reference

[Back to the README](../README.md)

Every table is defined once, in a contract. People, AI agents and the pipeline all read that contract.

## The estate

| Domain | System | Bronze | Silver | Gold |
| --- | --- | --- | --- | --- |
| Business | salesforce | 5 | 5 | 10 |
| Marketing | google ads | 1 | 1 | 3 |
| Marketing | google analytics | 2 | 2 | 7 |
| Marketing | hubspot | 2 | 2 | 4 |
| Marketing | meta ads | 1 | 1 | 2 |
| Marketplace | lakeride | 7 | 7 | 14 |
| Operations | checkr | 2 | 2 | 5 |
| Operations | onboarding | 2 | 2 | 3 |
| Operations | trust safety | 1 | 1 | 3 |
| Operations | twilio | 1 | 1 | 4 |
| Operations | zendesk | 1 | 1 | 5 |
| Payments | driver expenses | 1 | 1 | 3 |
| Payments | stripe | 3 | 3 | 6 |
| Reference | internal | 10 | 10 | 9 |
| Shared | shared | 0 | 0 | 7 |

Bronze holds files as received. Silver holds typed, cleaned and checked rows. Gold holds facts, dimensions and products. Storage is one Unity Catalog catalog per domain. A row that fails a rule goes to the domain's `quarantine` tables with the rule it broke.

### What reads across systems

| System | Reads from |
| --- | --- |
| Marketing / hubspot | Marketplace / lakeride |
| Marketing / meta ads | Reference / internal |
| Marketplace / lakeride | Reference / internal |
| Operations / checkr | Marketplace / lakeride |
| Operations / onboarding | Marketplace / lakeride |
| Operations / trust safety | Marketplace / lakeride |
| Operations / twilio | Reference / internal |
| Operations / zendesk | Marketplace / lakeride |
| Payments / driver expenses | Marketplace / lakeride, Reference / internal |
| Payments / stripe | Marketplace / lakeride, Reference / internal |
| Shared / shared | Marketing / google ads, Marketing / meta ads, Marketing / hubspot, Marketplace / lakeride, Operations / checkr, Payments / stripe, Marketing / google analytics, Reference / internal |

## Where things live

| Path | What it holds |
| --- | --- |
| `contracts/<domain>/_domain.yaml` | Owner, service levels, data products, concepts and relationships |
| `contracts/<domain>/<system>/_system.yaml` | Storage, write strategy and the list of contracts |
| `contracts/<domain>/<system>/contracts/<layer>/` | One contract per table |
| `platform/databricks/` | What deploys and runs the contracts on Databricks |
| `platform/reports/` | Power BI semantic model and report |
| `docs/` | These guides |

Settings are inherited: domain, then system, then contract. Each level overrides the one above.

## Naming

| Item | Pattern | Example |
| --- | --- | --- |
| Contract | `<layer>_<system>_<entity>` | `silver_salesforce_accounts` |
| Gold | `gold_dim_`, `gold_fact_` | `gold_fact_cases` |
| Pipeline | `pl_data_<domain>_<system>` | `pl_data_business_salesforce` |
| Added columns | `_lakelogic_*` | `_lakelogic_run_id` |

## Add a source system

1. Copy a `_system.yaml` to `contracts/<domain>/<system>/` and set its storage.
2. Add Bronze, Silver and Gold contracts, and list each with its `depends_on`.
3. Copy a data pipeline in `platform/databricks` and change the domain and system.
4. Add it to the mesh orchestrator after the systems it reads.
5. Run `python platform/scripts/validate_release.py`.
