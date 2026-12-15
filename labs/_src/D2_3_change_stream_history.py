# /// script
# requires-python = ">=3.12"
# dependencies = ["polars>=2.0", "numpy>=2.0", "psutil>=7.0", "pyyaml>=6.0"]
# ///
# %% [markdown]
# # Lab 2.3 · History from a change stream
#
# Day 2 · Session 3 (Change data capture at scale) · 25 min.
#
# Hospital group H3's pharmacy system keeps only the current dispensing lines: a corrected quantity overwrites
# the old one and a cancelled line disappears. The readmission study needs what was dispensed **at
# discharge**, so the consortium reads the database's change log (change data capture) instead of
# copying the table. One day of that stream has arrived from three partitions, the way a streaming
# platform delivers it: in order within a partition, interleaved across partitions, with one batch
# delivered twice after a consumer restart and, as it turns out, a stretch that never arrived.
#
# **Reference state.** `data/lake/cdc/h3_dispensing/`, written by the setup cell:
# `snapshot_start.parquet` (the table at log position `snapshot_lsn`), `received.parquet` (the
# events in arrival order, with `partition` and `offset`) and `snapshot_end.parquet` (the table
# copied at the end of the day, for reconciliation). Nothing from Labs 2.1 and 2.2.
#
# **Tasks**
# - [ ] 1 · Duplicates and order (5')
# - [ ] 2 · The current table from the log (6')
# - [ ] 3 · A history table from the change stream (7')
# - [ ] 4 · An as-of query (4')
# - [ ] 5 · Reconcile with a snapshot and find the gap (3')
# - [ ] ✱ Stretch · Compact the history and measure what it saves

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

import datetime as dt

import polars as pl
import consortium as U
import consortium_lake

LAKE = consortium_lake.ensure_lake()
CDC = LAKE / "cdc" / "h3_dispensing"
START = pl.read_parquet(CDC / "snapshot_start.parquet")
RECEIVED = pl.read_parquet(CDC / "received.parquet")
END = pl.read_parquet(CDC / "snapshot_end.parquet")
START_LSN = int(START["snapshot_lsn"][0])
DAY_START = dt.datetime(2026, 1, 7)
VALUES = ["encounter_id", "atc_code", "quantity"]
WORK = U.lab_dir("D2_3")
print(f"start snapshot: {START.height:,} lines at lsn {START_LSN:,}; events received: {RECEIVED.height:,}; "
      f"end snapshot: {END.height:,} lines")
print(RECEIVED.head(4))

# %% [markdown]
# ## 1 · Duplicates and order (5')
#
# Each event carries its **log sequence number** (`lsn`): its position in the source database's
# log, unique and increasing. Delivery is **at least once**: after a restart the consumer received a
# batch again. Arrival order is not log order across partitions.
#
# ✏️ **Exercise** · `clean(events)`: drop repeated events (same `lsn`), sort by `lsn`, and return
# the result. Then count how many events arrived twice, and how many arrived **after** an event of
# the same line with a higher `lsn`.

# %%
def clean(events: pl.DataFrame) -> pl.DataFrame:
    # BEGIN SOLUTION
    return events.unique("lsn", keep="first").sort("lsn")
    # END SOLUTION


# %%
try:
    EVENTS = clean(RECEIVED)
except NotImplementedError:
    EVENTS = RECEIVED.unique("lsn", keep="first").sort("lsn")
dups = RECEIVED.height - EVENTS.height
stale = (RECEIVED.sort("arrival_seq")
         .with_columns(pl.col("lsn").cum_max().over("line_id").alias("seen_max"))
         .filter(pl.col("lsn") < pl.col("seen_max")).height)
print(f"{dups} events arrived twice; {stale} arrived after a newer event of the same line")
U.check(dups > 0 and EVENTS["lsn"].is_unique().all(), "every log position once")
U.check(stale > 0, "a replayed batch puts old events after new ones: arrival order is not log order")

# %% [markdown]
# ## 2 · The current table from the log (6')
#
# Start from the snapshot and apply every event after `snapshot_lsn`: an insert (`c`) adds the line,
# an update (`u`) replaces its values, a delete (`d`) removes it. Applied in log order, the last
# event of each line decides.
#
# ✏️ **Exercise** · `current(start, events)`: return the table after all events, with the columns
# of the snapshot (no `snapshot_lsn`). Hint: the last event per line, by `lsn`, is all you need;
# lines with no event keep their snapshot values.

# %%
def current(start: pl.DataFrame, events: pl.DataFrame) -> pl.DataFrame:
    # BEGIN SOLUTION
    last = events.filter(pl.col("lsn") > START_LSN).sort("lsn").group_by("line_id").last()
    untouched = start.drop("snapshot_lsn").join(last.select("line_id"), on="line_id", how="anti")
    changed = last.filter(pl.col("op") != "d").select(["line_id", *VALUES])
    return pl.concat([untouched, changed]).sort("line_id")
    # END SOLUTION


