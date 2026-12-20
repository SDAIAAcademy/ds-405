# /// script
# requires-python = ">=3.12"
# dependencies = ["polars>=2.0", "deltalake>=1.4", "pyarrow>=20.0", "numpy>=2.0", "psutil>=7.0", "pyyaml>=6.0"]
# ///
# %% [markdown]
# # Lab 2.2 · Late data and a backfill
#
# Day 2 · Session 2 (Partitions, late data and backfills) · 25 min.
#
# The consortium's curated encounter table holds all of 2025, partitioned by admission month, and
# grows every morning from the producers' deliveries. Rows for closed months keep arriving: hospital
# group H1's late December encounters, H3's very late November ones, H2's corrected discharge dates. And
# the job that built the table counted length of stay wrongly for a whole year. You check that the
# partitions match the queries, find which partitions each delivery touches, rewrite only those,
# backfill a year with the fixed job in a way that survives a crash half-way, and find a partition
# that was written but never registered.
#
# **Reference state.** The lake (setup cell): `data/lake/raw/encounters` for 2025 and
# `data/lake/landing/encounters/day=2026-01-01` to `day=2026-01-06`. Every table is written under
# `artifacts/D2_2/`. Nothing from Lab 2.1.
#
# **Tasks**
# - [ ] 1 · Partitions that match the filter (4')
# - [ ] 2 · Which partitions does a delivery touch? (5')
# - [ ] 3 · Rewrite only the touched partitions (5')
# - [ ] 4 · A backfill that survives a crash (7')
# - [ ] 5 · Written but not registered (4')
# - [ ] ✱ Stretch · Partition by day and count the small files

# %%
import os, sys, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    REPO_URL = "https://github.com/SDAIAAcademy/ds-405.git"
    if not Path("/content/ds-405").exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, "/content/ds-405"], check=True)
    os.chdir("/content/ds-405/labs")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements-colab.txt"], check=True)
else:
    while not Path("consortium.py").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import json
import shutil

import polars as pl
from deltalake import DeltaTable
import consortium as U
import consortium_lake

LAKE = consortium_lake.ensure_lake()
LANDING = LAKE / "landing" / "encounters"
DAYS = consortium_lake.LANDING_DAYS
WORK = U.lab_dir("D2_2")
TABLE = WORK / "curated_encounters"
KEY = ["encounter_id"]
COLS = ["encounter_id", "producer", "study_id", "admit_date", "discharge_date", "ward", "dx_group",
        "los_days", "admit_month", "delivered_day", "job"]


def job_v1(df: pl.DataFrame) -> pl.DataFrame:
    """The inherited job: counts both the admission and the discharge day (the contract says: the difference)."""
    return df.with_columns(pl.col("admit_date").dt.strftime("%Y-%m").alias("admit_month"),
                           ((pl.col("discharge_date") - pl.col("admit_date")).dt.total_days() + 1).cast(pl.Int32).alias("los_days"),
                           pl.lit("v1").alias("job")).select(COLS)


def job_v2(df: pl.DataFrame) -> pl.DataFrame:
    """The fixed job: length of stay = discharge date minus admission date, as the contract says."""
    return df.with_columns(pl.col("admit_date").dt.strftime("%Y-%m").alias("admit_month"),
                           (pl.col("discharge_date") - pl.col("admit_date")).dt.total_days().cast(pl.Int32).alias("los_days"),
                           pl.lit("v2").alias("job")).select(COLS)


def delivery(day: str) -> pl.DataFrame:
    return pl.concat([pl.read_parquet(f) for f in sorted((LANDING / f"day={day}").glob("*.parquet"))]) \
        .with_columns(pl.lit(day).alias("delivered_day"))


def partition(table: Path, month: str) -> pl.DataFrame:
    return pl.scan_delta(str(table)).filter(pl.col("admit_month") == month).collect()


def fingerprints(table: Path) -> dict:
    df = pl.read_delta(str(table))
    return {m: U.fingerprint(g.drop("admit_month"), KEY) for (m,), g in df.group_by("admit_month")}


raw = (pl.scan_parquet(LAKE / "raw" / "encounters" / "**" / "*.parquet", hive_partitioning=True)
       .drop("month").with_columns(pl.lit("2025-12-31").alias("delivered_day")).collect())
