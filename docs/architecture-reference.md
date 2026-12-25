# Architecture and reference

[Back to the README](../README.md)

**Read this when** you want the detail behind the README: the reference estate, how the pieces fit, what gets created and where each file lives.

**The idea.** Every table is defined once, in a contract. People, AI agents and the pipeline all read that contract, so the definition and the behaviour cannot drift apart. This page shows where the contract sits and what it drives.

> Current inventory: 163 contracts across seven domains, including Business/Salesforce. There are 14 source-system trees plus the Shared registry. Some diagrams predate these additions; follow the README walkthrough and contract tree for the current scope. The counts are maintained by hand, so check them against `contracts/` before you quote them.

## Reference estate

```text
LakeRide · one Databricks lakehouse (Unity Catalog) · 7 domains · 14 source systems plus Shared
Source-processing domains use the medallion pattern: Bronze (raw, all-string, schema-flexible) → Silver (typed, cleaned, transformed, validated) → Gold (products)
│
├── Marketplace   (lakeride)                          ← shown expanded as the example
│   ├── Bronze   raw · all-string · schema-flexible (evolves, keeps everything)
│   │     driver_profiles · rider_profiles · driver_telemetry · rider_app_events
│   │     trip_requests · trip_completed · trip_cancellations
│   ├── Silver   typed, cleaned, deduped, transformed, validated
│   │     driver_profiles · rider_profiles · trips (joined) · trip_requests
│   │     driver_telemetry · rider_app_events
│   └── Gold   business products
│         dim_driver · dim_rider (SCD2) · code dims (trip_type, vehicle_type, …)
│         fact_trip_completed · fact_trip_requests · fact_trip_cancellations
│         fact_driver_telemetry · fact_rider_app_events
│
├── Payments     (stripe · driver_expenses)                       →  Bronze → Silver → Gold
├── Operations   (checkr · onboarding · trust_safety · twilio · zendesk)   →  Bronze → Silver → Gold
├── Marketing    (google_ads · google_analytics · hubspot · meta_ads)      →  Bronze → Silver → Gold
├── Business     (salesforce)                                    →  Bronze → Silver → Gold
├── Reference    (internal)      →  Bronze → Silver → Gold   ·  cities, fx rates
└── Shared       (cross-domain marts)   →  Gold   ·  products that join every domain
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakeride_architecture_dark.png">
  <img alt="LakeRide architecture: domains publish data products into per-domain Unity Catalog catalogs, governed by contracts as code" src="images/lakeride_architecture_light.png">
</picture>

*Seven LakeRide domains publish governed data products through Unity Catalog. LakeLogic Core applies
the shared contract controls and records quarantine and run evidence.*


## How the architecture works

Source-processing domains own Bronze, Silver, and Gold definitions. Shared products consume other domains' outputs directly. Shared
settings can be inherited from `_domain.yaml` and `_system.yaml`; individual
contracts keep dataset-specific rules beside the team that understands the data.

Because the contract is the single source, an AI agent reads an owner, a rule or a relationship from the same file the pipeline runs, and proposes a change as a pull request. See [How AI agents work from it](implementation-guide.md#how-ai-agents-work-from-it).

The repository contains 163 contracts across Marketplace, Marketing, Payments,
Operations, Business, Reference, and Shared. The examples include CSV, JSON, unstructured
PDF input, external Python logic, cross-domain Gold products, row-level lineage
tags, freshness and volume SLOs, and an engine-agnostic pipeline DAG.

### Medallion plus quarantine

![Medallion pipeline with quarantine](images/medallion_quarantine_flow.png)

*Contracts govern every layer. Row failures can enter quarantine while valid rows
continue; dataset gates can still stop an unsafe run.*

Quarantine is a failure path, not another medallion layer. A rejected row retains
the failed rule and source context. Structured run logs record what passed, what
failed, and how long each contract took.

### Dependency-aware execution

Contracts declare `depends_on` edges. LakeLogic builds the directed acyclic graph
and processes products in dependency order, including dependencies within the
same medallion layer.

The same rule orders whole systems. A system runs after every system it reads from:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakeride_delivery_run_order_dark.png">
  <img alt="LakeRide run order: 15 systems in four dependency levels, from Reference and the first sources to the Shared products that read seven systems" src="images/lakeride_delivery_run_order_light.png">
</picture>

Inside one system, the run draws its own tables:

![LakeLogic renders the LakeRide marketplace pipeline in Databricks: landing files feed Bronze, Silver and Gold tables](images/databricks_pipeline_dag.png)

### Cross-domain products

Shared Gold products can consume products owned by other domains. Their declared
dependencies preserve lineage across team boundaries.

![LakeRide cross-domain lineage](images/cross_domain_lineage.png)

*The shared revenue and driver products depend on data owned by Payments,
Marketplace, and Operations.*

### SCD Type 2

Gold contracts can declare SCD Type 2 materialization, including tracked columns,
surrogate keys, effective dates, current-version flags, and an unknown member.

![A Gold contract declaring SCD Type 2 materialization](images/scd2_gold_contract.png)


## What gets created

```text
One catalog per domain: lakeride_dev_<domain>
├── files                Volumes: `landing` (inbound source files) and `lakelogic_logs` (run logs)
├── bronze               Bronze Delta tables
├── silver               Silver Delta tables
├── gold                 Gold Delta tables
├── quarantine           Contract-failing rows
└── lakelogic            Run log, SLO results, retention and erasure evidence

