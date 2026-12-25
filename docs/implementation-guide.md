# LakeRide implementation guide

[Back to the README](../README.md)

## What you get

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakeride_architecture_dark.png">
  <img alt="Domains publish data products into per-domain Unity Catalog catalogs, governed by contracts as code" src="images/lakeride_architecture_light.png">
</picture>

Domains own their contracts and publish products into their own catalogs. Shared Gold products read across domain boundaries. Reusable drivers and deployment tooling are the common platform.

<img src="images/databricks_unity_catalog_domains.png" alt="Databricks Catalog searched for lakeride_dev: one catalog per domain (business, marketing, marketplace, operations, payments, reference, shared); the marketplace catalog holds bronze, files, gold, lakelogic, quarantine and silver schemas" width="340">

*After a run: one Unity Catalog catalog per domain, each with its own layer, quarantine and run-log schemas.*

Configured row failures go to quarantine with the rule they broke.

![Quarantined completed trips in Databricks, each row with the rule it broke and its category](images/databricks_quarantine_table.png)

*Synthetic data. Rows held in `quarantine_silver_lakeride_trip_completed` after a run.*

## The pattern in five rules

1. **Contracts hold the definition.** Schema, owner, quality rules and service levels sit beside the processing logic.
2. **Settings are inherited.** Domain, then system, then contract. Each level overrides the one above.
3. **Domains own their products.** Each has its own contract tree and its own catalog.
4. **Failures are evidence.** Check quarantine for rejected rows and the run log for execution status.
5. **Dependencies are declared.** Order of execution comes from `depends_on` and `links`, not from a hand-built schedule.

## The business it describes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakeride_ontology_dark.svg">
  <img alt="LakeRide business ontology: 11 core concepts. Riders take trips, drivers carry them out, charges bill them, and refunds come off net revenue" src="images/lakeride_ontology_light.svg" width="760">
</picture>

*The core concepts, how they relate and the domain that owns each one. The [business case](business-case.md#business-ontology) lists every concept and the columns that join them.*

## How it is delivered

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakeride_delivery_topology_dark.png">
  <img alt="LakeRide delivery topology on Databricks: 14 source systems land files, Databricks jobs run LakeLogic Core in notebooks, and seven domain catalogs in Unity Catalog hold Bronze, Silver, Gold and quarantine tables for BI, analytics and AI agents" src="images/lakeride_delivery_topology_light.png">
</picture>

*Drawn by LakeLogic from the contracts in this repository. The [architecture reference](architecture-reference.md#dependency-aware-execution) shows which system runs before which.*

## How AI agents work from it

Agents and engineers read and change the same files. The following files supply the context for a proposed change.

| What an agent needs | Where it is declared |
| --- | --- |
| What a field means | `description` on the field, in the contract |
| Who owns it | `ownership` in `_domain.yaml` |
| What is sensitive | `pii: true` on the field |
| How fresh and complete it should be | `slo` in `_domain.yaml` |
| What it depends on | `depends_on` in the system registry, `links` in the contract |
| Business concepts and how they relate | `concepts` and `relationships` in `_domain.yaml` |
| Agreed metrics | `metrics` in the contract |
| What went wrong | Quarantine rows and the `lakelogic` run log |

A relationship the agents can use, with the join columns written down:

```yaml
# contracts/marketplace/_domain.yaml
relationships:
- from: Trip
  verb: is billed by
  to: Charge
  cardinality: one_to_many
  x-columns:
    Trip: trip_id
    Charge: trip_id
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

The architecture reference covers [the repository layout](architecture-reference.md#repository-layout), [how settings are inherited](architecture-reference.md#how-configuration-is-inherited), [naming conventions](architecture-reference.md#conventions) and [adding a source system in five steps](architecture-reference.md#adapt-it-add-a-source-system).

## Deployment and lineage

![The mesh orchestrator job: setup, seed data, then one job per system, in dependency order](images/databricks_mesh_orchestrator_run_graph.png)

*The orchestrator runs Business and Reference first, then the systems that read them.*

<details>
<summary>Example lineage: Salesforce</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/databricks_pipeline_dag_dark.png">
  <img alt="Pipeline DAG for business / salesforce: a landing source feeds five Bronze and five Silver tables, then Gold dimensions, then the facts that read them" src="images/databricks_pipeline_dag_light.png">
</picture>

</details>

## Sample reports

Five Power BI reports read the Gold tables through two semantic models, both in [`platform/reports/`](../platform/reports/):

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
- The retention and erasure jobs do not make you GDPR compliant. See the [erasure workflow](erasure-requests.md).
- Agent-proposed changes still need human review. Quarantine and tests do not replace it.
- Do not run reset-oriented jobs against production tables.

Review permissions, service levels, recovery and running costs before production use.