job_v1(raw).write_delta(str(TABLE), delta_write_options={"partition_by": ["admit_month"]})
START = fingerprints(TABLE)
print(f"curated table: {raw.height:,} encounters in {len(START)} month partitions;",
      {d: delivery(d).height for d in DAYS}, "rows delivered per day")

# %% [markdown]
# ## 1 · Partitions that match the filter (4')
#
# The platform team once partitioned a copy of the table by **ward**, because the dashboards are
# by ward. The study asks for one admission month at a time. A reader can skip a partition only when
# the filter is on the partition column.
#
# ✏️ **Exercise** · `plan(root, partition_col, filter_col, value)`: return the number of files a
# reader must open and the rows it must read. If `filter_col` is the partition column, only the
# folder `<partition_col>=<value>` is needed; otherwise every file is.

# %%
BY_WARD = WORK / "by_ward"
job_v1(raw).write_parquet(BY_WARD, partition_by=["ward"])
BY_MONTH = WORK / "by_month"
job_v1(raw).write_parquet(BY_MONTH, partition_by=["admit_month"])


def plan(root: Path, partition_col: str, filter_col: str, value: str) -> dict:
    # BEGIN SOLUTION
    files = sorted(root.rglob("*.parquet"))
    if filter_col == partition_col:
        files = [f for f in files if f"{partition_col}={value}" in f.as_posix()]
    rows = sum(pl.scan_parquet(f).select(pl.len()).collect().item() for f in files)
    return {"files_opened": len(files), "rows_read": rows}
    # END SOLUTION


# %%
try:
    plans = {"by ward": plan(BY_WARD, "ward", "admit_month", "2025-12"),
             "by admission month": plan(BY_MONTH, "admit_month", "admit_month", "2025-12")}
except NotImplementedError:
    def count(fs):
        return {"files_opened": len(fs), "rows_read": sum(pl.scan_parquet(f).select(pl.len()).collect().item() for f in fs)}
    plans = {"by ward": count(sorted(BY_WARD.rglob("*.parquet"))),
             "by admission month": count([f for f in BY_MONTH.rglob("*.parquet") if "admit_month=2025-12" in f.as_posix()])}
needed = raw.filter(pl.col("admit_date").dt.strftime("%Y-%m") == "2025-12").height
for k, v in plans.items():
    print(f"{k:>20}: {v['files_opened']} files, {v['rows_read']:,} rows read for {needed:,} rows needed")
U.check(plans["by admission month"]["rows_read"] == needed, "partitioned on the filter column, the reader reads only what it needs")
U.check(plans["by ward"]["rows_read"] == raw.height, "partitioned on another column, it reads the whole year")

# %% [markdown]
# ## 2 · Which partitions does a delivery touch? (5')
#
# A delivery is filed by the day it **arrived**; the table is partitioned by the month the patient
# was **admitted**. A late row belongs to a month that is already closed and maybe already reported.
#
# ✏️ **Exercise** · `touched(df)`: for one delivery, return one row per admission month with the
# rows delivered, how many are **new** encounters and how many **replace** an encounter already in
# the table (join with `KNOWN`, the table's encounter identifiers), and the largest delay in days
# between admission and delivery.

# %%
KNOWN = pl.read_delta(str(TABLE), columns=["encounter_id"]).with_columns(pl.lit(True).alias("known"))


def touched(df: pl.DataFrame) -> pl.DataFrame:
    # BEGIN SOLUTION
    late = (pl.col("delivered_day").str.to_date() - pl.col("admit_date")).dt.total_days()
    return (df.join(KNOWN, on="encounter_id", how="left").with_columns(pl.col("known").fill_null(False))
            .with_columns(pl.col("admit_date").dt.strftime("%Y-%m").alias("admit_month"))
            .group_by("admit_month")
            .agg(rows=pl.len(), new=(~pl.col("known")).sum(), replaces=pl.col("known").sum(), max_days_late=late.max())
            .sort("admit_month"))
    # END SOLUTION


# %%
try:
    report = pl.concat([touched(delivery(d)).with_columns(pl.lit(d).alias("day")) for d in DAYS])
except NotImplementedError:
    report = pl.concat([delivery(d).join(KNOWN, on="encounter_id", how="left").with_columns(pl.col("known").fill_null(False))
                        .with_columns(pl.col("admit_date").dt.strftime("%Y-%m").alias("admit_month"))
                        .group_by("admit_month").agg(rows=pl.len(), new=(~pl.col("known")).sum(), replaces=pl.col("known").sum(),
                                                      max_days_late=(pl.col("delivered_day").str.to_date() - pl.col("admit_date")).dt.total_days().max())
                        .sort("admit_month").with_columns(pl.lit(d).alias("day")) for d in DAYS])
