# Troubleshooting LakeRide on Databricks

[Back to the README](../README.md)

**Read this when** a deployment, a run or a clean-up does not behave as expected. The examples use Azure Databricks. On AWS or GCP, use your own workspace URL.

## Bundle root not found

**Error**

```text
unable to locate bundle root: databricks.yml not found
```

Run every `databricks bundle` command from the repository's `platform/databricks/` directory:

```bash
cd lakeride-mobility-databricks-governed-lakehouse/platform/databricks
ls databricks.yml
```

On Windows PowerShell or Command Prompt, use `dir databricks.yml` for the check.

## Legacy credentials are ignored

**Error**

```text
stored credentials from older CLI versions are no longer used
```

Re-authenticate and complete the browser login:

```bash
databricks auth login --host https://<your-workspace>.azuredatabricks.net -p lakeride_dev
```

Do not interrupt the browser flow. Alternatively, create a personal access token in **Workspace Settings > Developer > Access tokens** and configure it:

```bash
databricks configure --host https://<your-workspace>.azuredatabricks.net --profile lakeride_dev
```

If required as a last resort, preserve the file-based cache with `DATABRICKS_AUTH_STORAGE=plaintext`.

## Deployment targets the wrong workspace

The bundle uses the default Databricks profile unless you specify another profile.

Pass the profile to every command:

```bash
databricks bundle deploy -t dev -p lakeride_dev
databricks bundle run setup -t dev -p lakeride_dev
```

You can instead set `DATABRICKS_CONFIG_PROFILE=lakeride_dev` in the shell running the commands.

Verify the current identity before deployment:

```bash
databricks -p lakeride_dev current-user me
```

## Profile conflicts with host

**Error**

```text
--profile conflicts with --host
```

A configured profile already carries its workspace host. Do not pass `--host` and `-p` to the same operational command. To change the host stored for a profile, run `databricks auth login` or `databricks configure` again with the new host.

## Remove an obsolete profile

The Databricks CLI does not provide a `profiles delete` command. Profiles are stored in:

- Windows: `%USERPROFILE%\.databrickscfg`
- macOS and Linux: `~/.databrickscfg`

Remove the relevant `[profile-name]` section and its properties, stopping before the next section header.

## Catalog creation fails

Typical causes are missing `CREATE CATALOG` permission or a workspace using Default Storage where a bare catalog creation cannot allocate storage.

Use one of these approaches:

1. Set the `catalog_storage_root` bundle variable to a storage location setup can use, then rerun setup.
2. In Databricks, open **Catalog > Create catalog** and create the `lakeride_dev_<domain>` catalogs yourself, then rerun setup. Setup reuses catalogs that already exist.
3. Ask an administrator to create the catalogs and grant the required permissions.

To use other catalog names, see [Catalog configuration](catalog-configuration.md).

## Workspace ID mismatch

**Error**

```text
workspace_id mismatch: provider is configured for workspace X but got Y
```

The local bundle state points to a different workspace, often after changing trial or development workspaces.

When possible, switch back to the original workspace and run `bundle destroy` first. Then remove the stale `platform/databricks/.databricks/` state directory and redeploy to the intended workspace.

The repository wrappers can perform the recovery:

```powershell
./deploy.ps1
```

```bash
./deploy.sh
```

They detect the mismatch, clear the stale local bundle state, and retry deployment.

## A run failed or stopped

Row failures that your contract allows go to quarantine and the run continues. Dataset gates, parsing errors and runtime failures can stop a run. Check, in this order:

1. The failed task and its error output in Databricks Workflows.
2. The run log of the system's domain catalog: `SELECT * FROM <domain catalog>.lakelogic.lakelogic_run_log LIMIT 20`.
3. `quarantine.fail_on_quarantine` in the system's `_system.yaml`.

## Quarantine holds more rows than expected

Open `<domain catalog>.quarantine.quarantine_<table>`. Each row names the rule it broke. Compare the volume with `min_good_ratio` and `max_quarantine_ratio` in the domain's `_domain.yaml`. The seed job adds bad rows on purpose (`invalid_ratio` 0.1 and `duplicate_ratio` 0.05 by default), so some quarantine is expected on synthetic data.

## The SLO job fails

`pl_monitor_slo` runs with `fail_on_breach` set to `true` and does not retry. A failure means a freshness or row-count threshold was breached. Results are in `<domain catalog>.lakelogic.lakelogic_slo_checks`. The thresholds are under `slo` in the domain's `_domain.yaml`.

## Run metadata goes somewhere you did not expect

If `telemetry_endpoint` is set, run metadata is also sent to that endpoint. Check `databricks.yml` and your job parameters, and leave it blank to keep run logs in the lakehouse. See [Run without telemetry](catalog-configuration.md#run-without-telemetry).

## Bundle destroy leaves resources behind

`bundle destroy` removes bundle-managed jobs and synced workspace files. It does not remove Unity Catalog objects created by the runtime setup notebook.

Remove both resource groups:

```bash
databricks bundle destroy -t dev -p lakeride_dev
for domain in business marketing marketplace operations payments reference shared; do
  databricks catalogs delete "lakeride_dev_${domain}" --force -p lakeride_dev
done
```

If jobs or files remain because the bundle state was reset, remove them explicitly.

Workspace files, under the bundle's `workspace.root_path` from `databricks.yml`:

```bash
databricks workspace delete /Workspace/Shared/lakeride-mobility-databricks-governed-lakehouse/dev --recursive -p lakeride_dev
```

List the jobs whose names start with `[dev] pl_`, then delete the returned job IDs:

```bash
databricks jobs list --output json -p lakeride_dev \
  | jq -r '.[] | select(.settings.name | startswith("[dev] pl_")) | .job_id'

databricks jobs delete <job-id> -p lakeride_dev
```

## Verify before destructive cleanup

Inspect bundle resources before removal:

```bash
databricks bundle summary -t dev -p lakeride_dev
```

The catalog deletion commands use `--force` and remove each catalog's schemas, Volumes, tables, and data. Confirm the catalog names before running them.
