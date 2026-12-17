# LakeRide: the business case

[Back to the README](../README.md)

LakeRide is a fictional ride hailing business. Riders book trips in an app, drivers carry them out, and a payment provider charges riders and pays drivers. Every number is synthetic.

## The problem

Each LakeRide team trusts its own system.

- **Marketplace** counts trips from the app. **Payments** counts charges from the payment provider. When revenue per trip looks wrong, nobody can say which trips explain it.
- **Operations** screens drivers in one tool and handles tickets in another, so a driver's record is split.
- **Marketing** reports what ads cost. Nobody can say what a new rider cost without joining three systems.
- **AI agents inherit all of this.** An agent can only answer from what is written down.

## Who owns what

| Domain | Accountable owner | Systems |
| --- | --- | --- |
| Marketplace | Platform Data Engineering | lakeride |
| Payments | Finance Engineering | driver expenses, stripe |
| Operations | Trust & Safety Team | checkr, onboarding, trust safety, twilio, zendesk |
| Marketing | Growth Team | google ads, google analytics, hubspot, meta ads |
| Business | Revenue Operations | salesforce |
| Reference | Platform Data Engineering | internal |
| Shared | Platform Data Engineering | shared |

Ownership is declared in each domain's `_domain.yaml`.

## Business ontology

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakeride_ontology_dark.svg">
  <img alt="LakeRide business ontology: 29 concepts; Driver, Rider, Trip, Charge and Business account have the most links" src="images/lakeride_ontology_light.svg" width="760">
</picture>

*Circle size is how many Silver contracts carry the concept's identifier. A shared column name is a hint, not proof of a valid join; the relationships below say how each one joins.*

### Concepts