print(report.select("day", "admit_month", "rows", "new", "replaces", "max_days_late"))
closed = report.filter(pl.col("admit_month") < "2026-01")
U.check(set(closed["admit_month"]) == {"2025-11", "2025-12"}, "January deliveries reach back into November and December")
U.check(closed["replaces"].sum() > 0, "and some rows replace encounters that were already reported")

# %% [markdown]
# ## 3 · Rewrite only the touched partitions (5')
#
# Rebuilding the whole table every morning would rewrite twelve months to change three. Instead,
# for each month a delivery touches, combine the month's current rows with the delivered rows (the
# newest delivery wins for an encounter seen twice) and **overwrite that one partition**.
#
# ✏️ **Exercise** · `apply(table, day)`: run `job_v1` on the delivery, rewrite each touched month
# with `write_delta(..., mode="overwrite", delta_write_options={"predicate": ..., "partition_by":
# ["admit_month"]})`, and return the list of months rewritten.

# %%
def apply(table: Path, day: str) -> list[str]:
    # BEGIN SOLUTION
    new = job_v1(delivery(day))
    months = sorted(new["admit_month"].unique())
    for m in months:
        rows = pl.concat([partition(table, m).select(COLS), new.filter(pl.col("admit_month") == m)])
        rows = rows.sort("delivered_day").unique(KEY, keep="last", maintain_order=True)
        rows.write_delta(str(table), mode="overwrite",
                         delta_write_options={"predicate": f"admit_month = '{m}'", "partition_by": ["admit_month"]})
    return months
    # END SOLUTION


# %%
def apply_safety_net(table: Path, day: str) -> list[str]:
    new = job_v1(delivery(day))
    months = sorted(new["admit_month"].unique())
    for m in months:
        rows = pl.concat([partition(table, m).select(COLS), new.filter(pl.col("admit_month") == m)]) \
            .sort("delivered_day").unique(KEY, keep="last", maintain_order=True)
        rows.write_delta(str(table), mode="overwrite",
                         delta_write_options={"predicate": f"admit_month = '{m}'", "partition_by": ["admit_month"]})
    return months


try:
    rewritten = {d: apply(TABLE, d) for d in DAYS}
except NotImplementedError:
    rewritten = {d: apply_safety_net(TABLE, d) for d in DAYS}
print(rewritten)
AFTER = fingerprints(TABLE)
changed = sorted(m for m in AFTER if AFTER[m] != START.get(m))
total = pl.read_delta(str(TABLE)).height
print("partitions changed:", changed, f"| rows now {total:,}")
U.check(changed == ["2025-11", "2025-12", "2026-01"], "only the touched months changed; the other ten are byte-for-byte the same content")
once = fingerprints(TABLE)
try:
    apply(TABLE, DAYS[-1])
except NotImplementedError:
    apply_safety_net(TABLE, DAYS[-1])
U.check(fingerprints(TABLE) == once, "re-applying a delivery changes nothing (the load is idempotent, partition by partition)")

# %% [markdown]
# ## 4 · A backfill that survives a crash (7')
#
# The job is fixed (`job_v2`), and every month must be recomputed: a **backfill**. Run it one
# partition at a time, oldest first, and write a line to a backfill log after each partition. A
# backfill of a year will be interrupted one day; a re-run must **resume**, skip what is done, and
# end with exactly the table an uninterrupted backfill gives.
#
# ✏️ **Exercise** · `backfill(table, months, log_path, fail_at=None)`: for each month not yet in
# the log, recompute it with `job_v2` from its own dates, overwrite the partition, then append
# `{"month", "rows", "fingerprint"}` to the log (JSON lines). If the month equals `fail_at`, raise
# `WorkerLost()` **before** writing it.

# %%
MONTHS = sorted(AFTER)
LOG = WORK / "backfill_log.jsonl"


class WorkerLost(Exception):
    """Stands in for a crash: a lost worker, a full disk, a cancelled job."""


