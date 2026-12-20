# /// script
# requires-python = ">=3.12"
# dependencies = ["polars>=2.0", "numpy>=2.0"]
# ///
"""The Day 2 lake: about 30 million synthetic rows in partitioned Parquet, written on demand.

    uv run python consortium_lake.py            # full size: 30 million rows (a few minutes, about 90 MB on disk)
    DS405_QUICK=1 uv run python consortium_lake.py   # 1 percent: about 300,000 rows (seconds)

Layout (hive partitions):
    data/lake/raw/encounters/producer=H2/month=2025-01/part-0.parquet
    data/lake/raw/labs/...        18 results per encounter (six tests, three rounds)
    data/lake/raw/pharmacy/...    6 dispensing lines per encounter
    data/lake/landing/encounters/day=2026-01-0N/<producer>.parquet   daily encounter deliveries (Lab 2.2)
    data/lake/cdc/h3_dispensing/   a change stream with its start and end snapshots (Lab 2.3)

Planted: hospital group H1's September 2025 laboratory partition carries creatinine in mg/dL while its unit
column still says umol/L (Lab 2.4). In the January deliveries, H1 sends late December encounters
on 2026-01-03, H3 late November encounters on 2026-01-05, and H2 corrected discharge dates of
December encounters on 2026-01-06 (Lab 2.2). The change stream arrives from three partitions, with
a replayed batch after a consumer restart and a stretch of the log lost during an outage (Lab 2.3).

Fixed seed: the same rows on every run for the same scale.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
LAKE = Path(os.environ.get("DS405_LAKE", HERE / "data" / "lake"))  # another folder: set DS405_LAKE
SEED = 405
PRODUCERS = ["H2", "H3", "H1"]
MONTHS = [f"2025-{m:02d}" for m in range(1, 13)]
WARDS = ["MED", "SURG", "CARD", "ICU", "OBS"]
DX = ["cardio", "renal", "metabolic", "respiratory", "infection", "surgical", "obstetric", "other"]
TESTS = {  # code: (unit, log-mean, log-sd)
    "CREAT": ("umol/L", np.log(90), 0.45), "GLU": ("mmol/L", np.log(6.4), 0.30), "HB": ("g/L", np.log(128), 0.15),
    "NA": ("mmol/L", np.log(139), 0.03), "K": ("mmol/L", np.log(4.2), 0.10), "WBC": ("10^9/L", np.log(8.0), 0.35)}
ATC = ["C03CA01", "C07AB07", "C09AA05", "A10BA02", "A10AE04", "B01AC06", "C10AA05", "J01CR02", "N02BE01", "H02AB06"]
ENC_PER_PM = 33_334  # encounters per producer and month at full size: 1.2 million in all
LAKE_VERSION = 4  # 2: encounter deliveries and the change stream (2026.1); 4: producer codes H1 to H3; a lake of another version is rewritten


def scale_default() -> float:
    return 0.01 if os.environ.get("DS405_QUICK", "0") == "1" else 1.0


# The producers' seed parts are fixed numbers, so every row stays the one earlier versions of the course wrote.
PRODUCER_SALT = {"H1": 3198673474, "H2": 1042364290, "H3": 4179582141}


def _rng(*parts) -> np.random.Generator:
    return np.random.default_rng([SEED, *[PRODUCER_SALT[p] if p in PRODUCER_SALT else hash_int(p) for p in parts]])


def hash_int(s) -> int:
    import hashlib
    return int(hashlib.sha256(str(s).encode("utf-8")).hexdigest()[:8], 16)


def _partition(table: str, producer: str, month: str) -> Path:
    return LAKE / "raw" / table / f"producer={producer}" / f"month={month}" / "part-0.parquet"


def encounters_for(producer: str, month: str, n: int) -> pl.DataFrame:
    r = _rng("enc", producer, month)
    y, m = map(int, month.split("-"))
    first = dt.date(y, m, 1)
    days = ((dt.date(y + (m == 12), m % 12 + 1, 1)) - first).days
    adm = np.array(first, dtype="datetime64[D]") + r.integers(0, days, n)
    los = (1 + r.gamma(1.8, 2.2, n)).astype(np.int16).clip(1, 60)
    return pl.DataFrame({
        "encounter_id": [f"{producer}-{month[2:4]}{month[5:]}-{i:06d}" for i in range(n)],
        "study_id": r.integers(1, 400_000, n).astype(np.int64),
        "admit_date": adm, "discharge_date": adm + los.astype("timedelta64[D]"),
        "ward": r.choice(WARDS, n, p=[0.45, 0.2, 0.15, 0.08, 0.12]),
        "dx_group": r.choice(DX, n), "los_days": los})


def labs_for(enc: pl.DataFrame, producer: str, month: str) -> pl.DataFrame:
    r = _rng("labs", producer, month)
    n = enc.height
    codes = list(TESTS)
    k = len(codes) * 3
    idx = np.repeat(np.arange(n), k)
    test = np.tile(np.repeat(codes, 3), n)
    seq = np.tile(np.tile([1, 2, 3], len(codes)), n).astype(np.int8)
    mu = np.array([TESTS[c][1] for c in codes]).repeat(3)
    sd = np.array([TESTS[c][2] for c in codes]).repeat(3)
    vals = np.exp(np.tile(mu, n) + np.tile(sd, n) * r.standard_normal(n * k)).astype(np.float32)
    if producer == "H1" and month == "2025-09":  # the planted unit flip: mg/dL under a umol/L label
        vals = np.where(test == "CREAT", vals / 88.42, vals).astype(np.float32)
    adm = enc["admit_date"].to_numpy()[idx]
    los = enc["los_days"].to_numpy()[idx].astype(np.int64)
    offs = np.minimum((seq.astype(np.int64) - 1) * np.maximum(los // 2, 1), los)
    return pl.DataFrame({
        "encounter_id": enc["encounter_id"].gather(idx), "test_code": test, "result_seq": seq,
        "value": np.round(vals, 2), "unit": np.array([TESTS[c][0] for c in codes]).repeat(3)[np.tile(np.arange(k), n)],
        "result_date": adm + offs.astype("timedelta64[D]")})


def pharmacy_for(enc: pl.DataFrame, producer: str, month: str) -> pl.DataFrame:
    r = _rng("rx", producer, month)
    n = enc.height
    idx = np.repeat(np.arange(n), 6)
    return pl.DataFrame({
        "encounter_id": enc["encounter_id"].gather(idx), "atc_code": r.choice(ATC, n * 6),
        "dispensed_date": enc["admit_date"].to_numpy()[idx] + r.integers(0, 3, n * 6).astype("timedelta64[D]"),
        "quantity": r.integers(1, 60, n * 6).astype(np.int16)})


LANDING_DAYS = [f"2026-01-0{d}" for d in range(1, 7)]


def _new_encounters(r: np.random.Generator, producer: str, ids: list[str], first: dt.date, days: int) -> pl.DataFrame:
    n = len(ids)
    adm = np.array(first, dtype="datetime64[D]") + r.integers(0, max(days, 1), n)
    los = (1 + r.gamma(1.8, 2.2, n)).astype(np.int16).clip(1, 60)
    return pl.DataFrame({
        "encounter_id": ids, "study_id": r.integers(1, 400_000, n).astype(np.int64),
        "admit_date": adm, "discharge_date": adm + los.astype("timedelta64[D]"),
        "ward": r.choice(WARDS, n, p=[0.45, 0.2, 0.15, 0.08, 0.12]), "dx_group": r.choice(DX, n),
        "los_days": los, "producer": [producer] * n})


def landing(scale: float):
    """Six days of encounter deliveries for Lab 2.2: on-time rows, late rows for closed months, corrections."""
    base = LAKE / "landing" / "encounters"
    n_day = max(20, int(1_100 * scale))
    for d, day in enumerate(LANDING_DAYS, start=1):
        for p in PRODUCERS:
            r = _rng("landing-enc", p, day)
            ids = [f"{p}-2601-D{d}{i:05d}" for i in range(n_day)]
            parts = [_new_encounters(r, p, ids, dt.date(2026, 1, max(d - 1, 1)), 2)]
            if p == "H1" and d == 3:  # H1's late December encounters
                k = max(10, int(3_300 * scale))
                parts.append(_new_encounters(r, p, [f"H1-2512-L{i:05d}" for i in range(k)], dt.date(2025, 12, 1), 31))
            if p == "H3" and d == 5:  # H3's very late November encounters
                k = max(5, int(700 * scale))
                parts.append(_new_encounters(r, p, [f"H3-2511-L{i:05d}" for i in range(k)], dt.date(2025, 11, 1), 30))
            if p == "H2" and d == 6:  # H2 corrects discharge dates of some December encounters
                dec = encounters_for("H2", "2025-12", max(30, int(ENC_PER_PM * scale)))
                k = max(5, int(170 * scale))
                fix = dec.head(k).with_columns((pl.col("discharge_date") + pl.duration(days=1)).alias("discharge_date"),
                                               (pl.col("los_days") + 1).alias("los_days"), pl.lit("H2").alias("producer"))
                parts.append(fix)
            df = pl.concat(parts).with_columns(pl.col("los_days").cast(pl.Int16))
            out = base / f"day={day}" / f"{p}.parquet"
            out.parent.mkdir(parents=True, exist_ok=True)
            df.write_parquet(out)


def cdc_stream(scale: float):
    """Lab 2.3: one day of H3's dispensing table as a change stream, with its start and end snapshots.

    Events carry a log sequence number (lsn) from the source database's log, an operation
    (c = insert, u = update, d = delete) and the row after the change. They are routed to three
    partitions by line, each with its own dense offset, so the order of one line's events is kept;
    the order across lines is not. Planted: after a restart the consumer receives 200 events of
    partition 1 a second time, late in the day; during an outage a stretch of partition 2 expired
    and was never received."""
    out = LAKE / "cdc" / "h3_dispensing"
    out.mkdir(parents=True, exist_ok=True)
    r = _rng("cdc", "H3", "2026-01-07")
    n0 = max(2_000, int(200_000 * scale))
    n_ev = max(1_500, int(24_000 * scale))
    start_lsn = 1_000_000
    t0 = dt.datetime(2026, 1, 7)
    lines = {i: (f"H3-2601-{r.integers(0, 40_000):06d}", ATC[r.integers(0, len(ATC))], int(r.integers(1, 60))) for i in range(n0)}
    snap0 = pl.DataFrame({"line_id": [f"H3-RX-{i:07d}" for i in lines], "encounter_id": [v[0] for v in lines.values()],
                          "atc_code": [v[1] for v in lines.values()], "quantity": [v[2] for v in lines.values()]})
    live = list(lines)
    live_set = set(live)
    nxt = n0
    ev = []
    secs = np.sort(r.integers(0, 86_400, n_ev))
    for j in range(n_ev):
        u = r.random()
        if u < 0.55 or not live:
            k = nxt; nxt += 1
            lines[k] = (f"H3-2601-{r.integers(0, 40_000):06d}", ATC[r.integers(0, len(ATC))], int(r.integers(1, 60)))
            live.append(k); live_set.add(k); op = "c"
        elif u < 0.93:
            recent = live[-300:]
            k = recent[r.integers(0, len(recent))] if r.random() < 0.5 else live[r.integers(0, len(live))]
            e, a, q = lines[k]
            lines[k] = (e, a if r.random() < 0.7 else ATC[r.integers(0, len(ATC))], int(r.integers(1, 60)))
            op = "u"
        else:
            idx = int(r.integers(max(0, len(live) - 300), len(live))) if r.random() < 0.5 else int(r.integers(0, len(live)))
            k = live[idx]; live[idx] = live[-1]; live.pop(); live_set.discard(k); op = "d"
        e, a, q = lines[k]
        ev.append({"lsn": start_lsn + j + 1, "op": op, "line_id": f"H3-RX-{k:07d}", "partition": (k * 2654435761) % 4294967296 % 3,
                   "encounter_id": None if op == "d" else e, "atc_code": None if op == "d" else a,
                   "quantity": None if op == "d" else q, "commit_ts": t0 + dt.timedelta(seconds=int(secs[j]))})
        if op == "d":
            del lines[k]
    events = (pl.DataFrame(ev).with_columns(pl.col("quantity").cast(pl.Int64), pl.col("partition").cast(pl.Int8))
              .sort("lsn").with_columns((pl.int_range(pl.len()).over("partition")).cast(pl.Int64).alias("offset")))
    end = pl.DataFrame({"line_id": [f"H3-RX-{i:07d}" for i in lines], "encounter_id": [v[0] for v in lines.values()],
                        "atc_code": [v[1] for v in lines.values()], "quantity": [v[2] for v in lines.values()]})
    # what the consumer received: partition 2 lost a stretch of the log during an outage
    lo, hi = start_lsn + int(n_ev * 0.40), start_lsn + int(n_ev * 0.46)
    received = events.filter(~((pl.col("partition") == 2) & pl.col("lsn").is_between(lo, hi, closed="left")))
    # arrival: the consumer polls the three partitions in turn, 50 events at a time
    batches = []
    for p in range(3):
        part = received.filter(pl.col("partition") == p).sort("lsn")
        for b in range(0, part.height, 50):
            batches.append((b // 50, p, part.slice(b, 50)))
    batches.sort(key=lambda t: (t[0], t[1]))
    order = [t[2] for t in batches]
    # a restart replays four early batches of partition 1 (from its last committed offset) late in the day
    replay = pl.concat([t[2] for t in batches if t[1] == 1 and 4 <= t[0] < 8])
    order.insert(int(len(order) * 0.9), replay)
    arrived = pl.concat(order).with_row_index("arrival_seq", offset=1)
    snap0.with_columns(pl.lit(start_lsn).alias("snapshot_lsn")).write_parquet(out / "snapshot_start.parquet")
    arrived.write_parquet(out / "received.parquet")
    end.with_columns(pl.lit(start_lsn + n_ev).alias("snapshot_lsn")).write_parquet(out / "snapshot_end.parquet")


def ensure_lake(scale: float | None = None, force: bool = False) -> Path:
    """Write the lake unless a lake of the same scale is already there. Returns its folder."""
    scale = scale_default() if scale is None else scale
    marker = LAKE / "_lake.json"
    if marker.exists() and not force:
        info = json.loads(marker.read_text(encoding="utf-8"))
        if info.get("scale") == scale and info.get("version") == LAKE_VERSION:
            return LAKE
    if LAKE.exists():
        shutil.rmtree(LAKE)
    n = max(30, int(ENC_PER_PM * scale))
    counts = {"encounters": 0, "labs": 0, "pharmacy": 0}
    for p in PRODUCERS:
        for m in MONTHS:
            enc = encounters_for(p, m, n)
            for table, df in (("encounters", enc), ("labs", labs_for(enc, p, m)), ("pharmacy", pharmacy_for(enc, p, m))):
                path = _partition(table, p, m)
                path.parent.mkdir(parents=True, exist_ok=True)
                df.write_parquet(path, row_group_size=256_000)
                counts[table] += df.height
    landing(scale)
    cdc_stream(scale)
    marker.write_text(json.dumps({"scale": scale, "version": LAKE_VERSION, "rows": counts, "total": sum(counts.values())}, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    return LAKE


def lake_info() -> dict:
    return json.loads((LAKE / "_lake.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    import time
    t0 = time.perf_counter()
    ensure_lake(force="--force" in sys.argv)
    print(lake_info(), f"{time.perf_counter() - t0:.1f} s")
