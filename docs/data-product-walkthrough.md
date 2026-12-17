# Follow a data product

[Back to the README](../README.md)

**How do trip demand, completion and revenue vary by city and day?**

Marketplace supplies requests, trips and cancellations. Payments supplies charges. Shared joins them into one table.

## The steps

| Step | Contract | What to look at |
| --- | --- | --- |
| 1 | [`silver_lakeride_trip_requests`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_requests.yaml) | Requests by city and time |
| 2 | [`silver_lakeride_trip_completed`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_completed.yaml) | Completed trips and their fares |
| 3 | [`silver_lakeride_trip_cancellations`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_cancellations.yaml) | Cancellations and their reasons |
| 4 | [`silver_stripe_charges`](../contracts/payments/stripe/contracts/silver/silver_stripe_charges.yaml) | What riders were charged |
| 5 | [`gold_mart_marketplace_health`](../contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml) | The joined table, its rules and metrics |

## Query the result

One row is: one city on one day.

```sql
SELECT kpi_date, city_code, requested_trips, completed_trips, completion_rate, gross_revenue_amount
FROM lakeride_dev_shared.gold.gold_mart_marketplace_health
ORDER BY kpi_date DESC, completion_rate;
```

Change the catalog name for your deployment. A finished run does not prove the figures: check row counts and the quarantine tables.

## Try a reviewed change

Open [`gold_mart_marketplace_health`](../contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml). A row is held back when completed trips exceed requests. Change a rule, run the Shared pipeline in a demo environment, and compare the quarantine tables.

Make the change on a branch and open a pull request. With LakeLogic Platform you can ask for it in plain English; it still arrives as a pull request that a person reviews.