| Concept | Meaning | Identifier | Owner | Contract |
| --- | --- | --- | --- | --- |
| Rider | A person with a LakeRide account who books trips. | `rider_id` | Marketplace | [`silver_lakeride_rider_profiles`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_rider_profiles.yaml) |
| Driver | A person who carries out trips in their own vehicle. | `driver_id` | Marketplace | [`silver_lakeride_driver_profiles`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_driver_profiles.yaml) |
| Trip request | A rider asking for a ride, with the estimated fare and surge multiplier. | `request_id` | Marketplace | [`silver_lakeride_trip_requests`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_requests.yaml) |
| Trip | A completed ride, with fare, tip, distance and both ratings. | `trip_id` | Marketplace | [`silver_lakeride_trip_completed`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_completed.yaml) |
| Trip cancellation | A booked ride called off by the rider, the driver or the platform, with a reason and any fee. | `cancellation_id` | Marketplace | [`silver_lakeride_trip_cancellations`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_cancellations.yaml) |
| Location ping | One reading of a driver's position and speed. | `telemetry_id` | Marketplace | [`silver_lakeride_driver_telemetry`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_driver_telemetry.yaml) |
| Rider app event | One action a rider took in the app, such as opening a screen. | `event_id` | Marketplace | [`silver_lakeride_rider_app_events`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_rider_app_events.yaml) |
| Charge | Money taken from a rider for a trip, and whether it was collected. | `charge_id` | Payments | [`silver_stripe_charges`](../contracts/payments/stripe/contracts/silver/silver_stripe_charges.yaml) |
| Refund | Money returned to a rider against a charge. | `refund_id` | Payments | [`silver_stripe_refunds`](../contracts/payments/stripe/contracts/silver/silver_stripe_refunds.yaml) |
| Payout | Money sent to a driver's bank account. | `payout_id` | Payments | [`silver_stripe_payouts`](../contracts/payments/stripe/contracts/silver/silver_stripe_payouts.yaml) |
| Expense receipt | A receipt a driver sent in for fuel, charging or servicing. | `receipt_number` | Payments | [`silver_driver_expenses_receipts`](../contracts/payments/driver_expenses/contracts/silver/silver_driver_expenses_receipts.yaml) |
| Background check | A screening report on a driver, with its result and final decision. | `report_id` | Operations | [`silver_checkr_background_checks`](../contracts/operations/checkr/contracts/silver/silver_checkr_background_checks.yaml) |
| Driving licence | A driver's licence, read from the document uploaded at sign up. | `licence_no` | Operations | [`silver_onboarding_driving_licences`](../contracts/operations/onboarding/contracts/silver/silver_onboarding_driving_licences.yaml) |
| Insurance certificate | Proof that a driver's vehicle is insured, with the cover dates. | `policy_reference` | Operations | [`silver_onboarding_insurance_certificates`](../contracts/operations/onboarding/contracts/silver/silver_onboarding_insurance_certificates.yaml) |
| Incident report | A safety incident on a trip, with what happened and its estimated cost. | `incident_id` | Operations | [`silver_trust_safety_incident_reports`](../contracts/operations/trust_safety/contracts/silver/silver_trust_safety_incident_reports.yaml) |
| Support ticket | A question or complaint from a rider or driver, from first contact to solved. | `ticket_id` | Operations | [`silver_zendesk_support_tickets`](../contracts/operations/zendesk/contracts/silver/silver_zendesk_support_tickets.yaml) |
| Push notification | One marketing message sent to a rider's phone, with when it was delivered and opened. | `notification_id` | Marketing | [`silver_hubspot_push_notifications`](../contracts/marketing/hubspot/contracts/silver/silver_hubspot_push_notifications.yaml) |
| Business account | A company that buys rides for its staff. | `Id` | Business | [`silver_salesforce_accounts`](../contracts/business/salesforce/contracts/silver/silver_salesforce_accounts.yaml) |
| Contact | A person at a business account. | `Id` | Business | [`silver_salesforce_contacts`](../contracts/business/salesforce/contracts/silver/silver_salesforce_contacts.yaml) |
| Opportunity | A possible sale to a business account, with its stage and amount. | `Id` | Business | [`silver_salesforce_opportunities`](../contracts/business/salesforce/contracts/silver/silver_salesforce_opportunities.yaml) |
| Business contract | A signed agreement with a business account, with a monthly commitment. | `Id` | Business | [`silver_salesforce_contracts`](../contracts/business/salesforce/contracts/silver/silver_salesforce_contracts.yaml) |
| Case | A support case raised by a business account. | `Id` | Business | [`silver_salesforce_cases`](../contracts/business/salesforce/contracts/silver/silver_salesforce_cases.yaml) |
| City | A city where LakeRide runs, with its time zone, currency and launch date. | `city_code` | Reference | [`silver_internal_city_master`](../contracts/reference/internal/contracts/silver/silver_internal_city_master.yaml) |
| Zone | A neighbourhood within a city, used for pickup and drop off. | `zone_code` | Reference | [`silver_internal_zones`](../contracts/reference/internal/contracts/silver/silver_internal_zones.yaml) |
| Vehicle type | A class of vehicle, with its seats and service tier. | `vehicle_type_code` | Reference | [`silver_internal_dim_vehicle_type_seed`](../contracts/reference/internal/contracts/silver/silver_internal_dim_vehicle_type_seed.yaml) |
| Cancellation reason | Why a trip was cancelled, who is responsible, and whether a fee applies. | `reason_code` | Reference | [`silver_internal_dim_cancellation_reason_seed`](../contracts/reference/internal/contracts/silver/silver_internal_dim_cancellation_reason_seed.yaml) |
| Currency | A currency, with its symbol and decimal places. | `currency_code` | Reference | [`silver_internal_dim_currency_seed`](../contracts/reference/internal/contracts/silver/silver_internal_dim_currency_seed.yaml) |
| Payment method | A way to pay, such as card or wallet, and whether it settles at once. | `payment_method_code` | Reference | [`silver_internal_dim_payment_method_seed`](../contracts/reference/internal/contracts/silver/silver_internal_dim_payment_method_seed.yaml) |
| Daily FX rate | The rate between two currencies on one day. | `rate_date` | Reference | [`silver_internal_fx_rates_daily`](../contracts/reference/internal/contracts/silver/silver_internal_fx_rates_daily.yaml) |

### Relationships

