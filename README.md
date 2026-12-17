# LakeRide: A governed mobility lakehouse on Databricks

**Can you trust yesterday's ride revenue?**

A fare can be charged for a trip that never recorded a drop-off, and a card charge can have no trip behind it or name a rider LakeRide has never seen. LakeRide shows where each one is caught, which rule caught it and who owns the table.

LakeRide is a fictional ride hailing business. Riders book trips in an app, drivers carry them out, and a payment provider charges riders and pays drivers.

Every table has an executable data contract holding its schema, owner, personal data flags, quality rules and service levels. The same file tells an AI agent what the data means and tells the pipeline how to run it. A row that breaks a rule is quarantined with the rule it broke.

LakeRide is fictional and all data is synthetic. Food delivery, freight and fleet ownership are out of scope. No real company, rider or driver appears here.

|  |  |
| --- | --- |
| Domains | 7: Marketplace, Payments, Operations, Marketing, Business, Reference, Shared |
| Systems | 15, each with a `_system.yaml` registry |
| Contracts | 163: 39 Bronze, 39 Silver, 85 Gold |
| Data products | 25, each owned by one domain |
| Sources | CSV, JSON and Parquet files from 14 source systems, and PDF and image documents |
| Storage | One Unity Catalog catalog per domain, with quarantine and run log tables |
| Delivery | Databricks Asset Bundle, one job per system plus operations |
| Runtime | [LakeLogic Core](https://github.com/LakeLogic/LakeLogic) 2.12.0 or later, spec in [Open Lakehouse Contract](https://github.com/LakeLogic/open-lakehouse-contract) |

## The business it describes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_ontology_dark.svg">
  <img alt="LakeRide business ontology: 29 concepts; Driver, Rider, Trip, Charge and Business account have the most links" src="docs/images/lakeride_ontology_light.svg" width="760">
</picture>

*The main business concepts, the key that joins them and the domain that owns each one. Circle size is how many Silver contracts carry the key. The [business case](docs/business-case.md) defines each one.*

## What gets deployed

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_architecture_dark.png">
  <img alt="LakeRide architecture: contracts and test data drive LakeLogic Core, which builds one Unity Catalog catalog per domain, with quarantine and run history, on Databricks" src="docs/images/lakeride_architecture_light.png">
</picture>

## Data products

| Product | Domain | What it answers | Tables |
| --- | --- | --- | --- |
| Ride Demand and Fulfilment | Marketplace | Trips requested, completed and cancelled, by city and day. | `gold_fact_trip_requests`, `gold_fact_trip_requests_daily`, `gold_fact_trip_completed`, `gold_fact_trip_completed_daily`, `gold_fact_trip_cancellations`, `gold_dim_trip_type` |
| Rider and Driver Profiles | Marketplace | Who each rider and driver is, with history. | `gold_dim_rider_profiles`, `gold_dim_driver_profiles`, `gold_dim_preferred_payment_method` |
| Driver Telemetry | Marketplace | Where drivers were and how fast they moved, by day. | `gold_fact_driver_telemetry`, `gold_fact_driver_telemetry_daily`, `gold_dim_driver_telemetry_status` |
| Rider App Engagement | Marketplace | What riders do in the app. | `gold_fact_rider_app_events`, `gold_lakeride_dim_platform` |
| Rider Payments | Payments | What riders were charged and what was refunded. | `gold_fact_charges`, `gold_fact_charges_daily`, `gold_fact_refunds`, `gold_fact_refunds_daily` |
| Driver Payouts | Payments | What drivers were paid, and when. | `gold_fact_payouts`, `gold_fact_payouts_daily` |
| Driver Expenses | Payments | Expense receipts drivers sent in, read from documents. | `gold_fact_receipts`, `gold_fact_receipts_daily`, `gold_dim_service` |
| Background Screening | Operations | Driver background checks and their outcome. | `gold_fact_background_checks`, `gold_dim_background_checks_status`, `gold_dim_result`, `gold_dim_adjudication` |
| Driver Compliance | Operations | Driving licences and insurance certificates, read from documents. | `gold_dim_driver_licences`, `gold_dim_driving_licences`, `gold_fact_insurance_certificates`, `gold_dim_use` |
| Incident Reporting | Operations | Safety incidents on trips, with their estimated cost. | `gold_fact_incident_reports`, `gold_fact_incident_reports_daily`, `gold_dim_incident_type` |
| Customer Support | Operations | Support tickets from riders and drivers, and how they were handled. | `gold_fact_support_tickets`, `gold_dim_support_tickets_status`, `gold_zendesk_dim_priority`, `gold_dim_channel`, `gold_dim_entry_point` |
| SMS Messaging | Operations | Text messages sent and what they cost. | `gold_fact_sms_logs`, `gold_fact_sms_logs_daily`, `gold_dim_sms_logs_status`, `gold_dim_direction` |
| Acquisition Performance | Marketing | Ad spend against clicks, conversions and return, by day. | `gold_agg_acquisition_roi` |
| Ad Campaigns | Marketing | Search and social ad campaigns, by campaign and by day. | `gold_google_ads_fact_campaigns`, `gold_google_ads_fact_campaigns_daily`, `gold_meta_ads_fact_campaigns`, `gold_meta_ads_fact_campaigns_daily` |
| Email and Push Campaigns | Marketing | Emails and push notifications sent, opened and clicked. | `gold_fact_email_campaigns`, `gold_fact_push_notifications`, `gold_fact_push_notifications_daily`, `gold_hubspot_dim_platform` |
| Digital Behaviour | Marketing | Website sessions and app events, by device and country. | `gold_fact_sessions`, `gold_fact_sessions_daily`, `gold_fact_app_events`, `gold_dim_device_category`, `gold_dim_device_os`, `gold_dim_geo_country`, `gold_google_analytics_dim_event_name` |
| Sales Pipeline | Business | Business accounts, their contacts, open opportunities and signed contracts. | `gold_dim_accounts`, `gold_dim_contacts`, `gold_fact_opportunities`, `gold_dim_stage_name`, `gold_dim_lead_source`, `gold_fact_contracts` |
| Business Support Cases | Business | Support cases from business accounts, by status, priority and origin. | `gold_fact_cases`, `gold_dim_cases_status`, `gold_dim_origin`, `gold_salesforce_dim_priority` |
| Reference Data | Reference | Calendar, cities, countries, currencies and the code lists every domain joins to. | `gold_dim_date`, `gold_dim_city_master`, `gold_dim_country`, `gold_dim_currency`, `gold_dim_payment_method`, `gold_dim_vehicle_type`, `gold_dim_surge_tier`, `gold_dim_cancellation_reason` |
| Exchange Rates | Reference | Daily exchange rates between currencies. | `gold_fact_fx_rates_daily` |
| Marketplace Health | Shared | Requests, completions, cancellations, active drivers and revenue for each city and day. | `gold_mart_marketplace_health` |
| Revenue | Shared | Gross revenue, commission, payouts and refunds for each city, vehicle type and day. | `gold_fact_revenue_daily` |
| Acquisition Cost | Shared | What a new rider cost, by campaign and day. | `gold_mart_acquisition_cost` |
| Driver 360 | Shared | One row per driver with profile, screening result and lifetime payouts. | `gold_dim_driver_360` |
| Campaign Reach | Shared | Which riders and drivers each campaign reached, across channels. | `gold_dim_campaign`, `gold_dim_customer`, `gold_fact_campaign_touch` |

## What you can learn

| Your focus | What to inspect |
| --- | --- |
| City operations | [`gold_mart_marketplace_health`](contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml): requests, completions and cancellations for each city and day |
| Finance | [`gold_fact_revenue_daily`](contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml): gross revenue to net revenue, with commission, payouts and refunds |
| Driver safety | [`gold_dim_driver_360`](contracts/shared/shared/contracts/gold/gold_dim_driver_360.yaml): each driver's profile, screening result and payouts in one row |
| Marketing | [`gold_mart_acquisition_cost`](contracts/shared/shared/contracts/gold/gold_mart_acquisition_cost.yaml): what a new rider cost, by campaign |
| Governance | Rider and driver names, phones and addresses are flagged as personal data in Silver and kept out of Gold |

## How AI agents work from it

Agents and engineers read and change the same files.

| What an agent needs | Where it is declared |
| --- | --- |
| What a field means | `description` on the field, in the contract |
| Who owns it | `ownership` in `_domain.yaml` |
| What is sensitive | `pii: true` on the field |
| How fresh and complete it should be | `slo` in `_domain.yaml` |
| What it depends on | `depends_on` in the system registry, `links` in the contract |
| Business concepts and how they relate | `concepts` and `relationships` in `_domain.yaml` |
| Agreed metrics | `metrics` in the contract |
| What went wrong | Quarantine rows and the run log |

A relationship, with the join columns written down:

```yaml
# contracts/marketplace/_domain.yaml
relationships:
- from: Rider
  verb: places
  to: Trip request
  cardinality: one_to_many
  x-columns:
    Rider: rider_id
    Trip request: rider_id
```

An agreed metric, defined once:

```yaml
# contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_cancellations.yaml
metrics:
- name: Cancelled trips
  also_called:
  - cancellations
  of: Trip
  expression: COUNT(*)
  additivity: additive
  description: Trips cancelled by the rider or the driver before pickup.
```

## Planted problems

The seed job makes sample rows from each Bronze contract. By default it makes 10% of rows break a rule and appends 5%
as duplicates (`invalid_ratio` and `duplicate_ratio` on the seed job).

| Problem | Where it is caught |
| --- | --- |
| A row that breaks a Silver rule | Quarantined with the rule it broke |
| A row delivered twice | De-duplicated in Silver, where the contract declares it |

![Quarantined completed trips in Databricks, each row with the rule it broke](docs/images/databricks_quarantine_table.png)

## Sample report

[`platform/reports/`](platform/reports/) holds two Power BI semantic models and five reports on the Gold tables.

| Report | What it answers |
| --- | --- |
| Executive | Revenue, take rate and completion by day and city, refunds, cancellations, gross to net revenue |
| Campaign ROI | What the ads cost and what they brought back |
| Acquisition cost | What a new rider costs, by campaign |
| Channel spend | Where the marketing money goes |
| Revenue by city | Revenue, refunds and trips for each city |

To change a report, edit `make_report.py` and run it again. Publish with `deploy_to_fabric.py`.

## Run it

You need a signed-in Databricks CLI, Unity Catalog, and permission to create catalogs. Storage is the metastore's own unless you set `catalog_storage_root` in [`databricks.yml`](platform/databricks/databricks.yml).

```bash
cd platform/databricks
./deploy.sh dev
```

On Windows PowerShell, use `.\deploy.ps1 -Target dev`.

Then run **`pl_data_00_mesh_orchestrator`** in Databricks Workflows. It creates the catalogs, seeds each system's landing folder with sample rows made from its Bronze contract, then runs every system in dependency order.

Running it uses paid compute. No live source credentials are needed.

### Check it without a platform

```bash
python platform/scripts/validate_release.py
```

## Verify a run

A finished job is not proof. Check accepted and rejected rows in each domain's `quarantine` tables, run status and quality results in the `lakelogic` tables, and freshness and row counts from the service level job.

## Limits

- No run against expected figures is recorded here. The screenshots come from a run on the seed's sample rows.
- The seed's bad rows are random, not planted problems with known answers. LakeRide has no data generator yet.
- Synthetic tests do not prove production performance, security or business correctness.
- Erasure has its own guide: [erasure requests](docs/erasure-requests.md). Other ways to run it: [catalog configuration](docs/catalog-configuration.md), [manual run](docs/manual-run.md), [setup without the CLI](docs/no-cli-setup.md) and [troubleshooting](docs/troubleshooting.md).
- Separate catalogs and declared owners do not create team permissions. Set those yourself.
- The retention and erasure jobs do not make you compliant with any law.
- Do not run reset pipelines against production tables.

## Documentation

| Read | For |
| --- | --- |
| [Business case](docs/business-case.md) | The problem, who owns what, the concepts and a story you can present |
| [Architecture reference](docs/architecture-reference.md) | Layout, run order, naming and adding a source system |
| [Data product walkthrough](docs/data-product-walkthrough.md) | One product from source to SQL |
| [Blueprint design](docs/blueprint.md) | The design this repository was built from |

This repository is [Apache 2.0 licensed](LICENSE); retain the required notices when reusing it.
