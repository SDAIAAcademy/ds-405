# Changes

## 2027.6.2 (2026-12-24)

No outcome, slide id, lab, data or question changed.

- Capstone notes: the deadline of the follow-up task is the one on the slide. The notes no longer ask you to confirm it.

## 2027.6.1 (2026-12-24)

No slide, lab, data, outcome or question changed.

- The audience line now opens with "Practitioners", the word the Academy uses for people who do, or are training to do, the hands-on work of a field. It said "Specialists". Who the course is for has not changed.

## 2027.6.0 (2026-12-22)

- Changed: the tracked follow-up task now says what to hand in, to whom and by when: the decision record of one release at the participant's organisation, in the form of Lab 4.4, sent to the trainer within four weeks of the capstone day. It is in the README and on the closing slide, where the same exercise was only a suggestion. No topic, lab, dataset, outcome or answer changes.

## 2027.5.0 (2026-12-20)

The course promises only what it has. No topic, lab, data, outcome or answer changes.

- Removed: the supervised entry and exit checks, which had no paper in the course. Their 20% of the marks goes to the other two parts in proportion: the capstone rubric is now 75% (was 60%) and the live defence 25% (was 20%). The points inside the rubric are unchanged, and so is passing: 70% overall and at least 60% on the capstone rubric. AI stays off for the first contract (Lab 1.2).
- Replaced: "guided pre-work", which had no file, with a short list in the README of what to revise before Day 1.

## 2027.4.1 (2026-12-20)

Corrections after every figure was compared with the full run of the labs. No answer key, dataset or computation changes.

- Day 1: the notes of `hidden-change` and the text of Lab 1.4 say that, if H3 kept the old column name and changed the unit, the range rule would fail on every row, not only on some values.
- Day 2: `deletes` says that 1,706 cancellations arrived, not that 1,706 lines were cancelled, because some events of that day were lost. `openlineage` shows the run id that Lab 2.4 prints.
- Day 2: `the-lake` gives 87 MB for the three tables it lists, not 88 MB; the notes give 89 MB for the whole lake.
- Day 2: Lab 2.2 says that only a full vacuum deletes a file the table's log never mentioned, once it is older than the retention period. The help text of `consortium_lake.py` gives the lake's size as about 90 MB, not 1 GB.
- Day 3: the text of Lab 3.3 lists all eleven features of the study's model; diabetes and age 75 or over were missing. The stretch of Lab 3.3 in `course.json` is now the one in the notebook.

## 2027.4.0 (2026-12-20)

Pacing: one idea at a time, each term explained before it is used. No slide, checkpoint or figure was removed; answer keys, outcomes and lab code are unchanged.

- Added: `course-map` and `course-assumes` (day 1): the week on one line, and the four ideas the course builds on. Other assumed ideas (keyed hash, precision and recall, idempotent loads, AUC) return in one line where they are first used.
- Changed: 70 terms are named and defined on the slide that first needs them, and listed in `course.json`.
- Changed: tables, cards and figures appear step by step, so that a question is asked before its answer is on the screen. About half the headings now ask or name instead of giving the answer.
- Changed: the trainer's notes follow the presses and give the question for each.
- Changed: `dp-recap` (day 4) is a four-line refresher that stands alone; references to other courses moved to the notes.
- Changed: the closing slide names the two courses that go deeper, DS-309 and DS-311.
- Changed: the README's outcomes and prerequisites match `course.json`.
- Changed: the text of Labs 1.2, 1.3 and 2.3 no longer refers to other courses or to checks outside the course.
- Fixed: `codes-differ` (day 1) said that a join on the raw code returns only H2's rows; 322 rows of H3 match too, and the study loses 59.6% of its rows, not two thirds.
- Fixed: `hidden-change` (day 1) gives the creatinine factor as 88.4; `keyed-hash` (day 1) says that the missed pairs have two digits swapped; one wrong option of `check-linkage` (day 1) no longer contradicts the session.
- Fixed: Lab 1.3 says, as `encodings-personal` (day 1) does, that only the producers share the project key; its text and `dice-threshold` (day 1) no longer take the planted look-alike pairs for the closest strangers.
- Fixed: `bloom-encoding` (day 1) says that a swap of two neighbouring digits changes at most three bigrams; the text of Lab 3.4 says that the two encounter groups are almost equal in number.
- Changed: one printed check message in Lab 2.2 no longer refers to another course.
- Changed: two practice questions use plain words for terms taught later (`q-d2-written-not-found`, `q-d3-small-ward`).

## 2027.3.0 (2026-12-14)

Alignment with the Data Science track: this course now owns privacy-preserving linkage, late data and backfills at scale, change data capture at scale, synthetic data and budgets over many releases.

