---
course: "Data Preparation at Scale: Contracts, Synthetic Data and Privacy"
code: "DS-405"
version: "2027.4.0"
deck: "day2"
day: 2
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ds-405/slides/day2.html"
---

# Data Preparation at Scale: Contracts, Synthetic Data and Privacy

## Day 2: Prepare at scale

Thirty million rows on a laptop, loaded once, rebuilt exactly, gated per partition

#### [day2#title] Prepare at scale

*SDAIA Academy · Data Preparation at Scale: Contracts, Synthetic Data and Privacy*

Day 2: Thirty million rows on a laptop, loaded once, rebuilt exactly, gated per partition

Data Science Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DS-405

#### [day2#agenda] Prepare at scale

*Today*

- **Session 1 · Columnar files and lazy execution**: Partitioned columnar files and lazy plans that read only what the query needs, measured in time and peak memory
- **Session 2 · Partitions, late data and backfills**: Partitions on the filter column, late rows rewritten partition by partition, a backfill that resumes after a crash, and unregistered partitions
- **Session 3 · Change data capture at scale**: A change stream applied in log order despite repeats, a history table with deletes, as-of queries, and reconciliation with a snapshot
- **Session 4 · Gates and lineage at scale**: Blocking rules per partition so one bad delivery stops alone, and lineage events that lead back to the producer

#### [day2#review-day1] Yesterday in one decision

*Review of Day 1*

**Question:** Hospital group H1 tells you that from next month its weight column will hold kilograms, under the same name. What do you do first?

- A. Classify it as a breaking unit change: new major version, notice, a parallel run
- B. Thank them and remove the unit clause from the contract the same day
- C. Add an if-statement on the date in the study's pipeline
- D. Nothing: the range rule will catch any problem

### Session 1: Columnar files and lazy execution

#### [day2#s1] Columnar files and lazy execution

*Session 1*

- Explain projection and predicate pushdown into partitioned Parquet
- Rewrite an eager cleaning script as a lazy query
- Measure wall time and peak memory of both on the same data

Course map: Day 2 of 4, session 1 of 4

#### [day2#the-lake] One year from three producers: how big is it on disk?

*The data today*

| Table | Rows |
| --- | --- |
| encounters | 1,200,024 |
| labs (six tests, three rounds) | 21,600,432 |
| pharmacy | 7,200,144 |
| total | 30,000,600 |

**88 MB**

```
# file: data/lake/raw
labs/producer=H2/month=2025-01/part-0.parquet
labs/producer=H2/month=2025-02/part-0.parquet
...
labs/producer=H1/month=2025-12/part-0.parquet
```

Each folder, here one producer and one month, is a partition.

#### [day2#rows-vs-columns] The query needs three columns. What does each file make you read?

*Inside a file*

- **A CSV file.** Stored by row: every row is read, whole.
- **A Parquet file.** Stored by column, typed and compressed: three are read. Statistics per row group, a block of rows, let a reader skip blocks.

Partitions add a third skip: whole files, by their folder names.

#### [day2#lazy-plans] A lazy query is a plan: nothing runs until you collect it

*The plan of a query*

```
# file: q.explain()
simple π 2/2 ["encounter_id", "value"]
  Parquet SCAN [.../producer=H1/month=2025-09/part-0.parquet, ... 2 other sources]
  PROJECT 4/8 COLUMNS
  SELECTION: (col("month") == "2025-09") & (col("test_code") == "CREAT")
```

- **3 of 36 files** opened: the month filter ruled out the rest.
- **4 of 8 columns** read: the select and the filter need no more.
- Moving filters and column lists into the file scan is pushdown.

#### [day2#eager-vs-lazy] The eager script needs 2.7 GB. How much does the lazy query need?

*The same question, four ways*

| Query on 30 million rows | Seconds | Peak memory, MB |
| --- | --- | --- |
| Eager script (pandas, reads everything first) | 19.6 | 2,693 |
| Lazy query (Polars) | 0.58 | 391 |
| Lazy query, run in batches | 0.47 | 112 |
| DuckDB SQL, same files (stretch) | 1.70 | 198 |

One run, 14-thread laptop, 34 GB of memory. Your numbers will differ; the order will not.

#### [day2#same-result-first] A faster query with another answer is a bug

*Before you celebrate*

- Compare every key and value, with a tolerance stated for floats.
- Watch joins: an inner join on a filtered side silently drops rows.
- Watch nulls: `mean` skips them in both tools, `len` counts them.

- **Already in the output.** H1, September: mean highest creatinine **1.57**, other months about 140. Lab 2.4 finds out why.