Domains: marketplace, marketing, payments, operations, business,
         reference (shared lookups and conformed dimensions),
         shared (cross-domain marts; gold only)
```

There is no separate platform catalog. Each `_system.yaml` sets its own table,
landing and log locations. The jobs read contracts from the workspace files the
bundle syncs, at `${workspace.file_path}/contracts`.

## Repository layout

The repository keeps reusable data-product definitions separate from the code
that deploys and runs them on Databricks:

```text
.github/
  workflows/validate.yml      CI validation for contracts and Python files
contracts/             Domain-owned contract trees
  business/                   Salesforce
  marketing/                  Google Ads, Google Analytics, HubSpot, and Meta Ads
  marketplace/                Trips, riders, drivers, telemetry, and pricing
  operations/                 Checkr, onboarding, trust and safety, Twilio, and Zendesk
  payments/                   Stripe and driver expenses
  reference/                  Shared lookups and conformed reference data
  shared/                     Cross-domain products and marts
platform/databricks/
  databricks.yml              Asset Bundle variables, sync paths and targets
  deploy.ps1 / deploy.sh      Windows and Unix deployment wrappers
  notebooks/
    nb_00_setup.py            Catalog, schema and Volume setup from the registries
    nb_pipeline_driver.py     Registry-driven Bronze, Silver, and Gold runner
    nb_test_data_driver.py    Synthetic landing-data generator
    nb_slo_checks.py          Service-level (freshness / row-count) checks
    nb_maintenance_optimize.py  Delta OPTIMIZE + VACUUM
    nb_compliance_retention_check.py  Read-only retention check
    nb_compliance_erasure.py  Data-subject erasure tooling, dry run by default
  resources/                  Jobs, grouped as LakeLogic Build Centre renders them
    admin/                    pl_admin_setup, pl_admin_maintenance
    data/                     pl_data_00_mesh_orchestrator (setup, seed, then every system),
                              pl_data_<domain>_<system> (bronze, silver and gold tasks)
    monitor/                  pl_monitor_slo
    privacy/                  pl_privacy_retention, pl_privacy_erasure
    test/                     pl_test_synthetic_seed (every system that ingests files)
  tests/                      Bundle structure tests
docs/                         Alternative setup and troubleshooting guides
  images/                     README screenshots and architecture diagrams