def current_by_arrival(start: pl.DataFrame, events: pl.DataFrame) -> pl.DataFrame:
    """What a consumer that trusts arrival order builds: the last event to ARRIVE wins."""
    last = events.sort("arrival_seq").group_by("line_id").last()
    untouched = start.drop("snapshot_lsn").join(last.select("line_id"), on="line_id", how="anti")
    return pl.concat([untouched, last.filter(pl.col("op") != "d").select(["line_id", *VALUES])]).sort("line_id")


# %%
try:
    NOW = current(START, EVENTS)
except NotImplementedError:
    last = EVENTS.group_by("line_id").last()
    NOW = pl.concat([START.drop("snapshot_lsn").join(last.select("line_id"), on="line_id", how="anti"),
                     last.filter(pl.col("op") != "d").select(["line_id", *VALUES])]).sort("line_id")
naive = current_by_arrival(START, RECEIVED)
wrong = naive.join(NOW, on="line_id", how="full", suffix="_log").filter(
    pl.any_horizontal([pl.col(c).ne_missing(pl.col(c + "_log")) for c in VALUES]) | pl.col("line_id").is_null() | pl.col("line_id_log").is_null()).height
print(f"current table: {NOW.height:,} lines; arrival order would get {wrong} lines wrong")
U.check(wrong > 0, "trusting arrival order brings back old values and deleted lines")

# %% [markdown]
# ## 3 · A history table from the change stream (7')
#
# A **history table** has one row per version of a line, with `valid_from` and `valid_to`. The
# snapshot gives each line a first version valid from the start of the day; every insert or update
# opens a version at its `commit_ts`; the next event of the same line (an update or a delete)
# closes it. A deleted line has no open version. (DS-307 used the same layout for a changing
# dimension; here the source is the change stream, and deletes matter.)
#
# ✏️ **Exercise** · `history(start, events)`: return `line_id`, the value columns, `valid_from`,
# `valid_to` (null while current) and `lsn` (the event that opened the version; `START_LSN` for the
# snapshot).

# %%
def history(start: pl.DataFrame, events: pl.DataFrame) -> pl.DataFrame:
    # BEGIN SOLUTION
    base = start.select("line_id", *VALUES, pl.lit(START_LSN, dtype=pl.Int64).alias("lsn"), pl.lit("r").alias("op"),
                        pl.lit(DAY_START, dtype=pl.Datetime("us")).alias("commit_ts"))
    ev = events.filter(pl.col("lsn") > START_LSN).select("line_id", *VALUES, "lsn", "op", "commit_ts")
    allv = pl.concat([base, ev.with_columns(pl.col("commit_ts").cast(base.schema["commit_ts"]))]).sort("line_id", "lsn")
    allv = allv.with_columns(pl.col("commit_ts").shift(-1).over("line_id").alias("valid_to"))
    return (allv.filter(pl.col("op") != "d")
            .select("line_id", *VALUES, pl.col("commit_ts").alias("valid_from"), "valid_to", "lsn"))
    # END SOLUTION


# %%
try:
    HIST = history(START, EVENTS)
except NotImplementedError:
    base = START.select("line_id", *VALUES, pl.lit(START_LSN, dtype=pl.Int64).alias("lsn"), pl.lit("r").alias("op"), pl.lit(DAY_START, dtype=pl.Datetime("us")).alias("commit_ts"))
    ev = EVENTS.select("line_id", *VALUES, "lsn", "op", "commit_ts")
    allv = pl.concat([base, ev.with_columns(pl.col("commit_ts").cast(base.schema["commit_ts"]))]).sort("line_id", "lsn") \
        .with_columns(pl.col("commit_ts").shift(-1).over("line_id").alias("valid_to"))
    HIST = allv.filter(pl.col("op") != "d").select("line_id", *VALUES, pl.col("commit_ts").alias("valid_from"), "valid_to", "lsn")
HIST.write_parquet(WORK / "dispensing_history.parquet")
open_rows = HIST.filter(pl.col("valid_to").is_null())
closed_by_delete = EVENTS.filter(pl.col("op") == "d").height
print(f"history: {HIST.height:,} versions of {HIST['line_id'].n_unique():,} lines; {open_rows.height:,} open; "
      f"{closed_by_delete:,} lines closed by a delete")
U.check(open_rows.height == NOW.height, "the open versions are exactly the current table")
U.check(HIST.filter(pl.col("valid_to") < pl.col("valid_from")).height == 0, "no version ends before it starts")

# %% [markdown]
# ## 4 · An as-of query (4')
#
# The study asks: which lines were active at 14:00, and what total quantity? The copy taken every
# evening cannot answer; the history can.
#
# ✏️ **Exercise** · `as_of(hist, ts)`: the versions valid at time `ts` (started at or before it, and
# not yet ended).

# %%
def as_of(hist: pl.DataFrame, ts: dt.datetime) -> pl.DataFrame:
    # BEGIN SOLUTION
    return hist.filter((pl.col("valid_from") <= ts) & (pl.col("valid_to").is_null() | (pl.col("valid_to") > ts)))
    # END SOLUTION