#### [day2#streaming] Streaming runs the plan on one batch of rows at a time

*Larger than memory*

1. **Scan** a batch of row groups
2. **Filter and project** in the batch
3. **Partial aggregates** kept, batch dropped: memory stays flat

> **Not every operation streams.** A global sort or a wide join may fall back to memory. Check the plan, and measure at full size once.

#### [day2#check-lazy] Where the filter goes

*Checkpoint*

**Question:** Your lazy query is fast, but its peak memory equals the eager script's. Which change most likely helps?

- A. Rewrite the lake as one unpartitioned Parquet file
- B. Run it on more CPU cores
- C. Collect the labs table first, then filter it
- D. Read the plan: put the month and test filters on the scan, and select only needed columns

#### [day2#lab-2-1] From eager to lazy

Lab 2.1 · 25 min

Rewrite an eager cleaning script as a lazy query over the partitioned lake and compare time, peak memory and the result.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D2_1_lazy_columnar.ipynb)

- [ ] Run the eager script and measure it (5 min)
- [ ] Read the lake's partitions and the query plan (5 min)
- [ ] Write the lazy query (8 min)
- [ ] Same result, less time and memory (4 min)
- [ ] Streaming for the full size (3 min)
- [ ] ✱ Stretch: The same query in DuckDB SQL over the same files

### Session 2: Partitions, late data and backfills

#### [day2#s2] Partitions, late data and backfills

*Session 2*

- Choose partition columns from the filters the queries use, and measure what a wrong choice reads
- Find the partitions a late delivery touches and rewrite only those, proving the others unchanged
- Run a backfill one partition at a time with a log, so that a re-run resumes and gives the same table
- Diagnose data that was written but is not found, and register it through the table or its catalog

Course map: Day 2 of 4, session 2 of 4

#### [day2#late-rows] Rows for closed months keep arriving

*The first week of January*

- **3 January.** H1 sends 3,300 December encounters, up to 33 days after admission.
- **5 January.** H3 sends 700 November encounters, up to 65 days late.
- **6 January.** H2 corrects the discharge dates of 170 December encounters.

December was released on 2 January. How do you update only the right months in 1.2 million rows?

#### [day2#recall-idempotent] A load runs twice by mistake. What is in the table?

*Loading*

> **Recap.** A load is idempotent when running it twice leaves the same table as running it once.

| Load | Run twice | A late correction |
| --- | --- | --- |
| Append | doubles the rows | sits beside the original |
| Overwrite the delivery's partition | same table | sits beside the original |
| Merge on the business key | same table | replaces the original |

The proof: equal fingerprints, a hash of the table's content, after one load and after two.

#### [day2#partition-filter] December 2025, from a year stored in two ways

*Reading one month*

| Query: admissions in December 2025 | Files opened | Rows read |
| --- | --- | --- |
| Table partitioned by ward | 5 | 1,200,024 |
| Table partitioned by admission month | 1 | 100,002 |

Partition pruning: a reader skips a folder only when the filter names its column. So partition on the column your users filter on.

#### [day2#partition-size] Would one partition per day be better still?

*How fine?*

**373 files** thirteen months by admission day, about 3,300 rows each

- Reading all months took 0.9 s by day, 0.5 s by month.
- Every file has a fixed cost: listing, opening, reading its footer.
- Choose the coarsest partition that still prunes the common filters.

#### [day2#two-clocks] A row has two dates: when it happened and when it arrived

*Arrival and event*

1. **Landing area** by delivery day: `day=2026-01-03/`
2. **Curated table** by admission month: `admit_month=2025-12/` and `2026-01/`

- Landing follows arrival: easy to load, replay and audit.
- Curated follows the event, which the study filters on.
- So one delivery can touch several partitions, some of them closed.

#### [day2#touched] List the partitions each delivery touches

*Before you load*

| Delivered | Admission month | Rows | Most days late | New | Replace |
| --- | --- | --- | --- | --- | --- |
| 3 January | 2025-12 | 3,300 | 33 | 3,300 | 0 |
| 5 January | 2025-11 | 700 | 65 | 700 | 0 |
| 6 January | 2025-12 | 170 | 36 | 0 | 170 |
| Each day | 2026-01 | 3,300 | 1 | 3,300 | 0 |

New rows change counts, replacing rows change values: both reopen a released month.

#### [day2#rewrite-touched] Rewrite only the partitions a delivery touches

*One month at a time*

```python
# file: Lab 2.2
for m in touched_months:
    rows = pl.concat([partition(table, m), new.filter(pl.col("admit_month") == m)])
    rows = rows.sort("delivered_day").unique(KEY, keep="last")   # newest delivery wins
    rows.write_delta(table, mode="overwrite", delta_write_options={
        "predicate": f"admit_month = '{m}'", "partition_by": ["admit_month"]})
```