platform/reports/             Power BI reports and semantic models
  make_report.py              Writes the report files
  deploy_to_fabric.py         Publishes the models and reports to a Fabric workspace
platform/scripts/
  validate_release.py         Static checks used locally and in CI
README.md                     Public overview and quickstart
LICENSE                       Apache 2.0 licence
```

`contracts/` contains the portable business definitions. `platform/databricks/`
contains the platform-specific deployment and execution code. This boundary is
intentional: a domain team can review its contracts without needing to understand
the complete Asset Bundle, while the platform team can change deployment code
without moving business rules into notebooks.

Every domain folder has the same shape:

```text
contracts/<domain>/
  _domain.yaml              Owner, SLOs, business concepts and relationships
  <system>/
    _system.yaml            System defaults and contract registry
    contracts/
      bronze/               Source-aligned ingestion contracts
      silver/               Cleaned and conformed data products
      gold/                 Business-facing facts, dimensions, and aggregates
```

## How configuration is inherited

**Domain** sets ownership and service levels once.

```yaml
# contracts/marketplace/_domain.yaml
ownership:
  domain_owner: Platform Data Engineering
  jira_project: MKTPL
slo:
  freshness:
    silver:
      max_delay_minutes: 180
  quality:
    min_good_ratio: 0.92
    max_quarantine_ratio: 0.08
```

**System** sets where data lives and how each layer is written.

```yaml
# contracts/payments/stripe/_system.yaml
quarantine:
  enabled: true
  fail_on_quarantine: false
  include_error_reason: true
storage:
  quarantine_table_name: quarantine_{table}
materialization:
  bronze: { strategy: append, format: delta }
  silver: { strategy: merge,  format: delta }
  gold:   { strategy: merge,  format: delta }
```

**Contract** declares the fields and their rules.

```yaml
# contracts/shared/shared/contracts/gold/gold_dim_driver_360.yaml
model:
  fields:
    - name: driver_id
      type: string
      required: true
    - name: email
      type: string
      pii: true
```

## Conventions

| Item | Pattern | Example |
| --- | --- | --- |
| Contract | `<layer>_<system>_<entity>` | `silver_stripe_charges` |
| Gold products | `gold_dim_`, `gold_fact_`, `gold_mart_` | `gold_mart_marketplace_health` |
| Catalog | `<domain_catalog_prefix>_<domain>` | `lakeride_dev_payments` |
| Quarantine table | `quarantine_{table}` | `quarantine_silver_lakeride_trip_completed` |
| Job | `pl_data_<domain>_<system>` | `pl_data_payments_stripe` |
| Lineage columns | `_lakelogic_*` | `_lakelogic_run_id` |

Each domain catalog holds `files` (landing and log Volumes), `bronze`, `silver`, `gold`, `quarantine` and `lakelogic` (run log, SLO results, retention and erasure evidence).

## Adapt it: add a source system

1. **Registry.** Copy a `_system.yaml` to `contracts/<domain>/<system>/` and set `source_system`, `storage` and `environments`.
2. **Contracts.** Add Bronze, Silver and Gold files under `contracts/`. Register each in the `contracts:` list with `layer`, `entity`, `path` and `depends_on`.
3. **Job.** Copy a job to `platform/databricks/resources/data/<domain>_<system>.job.yml` and change the `domain` and `system` tags and parameters.
4. **Orchestration.** Add a task to `_mesh_orchestrator.job.yml` with its upstream systems. The tests do not check this, so review it by hand.
5. **Check.** From `platform/databricks`, run `pytest tests/`. From the repository root, run `python platform/scripts/validate_release.py`.

The tests confirm that every registered contract file exists, every system has a data job, every job is filed in its group, and every notebook it references exists.

To use your own catalog names, change `domain_catalog_prefix`, `ls_catalog` and `log_path` in every `_system.yaml`. Keep them identical across systems, because Shared products read other domains' catalogs. See [catalog configuration](catalog-configuration.md).