# %%
T14 = DAY_START + dt.timedelta(hours=14)
try:
    at14 = as_of(HIST, T14)
except NotImplementedError:
    at14 = HIST.filter((pl.col("valid_from") <= T14) & (pl.col("valid_to").is_null() | (pl.col("valid_to") > T14)))
asof = {"lines_at_14h": at14.height, "quantity_at_14h": int(at14["quantity"].sum()),
        "lines_now": NOW.height, "quantity_now": int(NOW["quantity"].sum())}
print(asof)
U.check(at14["line_id"].is_unique().all(), "one version per line at any moment")
U.check(asof["lines_at_14h"] != asof["lines_now"], "the evening copy would have given another answer")

# %% [markdown]
# ## 5 · Reconcile with a snapshot and find the gap (3')
#
# The source was copied once more at the end of the day. Compare it with the current table you
# derived from the log, line by line. Then look for events that never arrived. Log sequence numbers
# order the changes but need not be consecutive (in many databases they are byte positions). The
# streaming platform numbers each partition's events with a consecutive **offset**: a jump in the
# offsets of a partition means events were lost.
#
# ✏️ **Exercise** · `gaps(events)`: for each partition, return the missing offset ranges as
# `(partition, first_missing, last_missing)`.

# %%
def gaps(events: pl.DataFrame) -> list[tuple[int, int, int]]:
    # BEGIN SOLUTION
    out = []
    for (p,), g in events.group_by("partition"):
        off = g["offset"].sort().to_list()
        out += [(int(p), a + 1, b - 1) for a, b in zip(off, off[1:]) if b - a > 1]
    return sorted(out)
    # END SOLUTION


# %%
end = END.drop("snapshot_lsn")
cmp = end.join(NOW, on="line_id", how="full", suffix="_log", coalesce=True)
recon = {"only_in_snapshot": cmp.filter(pl.col("encounter_id_log").is_null()).height,
         "only_in_log_table": cmp.filter(pl.col("encounter_id").is_null()).height,
         "values_differ": cmp.filter(pl.col("encounter_id").is_not_null() & pl.col("encounter_id_log").is_not_null()
                                     & pl.any_horizontal([pl.col(c).ne_missing(pl.col(c + "_log")) for c in VALUES])).height}
try:
    missing = gaps(EVENTS)
except NotImplementedError:
    missing = []
    for (p,), g in EVENTS.group_by("partition"):
        off = g["offset"].sort().to_list()
        missing += [(int(p), a + 1, b - 1) for a, b in zip(off, off[1:]) if b - a > 1]
n_missing = sum(b - a + 1 for _, a, b in missing)
lost = EVENTS.filter(pl.col("partition") == missing[0][0]) if missing else EVENTS.clear()
print(recon, f"| gaps (partition, first, last offset): {missing}; {n_missing} events never received")
U.check(sum(recon.values()) > 0, "the log-built table does not match the snapshot")
U.check(len(missing) == 1 and n_missing > 0, "because one stretch of one partition never arrived")

# %% [markdown]
# 🔍 The partition that lost events cannot tell you what they were. The cure is not to patch
# lines by hand: take a fresh snapshot, restart the stream from that snapshot's log position, and
# mark the history of that partition's lines between the last event before the gap and the new
# snapshot as **unknown**, not as "no change".

# %% [markdown]
# ## ✱ Stretch · Compact the history and measure what it saves
#
# A version that lasted less than a minute was a correction typed and fixed at once. Count the
# versions shorter than 60 seconds and the share of the history they make up. Would you drop them?
# Who must agree?

# %%
def short_versions() -> dict:
    # BEGIN SOLUTION
    dur = (pl.col("valid_to") - pl.col("valid_from")).dt.total_seconds()
    short = HIST.filter(pl.col("valid_to").is_not_null() & (dur < 60)).height
    return {"versions": HIST.height, "shorter_than_60_s": short, "share": round(short / HIST.height, 4)}
    # END SOLUTION


try:
    print(short_versions())
except NotImplementedError:
    print("Stretch not attempted.")

# %% [markdown]
# ## Checkpoint
#
# 1. Why must events be applied by log position and not by arrival order?
# 2. The open versions of your history equal your current table, yet the table does not match the evening snapshot. What went wrong, and what do you do?
# 3. Why is a delete event more important to the study than an update?
#
# <details><summary>Answers</summary>
#
# 1. Delivery is at least once and partitions interleave: a replayed batch arrives late with old values. Only the log position orders the changes as the source made them.
# 2. Events never arrived (a jump in one partition's offsets). Re-snapshot, restart from the snapshot's log position, and mark that stretch of history as unknown.
# 3. A deleted line was dispensed and then cancelled: kept by mistake, it adds a medicine the patient never took. A copy by updated-at time never sees it.
# </details>
#
# **Carry forward.** `artifacts/D2_3/dispensing_history.parquet`. Lab 2.4 reads the lake.