| Relationship | Joins on | How many |
| --- | --- | --- |
| Rider places Trip request | `rider_id` | one to many |
| Rider takes Trip | `rider_id` | one to many |
| Driver carries out Trip | `driver_id` | one to many |
| Rider is named in Trip cancellation | `rider_id` | one to many |
| Driver is named in Trip cancellation | `driver_id` | one to many |
| Driver sends Location ping | `driver_id` | one to many |
| Rider generates Rider app event | `rider_id` | one to many |
| Trip is billed by Charge | `trip_id` | one to many |
| Driver is screened by Background check | `driver_id` | one to many |
| Driver holds Driving licence | `driver_id` | one to many |
| Driver is insured by Insurance certificate | `driver_id` | one to many |
| Driver is paid by Payout | `driver_id` | one to many |
| Driver claims Expense receipt | `driver_id` | one to many |
| Rider raises Support ticket | `rider_id` | one to many |
| Driver raises Support ticket | `driver_id` | one to many |
| Trip is reported in Incident report | `trip_id` | one to many |
| Charge is returned by Refund | `charge_id` | one to many |
| Rider receives Push notification | `rider_id` | one to many |
| Business account employs Contact | `Id` = `AccountId` | one to many |
| Business account is offered Opportunity | `Id` = `AccountId` | one to many |
| Business account signs Business contract | `Id` = `AccountId` | one to many |
| Business account raises Case | `Id` = `AccountId` | one to many |
| Contact is named in Case | `Id` = `ContactId` | one to many |
| City is divided into Zone | `city_code` | one to many |
| City hosts Trip | `city_code` | one to many |
| Vehicle type classifies Driver | `vehicle_type_code` = `vehicle_type` | one to many |
| Cancellation reason explains Trip cancellation | `reason_code` = `cancel_reason_code` | one to many |
| Currency prices Charge | `currency_code` = `currency` | one to many |
| Payment method pays Charge | `payment_method_code` = `payment_method_type` | one to many |
| Currency is quoted in Daily FX rate | `currency_code` = `base_currency` | one to many |

### Agreed metrics

| Metric | Meaning | Defined in |
| --- | --- | --- |
| Cancelled trips | Trips cancelled by the rider or the driver before pickup. | [`gold_fact_trip_cancellations`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_cancellations.yaml) |
| Completed trips | Trips that reached drop-off. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Fare total | Fares charged for completed trips, before tips. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Tips total | Tips riders added to completed trips. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Average fare | The average fare per completed trip. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Average distance km | The average distance of a completed trip, in kilometres. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Average trip duration | Typical length of a completed ride in minutes, used to compare service levels and city performance. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Tip share of fare | How much riders tip relative to what they are charged in fares. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Active drivers | Number of different drivers who completed at least one trip in the period. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Active riders | Number of different riders who took at least one completed trip in the period. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Average rider rating | Average score riders give drivers, a signal of customer satisfaction. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Average surge multiplier | How strongly fares are scaled up by demand on an average trip. | [`gold_fact_trip_completed`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_completed.yaml) |
| Trip requests | Ride and delivery requests riders made, whether or not a trip followed. | [`gold_fact_trip_requests`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_requests.yaml) |
| Estimated fare total | The fares quoted to riders when they requested, summed. | [`gold_fact_trip_requests`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_requests.yaml) |
| Average estimated fare | The average fare quoted per request. | [`gold_fact_trip_requests`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_requests.yaml) |
| Background checks | Driver background checks run through Checkr. | [`gold_fact_background_checks`](../contracts/operations/checkr/contracts/gold/gold_fact_background_checks.yaml) |
| Insurance certificates | Insurance certificates drivers supplied at onboarding. | [`gold_fact_insurance_certificates`](../contracts/operations/onboarding/contracts/gold/gold_fact_insurance_certificates.yaml) |
| Incident reports | Safety incidents reported on trips. | [`gold_fact_incident_reports`](../contracts/operations/trust_safety/contracts/gold/gold_fact_incident_reports.yaml) |
| Estimated incident cost | The estimated cost of reported incidents. | [`gold_fact_incident_reports`](../contracts/operations/trust_safety/contracts/gold/gold_fact_incident_reports.yaml) |
| SMS messages | Text messages sent and received through Twilio. | [`gold_fact_sms_logs`](../contracts/operations/twilio/contracts/gold/gold_fact_sms_logs.yaml) |
| SMS cost | What the text messages cost. Summed as stored, not converted between currencies. | [`gold_fact_sms_logs`](../contracts/operations/twilio/contracts/gold/gold_fact_sms_logs.yaml) |
| Support tickets | Tickets riders and drivers raised with support. | [`gold_fact_support_tickets`](../contracts/operations/zendesk/contracts/gold/gold_fact_support_tickets.yaml) |
| Expense receipts | Expense receipts drivers submitted. | [`gold_fact_receipts`](../contracts/payments/driver_expenses/contracts/gold/gold_fact_receipts.yaml) |
| Expense total | The total on drivers' expense receipts, VAT included. | [`gold_fact_receipts`](../contracts/payments/driver_expenses/contracts/gold/gold_fact_receipts.yaml) |
| Expense VAT total | The VAT on drivers' expense receipts. | [`gold_fact_receipts`](../contracts/payments/driver_expenses/contracts/gold/gold_fact_receipts.yaml) |
| Charges | Card charges taken from riders through Stripe. | [`gold_fact_charges`](../contracts/payments/stripe/contracts/gold/gold_fact_charges.yaml) |
| Charge amount total | The amount charged to riders. Summed as stored, not converted between currencies. | [`gold_fact_charges`](../contracts/payments/stripe/contracts/gold/gold_fact_charges.yaml) |
| Payouts | Payouts sent to drivers through Stripe. | [`gold_fact_payouts`](../contracts/payments/stripe/contracts/gold/gold_fact_payouts.yaml) |
| Payout amount total | The amount paid out to drivers. Summed as stored, not converted between currencies. | [`gold_fact_payouts`](../contracts/payments/stripe/contracts/gold/gold_fact_payouts.yaml) |
| Refunds | Refunds issued to riders against a charge. | [`gold_fact_refunds`](../contracts/payments/stripe/contracts/gold/gold_fact_refunds.yaml) |
| Refunded amount total | The amount refunded to riders. Summed as stored, not converted between currencies. | [`gold_fact_refunds`](../contracts/payments/stripe/contracts/gold/gold_fact_refunds.yaml) |
| Gross revenue | Succeeded charges, converted to GBP at the charge day's rate. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Refund amount | Succeeded refunds against the day's charges, in GBP. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Net revenue | Gross revenue less refunds, in GBP. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Platform commission | The platform's take from gross revenue, in GBP. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Take rate | The share of gross revenue the platform keeps. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Driver share of gross | Gross revenue less the platform's commission, in GBP. Not what was paid out on the day. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Refund rate | Refunds as a share of gross revenue. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Charged trips | Distinct trips with a succeeded charge, cancelled trips excluded. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Net revenue per charged trip | Net revenue divided by charged trips. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Gross revenue per charged trip | Gross revenue divided by charged trips. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Unconverted charges | Charges left out of revenue because their day had no FX rate. Never guessed. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Days with unconverted charges | Days on which at least one charge was left out for lack of an FX rate. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Average daily gross revenue | Gross revenue per day that has revenue. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Average daily net revenue | Net revenue per day that has revenue. | [`gold_fact_revenue_daily`](../contracts/shared/shared/contracts/gold/gold_fact_revenue_daily.yaml) |
| Completion rate | Of the trips riders requested, the share completed. Summed counts are divided, so a total over days or cities is not an average of daily rates. | [`gold_mart_marketplace_health`](../contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml) |
| Cancellation rate | Of the trips riders requested, the share cancelled. | [`gold_mart_marketplace_health`](../contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml) |
| Trips per active driver-day | Completed trips per day a driver was active. The mart's driver_utilization_rate, over any number of days or cities. | [`gold_mart_marketplace_health`](../contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml) |