def backfill(table: Path, months: list[str], log_path: Path, fail_at: str | None = None) -> int:
    # BEGIN SOLUTION
    done = set()
    if log_path.exists():
        done = {json.loads(line)["month"] for line in log_path.read_text(encoding="utf-8").splitlines()}
    ran = 0
    for m in months:
        if m in done:
            continue
        if m == fail_at:
            raise WorkerLost(f"worker lost while writing {m}")
        fixed = job_v2(partition(table, m))
        fixed.write_delta(str(table), mode="overwrite",
                          delta_write_options={"predicate": f"admit_month = '{m}'", "partition_by": ["admit_month"]})
        with log_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"month": m, "rows": fixed.height, "fingerprint": U.fingerprint(fixed, KEY)}) + "\n")
        ran += 1
    return ran
    # END SOLUTION


# %%
REFERENCE = WORK / "reference_v2"
shutil.copytree(TABLE, REFERENCE)
for m in MONTHS:  # what an uninterrupted backfill gives
    job_v2(partition(REFERENCE, m)).write_delta(str(REFERENCE), mode="overwrite",
                                                delta_write_options={"predicate": f"admit_month = '{m}'", "partition_by": ["admit_month"]})
mean_before = pl.read_delta(str(TABLE))["los_days"].mean()
try:
    try:
        backfill(TABLE, MONTHS, LOG, fail_at="2025-08")
    except WorkerLost as e:
        print("first run stopped:", e, "| months in the log:", len(LOG.read_text().splitlines()))
    resumed = backfill(TABLE, MONTHS, LOG)
    print("second run recomputed", resumed, "months")
    U.check(resumed == len(MONTHS) - 7, "the second run resumed at August and skipped the seven months already done")
except NotImplementedError:
    shutil.rmtree(TABLE)
    shutil.copytree(REFERENCE, TABLE)
same = fingerprints(TABLE) == fingerprints(REFERENCE)
mean_after = pl.read_delta(str(TABLE))["los_days"].mean()
print(f"mean length of stay: {mean_before:.3f} -> {mean_after:.3f} days")
U.check(same, "interrupted and resumed, the table equals an uninterrupted backfill")
U.check(abs((mean_before - mean_after) - 1) < 1e-9, "every stay is one day shorter, as the fix intends")
print(len(DeltaTable(str(TABLE)).history()), "commits in the table's log so far")

# %% [markdown]
# ## 5 · Written but not registered (4')
#
# A colleague's job wrote February 2026 straight into the table's folder and reported success. The
# study sees no February. A table format reads only the files its log lists; a catalogue reads only
# the partitions it has registered.
#
# Careful: the folder also holds files that the overwrites and the backfill **replaced**. The log
# records them as removed, readers skip them, and a vacuum deletes them later. They are not missing.
# A stray file is one the log has never mentioned at all.
#
# ✏️ **Exercise** · `unregistered(table)`: return the Parquet files under the table's folder whose
# names appear in no `add` and no `remove` action of the log (`log_mentions` reads them for you).
# The cell after it registers them by appending their rows through the table's writer.

# %%
feb = job_v2(delivery(DAYS[0]).with_columns(pl.col("admit_date") + pl.duration(days=31),
                                            pl.col("discharge_date") + pl.duration(days=31),
                                            pl.col("encounter_id").str.replace("2601", "2602")))
stray = TABLE / "admit_month=2026-02" / "part-from-colleague.parquet"
stray.parent.mkdir(parents=True, exist_ok=True)
feb.drop("admit_month").write_parquet(stray)
seen_before = pl.read_delta(str(TABLE)).filter(pl.col("admit_month") == "2026-02").height
by_glob = pl.scan_parquet(TABLE / "**" / "*.parquet", hive_partitioning=True).filter(pl.col("admit_month") == "2026-02").select(pl.len()).collect().item()
all_by_glob = pl.scan_parquet(TABLE / "**" / "*.parquet", hive_partitioning=True).select(pl.len()).collect().item()
print(f"February through the table: {seen_before} rows; through a folder glob: {by_glob} rows")
print(f"all months through the table: {pl.read_delta(str(TABLE)).height:,} rows; through a folder glob: {all_by_glob:,} rows")


def log_mentions(table: Path) -> dict:
    """File names in the table's log: those added, and those later removed."""
    added, removed = set(), set()
    for commit in sorted((table / "_delta_log").glob("*.json")):
        for line in commit.read_text(encoding="utf-8").splitlines():
            action = json.loads(line)
            if "add" in action:
                added.add(Path(action["add"]["path"]).name)
            if "remove" in action:
                removed.add(Path(action["remove"]["path"]).name)
    return {"added": added, "removed": removed}