After six deliveries, 3 of 13 partitions changed and 10 kept their fingerprint. A delivery applied again changes nothing.

#### [day2#closed-months] December's figure is already out. What do you do with it?

*A rule for late rows*

- **Release, then restate.** Release on time; list each changed figure in the next release: old value, new value, reason.
- **Or wait for a window.** Release a month once its rows have had, say, 45 days to arrive.

Either way, write the rule into the contract.

#### [day2#backfill] The job is fixed. What about the thirteen months it already wrote?

*A bug in the length of stay*

- The job counted both the admission and the discharge day: every stay is one day too long.
- Running a fixed job again over past periods is a backfill.
- One partition at a time, oldest first, each logged after it is written.

**5.463 → 4.463** mean length of stay in days, before and after

#### [day2#backfill-resume] The backfill stops in August. How much does the second run redo?

*When the worker is lost*

- run 1: January to July 2025 written and logged
- August: worker lost before the write
- run 2: reads the log, skips 7 months, recomputes 6
- check: every month's fingerprint equals an uninterrupted backfill

Safe because each partition is replaced whole in one commit, and logged only after it.

#### [day2#written-not-found] The job wrote February. Why does the study see no rows?

*After the backfill*

- job: wrote February into `admit_month=2026-02/`: "success"
- study: February: 0 rows
- glob: reading the folder: February 3,300 rows; all months 2,926,856, not 1,223,824

| Parquet files in the table's folder | 37 |
| --- | --- |
| In the current table | 13 |
| Replaced, waiting for clean-up | 23 |
| Never in the table's log | 1 |

- A table format, here Delta, keeps a log of the files that make up the table. Readers trust the log, not the folder.
- The fix: append the rows through the table's writer.

#### [day2#register-partitions] Compare what the metadata lists with what the folder holds

*Diagnose, then register*

Tables without a log rely on a catalogue, which lists each table's partitions.

| What you find | The cure |
| --- | --- |
| Files the table's log never mentions | Write the rows through the table's writer, so a commit lists them |
| A new folder the catalogue does not list | Register it: `ALTER TABLE … ADD PARTITION`, or `MSCK REPAIR TABLE` for every new folder |
| `month=2026-1` beside `month=2026-01` | Fix the writer's format: a filter on 2026-01 finds none of its rows |

#### [day2#check-backfill] Resume the backfill

*Checkpoint*

**Question:** A backfill over 13 monthly partitions stopped while it was writing the eighth. Its log lists seven months. Which re-run is both correct and cheapest?

- A. Start again from the first month
- B. Recompute only the month that failed
- C. Skip the seven logged months and recompute the other six, each replacing its partition
- D. Append the recomputed rows of the other six months

#### [day2#lab-2-2] Late data and a backfill

Lab 2.2 · 25 min

Compare two partition layouts for the study's filter, find which closed months three late deliveries touch, rewrite only those partitions, backfill a fixed job in a way that survives a crash half-way, and register a partition the table never listed.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D2_2_late_data_backfill.ipynb)

- [ ] Partitions that match the filter (4 min)
- [ ] Which partitions does a delivery touch? (5 min)
- [ ] Rewrite only the touched partitions (5 min)
- [ ] A backfill that survives a crash (7 min)
- [ ] Written but not registered (4 min)
- [ ] ✱ Stretch: Partition by day instead of month and count the small files

### Session 3: Change data capture at scale

#### [day2#s3] Change data capture at scale

*Session 3*

- Apply a change stream by log position, dropping events delivered twice and ignoring arrival order
- Build a history table with validity intervals from the change stream, deletes included, and query it as of a time
- Reconcile the table derived from the log with a snapshot, find lost events from partition offsets, and recover by a new snapshot
- Distinguish a table format's versions from a history table, and set retention for reproducibility and for deletion requests

Course map: Day 2 of 4, session 3 of 4

#### [day2#discharge-question] "What was the patient dispensed at discharge?"

*The study's question*

- H3's pharmacy system has one row per dispensing line.
- A corrected quantity overwrites the old one.
- A cancelled line disappears.

- **A copy every evening?** It misses every change between copies, and lines created and cancelled in between.

Reading the database's own log of changes instead is change data capture (CDC).

#### [day2#reload-or-capture] A copy every 15 minutes, made in three ways

*The price of a fresh copy*

| One day, 96 copies | Rows read | Deletes seen |
| --- | --- | --- |
| Full reload each time | 46,272,005 | all |
| Query on an updated-at column | 6,171 | 0 of 129 |
| Change data capture from the log | 6,436 events | 129 of 129 |

