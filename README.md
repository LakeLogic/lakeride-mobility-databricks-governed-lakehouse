# LakeRide: A governed mobility data mesh on Databricks

> Formerly **RideFlow**. The project was renamed LakeRide on 2026-12-04; old links redirect here.

**Can you trust yesterday's ride revenue?**

A trip can arrive twice, a fare can come through negative, and a card charge can name a rider the business has never seen. LakeRide shows where each one is caught, which rule caught it and who owns the table.

**One specification. Your pipelines and your AI agents work from the same file.**

AI agents are only as reliable as the definitions they read. In May 2026, [Gartner said](https://www.gartner.com/en/newsroom/press-releases/2026-05-11-gartner-says-lack-of-semantics-causes-inaccurate-artificial-intelligence-agents-and-wasted-spending) that without a clear understanding of the relationships and rules in a company's data, AI agents cannot operate accurately and are far more likely to hallucinate.

AI makes building one pipeline fast. Building fifty the same way is the hard part.

LakeRide is a blueprint for that: a governed, domain-owned lakehouse on Databricks, for reporting, analytics and AI. Every governed table has an executable data contract holding its schema, owner, PII flags, quality rules and service levels. The same file tells an agent what the data means and tells the pipeline how to run it. Rows that break a rule are quarantined with the rule they broke. [Open Lakehouse Contract](https://github.com/LakeLogic/open-lakehouse-contract) is the specification; [LakeLogic Core](https://github.com/LakeLogic/LakeLogic) runs it.

LakeLogic's data agents can update those contracts from a plain-English request. The change arrives as a pull request, so a person reviews it before it ships.

### Why explore it

- **Trust.** The definition an agent reads is the one the pipeline enforces, so the two cannot drift apart. Speed of detection matters: where issues are found days later than acceptable, 72% of data leaders report significant or severe business impact, against 22% where they are caught at an acceptable speed ([Monte Carlo and CDO Magazine, March 2026](https://www.montecarlodata.com/state-of-ai-reliability), a vendor-commissioned survey).
- **Maintenance.** A change is a reviewed pull request on a contract, not a patch buried in a notebook.
- **Speed.** A new source is a set of contracts, one job and an orchestrator entry, not a new pipeline design.
- **Evidence.** Every run leaves quarantined rows, a run log and service-level results, so you can check the data and not only the job status.

LakeRide is a fictional ride-hailing business with synthetic data. The structure is the point, not the story.

| | |
| --- | --- |
| Domains | 7: Marketplace, Payments, Operations, Marketing, Business, Reference, Shared |
| Registries | 15 `_system.yaml` files: 14 source systems plus Shared |
| Contracts | 163, across Bronze, Silver and Gold |
| Governance | One Unity Catalog catalog per domain, with quarantine and run-log schemas |
| Delivery | Databricks Asset Bundle, 22 jobs, one per system plus operations |
| Runtime | [LakeLogic Core](https://github.com/LakeLogic/LakeLogic), spec in [Open Lakehouse Contract](https://github.com/LakeLogic/open-lakehouse-contract) |

## What you get

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_architecture_dark.png">
  <img alt="Domains publish data products into per-domain Unity Catalog catalogs, governed by contracts as code" src="docs/images/lakeride_architecture_light.png">
</picture>

Domains own their contracts and publish products into their own catalogs. Shared Gold products read across domain boundaries. Reusable drivers and deployment tooling are the common platform.

<img src="docs/images/databricks_unity_catalog_domains.png" alt="Databricks Catalog searched for lakeride_dev: one catalog per domain (business, marketing, marketplace, operations, payments, reference, shared); the marketplace catalog holds bronze, files, gold, lakelogic, quarantine and silver schemas" width="340">

*After a run: one Unity Catalog catalog per domain, each with its own layer, quarantine and run-log schemas.*

Rows that break a rule do not disappear. They go to quarantine with the rule they broke.

![Quarantined completed trips in Databricks, each row with the rule it broke and its category](docs/images/databricks_quarantine_table.png)

*Synthetic data. Rows held in `quarantine_silver_lakeride_trip_completed` after a run.*

## The pattern in five rules

1. **Contracts hold the definition.** Schema, owner, quality rules and service levels sit beside the processing logic.
2. **Settings are inherited.** Domain, then system, then contract. Each level overrides the one above.
3. **Domains own their products.** Each has its own contract tree and its own catalog.
4. **Failures are evidence.** Bad rows are quarantined, and every run writes a log.
5. **Dependencies are declared.** Order of execution comes from `depends_on` and `links`, not from a hand-built schedule.

## The business it describes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_ontology_dark.svg">
  <img alt="LakeRide business ontology: Trip at the centre, joined to Rider, Driver, City and Charge; each circle sized by how many Silver contracts carry its key, coloured by owning domain" src="docs/images/lakeride_ontology_light.svg" width="640">
</picture>

*The main business concepts, the key that joins them and the domain that owns each one. The [business case](docs/business-case.md#business-ontology) says which relationships the owners have agreed.*

## How it is delivered

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakeride_delivery_topology_dark.png">
  <img alt="LakeRide delivery topology on Databricks: 14 source systems land files, Databricks jobs run LakeLogic Core in notebooks, and seven domain catalogs in Unity Catalog hold Bronze, Silver, Gold and quarantine tables for BI, analytics and AI agents" src="docs/images/lakeride_delivery_topology_light.png">
</picture>

*Drawn by LakeLogic from the contracts in this repository. The [architecture reference](docs/architecture-reference.md#dependency-aware-execution) shows which system runs before which.*

## How AI agents work from it

Agents and engineers read and change the same files. Nothing the agent relies on lives in someone's head or in a separate wiki.

| What an agent needs | Where it is declared |
| --- | --- |
| What a field means | `description` on the field, in the contract |
| Who owns it | `ownership` in `_domain.yaml` |
| What is sensitive | `pii: true` on the field |
| How fresh and complete it should be | `slo` in `_domain.yaml` |
| What it depends on | `depends_on` in the system registry, `links` in the contract |
| Business concepts and how they relate | `relationships` in `_domain.yaml` |
| Agreed metrics | `metrics` in the contract |
| What went wrong | Quarantine rows and the `lakelogic` run log |

A relationship the agents can use, with the join columns written down:

```yaml
# contracts/marketplace/_domain.yaml
relationships:
- from: Trip completed
  verb: is billed by
  to: Charge
  cardinality: one_to_many
  x-columns:
    Charge: trip_id
    Trip completed: trip_id
```

An agreed metric, defined once:

```yaml
# contracts/business/salesforce/contracts/silver/silver_salesforce_cases.yaml
metrics:
- name: Cases
  expression: COUNT(*)
  of: Case
  description: Support cases logged in Salesforce, one row per case.
```

**The change flow.** You ask for a change in plain English. The agent proposes a diff to the contract. It arrives as a pull request. A person reviews and merges it, and the next run applies it.

The agents are part of LakeLogic Platform, not this repository. The repository holds what they work from and the history they leave. See [PR #74](https://github.com/LakeLogic/lakeride-mobility-databricks-governed-lakehouse/pull/74), where the LakeLogic app agreed a business relationship in the marketplace domain.

## Make it yours

`contracts/` is portable: it holds the business definitions, owned by domains. `platform/databricks/` holds the jobs, notebooks and deployment code. A domain team can review its contracts without reading the bundle.

The architecture reference covers [the repository layout](docs/architecture-reference.md#repository-layout), [how settings are inherited](docs/architecture-reference.md#how-configuration-is-inherited), [naming conventions](docs/architecture-reference.md#conventions) and [adding a source system in five steps](docs/architecture-reference.md#adapt-it-add-a-source-system).

## Worked example: a product across domains

**How do trip demand, completion and revenue vary by city and day?**

Marketplace supplies requests and completed trips. Payments supplies charges. Shared joins them in `gold_mart_marketplace_health`, one row per `(kpi_date, city_code)`.

`gold_dim_driver_360` is a second example. It joins marketplace profiles, Checkr background checks and Stripe payouts into one row per driver.

The [guided walkthrough](docs/data-product-walkthrough.md) links the contracts, defines the measures, gives a SQL query and shows how to review a quality-rule change.

## Run it

You need an authenticated Databricks CLI, Unity Catalog, suitable compute and permission to create catalogs. See [prerequisites](docs/catalog-configuration.md).

```bash
cd platform/databricks
./deploy.sh dev
```

On Windows PowerShell:

```powershell
Set-Location platform/databricks
.\deploy.ps1 -Target dev
```

Then run **`pl_data_00_mesh_orchestrator`** in Databricks Workflows.

**Check before deploying:**

- **Cost and storage.** Review [`databricks.yml`](platform/databricks/databricks.yml) and replace the storage locations for your environment.
- **Telemetry.** Blank by default, so everything stays in your lakehouse. Run metadata goes to LakeLogic Platform only if you set an endpoint and a key.
- **Resets.** Some demo pipelines reset layers or overwrite outputs. Check the job parameters before any rerun.

No live source credentials are needed. The seed job generates synthetic input from the Bronze contracts.

![The mesh orchestrator job: setup, seed data, then one job per system, in dependency order](docs/images/databricks_mesh_orchestrator_run_graph.png)

*The orchestrator runs Business and Reference first, then the systems that read them.*

Other routes: [manual walkthrough](docs/manual-run.md), [setup without the CLI](docs/no-cli-setup.md), [troubleshooting](docs/troubleshooting.md).

## Verify a run

A finished job is not proof. Check:

- Accepted and rejected rows in each domain's `quarantine` schema.
- Run status and quality results in the `lakelogic` schema.
- Freshness and row-count results from the SLO job.
- The lineage DAG each run renders with `pipeline.visualize_dag()`.

<details>
<summary>Example lineage: Salesforce</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/databricks_pipeline_dag_dark.png">
  <img alt="Pipeline DAG for business / salesforce: a landing source feeds five Bronze and five Silver tables, then Gold dimensions, then the facts that read them" src="docs/images/databricks_pipeline_dag_light.png">
</picture>

</details>

## Sample reports

Five Power BI reports read the Gold tables through two semantic models, both in [`platform/reports/`](platform/reports/):

| Report | What it answers |
| --- | --- |
| Executive (4 pages) | Revenue, take rate and completion, by day and city; refunds and cancellations; gross to net revenue step by step |
| Campaign ROI | What the Google ads cost and what they brought back |
| Acquisition cost | What a new rider costs, by campaign |
| Channel spend | Where the marketing money goes |
| Revenue by city | Revenue, refunds and trips for each city |

Publish them to a Microsoft Fabric workspace with `deploy_to_fabric.py`. It needs your Databricks host and SQL warehouse path, and you add the Databricks sign-in to each semantic model afterwards. To change a report, edit `make_report.py` and run it again.

## Limits

- Synthetic tests do not establish production performance, security or business correctness.
- Configured row failures go to quarantine. Dataset gates and execution errors can stop a run.
- Separate catalogs and declared owners do not create team permissions. Configure Unity Catalog grants yourself.
- The retention and erasure jobs do not make you GDPR compliant. See the [erasure workflow](docs/erasure-requests.md).
- Agent-proposed changes still need human review. Quarantine and tests do not replace it.
- Do not run reset-oriented jobs against production tables.

Review permissions, service levels, recovery and running costs before production use.

## Documentation

| Read | For |
| --- | --- |
| [Business case](docs/business-case.md) | Who owns what, and a presentable walkthrough |
| [Architecture reference](docs/architecture-reference.md) | Layout, medallion with quarantine, SCD2, cross-domain lineage |
| [Data product walkthrough](docs/data-product-walkthrough.md) | One product from contract to SQL |
| [Catalog configuration](docs/catalog-configuration.md) | Catalog names, bundle variables and running without telemetry |
| [Manual run](docs/manual-run.md) and [setup without the CLI](docs/no-cli-setup.md) | Running or provisioning step by step |
| [Erasure requests](docs/erasure-requests.md) | Privacy operations and their evidence |
| [Troubleshooting](docs/troubleshooting.md) | Deployment, run and clean-up problems |

<sub>Generated by LakeLogic Lakehouse Studio · revision chv1:2363087383756d2867a21c9f1cf6b32fb0a38381dc34251cc866a0f28a067fb9 · governance seal sha256:f73b1d4ee46b840f739932844b48ac4c237a543305f8673f2258a48d95d17a7c · source snap-8db66a0e80c042cd</sub>