def unregistered(table: Path) -> list[Path]:
    # BEGIN SOLUTION
    known = log_mentions(table)
    mentioned = known["added"] | known["removed"]
    return sorted(f for f in table.rglob("*.parquet") if "_delta_log" not in f.parts and f.name not in mentioned)
    # END SOLUTION


# %%
try:
    found = unregistered(TABLE)
except NotImplementedError:
    found = [stray]
on_disk = [f for f in TABLE.rglob("*.parquet") if "_delta_log" not in f.parts]
live = {Path(u).name for u in DeltaTable(str(TABLE)).file_uris()}
print(f"{len(on_disk)} Parquet files in the folder; {len(live)} in the current table; "
      f"{len(log_mentions(TABLE)['removed'])} replaced and awaiting vacuum; stray: {[f.relative_to(TABLE).as_posix() for f in found]}")
U.check(len(found) == 1, "one file that the log never mentioned: the colleague's February")
for f in found:
    month = f.parent.name.split("=", 1)[1]
    pl.read_parquet(f).with_columns(pl.lit(month).alias("admit_month")).select(COLS) \
        .write_delta(str(TABLE), mode="append", delta_write_options={"partition_by": ["admit_month"]})
seen_after = pl.read_delta(str(TABLE)).filter(pl.col("admit_month") == "2026-02").height
U.check(seen_before == 0 and by_glob == feb.height, "written but invisible: the glob sees it, the table does not")
U.check(seen_after == feb.height, f"registered through the writer: {seen_after} February rows in the table")

# %% [markdown]
# 🔍 In a Hive-style catalogue the same symptom has another cure: `ALTER TABLE ... ADD PARTITION`
# for one folder, or `MSCK REPAIR TABLE` for all of them. The stray file itself is still on disk and
# not part of the table. A later full vacuum (`vacuum(full=True)` in this library) deletes it, once
# it is older than the retention period; the default vacuum here leaves it.

# %% [markdown]
# ## ✱ Stretch · Partition by day and count the small files
#
# Write the curated table partitioned by admission **date** instead of month. Count the files, the
# median rows per file, and time a query for the whole year against the month layout.

# %%
def small_files() -> dict:
    # BEGIN SOLUTION
    import time
    by_day = WORK / "by_day"
    pl.read_delta(str(TABLE)).with_columns(pl.col("admit_date").cast(pl.String).alias("admit_day")) \
        .write_parquet(by_day, partition_by=["admit_day"])
    files = list(by_day.rglob("*.parquet"))
    sizes = [pl.scan_parquet(f).select(pl.len()).collect().item() for f in files]
    t0 = time.perf_counter(); pl.scan_parquet(by_day / "**" / "*.parquet").select(pl.col("los_days").mean()).collect(); t_day = time.perf_counter() - t0
    t0 = time.perf_counter(); pl.scan_parquet(BY_MONTH / "**" / "*.parquet").select(pl.col("los_days").mean()).collect(); t_month = time.perf_counter() - t0
    return {"files": len(files), "median_rows_per_file": sorted(sizes)[len(sizes) // 2],
            "seconds_by_day": round(t_day, 2), "seconds_by_month": round(t_month, 2)}
    # END SOLUTION


try:
    print(small_files())
except NotImplementedError:
    print("Stretch not attempted.")

# %% [markdown]
# ## Checkpoint
#
# 1. H1's late December rows arrive on 3 January. Which partitions are rewritten, and which are not?
# 2. Your backfill stops at August. What does the re-run do, and how do you know the result is right?
# 3. The job says it wrote February; the study sees no February. What do you compare first?
#
# <details><summary>Answers</summary>
#
# 1. December (the late rows) and January (that day's on-time rows); the other months are not touched, and their content fingerprints prove it.
# 2. It reads the backfill log, skips the seven months already done and recomputes the rest; its fingerprints equal those of an uninterrupted backfill.
# 3. The files in the folder against the files the table's log (or the catalogue's partitions) lists. Register what is missing through the writer or the catalogue, never by telling readers to glob the folder.
# </details>
#
# **Carry forward.** `artifacts/D2_2/backfill_log.jsonl`. Lab 2.3 reads the change stream in the lake.