One simulated day of a 480,000-line table: 4,416 inserts, 1,891 updates, 129 deletes.

#### [day2#stream-shape] From the database log to a partitioned stream

*From the source to your table*

1. **Database log** every committed change, in order
2. **Connector** turns changes into events
3. **Topic** 3 partitions, by line
4. **Consumer** builds the tables

- **Ordered per partition.** Each partition numbers its events one by one: the offset. There is no order across partitions.
- **At least once.** While events are kept, none is skipped. After a restart some arrive twice.
- **Kept for a while.** A consumer away longer than the retention period loses events.

#### [day2#change-event] What happened to this dispensing line?

*Three events of one line*

| lsn | op | line_id | atc_code | quantity | commit_ts | partition · offset |
| --- | --- | --- | --- | --- | --- | --- |
| 1000311 | c | H3-RX-0200155 | N02BE01 | 30 | 00:16:57 | 1 · 109 |
| 1000778 | u | H3-RX-0200155 | N02BE01 | 58 | 00:46:00 | 1 · 269 |
| 1001493 | d | H3-RX-0200155 |  |  | 01:28:58 | 1 · 502 |

- **lsn**, the log sequence number: unique and increasing, in commit order.
- **op**: c insert, u update, d delete; a delete carries no row.
- Dispensed, quantity corrected, then cancelled.

#### [day2#log-order] Drop repeats by log position, then apply in log order

*Repeats and order*

| One day of H3's stream | Events or lines |
| --- | --- |
| Events received | 23,717 |
| Events delivered twice after a restart | 200 |
| Events that arrived after a newer event of the same line | 44 |
| Lines wrong if the last event to *arrive* wins | 22 |

In log order, the last event of each line by lsn decides: 211,092 current lines.

#### [day2#deletes] 1,706 dispensing lines were cancelled in one day

*Cancelled lines*

- Kept by mistake, a cancelled line adds a medicine the patient never took.
- In the history, a delete closes the line's last version and opens nothing.

#### [day2#history-table] A history table keeps every version, valid from and valid to

*One row per version*

| line_id | atc_code | quantity | valid_from | valid_to |
| --- | --- | --- | --- | --- |
| H3-RX-0200155 | N02BE01 | 30 | 00:16:57 | 00:46:00 |
| H3-RX-0200155 | N02BE01 | 58 | 00:46:00 | 01:28:58 |

The open versions, with no valid_to, are exactly the current table: 211,092 lines of 221,811 versions.

#### [day2#as-of] An as-of query: what was true at 14:00 on 7 January?

*One moment*

```python
# file: Lab 2.3
hist.filter((pl.col("valid_from") <= ts) &
            (pl.col("valid_to").is_null() | (pl.col("valid_to") > ts)))
```

| H3's dispensing lines | Lines | Total quantity |
| --- | --- | --- |
| At the end of the day | 211,092 | 6,340,222 |
| At 14:00 | 206,411 | 6,202,052 |

#### [day2#reconcile] The snapshot, a full copy of the source, disagrees with the log

*The evening check*

| Evening snapshot against the log's table | Lines |
| --- | --- |
| Only in the snapshot | 224 |
| Only in the table built from the log | 25 |
| Values differ | 105 |

- partitions 0, 1: offsets with no jump
- partition 2: offsets 3,228 to 3,710 never received: 483 events

Log positions may skip numbers; offsets count one by one, so a jump means lost events.

#### [day2#gap-recovery] A gap cannot be patched: start again from a new snapshot

*The lost events*

1. **1 · Snapshot** copy the table with its log position
2. **2 · Restart** read the stream from that position
3. **3 · Mark** history from the gap to the snapshot: unknown

Unknown is not "no change": an as-of query inside the gap must say it cannot answer.

#### [day2#versions-or-history] A table's versions are not a history table

*Two kinds of history*

- **Table versions (time travel).** What *our table* held after each commit. Record the version you read and the output's fingerprint, and a release can be reproduced, until vacuum deletes the replaced files.
- **History table.** What *the source* held at any moment, as ordinary rows.

Both keep personal data: a deletion request under the PDPL must reach old versions and history rows.

#### [day2#check-cdc] A replayed batch

*Checkpoint*

**Question:** After a restart, 200 events of one partition arrive again, late in the day. The pipeline keeps each line's last-arrived event. What happens?

- A. Nothing: keeping one event per line already removes the repeats
- B. Lines that changed again after those events go back to older values
- C. The load fails with a duplicate-key error
- D. Only the count of events is inflated; the table is right

