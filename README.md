# LakeRide: a governed mobility lakehouse on Databricks

**Can you trust yesterday's ride revenue?**

A payment arrives before the completed trip it belongs to. The pipeline finishes successfully.
Does that payment appear in yesterday's revenue?

LakeRide is a fictional ride-hailing business built with synthetic data. Follow a trip from booking
to payment and see how data contracts govern what reaches a report.

[Run on Databricks](#quick-start) · [Trace the revenue figure](#how-ride-revenue-is-calculated) · [Browse the contracts](contracts/)

## The business in one picture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_ontology_dark.svg">
  <img alt="LakeRide business ontology: 11 core concepts. Riders take trips, drivers carry them out, charges bill them, and refunds come off net revenue" src="docs/images/lakeride_ontology_light.svg" width="760">
</picture>

*The core concepts and how they relate. Circle size shows how many Silver contracts hold each one.
The [business case](docs/business-case.md#business-ontology) lists every concept, its owner and the columns that join them.*

## Architecture

| Domains | Source systems | Data contracts | Databricks jobs |
| ---: | ---: | ---: | ---: |
| 7 | 14 | 163 | 22 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_architecture_dark.png">
  <img alt="Domains publish data products into per-domain Unity Catalog catalogs, governed by contracts as code" src="docs/images/lakeride_architecture_light.png">
</picture>

Each domain publishes data products in its own Unity Catalog catalog. Shared products combine
data across domains. The [Open Lakehouse Contract](https://github.com/LakeLogic/open-lakehouse-contract)
defines the specification. [LakeLogic Core](https://github.com/LakeLogic/LakeLogic) executes the pipelines.

## How ride revenue is calculated

1. **Marketplace** validates [completed trips](contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_completed.yaml).
   For example, a negative fare fails the minimum fare check.
2. **Payments** supplies [charges](contracts/payments/stripe/contracts/silver/silver_stripe_charges.yaml), linked to trips by `trip_id`.
3. **Shared** joins succeeded charges to completed trips in the [daily revenue contract](contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml),
   converts them to GBP and takes off refunds, by city, vehicle type and day.

**The unmatched payment is excluded.** The join requires a matching completed trip.
Before signing off the figure, reconcile unmatched charges and check for late or quarantined trips.
A row with a missing exchange rate fails the `revenue_fx_complete` check and is held in quarantine, not published short.

![Quarantined trips and the rules they failed](docs/images/databricks_quarantine_table.png)

Quarantine explains configured row failures. A missing match in a join is a separate issue.
The [worked example](docs/data-product-walkthrough.md) follows another shared product, with a rule change to try.

## Quick start

Use an isolated development workspace. The seed job generates synthetic input, so you do not need
credentials for live ride-hailing or payment systems.

**Before deploying**

- Set up an authenticated Databricks CLI profile, Unity Catalog, compute and permission to create catalogs.
- Follow the [catalog configuration guide](docs/catalog-configuration.md). Review storage locations,
  compute costs and telemetry settings in [databricks.yml](platform/databricks/databricks.yml).
- Check job parameters. Some jobs reset layers or overwrite outputs. Keep them away from production tables.

From the repository root, choose one command sequence.

**macOS or Linux**

```bash
cd platform/databricks
bash deploy.sh dev
```

**Windows PowerShell**

```powershell
Set-Location platform/databricks
.\deploy.ps1 -Target dev
```

In Databricks Workflows, run **`pl_data_00_mesh_orchestrator`**.

### Verify the run

- Check the seven domain catalogs and inspect accepted rows in the destination tables.
- Review rejected records in `quarantine` and execution results in `lakelogic`.
- Check freshness and row counts from the service-level job.
- Query the revenue figure. Catalog names assume the default settings:

```sql
SELECT kpi_date, city_code, vehicle_type,
       gross_revenue_amount, refund_amount, net_revenue_amount
FROM lakeride_dev_shared.gold.gold_fact_revenue_daily
ORDER BY kpi_date DESC, city_code;
```

See the [run diagrams and production limits](docs/implementation-guide.md#deployment-and-lineage)
or [troubleshooting guide](docs/troubleshooting.md).

## Business definitions and AI agents

**Your team and AI agents work from the same contracts.**

For example, [Marketplace](contracts/marketplace/_domain.yaml) describes business relationships,
ownership and service levels. System registries define dependencies. Table contracts specify
fields, transformations and validation rules. Together they give a catalogue or an AI agent
context for interpreting a metric and tracing its inputs.

LakeLogic Platform agents can propose changes through pull requests for human review.
The agents are separate from this repository. See [an example change](https://github.com/LakeLogic/lakeride-mobility-databricks-governed-lakehouse/pull/74)
and the [agent metadata guide](docs/implementation-guide.md#how-ai-agents-work-from-it).

## Documentation

| Goal | Guide |
| --- | --- |
| Understand the business, its owners and every concept | [Business case](docs/business-case.md) |
| See the lineage and deployment diagrams | [Implementation guide](docs/implementation-guide.md) |
| Add a source or adapt the architecture | [Architecture reference](docs/architecture-reference.md) |
| Set up manually | [Manual run](docs/manual-run.md) · [Setup without the CLI](docs/no-cli-setup.md) |
| Publish the five Power BI reports | [Report guide](docs/implementation-guide.md#sample-reports) · [Report files](platform/reports/) |
| Review privacy operations | [Erasure workflow](docs/erasure-requests.md) |

Synthetic runs demonstrate the design. Before production use, validate permissions, recovery,
performance and business rules in your environment. Review the [limitations](docs/implementation-guide.md#limits).

<sub>LakeRide was formerly called RideFlow.</sub>

<sub>Generated by LakeLogic Lakehouse Studio · revision chv1:2363087383756d2867a21c9f1cf6b32fb0a38381dc34251cc866a0f28a067fb9 · governance seal sha256:f73b1d4ee46b840f739932844b48ac4c237a543305f8673f2258a48d95d17a7c · source snap-8db66a0e80c042cd</sub>