### Where the ontology has gaps

- **Sessions, app events and email campaigns** carry a visitor or an email address, not a rider key.
- **SMS messages** carry a phone number, not a rider or driver key.
- **Business accounts** are not linked to the riders who travel for them.
- **Background checks** and **Checkr licence files** match only on licence number.

Each gap is a question for the owning team.

## The story: "Why did completion drop in one city?"

**1. The question.** City operations sees completion fall on one day. Open [`gold_mart_marketplace_health`](../contracts/shared/shared/contracts/gold/gold_mart_marketplace_health.yaml): one row per city and day, with requests, completions and cancellations.

**2. Who owns the inputs.** Requests and trips belong to Marketplace, charges to Payments, cities to Reference. Each `_domain.yaml` names the owner.

**3. What was checked first.** [`silver_lakeride_trip_completed`](../contracts/marketplace/lakeride/contracts/silver/silver_lakeride_trip_completed.yaml) quarantines a trip that breaks a rule, with the rule it broke. A quarantined trip is not counted.

**4. Where the gap is.** [`gold_fact_trip_cancellations`](../contracts/marketplace/lakeride/contracts/gold/gold_fact_trip_cancellations.yaml) gives each cancellation a reason, so the drop leads to a reason, not a guess.

**5. Change it safely.** Operations wants a new rule on trips. That is a change to one contract, reviewed in a pull request.

## What this is not

LakeRide is a reference project with synthetic data. It shows the pattern. It does not prove production performance, financial accuracy or regulatory compliance.