#### [day2#lab-2-3] History from a change stream

Lab 2.3 · 25 min

Clean one day of a pharmacy change stream that arrived from three partitions, derive the current table and a history table with deletes, answer an as-of question, and reconcile with the evening snapshot to find the events that never arrived.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D2_3_change_stream_history.ipynb)

- [ ] Duplicates and order (5 min)
- [ ] The current table from the log (6 min)
- [ ] A history table from the change stream (7 min)
- [ ] An as-of query (4 min)
- [ ] Reconcile with a snapshot and find the gap (3 min)
- [ ] ✱ Stretch: Count the versions that lasted under a minute and decide who may compact them

### Session 4: Gates and lineage at scale

#### [day2#s4] Gates and lineage at scale

*Session 4*

- Run blocking rules per partition and quarantine the failures
- Emit OpenLineage run events for every job run
- Trace a defect in an output to its producer and partition

Course map: Day 2 of 4, session 4 of 4

#### [day2#dip] Median creatinine fell by a quarter in September, and nobody knows why

*Yesterday's figure*

| Item | Value |
| --- | --- |
| 2025-08 | 89.8 |
| 2025-09 | 66.5 |
| 2025-10 | 90.1 |

Median creatinine, µmol/L, all producers, from yesterday's run without gates.

#### [day2#gate-per-partition] Gate each partition, so one bad delivery stops alone

*36 gates, one query*

- The contract's ranges, per test: creatinine 20 to 1,500 µmol/L, glucose 1 to 60 mmol/L.
- A partition fails if more than 0.5% of its results fall outside.

| Partition | Rows | Invalid |
| --- | --- | --- |
| H1, 2025-09 | 600,012 | 100,002 (16.7%) |
| other 35 |  | 0 |

One sixth, and there are six tests: every creatinine result is out of range.

#### [day2#quarantine] Publish what passed, hold what failed, and say what is missing

*After the gate*

1. **35 partitions** published
2. **H1 2025-09** in quarantine: kept apart until H1 re-sends
3. **September figure** 90.2, from 2 producers, flagged

#### [day2#openlineage] Lineage records which run read what and wrote what

*One event per run*

```json
// file: artifacts/D2_4/today.jsonl
{"eventType": "FAIL",
 "job": {"namespace": "consortium", "name": "consortium.labs_gate"},
 "run": {"runId": "dba00c8e-...", "facets": {"gate": {"invalid": 100002, "rows": 600012}}},
 "inputs":  [{"name": "raw/labs/producer=H1/month=2025-09"}],
 "outputs": [{"name": "quarantine/labs/producer=H1/month=2025-09"}]}
```

The format is OpenLineage, an open standard.

#### [day2#trace-back] Walk the events backwards from the figure

*From the figure to its source*

- start: `analysis/monthly_creatinine`
- written by: `consortium.monthly_creatinine`: 36 curated partitions
- written by: `consortium.labs_publish`: 36 raw partitions; September: 3
- medians: H2 89.97 · H3 90.51 · **H1 1.02**
- traced: H1, September: creatinine in mg/dL under a µmol/L label

#### [day2#check-gates] One partition fails

*Checkpoint*

**Question:** H1's September laboratory partition fails its gate. The study's monthly report is due today. What does the pipeline do?

- A. Stop the whole load until H1 re-sends
- B. Publish it with a warning in the log
- C. Publish the 35 partitions that passed, quarantine H1's September, and flag September as two producers
- D. Divide the partition's values by 88.42 and publish

#### [day2#lab-2-4] Gates and lineage per partition

Lab 2.4 · 25 min

Run blocking rules per partition of the lake, quarantine what fails, emit lineage events, and trace a seeded defect to its producer and partition.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D2_4_gates_lineage.ipynb)

- [ ] Contract rules as per-partition gates (7 min)
- [ ] Quarantine and publish the rest (5 min)
- [ ] Emit OpenLineage run events (6 min)
- [ ] Trace the defect back through the events (7 min)
- [ ] ✱ Stretch: A gate on the distribution, not only on the values

#### [day2#wrap-up] Three things to keep

*Day 2 · wrap-up*

- **Read less.** Partitions, columns and lazy plans: 2.7 GB became 112 MB for the same answer.
- **Late rows and change streams.** Rewrite only touched partitions; backfill with a log; apply change events in log order.
- **History and gates.** Reconcile history with a snapshot; record the version you read; gate per partition; emit lineage.

#### [day2#next] Day 3: Synthesise and attack

*Next*

The university wants a copy. Tomorrow you make artificial patients, test the readmission model on them, and attack them.