- Changed: day 1, session 3 is now "Privacy-preserving linkage across producers": `separation`, `bloom-encoding`, `dice-threshold`, `link-ids`, `frequency-attack`, `encodings-personal` and `check-linkage` replace `pseudonym-vs-anonymous`, `plain-hash-reversed` and `check-hash`. Lab 1.3 is now "Linkage without sharing identifiers" (`D1_3_privacy_linkage`), with record-level Bloom filters under a key the linkage unit never receives.
- Changed: day 2, session 2 is now "Partitions, late data and backfills" (13 slides, from `late-rows` to `check-backfill`), with one recall slide on idempotent loads. Lab 2.2 is now "Late data and a backfill" (`D2_2_late_data_backfill`): partition pruning, a touched-partitions report, a rewrite per month, a resumable backfill and files no table registered.
- Changed: day 2, session 3 is now "Change data capture at scale" (12 slides, from `discharge-question` to `check-cdc`), with one slide on table versions, vacuum and reproduction. Lab 2.3 is now "History from a change stream" (`D2_3_change_stream_history`): repeats, log order, deletes, a history table, an as-of query, reconciliation and a gap found by partition offsets. Type 2 slowly changing dimensions stay with DS-307.
- Removed: `loads-run-twice`, `append-doubles`, `fingerprint`, `partition-overwrite`, `merge-on-key`, `proof-twice`, `change-log`, `check-idempotent`, `reproduce-question`, `table-formats`, `history-log`, `record-version`, `rebuild-identical`, `vacuum` and `check-history` (day 2), and the labs `D1_3_keyed_linkage`, `D2_2_idempotent_load` and `D2_3_table_snapshots`.
- Added: `synthetic-terms`, `parent-then-children`, `utility-ladder`, `build-then-conclude` and `two-promises` (day 3), and `history-identifies`, `sequential`, `parallel`, `every-release` and `protect-what` (day 4). Counts by region are disjoint in people and use parallel composition; counts by hospital group are not (22% of patients visit two or three groups) and add up.
- Fixed: `dp-recap` (day 4) now says what DS-309 covered and what is new here.
- Changed: the data generator writes January deliveries with late and corrected rows, and a pharmacy change stream with repeats and one lost range of events.
- Changed: prerequisites add DS-311 (and keep DS-309); outcomes LO1, LO2 and LO4 name the new linkage, late-data, change-capture and composition work. Three sources added (Debezium PostgreSQL connector, Apache Kafka design, Christen, Ranbaduge and Schnell 2020).
- Added: 20 exam-style practice questions, one per session plus one more for day 1 session 3, day 2 sessions 2 and 3, and day 4 session 2. `q-d1-key-custody` and `q-d1-linkage-report` follow the new linkage session; `q-d2-written-not-found` moves to session 2 and `q-d2-capture-or-reload` to session 3. Option lengths of the older questions are evened out, so the key is no longer the longest option in most of them.
- Changed: the case has no invented or real names. The case organisation is "a health data consortium of three hospital groups" (short form "the consortium"); the three producers are hospital groups H1, H2 and H3, which are also their codes in the data (file names `h1_encounters.csv` to `h3_encounters.csv`, `h3_v2_sample.csv`, `cdc/h3_dispensing/`); the study's regions are R1 to R7. The lab modules are now `consortium.py` and `consortium_lake.py`, the settings `DS405_QUICK` and `DS405_LAKE`, and two slide ids `consortium-case` and `h3-v2-decision`. Every random draw and every figure is unchanged; the Day 2 lake is version 4, so an older lake is written again.
- Review: day 2 slide text cut to 2,595 words; the detail moved to the notes.
- Review: in full mode the Lab 2.1 starter stopped on a comparison with the stored quick-mode reference before any work; it now compares only the learner's own lazy query and says that a reference stands in.
- Review: thirteen practice questions state the formats, sensitivity, join type or cost their key depends on; `q-d3-child-relation` now gives the 301 patients without a stay that random parents produce.

## 2027.2.0 (2026-11-24)

- Added: `reload-or-capture` and `change-log` (day 2, session 2): choosing log-based change data capture or a full reload for a source copied often, with a simulated day of copies.
- Added: `written-not-found` and `register-partitions` (day 2, session 3): data written into a table's folder but not found by the table, how to diagnose it and how to register it.
- Added: a stretch question at the end of Lab 2.3, "Written but not found", with its reference solution and checks.
- Added: two practice questions, `q-d2-capture-or-reload` and `q-d2-written-not-found`.
- Added: one session outcome each to day 2, sessions 2 and 3, and four sources (Delta transaction log protocol, Spark SQL REPAIR TABLE and ALTER TABLE, Debezium features).
- Added: `labs/_tools/day2_examples.py`, which computes the numbers of the new slides.
- Tightened: the wording of `fingerprint` and `record-version`, and the notes of `loads-run-twice`, `proof-twice`, `reproduce-question`, `table-formats` and `history-log` (day 2).
