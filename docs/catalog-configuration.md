# Use different Unity Catalog catalogs

[Back to the README](../README.md)

**Read this when** you want to change catalog names, set bundle variables, grant permissions or run without telemetry.

The demo uses one catalog per domain: `lakeride_dev_<domain>`. Each holds that domain's layer schemas, quarantine, run logs, and a `files` schema with the `landing` and `lakelogic_logs` Volumes. There is no separate platform catalog.

## Where the names come from

Each system's `_system.yaml` sets its own locations under `environments: dev:`:

```yaml
environments:
  dev:
    project_root: /Workspace/Shared/lakeride-mobility-databricks-governed-lakehouse/dev
    domain_catalog_prefix: lakeride_dev
    log_path: /Volumes/lakeride_dev_{domain}/files/lakelogic_logs
    catalog: ${DATABRICKS_DEV_CATALOG}
    ls_catalog: lakeride_dev
    ls_schema: files
    ls_volume: landing
```

- Tables go to `<domain_catalog_prefix>_<domain>.<layer>`.
- Landing files go to `/Volumes/<ls_catalog>_<domain>/files/landing/<system>`.
- Run logs go to `log_path`.

To use other catalog names, change `domain_catalog_prefix`, `ls_catalog` and `log_path` in every `contracts/*/*/_system.yaml`. Keep them consistent across systems, because Shared products read other domains' catalogs.

## Notebook parameters

Every notebook takes the same core parameters:

| Parameter | Meaning |
| --- | --- |
| `catalog` | Passed to the registry as `DATABRICKS_<ENV>_CATALOG` |
| `contracts_root` | Workspace folder holding the `contracts/` tree |
| `domain` / `system` | Which `<contracts_root>/<domain>/<system>/_system.yaml` to load |
| `environment` | A key under `environments:` in `_system.yaml`; only `dev` exists |

`nb_00_setup.py` takes `catalog`, `contracts_root` and `environment` only. It reads every registry under `contracts_root`.

## Asset Bundle variables

`platform/databricks/databricks.yml` defines the variables the jobs pass to the notebooks. Override them under `targets: dev: variables:`, or with `--var` on the command line.

| Variable | Use |
| --- | --- |
| `catalog` | Passed as each notebook's `catalog` parameter. Default `lakeride_dev`. |
| `catalog_storage_root` | Managed location for a catalog setup creates. Blank uses the metastore's storage. |
| `landing_storage_root` | External storage for the landing Volumes. Blank uses managed Volumes. |
| `lakelogic_version`, `lakelogic_wheel`, `lakelogic_extras` | The LakeLogic install |
| `metadata_reader` | Application ID of the service principal LakeLogic scans as. Setup grants it read access on each catalog. Blank grants nothing. Not a secret. Replace the value in the `dev` target with your own. |
| `telemetry_endpoint` | Where run logs are also sent. Blank keeps run logs in the lakehouse. |
| `telemetry_key_scope`, `telemetry_key_secret` | Databricks secret scope and secret name that hold the API key. The key is never stored in the bundle. |
| `telemetry_endpoint_secret` | Secret name that holds the ingest URL, used when `telemetry_endpoint` is blank. |

The jobs set `contracts_root` to `${workspace.file_path}/contracts` and `environment` to the bundle target. The bundle syncs `contracts/` into its workspace root.

The `catalog` variable alone does not rename the domain catalogs. Those names come from the registry settings above.

## Run without telemetry

If `telemetry_endpoint` or `telemetry_endpoint_secret` is set, run metadata is also sent to a LakeLogic Platform endpoint. To keep everything in your lakehouse:

1. Leave `telemetry_endpoint` blank. If `databricks.yml` sets a value, override it under `targets: dev: variables:`.
2. Leave `telemetry_key_scope`, `telemetry_key_secret` and `telemetry_endpoint_secret` blank.
3. Check the job parameters and any secret scope your workspace already defines, so no reporting destination remains configured.

Run logs and quality results stay in each domain's `lakelogic` schema.

## Required permissions

To create a new catalog, the identity running setup needs metastore `CREATE CATALOG`. On a metastore with no default storage, setup also needs `catalog_storage_root`.

If you do not have that privilege:

1. Ask an administrator to create the `lakeride_dev_<domain>` catalogs.
2. Grant your identity permission to create schemas and Volumes inside them.
3. Run setup again.

Setup checks whether each catalog exists first. When it exists, setup adds the required schemas and Volumes.

## Verify the target before deployment

Authenticate with an explicit Databricks profile and verify the current identity:

```bash
databricks auth login --host https://<your-workspace>.azuredatabricks.net -p lakeride_dev
databricks -p lakeride_dev current-user me
```

Pass `-p lakeride_dev` to bundle commands or set `DATABRICKS_CONFIG_PROFILE=lakeride_dev`. Otherwise, the CLI may use the default profile and target a different workspace.

## Clean up renamed catalogs

Replace the default prefix in the deletion command. It uses `--force` and deletes every schema, Volume and table in each catalog, so check the names first:

```bash
for domain in business marketing marketplace operations payments reference shared; do
  databricks catalogs delete "<your-prefix>_${domain}" --force -p lakeride_dev
done
```

Catalog deletion does not remove bundle-managed jobs or synced workspace files. Run `databricks bundle destroy` separately when the Asset Bundle was deployed.
