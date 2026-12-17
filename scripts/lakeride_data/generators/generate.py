"""Synthetic data for the LakeRide blueprint. ILLUSTRATIVE: LakeRide is a fictional ride hailing and
food delivery company in six UK cities, and every value is made up.

    cd scripts/lakeride_data && python -m generators.generate --scale demo --out ../../data --end today

Writes every source the Bronze contracts read, under
    <out>/landing/<domain>/<system>/<table>/y_YYYY/m_MM/d_DD[/h_HH]/<file>
(the reference seeds sit straight in their table folder, as the contracts read them), plus
<out>/manifest.json: each planted problem, how many rows carry it, the keys that find it and the
contract rule that catches it. The window is 14 days ending --end. One seed and one end date always
give the same bytes.

No real person or organisation appears: names come from made-up lists, emails end in @example.test,
phone numbers are in the 07700 900xxx drama range, card and bank numbers are only last four digits,
and every company, merchant and insurer is invented.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
from collections import defaultdict
from datetime import date, datetime, timedelta

from .documents import write_docx, write_image
from .pdf import write_text_pdf

DAYS = 14
SCALES = {
    # every planted problem can be counted by hand
    "demo": dict(riders=400, drivers=120, trips=220, sessions=120, accounts=30),
    "small": dict(riders=400, drivers=120, trips=220, sessions=120, accounts=30),
    # about 10 times demo; trip ids grow past four digits, so incident reports only cite the first 9999
    "integration": dict(riders=4000, drivers=1200, trips=2200, sessions=1200, accounts=120),
}

FIRST = ["Ada", "Ben", "Cara", "Dev", "Ella", "Finn", "Gita", "Hugo", "Iris", "Jon", "Kemi", "Leo", "Maya", "Nico", "Orla",
         "Priya", "Quinn", "Rosa", "Sami", "Tess", "Umar", "Vera", "Wes", "Yara", "Zane"]
LAST = ["Ashcombe", "Brightwell", "Calder", "Dunmore", "Elsworth", "Fairley", "Greaves", "Holloway", "Inchcape", "Jessop",
        "Kirkland", "Lomax", "Marlowe", "Netherby", "Oakley", "Penrose", "Quayle", "Redfern", "Stanbury", "Tolland"]
CITIES = [  # code, name, region, county, lat, lng, population, launched
    ("LDN", "London", "London", "Greater London", 51.5072, -0.1276, 8900000, "2019-03-01"),
    ("MAN", "Manchester", "North West", "Greater Manchester", 53.4808, -2.2426, 550000, "2020-06-15"),
    ("BHM", "Birmingham", "West Midlands", "West Midlands", 52.4862, -1.8904, 1140000, "2020-09-01"),
    ("LDS", "Leeds", "Yorkshire and the Humber", "West Yorkshire", 53.8008, -1.5491, 790000, "2021-04-12"),
    ("GLA", "Glasgow", "Scotland", "Glasgow City", 55.8642, -4.2518, 630000, "2021-10-04"),
    ("BRS", "Bristol", "South West", "City of Bristol", 51.4545, -2.5879, 470000, "2022-05-23"),
]
CITY_WEIGHT = [40, 14, 14, 11, 11, 10]
AREAS = ["central", "north", "south", "east", "west"]
PAYMENT_METHODS = [("credit_card", "Credit card", "card", True, False), ("debit_card", "Debit card", "card", True, False),
                   ("apple_pay", "Apple Pay", "wallet", False, True), ("google_pay", "Google Pay", "wallet", False, True),
                   ("paypal", "PayPal", "wallet", True, False), ("bank_transfer", "Bank transfer", "bank", True, False)]
PM_WEIGHT = [30, 25, 20, 12, 10, 3]
VEHICLES = [("basic", "LakeRide Basic", 4, "economy", False), ("standard", "LakeRide Standard", 4, "economy", True),
            ("premium", "LakeRide Premium", 4, "premium", True), ("pro", "LakeRide Pro XL", 6, "premium", True),
            ("enterprise", "LakeRide Business", 4, "business", True)]
CANCEL_REASONS = [("rider_changed_mind", "Rider changed their mind", "rider", False, False, "low"),
                  ("rider_no_show", "Rider did not appear at pickup", "rider", True, False, "medium"),
                  ("driver_no_show", "Driver did not arrive", "driver", False, True, "high"),
                  ("long_eta", "Pickup time too long", "rider", False, False, "low"),
                  ("wrong_pickup", "Pickup pin in the wrong place", "rider", False, False, "low"),
                  ("vehicle_issue", "Vehicle problem before pickup", "driver", False, True, "medium")]
MERCHANTS = ["SPARKLEWASH", "AQUABAY", "SHINEPOINT"]
WASH_SERVICES = ["Full valet", "Exterior wash", "Interior clean", "Express wash"]
INCIDENT_TYPES = ["Minor collision", "Lost property", "Rider complaint", "Road obstruction", "Vehicle damage"]
SF_INDUSTRIES = ["Logistics", "Hospitality", "Healthcare", "Retail", "Technology", "Events"]
SF_SUFFIX = ["Logistics Ltd", "Hotels Group", "Health Partners", "Retail Co", "Software Ltd", "Events Ltd"]
SF_PREFIX = ["Harbourline", "Kestrel", "Northgate", "Lumen", "Brackenfield", "Copperleaf", "Westmere", "Ravenscar",
             "Silverbirch", "Thistledown", "Oakmont", "Fernhill", "Larkrise", "Ambergate", "Highmoor"]


def money(x: float) -> str:
    return f"{x:.2f}"


def iso(t) -> str:
    if t is None:
        return ""
    return t.strftime("%Y-%m-%dT%H:%M:%S") if isinstance(t, datetime) else t.isoformat()


def at(d: date, minutes: int) -> datetime:
    return datetime(d.year, d.month, d.day) + timedelta(minutes=minutes)


class Writer:
    def __init__(self, root: str):
        self.root, self.files = root, []

    def path(self, rel: str) -> str:
        p = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        self.files.append(rel)
        return p

    def csv(self, rel, header, rows):
        with open(self.path(rel), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)

    def jsonl(self, rel, recs):
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))

    def json(self, rel, recs):
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(recs, ensure_ascii=False, indent=1) + "\n")


def landed(domain, system, table, day, filename, hour=None):
    part = f"y_{day:%Y}/m_{day:%m}/d_{day:%d}" + (f"/h_{hour:02d}" if hour is not None else "")
    return f"landing/{domain}/{system}/{table}/{part}/{filename}"


def seed_file(table, filename):
    return f"landing/reference/internal/{table}/{filename}"


def write_by_day(W, rows, day_of, write_one):
    groups = defaultdict(list)
    for r in rows:
        groups[day_of(r)].append(r)
    for d in sorted(groups):
        write_one(d, groups[d])


#: The date dimension's columns, as gold_dim_date's model names them. Its rows come from the
#: contract's calendar generator (external_logic); the seed only gives the load a header.
DIM_DATE_COLUMNS = ("date_key full_date year month day day_of_week day_of_year day_name day_abbrev month_name "
                    "month_abbrev quarter year_quarter year_month iso_year iso_week iso_weekday is_weekend "
                    "is_business_day is_holiday holiday_name is_month_start is_month_end is_quarter_start "
                    "is_quarter_end is_year_start is_year_end fiscal_year fiscal_quarter fiscal_month "
                    "fiscal_year_quarter").split()


def generate(scale: str, out: str, seed: int, end: date) -> dict:
    cfg = SCALES[scale]
    rng = random.Random(f"{seed}-{end.isoformat()}")
    start = end - timedelta(days=DAYS - 1)
    days = [start + timedelta(days=i) for i in range(DAYS)]
    W = Writer(out)
    planted: dict = {}

    def person():
        return f"{rng.choice(FIRST)} {rng.choice(LAST)}"

    def email(name, n):
        return f"{name.lower().replace(' ', '.')}.{n}@example.test"

    def phone():
        return f"+44 7700 900{rng.randint(0, 999):03d}"

    def address(city):
        return f"{rng.randint(1, 180)} {rng.choice(['Mill', 'Station', 'Orchard', 'Harbour', 'Canal', 'Chapel'])} " \
               f"{rng.choice(['Road', 'Street', 'Lane', 'Way'])}, {city[1]}"

    # ------------------------------------------------------------------ reference seeds
    W.csv(seed_file("city_master", "city_master.csv"),
          ["city_code", "city_name", "country_code", "region", "county", "centre_lat", "centre_lng", "population", "timezone",
           "default_currency", "geofence_wkt", "launched_at", "sunset_at"],
          [[c[0], c[1], "GB", c[2], c[3], c[4], c[5], c[6], "Europe/London", "GBP",
            f"POLYGON(({c[5] - .2:.4f} {c[4] - .1:.4f}, {c[5] + .2:.4f} {c[4] - .1:.4f}, {c[5] + .2:.4f} {c[4] + .1:.4f}, "
            f"{c[5] - .2:.4f} {c[4] + .1:.4f}, {c[5] - .2:.4f} {c[4] - .1:.4f}))", c[7] + "T00:00:00", ""] for c in CITIES])
    zones = {}
    zone_rows = []
    for c in CITIES:
        zones[c[0]] = []
        for i, a in enumerate(AREAS, 1):
            code = f"{c[0]}-Z{i:02d}"
            lat, lng = c[4] + rng.uniform(-.05, .05), c[5] + rng.uniform(-.07, .07)
            zones[c[0]].append((code, lat, lng))
            zone_rows.append([code, f"{c[1]} {a}", c[0], "GB", round(lat, 5), round(lng, 5), round(rng.uniform(.2, 1), 2)])
    W.csv(seed_file("zones", "zones.csv"), ["zone_code", "zone_name", "city_code", "country_code", "centre_lat", "centre_lng",
                                             "demand_weight"], zone_rows)
    W.csv(seed_file("dim_cancellation_reason_seed", "dim_cancellation_reason_seed.csv"),
          ["reason_code", "reason_label", "actor", "charge_cancellation_fee", "counts_against_driver_rating", "severity"],
          [[r[0], r[1], r[2], str(r[3]).lower(), str(r[4]).lower(), r[5]] for r in CANCEL_REASONS])
    W.csv(seed_file("dim_country_seed", "dim_country_seed.csv"),
          ["country_alpha3", "country_alpha2", "country_name", "country_numeric", "region", "sub_region"],
          [["GBR", "GB", "United Kingdom", 826, "Europe", "Northern Europe"], ["IRL", "IE", "Ireland", 372, "Europe", "Northern Europe"],
           ["FRA", "FR", "France", 250, "Europe", "Western Europe"], ["USA", "US", "United States of America", 840, "Americas", "Northern America"]])
    W.csv(seed_file("dim_currency_seed", "dim_currency_seed.csv"),
          ["currency_code", "currency_numeric", "currency_name", "symbol", "minor_units"],
          [["GBP", 826, "Pound sterling", "£", 2], ["EUR", 978, "Euro", "€", 2], ["USD", 840, "US dollar", "$", 2]])
    W.csv(seed_file("dim_payment_method_seed", "dim_payment_method_seed.csv"),
          ["payment_method_code", "payment_method_name", "rail", "requires_strong_auth", "settles_instantly"],
          [[p[0], p[1], p[2], str(p[3]).lower(), str(p[4]).lower()] for p in PAYMENT_METHODS])
    W.csv(seed_file("dim_surge_tier_seed", "dim_surge_tier_seed.csv"),
          ["surge_tier_code", "multiplier_min", "multiplier_max", "display_label", "notify_rider"],
          [["none", 1.0, 1.19, "Normal fares", "false"], ["low", 1.2, 1.49, "Busy", "true"], ["medium", 1.5, 1.99, "Very busy", "true"],
           ["high", 2.0, 10.0, "Fares are higher", "true"]])
    W.csv(seed_file("dim_vehicle_type_seed", "dim_vehicle_type_seed.csv"),
          ["vehicle_type_code", "vehicle_type_name", "passenger_capacity", "product_tier", "requires_inspection"],
          [[v[0], v[1], v[2], v[3], str(v[4]).lower()] for v in VEHICLES])
    with open(W.path(seed_file("dim_date_seed", "dim_date_seed.csv")), "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerow(DIM_DATE_COLUMNS)
    fx = []
    eur, usd = 1.17, 1.26
    for d in days:
        eur += rng.uniform(-.006, .006)
        usd += rng.uniform(-.008, .008)
        fx += [[d.isoformat(), "GBP", "EUR", f"{eur:.6f}", "lakeride_treasury"], [d.isoformat(), "GBP", "USD", f"{usd:.6f}", "lakeride_treasury"]]
    W.csv(seed_file("fx_rates_daily", "fx_rates_daily.csv"), ["rate_date", "base_currency", "quote_currency", "rate", "source_feed"], fx)

    # ------------------------------------------------------------------ people
    profiles_day = start
    profile_stamp = at(start - timedelta(days=45), 9 * 60)
    riders = []
    for i in range(1, cfg["riders"] + 1):
        name, city = person(), rng.choices(CITIES, CITY_WEIGHT)[0]
        riders.append(dict(id=f"RID-{i:04d}", name=name, email=email(name, i), phone=phone(), city=city,
                           dob=date(rng.randint(1960, 2005), rng.randint(1, 12), rng.randint(1, 28)), addr=address(city),
                           signup=start - timedelta(days=rng.randint(60, 900)),
                           pm=rng.choices(PAYMENT_METHODS, PM_WEIGHT)[0][0]))
    drivers = []
    for i in range(1, cfg["drivers"] + 1):
        name, city = person(), rng.choices(CITIES, CITY_WEIGHT)[0]
        drivers.append(dict(id=f"DRI-{i:04d}", name=name, email=email(name, 5000 + i), phone=phone(), city=city,
                            dob=date(rng.randint(1965, 2001), rng.randint(1, 12), rng.randint(1, 28)), addr=address(city),
                            licence=f"{rng.choice(LAST)[:3].upper()}{rng.randint(100000, 999999)}{rng.choice('ABCDEFGHJK')}",
                            plate=f"{rng.choice(['LK', 'MA', 'BX', 'YD', 'SV', 'WA'])}{rng.randint(19, 25)} {''.join(rng.choice('ABCDEFGHJKLMNPRSTUVWXYZ') for _ in range(3))}",
                            vehicle=rng.choices(VEHICLES, [30, 40, 15, 10, 5])[0][0], bank=f"{rng.randint(0, 9999):04d}",
                            signup=start - timedelta(days=rng.randint(60, 1200)), rating=round(rng.uniform(4.3, 5.0), 2)))
    by_city_drivers = defaultdict(list)
    for dr in drivers:
        by_city_drivers[dr["city"][0]].append(dr)
    W.csv(landed("marketplace", "lakeride", "rider_profiles", profiles_day, "rider_profiles.csv", 6),
          ["rider_id", "name", "email", "phone", "date_of_birth", "home_address", "city_code", "country_code", "signup_date",
           "status", "preferred_payment_method", "updated_at"],
          [[r["id"], r["name"], r["email"], r["phone"], r["dob"].isoformat(), r["addr"], r["city"][0], "GB", r["signup"].isoformat(),
            "active", r["pm"], iso(profile_stamp)] for r in riders])
    W.csv(landed("marketplace", "lakeride", "driver_profiles", profiles_day, "driver_profiles.csv", 6),
          ["driver_id", "name", "email", "phone", "date_of_birth", "home_address", "licence_number", "licence_plate", "vehicle_type",
           "bank_account_last_four", "city_code", "country_code", "signup_date", "status", "rating", "updated_at"],
          [[d["id"], d["name"], d["email"], d["phone"], d["dob"].isoformat(), d["addr"], d["licence"], d["plate"], d["vehicle"], d["bank"],
            d["city"][0], "GB", d["signup"].isoformat(), "active", d["rating"], iso(profile_stamp)] for d in drivers])

    # ------------------------------------------------------------------ trips
    requests, completed, cancels, telemetry, events, charges = [], [], [], [], [], []
    rn = tn = cn = 0
    for d in days:
        n = int(cfg["trips"] * (1.25 if d.weekday() >= 4 else 1.0) * rng.uniform(.9, 1.1))
        for _ in range(n):
            rider = rng.choice(riders)
            city = rider["city"]
            pz, dz = rng.choice(zones[city[0]]), rng.choice(zones[city[0]])
            minute = int(min(1439, max(0, rng.gauss(17 * 60, 260))))
            req_at = at(d, minute)
            ttype = "eats_delivery" if rng.random() < .22 else "ride"
            dist = round(rng.uniform(1.2, 18.0), 2)
            surge = 1.0 if rng.random() < .75 else round(rng.uniform(1.2, 2.4), 2)
            fare = round((2.5 + dist * 1.35) * surge, 2)
            rn += 1
            req = dict(request_id=f"REQ-{rn:05d}", rider_id=rider["id"], trip_type=ttype, pickup_lat=round(pz[1] + rng.uniform(-.01, .01), 5),
                       pickup_lng=round(pz[2] + rng.uniform(-.01, .01), 5), dropoff_lat=round(dz[1] + rng.uniform(-.01, .01), 5),
                       dropoff_lng=round(dz[2] + rng.uniform(-.01, .01), 5), city_code=city[0], country_code="GB",
                       pickup_zone_code=pz[0], dropoff_zone_code=dz[0], requested_at=req_at, estimated_fare=fare,
                       estimated_eta_minutes=rng.randint(2, 14), surge_multiplier=surge)
            requests.append(req)
            roll = rng.random()
            if roll > .97:
                continue  # no driver accepted; the request alone is the record
            pool = by_city_drivers[city[0]] or drivers
            driver = rng.choice(pool)
            tn += 1
            trip_id = f"TRP-{tn:04d}"
            if roll > .88:
                cn += 1
                reason = rng.choice(CANCEL_REASONS)
                cancels.append(dict(cancellation_id=f"CAN-{cn:05d}", trip_id=trip_id, rider_id=rider["id"], driver_id=driver["id"],
                                    cancelled_by=reason[2], cancel_reason_code=reason[0], city_code=city[0], country_code="GB",
                                    requested_at=req_at, cancelled_at=req_at + timedelta(minutes=rng.randint(1, 9)),
                                    cancellation_fee=5.0 if reason[3] else 0.0))
                continue
            pickup = req_at + timedelta(minutes=req["estimated_eta_minutes"] + rng.randint(0, 4))
            dur = max(4, int(dist * rng.uniform(2.2, 3.6)))
            drop = pickup + timedelta(minutes=dur)
            tip = 0.0 if rng.random() < .7 else round(rng.choice([1, 2, 3, 5]), 2)
            pm = rider["pm"]
            t = dict(trip_id=trip_id, rider_id=rider["id"], driver_id=driver["id"], trip_type=ttype, pickup_lat=req["pickup_lat"],
                     pickup_lng=req["pickup_lng"], dropoff_lat=req["dropoff_lat"], dropoff_lng=req["dropoff_lng"], city_code=city[0],
                     country_code="GB", pickup_zone_code=pz[0], dropoff_zone_code=dz[0], requested_at=req_at, pickup_at=pickup,
                     dropoff_at=drop, distance_km=dist, duration_minutes=dur, fare_amount=fare, surge_multiplier=surge, tip_amount=tip,
                     payment_method=pm, rider_rating=float(rng.choice([4, 5, 5, 5])), driver_rating=float(rng.choice([4, 5, 5])),
                     notes="", day=d)
            completed.append(t)
            for k, (lat, lng, ts) in enumerate([(t["pickup_lat"], t["pickup_lng"], pickup),
                                                 ((t["pickup_lat"] + t["dropoff_lat"]) / 2, (t["pickup_lng"] + t["dropoff_lng"]) / 2,
                                                  pickup + timedelta(minutes=dur // 2)), (t["dropoff_lat"], t["dropoff_lng"], drop)]):
                telemetry.append(dict(telemetry_id=f"TEL-{tn:05d}-{k}", driver_id=driver["id"], gps_lat=round(lat, 5), gps_lng=round(lng, 5),
                                      speed_kmh=round(0.0 if k != 1 else rng.uniform(12, 55), 1), heading=str(rng.randint(0, 359)),
                                      accuracy_meters=str(rng.randint(3, 25)), trip_id=trip_id, status="active", city_code=city[0],
                                      timestamp=iso(ts)))
            charges.append(dict(charge_id=f"ch_{rng.getrandbits(56):014x}", rider_id=rider["id"], trip_id=trip_id,
                                amount=round(fare + tip, 2), currency="GBP", country_code="GB",
                                status="succeeded" if rng.random() < .97 else "failed",
                                payment_method_type=pm, card_last_four=f"{rng.randint(0, 9999):04d}" if "card" in pm else "",
                                billing_email=rider["email"], billing_address=rider["addr"], created_at=drop,
                                metadata_json=json.dumps({"trip_id": trip_id, "city": city[0]})))

    # planted 1: fare charged, but the trip never recorded a drop-off
    p1 = rng.sample(completed, 4)
    for t in p1:
        t["dropoff_lat"] = t["dropoff_lng"] = None
        t["dropoff_at"] = None
        t["dropoff_zone_code"] = ""
    planted["1_fare_without_completed_dropoff"] = dict(
        what="A trip with a fare and a Stripe charge but no drop-off: the app lost the trip end, yet the rider was billed.",
        rows=len(p1), keys={"trip_id": [t["trip_id"] for t in p1]}, contract="silver_lakeride_trip_completed",
        rule="dropoff_lng_not_null", action="quarantine")
    # planted 2: cash trips from a pilot the payment method list does not know
    rest = [t for t in completed if t not in p1]
    p2 = rng.sample(rest, 6)
    for t in p2:
        t["payment_method"] = "cash"
    planted["2_cash_payment_method_unknown"] = dict(
        what="Trips paid in cash during a Glasgow pilot; 'cash' is not an accepted payment method.",
        rows=len(p2), keys={"trip_id": [t["trip_id"] for t in p2]}, contract="silver_lakeride_trip_completed",
        rule="payment_method_accepted_values", action="quarantine")
    # planted 3: rider rating 0, the app's value for a skipped rating
    rest = [t for t in rest if t not in p2]
    p3 = rng.sample(rest, 5)
    for t in p3:
        t["rider_rating"] = 0.0
    planted["3_skipped_rating_sent_as_zero"] = dict(
        what="The Android app sends a skipped rider rating as 0 instead of leaving it empty.",
        rows=len(p3), keys={"trip_id": [t["trip_id"] for t in p3]}, contract="silver_lakeride_trip_completed",
        rule="rider_rating_range_min", action="quarantine")
    # planted 4: GPS glitches
    moving = [x for x in telemetry if x["speed_kmh"] > 0]
    p4 = rng.sample(moving, 5)
    for x in p4:
        x["speed_kmh"] = round(rng.uniform(380, 640), 1)
    planted["4_gps_speed_glitch"] = dict(
        what="Telemetry pings with impossible speeds (380 to 640 km/h) from a GPS jump.",
        rows=len(p4), keys={"telemetry_id": [x["telemetry_id"] for x in p4]}, contract="silver_lakeride_driver_telemetry",
        rule="speed_kmh_range_max", action="quarantine")

    write_by_day(W, requests, lambda r: r["requested_at"].date(), lambda d, rs: W.csv(
        landed("marketplace", "lakeride", "trip_requests", d, f"trip_requests_{d}.csv", 23), list(REQUEST_COLS),
        [[iso(r[c]) if c == "requested_at" else r[c] for c in REQUEST_COLS] for r in rs]))
    write_by_day(W, completed, lambda t: t["day"], lambda d, ts: W.csv(
        landed("marketplace", "lakeride", "trip_completed", d, f"trip_completed_{d}.csv", 23), list(TRIP_COLS),
        [["" if t[c] is None else iso(t[c]) if isinstance(t[c], datetime) else t[c] for c in TRIP_COLS] for t in ts]))
    write_by_day(W, cancels, lambda c: c["requested_at"].date(), lambda d, cs: W.csv(
        landed("marketplace", "lakeride", "trip_cancellations", d, f"trip_cancellations_{d}.csv", 23), list(CANCEL_COLS),
        [[iso(c[k]) if isinstance(c[k], datetime) else money(c[k]) if k == "cancellation_fee" else c[k] for k in CANCEL_COLS] for c in cs]))
    write_by_day(W, telemetry, lambda x: x["timestamp"][:10], lambda d, xs: W.jsonl(
        landed("marketplace", "lakeride", "driver_telemetry", date.fromisoformat(d), f"telemetry_{d}.jsonl", 23), xs))

    # rider app events; planted 9: the feed stops two days before the end
    feed_stop = end - timedelta(days=1)
    en = 0
    platforms = {}
    for t in completed:
        plat = platforms.setdefault(t["rider_id"], rng.choice(["ios", "android"]))
        for name, screen, off in [("app_open", "home", -3), ("ride_requested", "request", 0), ("trip_rated", "rating", 1)]:
            ts = t["requested_at"] + timedelta(minutes=off) if off <= 0 else (t["dropoff_at"] or t["pickup_at"]) + timedelta(minutes=2)
            if ts.date() >= feed_stop:
                continue
            en += 1
            events.append(dict(event_id=f"EVT-{en:06d}", rider_id=t["rider_id"], device_id=f"dev-{t['rider_id'][4:]}-{plat}",
                               ip_address=f"192.0.2.{rng.randint(1, 254)}", event_name=name, screen_name=screen,
                               event_timestamp=iso(ts), app_version=rng.choice(["5.12.0", "5.12.1", "5.13.0"]), platform=plat,
                               city_code=t["city_code"], event_properties_json=json.dumps({"trip_id": t["trip_id"]})))
    write_by_day(W, events, lambda e: e["event_timestamp"][:10], lambda d, es: W.jsonl(
        landed("marketplace", "lakeride", "rider_app_events", date.fromisoformat(d), f"rider_app_events_{d}.jsonl", 23), es))
    planted["9_rider_app_events_feed_stopped"] = dict(
        what=f"The rider app event feed stopped landing files from {feed_stop}: the last {(end - feed_stop).days + 1} days have no events.",
        rows=0, keys={"missing_days": [(feed_stop + timedelta(days=i)).isoformat() for i in range((end - feed_stop).days + 1)]},
        contract="bronze_lakeride_rider_app_events", rule="marketplace freshness service level (event_timestamp, 60 minutes)",
        action="service level breach")

    # ------------------------------------------------------------------ Stripe
    # planted 5: manual charges with no trip
    p5 = []
    for i in range(3):
        r = rng.choice(riders)
        c = dict(charge_id=f"ch_{rng.getrandbits(56):014x}", rider_id=r["id"], trip_id="", amount=round(rng.uniform(8, 30), 2),
                 currency="GBP", country_code="GB", status="succeeded", payment_method_type=r["pm"], card_last_four="",
                 billing_email=r["email"], billing_address=r["addr"], created_at=at(rng.choice(days), rng.randint(600, 1000)),
                 metadata_json=json.dumps({"source": "support_console"}))
        charges.append(c)
        p5.append(c)
    planted["5_charge_with_no_trip"] = dict(
        what="Charges taken from the support console with no trip attached.", rows=len(p5),
        keys={"charge_id": [c["charge_id"] for c in p5]}, contract="silver_stripe_charges", rule="trip_id_not_null", action="quarantine")
    # planted 6: charges for a rider LakeRide does not know
    p6 = []
    for i in range(2):
        t = rng.choice(completed)
        c = dict(charges[0], charge_id=f"ch_{rng.getrandbits(56):014x}", rider_id=f"RID-9{i + 1:03d}", trip_id=t["trip_id"],
                 amount=round(rng.uniform(9, 26), 2), created_at=t["requested_at"] + timedelta(minutes=40),
                 billing_email=f"unknown.rider.{i + 1}@example.test", metadata_json=json.dumps({"source": "legacy_checkout"}))
        charges.append(c)
        p6.append(c)
    planted["6_charge_for_unknown_rider"] = dict(
        what="Charges whose rider id matches no LakeRide rider profile (a legacy checkout).", rows=len(p6),
        keys={"charge_id": [c["charge_id"] for c in p6]}, contract="gold_fact_charges",
        rule="rider_sk_unknown_member_rows (warning)", action="flag")
    charge_cols = ["charge_id", "rider_id", "trip_id", "amount", "currency", "country_code", "status", "payment_method_type",
                   "card_last_four", "billing_email", "billing_address", "created_at", "metadata_json"]
    write_by_day(W, charges, lambda c: c["created_at"].date(), lambda d, cs: W.csv(
        landed("payments", "stripe", "charges", d, f"charges_{d}.csv"), charge_cols,
        [[iso(c[k]) if k == "created_at" else money(c[k]) if k == "amount" else c[k] for k in charge_cols] for c in cs]))

    refunds = []
    ok_charges = [c for c in charges if c["status"] == "succeeded" and c["trip_id"]]
    for i, c in enumerate(rng.sample(ok_charges, max(4, len(ok_charges) // 33)), 1):
        refunds.append(dict(refund_id=f"re_{rng.getrandbits(56):014x}", charge_id=c["charge_id"], rider_id=c["rider_id"],
                            amount=round(c["amount"] * rng.choice([.25, .5, 1.0]), 2), currency="GBP", country_code="GB",
                            status="succeeded", reason="requested_by_customer",
                            refund_reason=rng.choice(["Driver took a longer route", "Charged twice", "Trip cancelled late", "Order arrived cold"]),
                            created_at=c["created_at"] + timedelta(hours=rng.randint(2, 40))))
    p7 = rng.sample(refunds, 4)
    for r in p7:
        r["currency"] = "gbp"
    planted["7_refund_currency_lowercase"] = dict(
        what="Refunds issued through the Stripe API carry 'gbp' in lower case, which the accepted currency list rejects.",
        rows=len(p7), keys={"refund_id": [r["refund_id"] for r in p7]}, contract="silver_stripe_refunds",
        rule="currency_accepted_values", action="quarantine")
    refund_cols = ["refund_id", "charge_id", "rider_id", "amount", "currency", "country_code", "status", "reason", "refund_reason", "created_at"]
    write_by_day(W, [r for r in refunds if r["created_at"].date() <= end], lambda r: r["created_at"].date(), lambda d, rs: W.csv(
        landed("payments", "stripe", "refunds", d, f"refunds_{d}.csv"), refund_cols,
        [[iso(r[k]) if k == "created_at" else money(r[k]) if k == "amount" else r[k] for k in refund_cols] for r in rs]))

    # weekly payouts on Mondays, for the week before
    payouts = []
    earned = defaultdict(float)
    for t in completed:
        earned[(t["driver_id"], t["day"] - timedelta(days=t["day"].weekday()))] += t["fare_amount"] * .75 + t["tip_amount"]
    for (drv, week), amt in sorted(earned.items()):
        pay_day = week + timedelta(days=7)
        if pay_day > end:
            continue
        dr = next(x for x in drivers if x["id"] == drv)
        arrival = pay_day + timedelta(days=2)
        payouts.append(dict(payout_id=f"po_{rng.getrandbits(56):014x}", driver_id=drv, amount=round(amt, 2), currency="GBP",
                            country_code="GB", status="paid" if arrival <= end else "in_transit", payout_email=dr["email"],
                            bank_account_last_four=dr["bank"], arrival_date=arrival.isoformat() if arrival <= end else "",
                            created_at=at(pay_day, 7 * 60)))
    paid = [p for p in payouts if p["status"] == "paid"]
    p8 = rng.sample(paid, min(3, len(paid)))
    for p in p8:
        p["arrival_date"] = ""
    planted["8_paid_payout_without_arrival"] = dict(
        what="Payouts marked paid with no arrival date: the bank never confirmed the money arrived.", rows=len(p8),
        keys={"payout_id": [p["payout_id"] for p in p8]}, contract="silver_stripe_payouts", rule="paid_payout_has_arrival_date",
        action="quarantine")
    payout_cols = ["payout_id", "driver_id", "amount", "currency", "country_code", "status", "payout_email", "bank_account_last_four",
                   "arrival_date", "created_at"]
    write_by_day(W, payouts, lambda p: p["created_at"].date(), lambda d, ps: W.csv(
        landed("payments", "stripe", "payouts", d, f"payouts_{d}.csv"), payout_cols,
        [[iso(p[k]) if k == "created_at" else money(p[k]) if k == "amount" else p[k] for k in payout_cols] for p in ps]))

    # ------------------------------------------------------------------ operations
    checks = []
    for i, dr in enumerate(drivers, 1):
        created = at(days[i % DAYS], 8 * 60 + i % 300)
        status = "pending" if i % 17 == 0 else "complete"
        checks.append([f"rpt_{i:05d}", dr["id"], dr["name"], dr["dob"].isoformat(), f"{rng.randint(0, 9999):04d}", dr["licence"],
                       dr["addr"], status, "" if status == "pending" else ("consider" if i % 23 == 0 else "clear"),
                       "" if status == "pending" else iso(created + timedelta(hours=30)), iso(created),
                       "" if status == "pending" else ("engaged" if i % 23 == 0 else "")])
    write_by_day(W, checks, lambda r: r[10][:10], lambda d, rs: W.csv(
        landed("operations", "checkr", "background_checks", date.fromisoformat(d), f"background_checks_{d}.csv"),
        ["report_id", "driver_id", "full_name", "date_of_birth", "ssn_last_four", "licence_number", "address", "status", "result",
         "completed_at", "created_at", "adjudication"], rs))

    doc_drivers = drivers[:10]
    for i, dr in enumerate(doc_drivers):
        d = days[i % DAYS]
        expiry = d + timedelta(days=rng.randint(200, 2400))
        write_text_pdf(W.path(landed("operations", "checkr", "driver_licences", d, f"licence_{dr['id']}.pdf")),
                       ["Checkr Motor Vehicle Report", f"Name: {dr['name']}",
                        f"Licence No: {dr['licence'][:2]}-{rng.randint(10000000, 99999999)}", f"DOB: {dr['dob'].isoformat()}",
                        f"EXP: {expiry.isoformat()}", f"Classes: {rng.choice(['B', 'B, BE', 'B, D1'])}"])
    for i, dr in enumerate(drivers[10:18]):
        d = days[(i * 2) % DAYS]
        expiry = d + timedelta(days=rng.randint(200, 2400))
        write_image(W.path(landed("operations", "onboarding", "driving_licences", d, f"licence_{dr['id']}.jpg")),
                    ["LAKERIDE DRIVER LICENCE", dr["licence"], dr["id"], dr["name"], dr["dob"].strftime("%d/%m/%Y"),
                     expiry.strftime("%d/%m/%Y"), "B", dr["city"][0]])
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    for i, dr in enumerate(drivers[18:26]):
        d = days[(i * 2 + 1) % DAYS]
        cs = d - timedelta(days=rng.randint(10, 200))
        ce = cs.replace(year=cs.year + 1) - timedelta(days=1)
        write_text_pdf(W.path(landed("operations", "onboarding", "insurance_certificates", d, f"certificate_{dr['id']}.pdf")),
                       ["Larkfield Mutual Insurance", "Certificate of Motor Insurance", f"Policy number FMC-{rng.randint(10000000, 99999999)}",
                        "Policyholder", dr["name"], f"Driver {dr['id']}", f"Registration {dr['plate']}",
                        f"Cover from {cs.day} {months[cs.month - 1]} {cs.year}", f"Cover to {ce.day} {months[ce.month - 1]} {ce.year}",
                        "Hire and reward including ride hailing"])
    incident_trips = [t for t in completed if int(t["trip_id"][4:]) < 10000 and t["dropoff_at"]]
    for i, t in enumerate(rng.sample(incident_trips, min(8, len(incident_trips)))):
        d = t["day"]
        kind = INCIDENT_TYPES[i % len(INCIDENT_TYPES)]
        write_docx(W.path(landed("operations", "trust_safety", "incident_reports", d, f"incident_{d:%Y%m%d}_{i + 1:03d}.docx")),
                   ["LakeRide trust and safety incident report", f"Incident ID INC-{d:%Y%m%d}-{i + 1:03d}", f"Trip ID {t['trip_id']}",
                    f"Driver ID {t['driver_id']}", f"Date and time {t['pickup_at']:%d/%m/%Y %H:%M}",
                    f"Location {t['city_code']} {rng.choice(AREAS)} {rng.choice(['road', 'street', 'junction'])}",
                    f"Type {kind}", f"Estimated cost {rng.uniform(0, 650):.2f}", f"Reported by {person()}", "What happened",
                    rng.choice(["The rider left a bag on the back seat and asked for it to be returned.",
                                "A car pulled out and clipped the rear bumper at low speed.",
                                "The road was closed and the trip had to be rerouted.",
                                "The rider reported the driver was rude at pickup."])])
    for i, dr in enumerate(drivers[26:36]):
        d = days[(i * 3) % DAYS]
        total = round(rng.choice([8, 12, 18, 25]) + rng.choice([0, .5, .99]), 2)
        write_image(W.path(landed("payments", "driver_expenses", "receipts", d, f"receipt_{dr['id']}_{d:%Y%m%d}.jpg")),
                    ["Receipt", rng.choice(MERCHANTS), f"{dr['city'][0]} {rng.choice(AREAS)}", f"Date: {d:%d/%m/%Y} {rng.randint(7, 20):02d}:{rng.randint(0, 59):02d}",
                     f"Receipt: {rng.choice('ABCDEF')}{rng.randint(100000, 999999)}", rng.choice(WASH_SERVICES),
                     f"TOTAL GBP {total:.2f}", f"VAT incl. GBP {total / 6:.2f}", f"Card ending {dr['bank']}", f"Driver ID: {dr['id']}"])

    sms = []
    for i, t in enumerate(completed):
        if i % 4:
            continue
        r = next(x for x in riders if x["id"] == t["rider_id"])
        status = rng.choices(["delivered", "sent", "failed", "undelivered"], [90, 5, 3, 2])[0]
        sent = t["pickup_at"] - timedelta(minutes=2)
        sms.append([f"SM{rng.getrandbits(64):016x}", r["phone"], "+44 7700 900000", "Your LakeRide driver is arriving now.", status,
                    "outbound-api", "1", "0.04", "GBP", iso(sent), iso(sent + timedelta(seconds=5)) if status == "delivered" else "",
                    "30003" if status in ("failed", "undelivered") else ""])
    write_by_day(W, sms, lambda r: r[9][:10], lambda d, rs: W.csv(
        landed("operations", "twilio", "sms_logs", date.fromisoformat(d), f"sms_logs_{d}.csv", 23),
        ["message_sid", "recipient_phone", "sender_phone", "message_body", "status", "direction", "num_segments", "price", "price_unit",
         "sent_at", "delivered_at", "error_code"], rs))

    tickets = []
    charge_by_trip = {c["trip_id"]: c for c in charges if c["trip_id"]}
    subjects = ["Charged twice for my trip", "Driver was late", "App crashed at checkout", "Refund for cancelled trip",
                "Overcharged on surge", "Lost item in the car"]
    for i, t in enumerate(rng.sample([t for t in completed if t["trip_id"] in charge_by_trip], len(completed) // 50), 1):
        r = next(x for x in riders if x["id"] == t["rider_id"])
        created = (t["dropoff_at"] or t["pickup_at"]) + timedelta(hours=rng.randint(1, 20))
        status = rng.choice(["new", "open", "pending", "solved", "solved", "closed"])
        solved = created + timedelta(hours=rng.randint(2, 48)) if status in ("solved", "closed") else None
        tickets.append([f"ZD-{i:05d}", rng.choice(["in_app", "help_centre", "email"]), r["id"], t["trip_id"], t["driver_id"],
                        charge_by_trip[t["trip_id"]]["charge_id"], r["email"], r["name"], r["phone"], rng.choice(subjects),
                        "Please look into this trip, thank you.", status, rng.choice(["low", "medium", "high"]),
                        rng.choice(["mobile_app", "online", "social"]), f"agent.{rng.randint(1, 6)}@example.test",
                        json.dumps(["rider", t["trip_type"]]), iso(created), iso(solved or created), iso(solved),
                        rng.choice(["good", "bad", "offered", ""]) if solved else ""])
    write_by_day(W, [x for x in tickets if x[16][:10] <= end.isoformat()], lambda r: r[16][:10], lambda d, rs: W.csv(
        landed("operations", "zendesk", "support_tickets", date.fromisoformat(d), f"support_tickets_{d}.csv", 23),
        ["ticket_id", "entry_point", "rider_id", "trip_id", "driver_id", "charge_id", "requester_email", "requester_name",
         "requester_phone", "subject", "ticket_description", "status", "priority", "channel", "assignee", "tags_json", "created_at",
         "updated_at", "solved_at", "satisfaction_rating"], rs))

    # ------------------------------------------------------------------ marketing
    camps = [("gad-101", "Spring riders UK"), ("gad-102", "Eats launch Bristol"), ("gad-103", "Airport rides")]
    gads, metas = [], []
    for d in days:
        for cid, cname in camps:
            for g in (1, 2):
                imp = rng.randint(4000, 30000)
                clk = int(imp * rng.uniform(.01, .05))
                conv = int(clk * rng.uniform(.03, .12))
                gads.append([cid, cname, f"{cid}-ag{g}", f"{cname} group {g}", d.isoformat(), imp, clk, money(clk * rng.uniform(.4, 1.1)),
                             conv, "GBP", money(conv * rng.uniform(9, 20))])
                imp = rng.randint(6000, 40000)
                clk = int(imp * rng.uniform(.008, .03))
                conv = int(clk * rng.uniform(.02, .1))
                metas.append([cid.replace("gad", "meta"), cname, f"{cid.replace('gad', 'meta')}-as{g}", f"{cname} set {g}", d.isoformat(),
                              imp, clk, money(clk * rng.uniform(.3, .9)), conv, "GBP", json.dumps([{"action_type": "app_install", "value": conv}])])
    write_by_day(W, gads, lambda r: r[4], lambda d, rs: W.csv(
        landed("marketing", "google_ads", "campaigns", date.fromisoformat(d), f"campaigns_{d}.csv", 6),
        ["campaign_id", "campaign_name", "ad_group_id", "ad_group_name", "date", "impressions", "clicks", "cost", "conversions", "currency",
         "conversion_value"], rs))
    write_by_day(W, metas, lambda r: r[4], lambda d, rs: W.csv(
        landed("marketing", "meta_ads", "campaigns", date.fromisoformat(d), f"campaigns_{d}.csv", 6),
        ["campaign_id", "campaign_name", "adset_id", "adset_name", "date", "impressions", "clicks", "spend", "conversions", "currency",
         "actions_json"], rs))
    sessions, ga_events = [], []
    sn = 0
    for d in days:
        for _ in range(cfg["sessions"]):
            sn += 1
            r = rng.choice(riders) if rng.random() < .6 else None
            dev = rng.choice(["mobile", "mobile", "desktop", "tablet"])
            os_ = rng.choice(["iOS", "Android"]) if dev != "desktop" else rng.choice(["Windows", "macOS"])
            st = at(d, rng.randint(0, 1439))
            pseudo = f"ga.{rng.getrandbits(40):010x}"
            sessions.append([f"S{sn:06d}", pseudo, r["id"] if r else "", f"198.51.100.{rng.randint(1, 254)}", iso(st), rng.randint(5, 900),
                             rng.randint(1, 12), rng.choice(["direct", "organic", "paid", "social", "referral", "email"]),
                             rng.choice(["organic", "cpc", "social", "email"]), rng.choice(["", "spring_riders", "eats_launch"]), dev,
                             "United Kingdom", rng.choice(["/", "/ride", "/eats", "/drive"])])
            for k in range(2):
                ga_events.append([rng.choice(["page_view", "sign_up_start", "app_download_click"]), iso(st + timedelta(seconds=k * 7)),
                                  d.strftime("%Y%m%d"), pseudo, r["id"] if r else "", f"web-{sn}", f"198.51.100.{rng.randint(1, 254)}", dev,
                                  os_, "United Kingdom", rng.choice([c[1] for c in CITIES]), "web-3.4.0",
                                  json.dumps({"page": "/"})])
    write_by_day(W, sessions, lambda r: r[4][:10], lambda d, rs: W.csv(
        landed("marketing", "google_analytics", "sessions", date.fromisoformat(d), f"sessions_{d}.csv", 6),
        ["session_id", "user_pseudo_id", "user_id", "ip_address", "session_start", "session_duration_seconds", "page_views",
         "traffic_source", "traffic_medium", "traffic_campaign", "device_category", "geo_country", "landing_page"], rs))
    write_by_day(W, ga_events, lambda r: r[2], lambda d, rs: W.csv(
        landed("marketing", "google_analytics", "app_events", datetime.strptime(d, "%Y%m%d").date(), f"app_events_{d}.csv", 6),
        ["event_name", "event_timestamp", "event_date", "user_pseudo_id", "user_id", "device_id", "ip_address", "device_category",
         "device_os", "geo_country", "geo_city", "app_version", "event_params_json"],
        [[x[0], x[1], f"{x[2][:4]}-{x[2][4:6]}-{x[2][6:]}", *x[3:]] for x in rs]))
    emails = []
    for k, (cid, cname) in enumerate([("em-201", "Weekend ride offer"), ("em-202", "Eats free delivery"), ("em-203", "Refer a friend")]):
        d = days[2 + k * 4]
        for r in rng.sample(riders, min(120, len(riders))):
            sent = at(d, 9 * 60 + rng.randint(0, 30))
            opened = sent + timedelta(hours=rng.randint(1, 30)) if rng.random() < .35 else None
            clicked = opened + timedelta(minutes=2) if opened and rng.random() < .3 else None
            emails.append([cid, r["email"], r["name"], cname, f"{cname}: this week only", iso(sent), iso(opened), iso(clicked),
                           str(rng.random() < .02).lower(), str(rng.random() < .01).lower()])
    write_by_day(W, emails, lambda r: r[5][:10], lambda d, rs: W.csv(
        landed("marketing", "hubspot", "email_campaigns", date.fromisoformat(d), f"email_campaigns_{d}.csv", 10),
        ["campaign_id", "recipient_email", "recipient_name", "campaign_name", "subject_line", "sent_at", "opened_at", "clicked_at",
         "bounced", "unsubscribed"], rs))
    pushes = []
    pn = 0
    for d in days:
        for r in rng.sample(riders, min(40, len(riders))):
            pn += 1
            sent = at(d, 12 * 60 + rng.randint(0, 300))
            pushes.append([f"PN-{pn:06d}", r["id"], f"tok_{rng.getrandbits(48):012x}", rng.choice(["Lunch on us", "Rain means rides"]),
                           iso(sent), iso(sent + timedelta(seconds=3)), iso(sent + timedelta(minutes=9)) if rng.random() < .2 else "",
                           platforms.get(r["id"], "ios")])
    write_by_day(W, pushes, lambda r: r[4][:10], lambda d, rs: W.csv(
        landed("marketing", "hubspot", "push_notifications", date.fromisoformat(d), f"push_notifications_{d}.csv", 12),
        ["notification_id", "rider_id", "device_token", "campaign_name", "sent_at", "delivered_at", "opened_at", "platform"], rs))

    # ------------------------------------------------------------------ Salesforce (business travel accounts)
    def sf_stamp(t):
        return t.strftime("%Y-%m-%dT%H:%M:%S")

    accounts, contacts, opps, cases, sf_contracts = [], [], [], [], []
    for i in range(1, cfg["accounts"] + 1):
        k = (i - 1) % len(SF_INDUSTRIES)
        created = at(days[0], 8 * 60 + i)
        aid = f"001LR{i:013d}"
        city = rng.choices(CITIES, CITY_WEIGHT)[0]
        accounts.append(dict(attributes={"type": "Account", "url": f"/services/data/v60.0/sobjects/Account/{aid}"}, Id=aid,
                             Name=f"{SF_PREFIX[(i - 1) % len(SF_PREFIX)]} {SF_SUFFIX[k]}", Type="Customer - Direct",
                             Industry=SF_INDUSTRIES[k], BillingCity=city[1], BillingCountry="United Kingdom",
                             NumberOfEmployees=rng.randint(20, 4000), AnnualRevenue=float(rng.randint(1, 400) * 100000),
                             OwnerId=f"005LR{rng.randint(1, 5):013d}", LakeRide_Account_Code__c=f"BIZ-{i:04d}", CreatedDate=sf_stamp(created),
                             LastModifiedDate=sf_stamp(created), SystemModstamp=sf_stamp(created), IsDeleted=False, _day=days[0]))
        for j in range(2):
            cid = f"003LR{i * 10 + j:013d}"
            n = person()
            ct = at(days[0], 9 * 60 + i + j)
            contacts.append(dict(attributes={"type": "Contact", "url": f"/services/data/v60.0/sobjects/Contact/{cid}"}, Id=cid, AccountId=aid,
                                 FirstName=n.split()[0], LastName=n.split()[1], Email=email(n, 9000 + i * 10 + j), Title="Travel manager",
                                 Phone=phone(), MailingCity=city[1], CreatedDate=sf_stamp(ct), LastModifiedDate=sf_stamp(ct),
                                 SystemModstamp=sf_stamp(ct), IsDeleted=False, _day=days[0]))
        d = rng.choice(days)
        oid = f"006LR{i:013d}"
        stage = rng.choice(["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won", "Closed Lost"])
        ot = at(d, 11 * 60)
        opps.append(dict(attributes={"type": "Opportunity", "url": f"/services/data/v60.0/sobjects/Opportunity/{oid}"}, Id=oid, AccountId=aid,
                         Name=f"Business rides {accounts[-1]['Name']}", StageName=stage,
                         Probability={"Prospecting": 10, "Qualification": 20, "Proposal": 50, "Negotiation": 75, "Closed Won": 100, "Closed Lost": 0}[stage],
                         Amount=float(rng.randint(5, 120) * 1000), CloseDate=(d + timedelta(days=rng.randint(10, 90))).isoformat(),
                         LeadSource=rng.choice(["Web", "Referral", "Partner", "Event"]), OwnerId=accounts[-1]["OwnerId"], CreatedDate=sf_stamp(ot),
                         LastModifiedDate=sf_stamp(ot), SystemModstamp=sf_stamp(ot), IsDeleted=False, _day=d))
        if i % 2 == 0:
            d2 = rng.choice(days)
            ca = at(d2, 14 * 60)
            st = rng.choice(["New", "Working", "Escalated", "Closed"])
            cases.append(dict(attributes={"type": "Case", "url": f"/services/data/v60.0/sobjects/Case/500LR{i:013d}"}, Id=f"500LR{i:013d}",
                              AccountId=aid, ContactId=contacts[-1]["Id"], CaseNumber=f"{i:08d}", Subject=rng.choice(["Invoice query", "Add travellers", "Monthly report missing"]),
                              Status=st, Priority=rng.choice(["Low", "Medium", "High"]), Origin=rng.choice(["Email", "Phone", "Web"]),
                              CreatedDate=sf_stamp(ca), LastModifiedDate=sf_stamp(ca), SystemModstamp=sf_stamp(ca),
                              ClosedDate=(d2 + timedelta(days=1)).isoformat() if st == "Closed" else None, IsDeleted=False, _day=d2))
        if stage == "Closed Won":
            sd = d + timedelta(days=3)
            sf_contracts.append(dict(attributes={"type": "Contract", "url": f"/services/data/v60.0/sobjects/Contract/800LR{i:013d}"},
                                     Id=f"800LR{i:013d}", AccountId=aid, ContractNumber=f"{i:08d}", Status="Activated", StartDate=sd.isoformat(),
                                     ContractTerm=12, EndDate=(sd + timedelta(days=364)).isoformat(),
                                     LakeRide_Monthly_Commit__c=float(rng.randint(2, 40) * 500), CreatedDate=sf_stamp(at(min(d, end), 15 * 60)),
                                     LastModifiedDate=sf_stamp(at(min(d, end), 15 * 60)), SystemModstamp=sf_stamp(at(min(d, end), 15 * 60)),
                                     IsDeleted=False, _day=d))
    for table, recs in [("accounts", accounts), ("contacts", contacts), ("opportunities", opps), ("cases", cases), ("contracts", sf_contracts)]:
        write_by_day(W, recs, lambda r: r["_day"], lambda d, rs, table=table: W.json(
            landed("business", "salesforce", table, d, f"{table}_{d}.json"), [{k: v for k, v in r.items() if k != "_day"} for r in rs]))

    # ------------------------------------------------------------------ manifest
    manifest = {"blueprint": "LakeRide", "scale": scale, "seed": seed, "window": [start.isoformat(), end.isoformat()], "days": DAYS,
                "planted": planted, "missing_rules": MISSING_RULES,
                "volumes": {"trip_requests": len(requests), "trips_completed": len(completed), "trip_cancellations": len(cancels),
                            "telemetry_pings": len(telemetry), "rider_app_events": len(events), "stripe_charges": len(charges),
                            "stripe_refunds": len(refunds), "stripe_payouts": len(payouts), "support_tickets": len(tickets)},
                "files": len(W.files)}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=1, default=str)
        fh.write("\n")
    return manifest


REQUEST_COLS = ("request_id rider_id trip_type pickup_lat pickup_lng dropoff_lat dropoff_lng city_code country_code pickup_zone_code "
                "dropoff_zone_code requested_at estimated_fare estimated_eta_minutes surge_multiplier").split()
TRIP_COLS = ("trip_id rider_id driver_id trip_type pickup_lat pickup_lng dropoff_lat dropoff_lng city_code country_code pickup_zone_code "
             "dropoff_zone_code requested_at pickup_at dropoff_at distance_km duration_minutes fare_amount surge_multiplier tip_amount "
             "payment_method rider_rating driver_rating notes").split()
CANCEL_COLS = ("cancellation_id trip_id rider_id driver_id cancelled_by cancel_reason_code city_code country_code requested_at "
               "cancelled_at cancellation_fee").split()

#: Problems worth planting that no contract rule catches today; planting them would show nothing.
MISSING_RULES = {
    "expired_driver_documents": "No rule compares a licence expiry_date or an insurance cover_end with today (checkr, onboarding).",
    "personal_data_in_free_text": "No rule scans trip notes or ticket_description for phone numbers, emails or card numbers.",
    "duplicate_trip_events": "Silver deduplicates on trip_id and request_id without counting what it dropped, so a duplicate leaves no trace.",
    "payouts_that_do_not_add_up": "No rule reconciles a driver's payout with the fares of the trips it pays for.",
}


def tree_hash(out: str) -> str:
    h = hashlib.sha256()
    for root, dirs, files in os.walk(out):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(os.path.relpath(p, out).replace("\\", "/").encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scale", choices=list(SCALES), default="demo")
    ap.add_argument("--out", default="data")
    ap.add_argument("--seed", type=int, default=20261217)
    ap.add_argument("--end", default="today", help="last day of data: YYYY-MM-DD or today (the default)")
    a = ap.parse_args()
    end = date.today() if a.end == "today" else date.fromisoformat(a.end)
    os.makedirs(a.out, exist_ok=True)
    m = generate(a.scale, a.out, a.seed, end)
    print(f"wrote {m['files']} files to {a.out} ({a.scale}, {m['window'][0]} to {m['window'][1]}); planted problems: {len(m['planted'])}")


if __name__ == "__main__":
    main()
