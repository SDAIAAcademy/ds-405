---
course: "Data Preparation at Scale: Contracts, Synthetic Data and Privacy"
code: "DS-405"
version: "2027.6.2"
scope: "course"
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ds-405/"
---

# Data Preparation at Scale: Contracts, Synthetic Data and Privacy

Contract and link several data producers, prepare 30 million rows idempotently on a laptop, and release health data only after measuring its utility and its risk

Participants run data preparation for a fictional health data consortium (the case organisation): three hospital groups send encounter, laboratory and pharmacy extracts (about 30 million synthetic rows) for a readmission study, and a university partner wants a copy. They contract the producers and link their patients without sharing identifiers, rebuild preparation as an incremental pipeline over partitioned columnar tables with late data, backfills and change data capture, generate and attack synthetic versions, spend one privacy budget across many releases, compare privacy-enhancing methods for four requests, and write a release decision a privacy officer could sign. Single-table contracts and gated pipelines come from DS-311; de-identification and differential privacy for counts from DS-309; idempotent loads from DS-202.

- **Audience:** Practitioners. Data scientists who have completed the level 300 core and practicum, or can show equivalent work: an analysis they led from question to recommendation and defended.
- **Prerequisites:** DS-309 Responsible Data Science: Privacy, Fairness and Documentation; DS-311 Data Quality, Labelling and Pipelines for Analysis; Writes SQL with window functions and cleans data with a data-frame library; Setup: a laptop CPU with uv, or Google Colab. No model and no API key is needed. Run 00_setup_check before Day 1; see labs/README.md.
- **Case study:** A health data consortium of three hospital groups: The case organisation is a fictional health data consortium of three hospital groups (H1, H2 and H3) that send encounter, laboratory and pharmacy extracts for a 30-day readmission study, while a university partner asks for a copy. Participants contract and link the three producers, rebuild preparation as an incremental pipeline over partitioned columnar tables, generate and attack synthetic patient and encounter tables, spend a privacy budget over twelve monthly releases, pool a rate without pooling records, and write the release decision for the university. All data is synthetic, generated with a fixed seed, with planted identifiers and planted problems.

## Outcomes

- LO1 (Performance): Design shared data contracts, a privacy-preserving linkage and a breaking-change policy for a feed with several producers, given three producers whose extracts disagree on schema, codes and units
- LO2 (Applied): Implement an incremental, idempotent preparation pipeline over partitioned columnar tables that handles late data, backfills and change streams behind quality gates, given 30 million synthetic rows on a laptop
- LO3 (Performance): Evaluate a synthetic dataset for fidelity, analytical utility and disclosure risk, given two generators fitted to related patient and encounter tables
- LO4 (Applied): Compute differentially private statistics under one budget shared across repeated releases, charging each release by sequential or parallel composition, given twelve monthly statistics
- LO5 (Performance): Select a privacy-enhancing method for each data request by comparing protection, utility and cost, given four requests, from an internal analyst to an external university
- LO6 (Performance): Decide whether to release a dataset and on what conditions, and defend the decision, given the university request and the measured results

## Day 1: Contract the producers

Three producers, one contract, one linkage key, one change policy

#### [day1#title] Contract the producers

*SDAIA Academy · Data Preparation at Scale: Contracts, Synthetic Data and Privacy*

Day 1: Three producers, one contract, one linkage key, one change policy

Data Science Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DS-405

#### [day1#agenda] Contract the producers

*Today*

- **Session 1 · Preparation breaks where producers disagree**: Where three producers disagree on names, formats, codes, units and identifiers, found by profiling before mapping
- **Session 2 · One contract, three producers**: A shared contract in the Open Data Contract Standard with code maps, unit rules, quality rules and freshness, run on every producer
- **Session 3 · Privacy-preserving linkage across producers**: Bloom-filter encodings made at each producer, compared by a separate linkage unit, measured against a planted truth and attacked
- **Session 4 · Versions and breaking changes**: Versions for contracts, what counts as breaking, notice periods and approvers, tested on a real producer change

#### [day1#course-map] The course at a glance

*Data Preparation at Scale: Contracts, Synthetic Data and Privacy*

### Session 1: Preparation breaks where producers disagree

#### [day1#s1] Preparation breaks where producers disagree

*Session 1*

- Profile several extracts of the same entity side by side
- Classify each disagreement as schema, code, unit or identifier
- Write a disagreement register that a contract can resolve

Course map: Day 1 of 4, session 1 of 4

#### [day1#consortium-case] Three hospital groups send their stays to one study

*The case this week*

- **Hospital group H1.** 3,252 encounters this quarter
- **Hospital group H2.** 3,850 encounters
- **Hospital group H3.** 3,216 encounters

- An encounter is one hospital stay. At each group a data engineer runs the extract.
- **The study:** an epidemiologist counts readmissions, patients back in hospital within 30 days of leaving. Next month a university partner wants a copy.
- **Your role:** the data preparation and privacy engineer of the health data consortium that joins the three.

#### [day1#course-assumes] Four ideas this course builds on

*Before we start*

- A data contract is a written agreement on a feed: its columns, its rules and who answers for it.
- Profiling means counting and summarising a column before you use it.
- A gate is a check that stops data which breaks a rule.
- A pseudonym stands in for an identifier. The record is still personal data.

More depth: DS-311 for contracts and gates, DS-309 for pseudonyms.

#### [day1#duties] What do the two sides of a feed owe each other?

*Who owes what*

- **The producer, who sends the data.** The agreed columns, codes and units; deliveries on time; notice before a change; an answer when a delivery fails a rule.
- **The consumer, who uses it.** A written statement of what the analysis needs; the rules it will apply; no silent "fixes" of a producer's data downstream.

> **What goes wrong.** Each consumer quietly repairs each producer in its own code. Three studies, three different repairs, and nobody tells the producer.

#### [day1#four-kinds] Four kinds of disagreement, each fixed in a different place

*Where producers disagree*

| Kind | In the consortium | Fixed by |
| --- | --- | --- |
| **Schema**: names, formats | `AdmissionDate` as dd/mm/yyyy at H3 | a column map and a parse rule |
| **Codes**: the same idea, other values | sex as M/F, Male/Female, 1/2 | a code map the producer confirms |
| **Units**: the same number, other scale | weight in pounds at H1 | a unit factor in the contract |
| **Identifiers**: the same person, other spelling | `SA-` prefix, spaces, Arabic-Indic digits | one spelling rule, before patients are matched |

**Units and codes are the dangerous ones:** they pass every type check.

#### [day1#profile-first] The CSV reader offers to guess the types. Do you let it?

*Reading a file*

- H1's first `enc_id` is `0000001`. Read as a number, it becomes 1.
- H3 writes an admission as `01/10/2025`. It is 1 October; a guessing reader may say 10 January.
- Read every column as text first: you see what is there, not what a reader assumed.

```python
# file: Lab 1.1
raw = {p: U.load(f) for p, f in FILES.items()}
# U.load reads CSV with infer_schema=False:
# every column is a string until you decide
```

#### [day1#units-in-distribution] Two columns of numbers, three producers

*Weight and creatinine*

| Median at | H1 | H2 | H3 |
| --- | --- | --- | --- |
| Weight column | 171.7 | 78.3 | 78.1 |
| Creatinine column | 89.7 | 89.9 | 1.00 |

> **H1: pounds.** 171.7 / 78.3 is 2.2, the kg-to-lb factor.

> **H3: mg/dL.** 89.9 / 1.00 is about 90, close to 88.4, the mg/dL-to-µmol/L factor.

A unit difference shows in the distribution, never in the type.

#### [day1#codes-differ] One diagnosis code, written three ways

*The same diagnosis*

- **H2.** `I50.9`, as in ICD-10
- **H3.** `I509`: the dot is gone
- **H1.** `i50.9`: lower case

ICD-10 is the international list of diagnosis codes.

A join on the raw code returns H2's rows and a few of H3's. Nothing errors; the study loses six rows in ten.

**Compare the shape of codes, not only their values:** every letter as A, every digit as 9, so `I50.9` is `A99.9`.

#### [day1#register] A disagreement register lists every difference and its fix: the contract's to-do list

*Write it all down*

Each row: field, producer, kind, what you saw, the fix. Rows marked "confirm" go to the producer before the contract is signed.

**18** disagreements in the reference register

| Kind | Rows |
| --- | --- |
| code | 6 |
| format | 6 |
| schema, identifier, unit | 2 each |

#### [day1#check-units] A check that passes

*Checkpoint*

**Question:** All three producers' weight columns pass "a number between 1 and 500". What do you do before pooling them?

- A. Pool them: the rule passed for every producer
- B. Divide H1's values by 2.2 in the study notebook
- C. Compare the distributions by producer and confirm the unit with each producer
- D. Drop weight from the study

#### [day1#lab-1-1] Profile three producers

Lab 1.1 · 25 min

Profile the encounter extracts of hospital groups H1, H2 and H3 side by side and write a register of where schema, codes, units and identifiers disagree.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D1_1_profile_producers.ipynb)

- [ ] Load the three extracts and compare their columns (5 min)
- [ ] Match columns to the study's fields (5 min)
- [ ] Compare code sets: sex, diagnosis, disposition (6 min)
- [ ] Find the unit differences from the distributions (5 min)
- [ ] Write the disagreement register (4 min)
- [ ] ✱ Stretch: Find the identifier formats that would break a join

### Session 2: One contract, three producers

#### [day1#s2] One contract, three producers

*Session 2*

- Write a data contract in ODCS v3.2.0 for an entity with several producers
- Express code maps and unit conversions as contract clauses
- Run the contract against every producer and read which clause failed

Course map: Day 1 of 4, session 2 of 4

#### [day1#contract-promises] H1 sends pounds, and a contract of columns and types says nothing

*What a contract must say*

- The **schema**, the names, types, required fields and keys, is only a start: pounds pass all of it.

- **Meaning:** code sets, units, plausible ranges.
- **Quality:** rules every delivery must pass.
- **Service:** how recent and how often.
- **People:** the owner, the consumers, who approves a change.

#### [day1#odcs-anatomy] A contract that people read and programs run

*An open standard*

The Open Data Contract Standard (ODCS) fixes how to write a contract as one YAML document. We use v3.2.0.

```yaml
# file: data/contracts/encounter.skeleton.odcs.yaml
apiVersion: v3.2.0
kind: DataContract
id: consortium-encounter
version: 0.1.0
schema:
  - name: encounter
    properties:
      - name: weight_kg
        logicalType: number
        description: Body weight in kilograms.
slaProperties:
  - property: latency
    value: 2
    unit: d
```

#### [day1#producer-clauses] Each producer's differences become clauses in the one contract

*The mapping is data*

```yaml
# file: customProperties: producers
H3:
  columns: {admit_date: AdmissionDate, creatinine_umol_l: Creatinine_mgdl}
  date_formats: {admit_date: "%d/%m/%Y"}
  codes: {sex: {Male: M, Female: F}, disposition: {"1": HOME, "3": DIED}}
  transforms: {primary_dx: icd10_dot}
  units: {creatinine_umol_l: 88.42}
H1:
  units: {weight_kg: 0.453592}
```

> **Custom properties.** ODCS has no section for per-producer mappings; `customProperties` is where the standard lets you add one. Say so in the contract.

#### [day1#library-metrics] Five rules for the encounter table

*Rules every delivery must pass*

| The rule | In the contract |
| --- | --- |
| sex, ward, disposition in their code sets | `invalidValues` with `validValues` |
| ICD-10 with the dot | `invalidValues` with `pattern` |
| one row per `encounter_id` | `duplicateValues` |
| no discharge before admission | `type: sql` |
| weight 1 to 350 kg, creatinine 20 to 1,500 µmol/L | ranges (course extension) |

The standard's library metrics run on any engine; SQL covers the rest.

#### [day1#contract-results] One contract, three runs: 19 clauses each

*The contract, run*

| Producer | Passed | Failed clause | Value |
| --- | --- | --- | --- |
| H1 | 18 of 19 | discharge before admission | 16 rows |
| H2 | 19 of 19 | none |  |
| H3 | 17 of 19 | duplicate encounter ids; newest record too old | 37 rows; 9 days |

Each failure names the producer, the clause and the rows: the producer can act on it.

#### [day1#freshness] H3's extract stops nine days early. What does the study see?

*Nine days short*

**9 days** between H3's newest admission and its delivery

- Fewer patients, and no error: December looks quiet.
- Freshness is how old the newest record may be at delivery. The contract allows 2 days: `latency` under `slaProperties`.
- The rule blocks the delivery; the producer re-sends a complete one.

#### [day1#ai-off-contract] The first contract is written without an assistant

*How this lab runs*

- **AI off.** Lab 1.2: the decisions in a contract (what counts as valid, what blocks) are the skill being tested.
- **AI tutor.** The other labs: an assistant may explain an error message. It does not write the code that makes or attacks data.

#### [day1#check-contract] Where the factor lives

*Checkpoint*

**Question:** H3 confirms its creatinine is in mg/dL. Where should the factor 88.42 be written?

- A. In the contract, as a unit clause for H3's creatinine
- B. In the preparation pipeline's cleaning step
- C. In H3's hospital system, by changing its unit
- D. In the study's analysis notebook, with a comment

#### [day1#lab-1-2] One contract for three producers

Lab 1.2 · 25 min

Write the shared encounter contract in ODCS with code mappings, unit rules, quality rules and freshness, without AI assistance, and run it against all three extracts.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D1_2_shared_contract.ipynb)

- [ ] Read the skeleton: schema, properties, SLA (4 min)
- [ ] Add the code maps and unit rules for each producer (7 min)
- [ ] Add the quality rules (6 min)
- [ ] Run it on the three extracts (5 min)
- [ ] Read the failures: producer, clause, rows (3 min)
- [ ] ✱ Stretch: Express one rule as a Soda check in the contract's custom block

### Session 3: Privacy-preserving linkage across producers

#### [day1#s3] Privacy-preserving linkage across producers

*Session 3*

- Separate the linkage unit from the content, so that no single party holds both identities and health data
- Encode identifiers into keyed Bloom filters at each producer and link them by Dice similarity at a chosen threshold
- Measure precision and recall of the linkage against a known truth, and compare them with an exact keyed hash
- Show how a frequency attack reverses single-field encodings, and name the design choices that harden them

Course map: Day 1 of 4, session 3 of 4

#### [day1#why-link] Discharged by H2, then admitted by H3. Does the study see a readmission?

*The study's need*

- Not yet: each group has its own patient number. In this quarter's extracts, 1,953 pairs of local patients are the same person at two groups.
- Finding records of the same person in different sources is record linkage.

- **The constraint.** The national identifier would link them, but it may not leave the producer. Health data is sensitive data under the Personal Data Protection Law (PDPL). The study needs the link, not the identity.

#### [day1#keyed-hash] Replace each identifier by a code: how many of the 1,953 pairs match?

*The first idea*

> **Recap.** A keyed hash turns an identifier into a fixed code with a secret key. Equal identifiers give equal codes. Without a key, anyone could try all ten-digit values. The code is a pseudonym.

**1,939 of 1,953** true pairs found, and no false one

- In all 14 missed pairs, two neighbouring digits are swapped.
- The swap gives a completely different code: a hash knows "equal", never "almost equal".

#### [day1#separation] Nobody holds identities and clinical content together

*Who sees what*

1. **Each producer** splits a record: identifying part encoded, content part kept with a record number
2. **Linkage unit** a separate team: sees encodings only, links them, returns link identifiers
3. **Analysts** see content and link identifiers only

This is the separation principle: the linkage unit never sees a diagnosis; the analysts never see an identifier or an encoding.

#### [day1#bloom-encoding] Two similar identifiers should give similar codes

*From exact to approximate*

1. A Bloom filter is a row of bits, here 1,000, all zero at first.
2. Split each field into bigrams, pairs of neighbours: `_1`, `10`, `01`, ...
3. For each bigram, a keyed hash sets *k* bits.
4. All fields go into one filter per patient: a record-level filter.

| Field | Bits per bigram (*k*) |
| --- | --- |
| Identifier | 20 |
| Name | 10 |
| Birth date | 10 |
| Sex | 5 |

Swap two neighbouring digits and at most three bigrams of eleven change, so only a few bits change.

#### [day1#normalise-first] Every producer cleans the spelling the same way, by contract

*Before encoding*

| As typed | Normalised |
| --- | --- |
| `1012 345 678` (H3) | `1012345678` |
| `SA-1012345678` (H1) | `1012345678` |
| `Al Fulani-A`, `AL-FULANI-A` | `alfulania` |

A producer that encodes before normalising makes every patient a stranger. So the rule is written in the shared contract.

#### [day1#dice-threshold] How similar is similar enough?

*Comparing two filters*

- Dice similarity: 2 × bits set in both ÷ (bits in the first + bits in the second). Identical filters give 1. Only patients born in the same year are compared (blocking).

> **Recap.** Precision: the share of linked pairs that are right. Recall: the share of true pairs that were found.

| Threshold | Precision | Recall |
| --- | --- | --- |
| 0.70 | 0.629 | 1.000 |
| 0.75 | 0.977 | 1.000 |
| 0.85 | 1.000 | 1.000 |
| 1.00 | 1.000 | 0.993 |

True pairs score 0.88 or more. The closest strangers stop at 0.80. 0.85 sits in the gap.

#### [day1#match-rates] Approximate linkage finds the mistyped pairs without adding strangers

*Both methods, measured*

| Method | Linked pairs | Precision | Recall |
| --- | --- | --- | --- |
| Exact keyed hash of the identifier | 1,939 | 1.000 | 0.993 |
| Record-level Bloom filter, Dice ≥ 0.85 | 1,953 | 1.000 | 1.000 |

A missed pair hides a readmission. A false pair merges two strangers' histories.

#### [day1#link-ids] The linkage unit returns link identifiers, never encodings or scores

*What comes back*

| producer | local_id | link_id |
| --- | --- | --- |
| H2 | S002420 | L660557 |
| H3 | MRN-000264 | L660557 |
| H1 | R000005 | L660557 |
| H2 | S000001 | L283882 |

- 7,021 persons among 8,764 local patients.
- A link identifier is random and new for each project.
- Scores and encodings stay with the linkage unit and are deleted after linkage.

#### [day1#frequency-attack] One filter per field, and an attacker without the key

*A careless design*

- Equal names give equal filters: 60 distinct filters for 60 family names in 5,000 records.
- Rank the filters by count and line them up with a public ranking of names: a frequency attack.

**97%** of patients with one of the ten most common family names re-identified

A record-level filter repeats only for one person at several groups.

#### [day1#encodings-personal] The encodings are personal data: keep them with the linkage unit, then delete them

*What follows for the consortium*

- **Encode.** Record-level filters, normalisation by contract, one key per project shared by the producers only.
- **Hold.** Only the linkage unit holds filters and scores, under access logging.
- **Delete.** Filters and scores are deleted after linkage; link identifiers are what remains.

#### [day1#check-linkage] Which threshold do you run?

*Checkpoint*

**Question:** On a new quarter, true pairs score at least 0.86 and strangers at most 0.82. Which Dice threshold do you set?

- A. 0.75, so that no true pair is missed
- B. 1.00, so that only identical filters link
- C. 0.84, between the highest stranger and the lowest true pair
- D. 0.80, the highest score of a stranger last quarter

#### [day1#lab-1-3] Linkage without sharing identifiers

Lab 1.3 · 25 min

Measure the exact keyed hash, encode each producer's patients into Bloom filters, link them by Dice similarity at a separate linkage unit, return link identifiers instead of encodings, and reverse a careless single-field encoding by frequencies alone.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D1_3_privacy_linkage.ipynb)

- [ ] The exact keyed hash, measured (3 min)
- [ ] Encode each patient into a Bloom filter at the producer (7 min)
- [ ] Link by Dice similarity at the linkage unit and choose a threshold (6 min)
- [ ] Return link identifiers, not encodings (4 min)
- [ ] A frequency attack on single-field encodings (5 min)
- [ ] ✱ Stretch: Encode the same patients under another project's key and compare their similarity

### Session 4: Versions and breaking changes

#### [day1#s4] Versions and breaking changes

*Session 4*

- Classify schema and meaning changes as breaking or additive
- Write a breaking-change policy with notice periods and approvers
- Test the policy on a seeded producer change and decide the new version

Course map: Day 1 of 4, session 4 of 4

#### [day1#contracts-change] A producer's upgrade is your incident unless the change was agreed

*Contracts change*

- **January at H3.** A new hospital system; the extract changed; nobody was told.

- Versions tell consumers what kind of change it is.
- Notice gives them time to adapt.
- Approval makes the consortium, not one engineer, accept the change.

#### [day1#semver-contracts] Four changes: which of them hurt a consumer?

*Kinds of change*

A breaking change stops a consumer's code or makes its numbers wrong. An additive change leaves everything that worked working.

| Change | Class | Version |
| --- | --- | --- |
| A column removed or renamed | breaking | 1.0.0 to 2.0.0 |
| A type, unit or format changed | breaking | major |
| A new value in a closed code set | breaking | major |
| A new optional column | additive | 1.0.0 to 1.1.0 |

Semantic versioning: a breaking change moves the major number, an additive one the minor number.

#### [day1#hidden-change] One column removed, one added. What did H3 really do?

*Two extracts of H3, compared*

- schema diff: `Creatinine_mgdl` removed, `Creatinine` added
- values: median 1.00 becomes 89.3: close to 88.4, the mg/dL-to-µmol/L factor
- finding: renamed and unit changed: two breaking changes

> **The worse case.** Had H3 kept the old name, every type check would pass and creatinine would jump 88-fold.

#### [day1#policy-as-data] Write the policy as data, so it is applied the same way every time

*One rule for every change*

```python
# file: Lab 1.4
POLICY = {
  "breaking": ["removed_column", "renamed_column", "type_change", "unit_change",
               "format_change", "new_code_in_closed_set", "meaning_change"],
  "additive": ["new_optional_column", "new_code_in_open_set", "looser_rule"],
  "notice_days": {"breaking": 60, "additive": 14},
  "version_bump": {"breaking": "major", "additive": "minor"},
  "parallel_run_days": 30,
}
```

`parallel_run_days`: for 30 days both versions are delivered.

A breaking change also needs approval: the data board and the owner of the study.

#### [day1#h3-v2-decision] Classify each change in H3's January extract

*The policy, applied*

| Change found | Class |
| --- | --- |
| `DOB`: 600 of 600 values no longer dd/mm/yyyy | breaking |
| `DischargeStatus`: new value 5 | breaking |
| `Creatinine_mgdl` renamed `Creatinine` | breaking |
| `Creatinine` now in µmol/L | breaking |
| `Nationality` added | additive |

Four breaking changes make contract 2.0.0: 60 days' notice, approval by the data board and the study owner, 30 days of both versions.

#### [day1#parallel-run] From the announcement to the end of version 1

*After the decision*

1. **Announce** what, when, contract version
2. **Parallel run** both versions for 30 days, so consumers can compare
3. **Retire** version 1 after consumers confirm

> **Unannounced breaking delivery:** rejected by the gate, re-sent by the producer.

#### [day1#check-breaking] Minor or major?

*Checkpoint*

**Question:** H1 plans to rename `weight_lb` to `weight` and send kilograms. Its engineer calls it a minor clean-up. How do you classify it?

- A. Minor: one column, same data
- B. Breaking: a rename and a unit change; major version, notice and a parallel run
- C. Additive: the new unit is better
- D. Whatever H1 decides: it owns the data

#### [day1#lab-1-4] A breaking-change policy, tested

Lab 1.4 · 25 min

Draft the consortium's change policy (what counts as breaking, notice periods, who approves) and test it on hospital group H3's seeded version 2 extract.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D1_4_breaking_changes.ipynb)

- [ ] Draft the policy as data (6 min)
- [ ] Diff the old and new extract (7 min)
- [ ] Catch the change no schema diff shows (5 min)
- [ ] Apply the policy: version, notice, approver (5 min)
- [ ] One-page policy text (2 min)
- [ ] ✱ Stretch: Write the deprecation notice hospital group H3 should have sent

#### [day1#wrap-up] Three things to keep

*Day 1 · wrap-up*

- **Meaning fails silently.** Units and codes pass type checks. Profile the distributions and write the fix into the contract.
- **Link, do not identify.** Encodings at the producers, linkage apart from the content, link identifiers out. Measure recall and precision.
- **Change has a process.** Breaking or additive by policy; versions, notice, approval, a parallel run.

#### [day1#next] Day 2: Prepare at scale

*Next*

Thirty million rows on a laptop: read only what a question needs, absorb rows that arrive late, rebuild history, and stop one bad delivery alone. Set DS405_QUICK=1 if your laptop has less than 8 GB of free memory.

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

**87 MB**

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

#### [day2#deletes] 1,706 cancellations arrived in one day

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
 "run": {"runId": "352468d2-...", "facets": {"gate": {"invalid": 100002, "rows": 600012}}},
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

## Day 3: Synthesise and attack

Synthetic patients and encounters, measured for utility and attacked for privacy

#### [day3#title] Synthesise and attack

*SDAIA Academy · Data Preparation at Scale: Contracts, Synthetic Data and Privacy*

Day 3: Synthetic patients and encounters, measured for utility and attacked for privacy

Data Science Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DS-405

#### [day3#agenda] Synthesise and attack

*Today*

- **Session 1 · When synthetic data fits**: What synthetic data is for, what it cannot do, and when a de-identified extract or a query service fits better
- **Session 2 · Generating related tables**: Generators for a parent table and a child table that keep the relation: child counts and conditioning on the parent
- **Session 3 · Utility is measured against the analysis**: Fidelity scores against fitness for the analysis: train on synthetic, test on real, and the study's own estimate
- **Session 4 · Privacy is measured by attack**: Distance to the closest record against a holdout and membership inference, on each table and on linked records

#### [day3#review-day2] Yesterday in one decision

*Review of Day 2*

**Question:** Hospital group H1's delivery of 3 January holds 3,300 late December encounters and 1,100 January ones. The curated table is partitioned by admission month. Which partitions should the load rewrite?

- A. Only a partition for 3 January, the delivery day
- B. December and January only; the other months keep their fingerprints
- C. All thirteen months, to be safe
- D. January only; the December rows wait for the next backfill

### Session 1: When synthetic data fits

#### [day3#s1] When synthetic data fits

*Session 1*

- State what synthetic data can and cannot support
- Compare synthetic data, a de-identified extract and a query service for a request
- Record the residual risk of each option in a decision table

Course map: Day 3 of 4, session 1 of 4

#### [day3#study-tables] Two related tables, split before anyone copies anything

*The data today*

A holdout is a set of real patients kept apart from the start. The copies are made from the training patients only.

| Table | Train | Holdout |
| --- | --- | --- |
| patients (one row each) | 4,151 | 1,849 |
| encounters (one row per stay) | 9,156 | 4,102 |
| readmitted within 30 days | about 15% of stays |  |

- **What the holdout does.** It tests whether a copy is useful (session 3). It is also the "never seen" group that every attack compares with (session 4).

#### [day3#synthetic-terms] Synthetic data: new records drawn from a model of the real ones

*Words for today*

- **Generator.** The model that learns the distributions and draws the new records.
- **Fully synthetic.** Every record is generated. No row belongs to a real person, but the model learnt from real people.
- **Partially synthetic.** Real records with some columns replaced by generated values. Closer to the truth, and closer to the people.

A generator can memorise real people, so its output is tested by attack.

#### [day3#what-synthetic-is-for] What would you use a synthetic copy for, and what not?

*Synthetic data at work*

- **Good for patterns.**
  - Developing and testing code before access to real data
  - Teaching and data challenges
  - Patterns the generator was built to keep
- **Not for individuals.**
  - Exact counts, especially small ones
  - Rare groups, outliers, a named patient
  - Relationships the generator did not model

> **And not automatically private.** Privacy is a property to measure by attack, not a property of the word.

#### [day3#three-options] Three ways to answer a request for data

*The choice*

Residual risk is the risk that remains after the protection.

| Option | The requester gets | Residual risk |
| --- | --- | --- |
| **Synthetic file** | rows drawn from a model of the data | leaks if the generator memorises; analysis biased where it loses relations |
| **De-identified extract** | real rows, identifiers removed, minimum columns | still personal data; unique records can be found |
| **Query service** | answers to approved queries, never rows | small counts and subtraction can disclose; needs people to review |

#### [day3#rare-cells] How far off is a synthetic count?

*Counting in a synthetic file*

| Encounters in the real cell | Cells | Mean relative error | Lost | Invented |
| --- | --- | --- | --- | --- |
| 50 and more | 48 | 10% | 0 | 0 |
| 10 to 49 | 45 | 31% | 0 | 0 |
| 1 to 9 | 14 | 153% | 2 | 0 |
| 0 | 2 |  | 0 | 2 |

A cell is one region, diagnosis group and chronic kidney disease (CKD), yes or no. Real training data against the course's reference synthetic file.

Small cells are off by more than their own size.

#### [day3#unique-records] The names are removed. How many patients are still the only match?

*The extract*

| An acquaintance knows | Patients unique |
| --- | --- |
| sex, region | 0.0% |
| sex, year of birth, region | 4.2% |
| + nationality | 11.5% |
| + hospital group | 35.1% |

Columns that identify nobody alone and somebody together are quasi-identifiers.

#### [day3#four-requests] Four requests: the course's decisions, for you to challenge

*Which option, and why*

| Request | Option | Because |
| --- | --- | --- |
| Q1 university model development | synthetic | develop on synthetic; final fit by the consortium on real data |
| Q2 exact renal readmissions for the ministry | query service | small synthetic cells are off by 153% |
| Q3 public data challenge | synthetic | structure, not values; must pass attacks with margin |
| Q4 obstetric patients with CKD | extract | actual patients of a rare group; agreement and minimum columns |

#### [day3#check-options] Pick the option

*Checkpoint*

**Question:** The ministry asks for the number of readmissions per region and month, published on a public dashboard. Which option fits?

- A. A synthetic file the ministry counts itself
- B. A de-identified extract
- C. A query service on the real data, with small counts protected before publication
- D. The exact counts from the real data, as they are

#### [day3#lab-3-1] Four requests, three options

Lab 3.1 · 25 min

For four data requests, decide between synthetic data, a de-identified extract and a query service, with the evidence for each decision measured on the study tables.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D3_1_choose_method.ipynb)

- [ ] Read the four requests and what each needs (4 min)
- [ ] What a synthetic file gets wrong: rare cells (7 min)
- [ ] What an extract leaks: unique records (6 min)
- [ ] The decision table with residual risk (8 min)
- [ ] ✱ Stretch: Price each option in staff days and compute

### Session 2: Generating related tables

#### [day3#s2] Generating related tables

*Session 2*

- Explain why tables generated separately break the parent-child relation
- Fit a baseline generator and a conditional-tree generator to two related tables
- Check referential integrity and child counts of the synthetic tables

Course map: Day 3 of 4, session 2 of 4

#### [day3#relation-lost] Give each synthetic stay to a random synthetic patient. What changes?

*Two tables, generated apart*

| Encounters per patient | No heart failure | Heart failure (HF) |
| --- | --- | --- |
| Real | 2.14 | 3.06 |
| Random patient for each stay | 2.21 | 2.10 |

- **And.** 480 synthetic patients with no stay at all, where every real patient has at least one.

Every stay still points to a patient that exists: referential integrity holds. The relation is gone all the same.

#### [day3#two-generators] Two generators: a floor and a contender

*What the lab compares*

- **Independent baseline.** Every column drawn from its own distribution, its marginal. Perfect columns, no relationships: the floor any generator must beat.
- **Conditional trees.** Column by column: a tree fitted on the columns before it, a value copied from a random real row of the same leaf (at least 25 rows). The method of the synthpop package.

Both run on a laptop CPU in seconds. SDV's HMASynthesizer is the stretch, in Colab.

#### [day3#parent-then-children] In what order would you draw a patient and the stays?

*Two tables, one generator*

1. **1 · Patient** sex, year of birth, conditions
2. **2 · Count** the number of stays, given the patient
3. **3 · Stays** each one given the patient and its place in the history

The identifiers are new numbers. The links between them carry the relation.

#### [day3#tree-draw] Drawing one column, value by value

*Inside the tree*

1. **1 · Fit** a tree: this column from the columns before it, on real rows
2. **2 · Drop** each synthetic row into the tree: which leaf?
3. **3 · Copy** the value of a random real row in that leaf

> **Takeaway.** The leaf size is the dial: small leaves keep relations and copy people; large leaves blur both.

#### [day3#what-each-kept] What did each generator keep?

*The study's relations*

|  | Stays per HF patient | Readmission, HF ÷ not | Repeat ÷ first stay | Corr. CKD, creatinine |
| --- | --- | --- | --- | --- |
| Real | 3.06 | 2.07 | 1.69 | 0.77 |
| Independent | 2.28 | 1.16 | 0.98 | 0.00 |
| Conditional trees | 2.95 | 1.91 | 1.54 | 0.77 |

In both files every stay has a patient, and each patient's stays are numbered 1 to n.

The baseline keeps columns; the trees keep what the study needs, a little weaker.

#### [day3#check-relation] Where the child count goes

*Checkpoint*

**Question:** A colleague fits one generator to patients and another to encounters, then assigns each synthetic encounter to a random synthetic patient. What breaks first?

- A. Who comes back: stays per patient no longer depend on the patient's conditions
- B. Referential integrity: encounters with no patient
- C. The marginal distribution of each column
- D. The overall readmission rate

#### [day3#lab-3-2] Two generators for related tables

Lab 3.2 · 25 min

Fit two generators to the patient and encounter tables, an independent baseline and conditional trees that keep the parent-child relation, and check what each kept.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D3_2_relational_generators.ipynb)

- [ ] The relation: encounters per patient (4 min)
- [ ] Baseline: each column on its own (5 min)
- [ ] Conditional trees: parents with their child counts (7 min)
- [ ] Children conditioned on their parent (6 min)
- [ ] Integrity and relation checks (3 min)
- [ ] ✱ Stretch: Fit SDV's HMASynthesizer to the same tables in Colab

### Session 3: Utility is measured against the analysis

#### [day3#s3] Utility is measured against the analysis

*Session 3*

- Compute marginal and pairwise fidelity of a synthetic table
- Score analytical utility by training on synthetic and testing on real data
- Compare the study's key estimate on real and synthetic data

Course map: Day 3 of 4, session 3 of 4

#### [day3#utility-ladder] Three levels of evidence, from weakest to strongest

*Is the copy any good?*

Fidelity: how alike the data look. Utility: whether the analysis gives the same answer.

| Level | Measure | Blind to |
| --- | --- | --- |
| 1 · Column by column | distance between marginal distributions | every relation |
| 2 · Pairs of columns | gap between correlation matrices | the analysis |
| 3 · The analysis itself | a model trained on the copy, tested on real patients; the study's estimate | little that matters to this requester |

Report all three. Decide on the third.

#### [day3#fidelity-vs-fitness] How alike do the copies look?

*Levels 1 and 2, measured*

|  | Mean marginal distance | Correlation gap |
| --- | --- | --- |
| Independent | 0.015 | 0.064 |
| Conditional trees | 0.010 | 0.013 |
| Vendor: a file bought as "synthetic" | 0.000 | 0.000 |

0 is identical. Kolmogorov-Smirnov distance for numbers, total variation distance for categories.

On columns alone the baseline looks nearly perfect. Looking alike is not yet giving the same answer.

#### [day3#tstr] Does the readmission model still work?

*Level 3: the study's model*

Train on synthetic, test on real (TSTR): fit on the copy, score on the real holdout. Real to real (TRTR) is the ceiling.

> **Recap.** AUC: how well a model ranks patients by risk. 0.5 is guessing, 1.0 is perfect.

| Model trained on | AUC on the real holdout | Gap to real |
| --- | --- | --- |
| Real training data (TRTR) | 0.706 | 0 |
| Independent | 0.665 | 0.041 |
| Conditional trees | 0.705 | 0.001 |
| Vendor | 0.706 | 0.000 |

The gap is the price of training on synthetic data, for this model.

#### [day3#study-estimate] Does heart failure still double the risk?

*Level 3: the study's number*

The risk ratio: the readmission rate with heart failure, divided by the rate without.

| Data | Risk ratio | 95% interval |
| --- | --- | --- |
| Real | 2.07 | 1.84 to 2.33 |
| Independent | 1.16 | 0.96 to 1.41 |
| Conditional trees | 1.91 | 1.68 to 2.17 |

> **The baseline would publish "no clear effect".** Its interval includes 1.

#### [day3#build-then-conclude] Build on synthetic data; conclude on real data

*How the study uses it*

1. **1 · Build** the university writes and tests its code on the synthetic pair
2. **2 · Run** the consortium runs the same code on the real tables
3. **3 · Release** results only, checked before they leave

Generators tend to weaken effects, so the published estimate comes from real data.

#### [day3#check-utility] What proves utility

*Checkpoint*

**Question:** A generator's report shows every column's distribution within 2% of the real one. The university asks whether its readmission model will work. What do you answer?

- A. Yes: the distributions match
- B. Train on synthetic and test on the real training data
- C. Not known yet: train on synthetic, test on a real holdout, and compare the study's estimates
- D. No synthetic data can support a model

#### [day3#lab-3-3] Train on synthetic, test on real

Lab 3.3 · 25 min

Train the readmission model on each synthetic dataset, test it on real holdout data, and compare with fidelity scores and the study's own estimate.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D3_3_synthetic_utility.ipynb)

- [ ] Fidelity: marginals and correlations (6 min)
- [ ] Train on real, test on real: the reference (5 min)
- [ ] Train on synthetic, test on real (7 min)
- [ ] The study's estimate on each dataset (4 min)
- [ ] The utility report (3 min)
- [ ] ✱ Stretch: Repeat with a gradient-boosted model and see whether the ranking changes

### Session 4: Privacy is measured by attack

#### [day3#s4] Privacy is measured by attack

*Session 4*

- Compute distance-to-closest-record against a holdout baseline
- Run a membership-inference test and read its AUC
- Attack each synthetic table and the linked patient histories

Course map: Day 3 of 4, session 4 of 4

#### [day3#attacks] Two attacks, both against a group the generator never saw

*Privacy by attack*

Members: 1,849 training patients drawn at random, as many as the holdout has. Non-members: the holdout.

- **Distance to closest record (DCR).** For each synthetic record: is the nearest real record a member? No copying: about half the time, 0.5.
- **Membership inference.** For each real record: guess "was in training" from its distance to the nearest synthetic record. AUC 0.5 is guessing, 1.0 is certainty.

#### [day3#twins] 27% of members have an exact twin. Is that a leak?

*The first number*

- **27%** of members have an exact twin in the trees' patient table
- **21%** of non-members, never seen by the generator, have one too

Never count matches alone: compare members with non-members.

#### [day3#attack-results] The consortium's release board set its limits first. Which files pass?

*Table by table*

Limits: DCR share at most 0.55, membership AUC at most 0.60, on every table.

| Generator | Table | DCR share | Membership AUC | Passes |
| --- | --- | --- | --- | --- |
| Independent | patients / encounters | 0.49 / 0.50 | 0.52 / 0.51 | yes |
| Trees | patients / encounters | 0.52 / 0.50 | 0.55 / 0.51 | yes |
| Vendor | patients / encounters | 0.69 / 0.72 | 0.90 / 1.00 | no |

#### [day3#vendor] How did the vendor make this file?

*The label said "fully synthetic, privacy-safe"*

- **Measured.** 90% of real training encounters have a vendor record within 0.05 in scaled distance. Membership AUC on encounters: 1.00.

- The real rows
- New identifiers `V000001`…
- 1% noise on creatinine and glucose

> **"Synthetic" names a process, not a property.** Ask for the method, the holdout and the attack results per table, or run them yourself.

#### [day3#two-promises] Measured attacks and a formal guarantee are different promises

*What can you promise a patient?*

- **Measured attacks (today).** These attacks failed on this file. A stronger attacker, or a rare patient, may still succeed.
- **A generator trained with differential privacy.** Noise added by rule sets a limit, ε (epsilon), on what any one patient can change, whatever the attack. Rare cells and relations lose accuracy first.

Day 4 session 2 works with this limit.

#### [day3#check-attack] Reading an attack

*Checkpoint*

**Question:** A membership-inference test on a synthetic encounter table gives an AUC of 0.51; on the patient table, 0.88. What do you conclude?

- A. The release is safe on average
- B. Patient attributes are coarse, so the 0.88 does not matter
- C. The encounter test failed and should be re-run
- D. The patient table leaks its training patients; the release fails until it is fixed

#### [day3#lab-3-4] Attack each synthetic table

Lab 3.4 · 25 min

Run distance-to-closest-record and membership-inference tests on each synthetic table, including a vendor's file, and write the attack report.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D3_4_attack_synthetic.ipynb)

- [ ] Distances to train and to holdout (6 min)
- [ ] Distance to closest record, per table (6 min)
- [ ] Membership inference and its AUC (7 min)
- [ ] The vendor file (3 min)
- [ ] The attack report (3 min)
- [ ] ✱ Stretch: Attack the linked patient histories, not single rows

#### [day3#wrap-up] Three things to keep

*Day 3 · wrap-up*

- **Choose the option.** Synthetic for patterns; extracts for actual patients under agreement; a query service for exact counts.
- **Utility against the analysis.** Train on synthetic, test on real, and compare the study's own estimate.
- **Privacy by attack.** Per table and linked, against a holdout, with thresholds set first.

#### [day3#next] Day 4: Protect and decide

*Next*

How much a history of stays gives away, monthly statistics that protect every patient, a rate pooled without pooling records, and the release decision for the university.

## Day 4: Protect and decide

Longitudinal risk, a budget over twelve releases, pooling without pooling, and the decision

#### [day4#title] Protect and decide

*SDAIA Academy · Data Preparation at Scale: Contracts, Synthetic Data and Privacy*

Day 4: Longitudinal risk, a budget over twelve releases, pooling without pooling, and the decision

Data Science Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DS-405

#### [day4#agenda] Protect and decide

*Today*

- **Session 1 · Disclosure risk in longitudinal records**: Encounter sequences act as quasi-identifiers: risk measured with what an adversary knows, compared with the single-table estimate
- **Session 2 · Privacy budgets over many releases**: A privacy unit, a contribution bound, sequential and parallel composition, and a ledger that spends one budget over twelve monthly releases
- **Session 3 · Analysis without pooling records**: Federated analysis, secure aggregation and clean rooms: what each hides and what the result still reveals
- **Session 4 · The release decision**: A release decision a data protection officer can sign: method, lawful basis, classification, residual risk, conditions, approver

#### [day4#review-day3] Yesterday in one decision

*Review of Day 3*

**Question:** A new generator gives a TSTR AUC of 0.706, equal to the model trained on real data, and a membership AUC of 0.97 on encounters. What do you report?

- A. The best generator so far: release it
- B. Acceptable on average across the two measures
- C. The attack is unreliable when utility is this high
- D. It copies its training encounters: it fails, and its perfect utility is part of the evidence

### Session 1: Disclosure risk in longitudinal records

#### [day4#s1] Disclosure risk in longitudinal records

*Session 1*

- Measure uniqueness of encounter sequences as quasi-identifiers
- Compare longitudinal risk with the single-table estimate
- Reduce the risk by coarsening and truncation and measure the cost

Course map: Day 4 of 4, session 1 of 4

#### [day4#single-table] On one table, 4% of patients are unique

*The usual estimate*

**4.2%** of 4,151 patients unique on sex, year of birth and region

- **But the extract has a history attached.** Stays, months, diagnoses. A longitudinal record follows one person over time.

#### [day4#what-they-know] A relative knows your stays, not your record

*The adversary*

- **Facts.** Sex and year of birth: anyone who knows you.
- **Stays.** "In hospital in March for his heart, again in July": a token of month and diagnosis group per stay.
- **The test.** How many patients match the facts and have every known token? One means found.

#### [day4#history-identifies] Every known stay adds a column that few patients share

*Why a history identifies*

- On one table, risk comes from a few columns: sex, year of birth, region.
- A history adds a token for every stay: its month and its diagnosis group.
- Many patients share one token. Few share a whole sequence.

- **So measure it.** Count how many patients match what an adversary could know, for one, two and three known stays.

#### [day4#risk-by-known] How many known stays single out a patient?

*Measured on 4,151 patients*

| Known stays (month, diagnosis) | Patients with that many | Unique on stays only | + sex, year of birth |
| --- | --- | --- | --- |
| 1 | 4,151 | 0.0% | 40.1% |
| 2 | 2,809 | 12.4% | 96.6% |
| 3 | 1,395 | 90.5% | 100% |

Two stays, sex and year of birth find 97% of the patients who have two.

#### [day4#levers] Two ways to change a history before release

*Lowering the risk*

Coarsening: wider values, a decade for a year, a quarter for a month. Truncation: at most so many stays per patient.

| Release | Adversary knows | Unique |
| --- | --- | --- |
| as is | sex, year of birth, 2 stays | 96.6% |
| coarsened | sex, decade, 2 stays | 20.6% |
| coarsened | sex, decade, 3 stays | 78.0% |
| coarsened, at most 2 stays | sex, decade, 2 stays | 47.2% |

Other patients' later stays were the crowd a person hid in. Truncation dropped 24% of the stays, and made it worse. Measure every change.

#### [day4#check-longitudinal] Which number to report

*Checkpoint*

**Question:** An extract of patients with all their stays shows 4% of patients unique on sex, year of birth and region. What do you tell the release board?

- A. The risk is low: 4%
- B. The 4% ignores the stays: with two known stays nearly every patient with two is unique
- C. Release only the first two stays of each patient and the risk is solved
- D. The study identifiers are pseudonyms, so uniqueness does not matter

#### [day4#lab-4-1] Sequences as quasi-identifiers

Lab 4.1 · 25 min

Measure re-identification risk when encounter sequences act as quasi-identifiers and compare it with the single-table estimate, then coarsen and measure again.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D4_1_longitudinal_risk.ipynb)

- [ ] The single-table estimate (5 min)
- [ ] Sequences an adversary could know (7 min)
- [ ] Risk by number of known encounters (5 min)
- [ ] Coarsen and truncate, then measure again (6 min)
- [ ] The risk table (2 min)
- [ ] ✱ Stretch: Which patients stay unique after coarsening, and why

### Session 2: Privacy budgets over many releases

#### [day4#s2] Privacy budgets over many releases

*Session 2*

- Bound each person's contribution to a monthly statistic
- Charge releases by sequential composition, or by parallel composition when the groups are disjoint in people
- Allocate one budget across twelve releases and keep a ledger
- Plot error against budget and show why re-releases must be charged

Course map: Day 4 of 4, session 2 of 4

#### [day4#dp-recap] Four words of differential privacy

*Before the year of releases*

- The privacy unit is whose presence is hidden: here, a patient.
- The contribution bound is the most one unit can change the statistic.
- Laplace noise is random error added to the result. Its expected size is the bound ÷ ε.
- The privacy budget is the total ε you allow: less ε, more noise, more privacy.

New today: many releases under one budget.

#### [day4#contribution] A dashboard of readmissions: count the stays, or the patients?

*Before any noise*

- **Stays.** One patient had up to **3** readmitted stays in a month: the noise would need to cover 3.
- **Patients.** Each patient moves each month's count by at most **1**: about 140 to 200 a month in 2025.

This bound is the statistic's sensitivity: the noise is scaled to it, so a smaller bound means less noise for the same ε.

#### [day4#sequential] Each monthly count costs ε = 1/12. What does the year cost?

*Twelve releases*

- **The sum.** Twelve counts cost ε = 1. A patient can be in several of them. A thirteenth release needs more budget.
- **Sequential composition.** If the same patients can be in every release, the budgets add: ε₁ + ε₂ + … + εₖ.

The rule does not depend on the statistic: counts, means, a trained model.

#### [day4#parallel] What do seven counts cost, if nobody is in two of them?

*One month, split into groups*

| One month's counts, each at ε = 1/12 | Who is in them | Total ε |
| --- | --- | --- |
| By region of residence, 7 counts | each patient in exactly one | 1/12 |
| By hospital group, 3 counts | 1,533 of 7,021 patients (22%) seen at two or three groups | 3/12 |

Parallel composition: disjoint groups of people cost the largest share, not the sum.

Disjoint in people, not in rows. Fix the groups before you look at the data.

#### [day4#ledger] Twelve monthly counts or four quarterly ones, for the same ε = 1

*One budget for 2025*

| Allocation | Releases | ε each | Expected error |
| --- | --- | --- | --- |
| A: monthly counts | 12 | 1/12 | 12 patients (about 7%) |
| B: quarterly counts | 4 | 1/4 | 4 patients (under 1%) |

A ledger charges every release and refuses one that would overspend:

```
# file: ledger
refused: everything at once needs ε=1.0000, 0.9167 left
```

#### [day4#error-budget] The board wants half the error. What does it cost?

*Twelve monthly counts, measured*

| Yearly ε | 0.1 | 0.25 | 0.5 | 1 | 2 | 4 |
| --- | --- | --- | --- | --- | --- | --- |
| Mean absolute error, monthly count | 118.9 | 48.7 | 24.4 | 11.4 | 6.1 | 3.0 |
| Expected: 12 ÷ ε | 120 | 48 | 24 | 12 | 6 | 3 |

200 repetitions of the twelve releases per budget. The lab plots it to error_budget.png.

Error falls as one over the budget.

#### [day4#averaging] January is recomputed every night with fresh noise. What can a reader do?

*A dashboard that refreshes*

The true count, never published, is 154. The first night showed 158.0.

| Nightly copies of January, averaged | Estimate |
| --- | --- |
| 1 | 158.0 |
| 10 | 154.2 |
| 365 | 155.5 |

- **Charged to the ledger.** Twelve nights at ε = 1/12, then refused. Or store the first noisy value and serve it again: that costs nothing.

#### [day4#every-release] Which of these four spend budget?

*What counts as a release*

- A dashboard that recomputes a past month.
- A re-run after a bug fix.
- A synthetic table from a generator trained with differential privacy.
- One extra question from the ministry.

- **All four.** Every new answer that leaves the data is charged, whatever it is called.

**The ledger is the release register:** who asked, what, ε, the date. If a release is not in it, the guarantee no longer holds.

#### [day4#check-budget] The nightly dashboard

*Checkpoint*

**Question:** The ministry's dashboard recomputes every past month each night with fresh noise at ε = 1/12. The ledger is charged only once per month. What happens?

- A. Privacy improves: the noise keeps changing
- B. Nothing: each month is still released at ε = 1/12
- C. Anyone who averages the nightly values recovers the true counts; the real spend grows every night
- D. The dashboard fails when the budget runs out

#### [day4#lab-4-2] Twelve months, one budget

Lab 4.2 · 25 min

Allocate one privacy budget across twelve monthly readmission statistics with a ledger, plot error against budget, and show why a re-release must be charged.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D4_2_budget_ledger.ipynb)

- [ ] The privacy unit and the contribution bound (5 min)
- [ ] The ledger that refuses to overspend (6 min)
- [ ] Twelve releases under two allocations (6 min)
- [ ] Error against budget (5 min)
- [ ] The averaging attack on free re-releases (3 min)
- [ ] ✱ Stretch: The same releases with Gaussian noise under zero-concentrated accounting

### Session 3: Analysis without pooling records

#### [day4#s3] Analysis without pooling records

*Session 3*

- Explain federated analysis, secure aggregation and clean rooms
- Compute a pooled rate with a simulated secure-aggregation protocol
- Identify what the pooled output still discloses

Course map: Day 4 of 4, session 3 of 4

#### [day4#no-pooling] Analysis where the records stay

*Three ways*

- **Federated analysis.** The code travels to each site; only results come back.
- **Secure aggregation.** Sites send masked numbers; only their sum can be read.
- **Clean room.** A controlled environment where approved queries run on joined data and outputs are checked.

> **Each protects the inputs.** None protects the output by itself.

#### [day4#shares-masks] Masks that cancel in the sum

*Secure aggregation, step by step*

1. **1 · Agree** each pair of sites shares a random mask
2. **2 · Mask** add masks with later sites, subtract with earlier ones
3. **3 · Sum** the aggregator adds three random-looking numbers: the masks cancel

> **Result.** 2,023 readmitted of 13,258 stays: 15.26%, exact, and no site's count was ever seen.

#### [day4#dropout] H1 agrees its masks, then goes silent. Can the sum be read?

*A site is lost*

- No: two masked values arrive, and H1's masks are left in the sum.
- The survivors reveal the masks they shared with H1; the aggregator removes them: 1,369.

- **A late value is refused.** Once recovery starts, H1's masks are known, so its value could be unmasked alone.

#### [day4#output-reveals] The exact total is published: 2,023. What can H2 and H3 work out?

*After the protocol*

- **Two sites collude.** Total 2,023 minus H2's 688 and H3's 681: H1's 654, exactly.
- **A small subgroup.** Obstetric stays followed by readmission: total 17. The other two subtract theirs: H1 had 2.

> **Protect the output too:** minimum sites and people per cell, and noise on the published total (the stretch adds Laplace noise, ε = 0.5).

#### [day4#protect-what] Name what each method protects before you choose it

*Inputs and outputs*

| Method | Inputs, during the computation | The published output |
| --- | --- | --- |
| Federated analysis | yes: records stay at the sites | no |
| Secure aggregation | yes: only the sum is readable | no |
| Minimum cell sizes | no | partly: not against subtraction |
| Differential privacy on the total | no | yes, within a budget |

For the consortium's totals: secure aggregation and noise, together.

#### [day4#check-secagg] What the protocol protects

*Checkpoint*

**Question:** Three hospital groups compute a pooled readmission count by secure aggregation and publish it. Which statement is true?

- A. The aggregator never sees a site's count, but two sites together can compute the third's from the published total
- B. No one can learn anything about any site's count
- C. The published total is approximate because of the masks
- D. The aggregator must be trusted with every site's count

#### [day4#lab-4-3] A pooled rate without pooled records

Lab 4.3 · 25 min

Compute the cross-site readmission rate with a simulated secure-aggregation protocol, handle a site that drops out, and find what the result still discloses.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D4_3_secure_aggregation.ipynb)

- [ ] Each site's counts, kept at the site (4 min)
- [ ] Additive secret shares (7 min)
- [ ] Pairwise masks and the aggregator's view (6 min)
- [ ] A site drops out (5 min)
- [ ] What the total still reveals (3 min)
- [ ] ✱ Stretch: Add noise to the total before it leaves the aggregator

### Session 4: The release decision

#### [day4#s4] The release decision

*Session 4*

- Test a data request against the sharing policy and the secondary-use rules
- Write a release decision with method, residual risk, conditions and approver
- Defend the decision against the strongest objection

Course map: Day 4 of 4, session 4 of 4

#### [day4#the-request] The university's request, as it arrived

*On the board's table*

| Purpose | a 30-day readmission model for a thesis and papers; "may later be offered to hospitals" |
| --- | --- |
| Data | all patient and encounter columns, record level, 2025 |
| Access | a shared drive, open to the group's students; 24 months |
| Approval | institutional approval not attached; sent by email, not on the request form |

#### [day4#national-rules] What the request is tested against

*The national frameworks*

Secondary use: using data for a purpose other than the one it was collected for.

- **Secondary use: the applicant.** Legitimate purpose, not profit-oriented; the minimum necessary data; to the data source entity; an academic applicant through the institution with written approval; the request form.
- **Data Sharing Policy: eight principles.** Data sharing culture, single source of truth, legitimate purpose, authorized access, transparency, collective accountability, data security, ethical data use.

And the Personal Data Protection Law (PDPL): health data is sensitive; pseudonymised data remains personal data.

#### [day4#checklist] The request against the rules

*Rule by rule*

| Rule | Status |
| --- | --- |
| Academic applicant applies through the institution, with written approval | not met |
| Minimum necessary data (all columns requested; the model needs eleven features) | not met |
| Complete request form | not met |
| Authorized access, data security (a shared drive open to students) | not met |
| Legitimate purpose, transparency, collective accountability, ethical use | condition |

Five requirements fail before any question of method.

#### [day4#decision] Which method, at what risk, and on what conditions?

*The board decides*

- **Method**: the synthetic pair for development; the final model fitted by the consortium on real data from the group's code.
- **Why not an extract**: 97% unique at two known stays.
- **Utility**: AUC 0.705 against 0.706; risk ratio 1.91 inside 1.84 to 2.33.
- **Residual risk**: membership AUC 0.55 and 0.51, under 0.60.

- **Conditional approval.** Resubmission on the form, with institutional and ethics approval; an agreement naming users, purpose and term; no onward sharing; deletion confirmed. Approver: the consortium director; adviser: the data protection officer.

Written down with every number, this is the release decision record.

#### [day4#check-decision] The decision

*Checkpoint*

**Question:** The synthetic pair passes every attack. The university's request still lacks its academic authority's written approval. What does the board decide?

- A. Approve: the file is safe, so the approval is a formality
- B. Reject the request permanently
- C. Conditional approval: nothing moves until the request comes through the institution with written approval, on the form
- D. Send a de-identified extract instead, which needs no approval

#### [day4#lab-4-4] The decision for the university

Lab 4.4 · 25 min

Draft the decision for the university request (method, residual risk, conditions, approver) from the measured results, and test the request against the national rules for sharing and secondary use.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ds-405/blob/main/labs/D4_4_release_decision.ipynb)

- [ ] Read the request and the measured results (4 min)
- [ ] Test the request against the sharing principles and secondary-use rules (7 min)
- [ ] Choose the method and state the residual risk (6 min)
- [ ] Conditions and approver (5 min)
- [ ] Validate and write the record (3 min)
- [ ] ✱ Stretch: Write the strongest objection and your answer

#### [day4#wrap-up] Three things to keep

*Day 4 · wrap-up*

- **Histories identify.** Measure risk with what an adversary knows; measure every lever.
- **Budgets are accounts.** Bound each person, charge every release, cache what you publish.
- **Decide on evidence.** Rules first, then method, residual risk, conditions and a named approver.

#### [day4#next] The capstone: a release package and its defence

*Next*

Choose R-A, R-B or R-C. Contracts and pipeline, synthetic data validation, privacy method and risk, the release decision, and a repository that runs from a clone.

## Capstone: Capstone: a release package and its defence

Ten minutes each, questions included: the package, its measured results and one attack re-run live

#### [capstone#title] Capstone: a release package and its defence

*SDAIA Academy · Data Preparation at Scale: Contracts, Synthetic Data and Privacy*

Capstone: Ten minutes each, questions included: the package, its measured results and one attack re-run live

Data Science Track · 4 teaching days + capstone day · 10 min talk and demo · DS-405

#### [capstone#requests] One release package for one of three requests

*Capstone*

- **R-A · University copy.** The university partner's readmission modelling, resubmitted with approval. A synthetic pair or a code-to-data design, with its utility and attacks.
- **R-B · Public challenge.** A teaching dataset anyone can download. Must pass the attacks with margin: it is public forever.
- **R-C · Ministry dashboard.** Monthly readmission statistics for 2025 under one budget, with a ledger and small-cell rules.

Every package: contracts and pipeline, the protected or synthetic data, the utility and attack (or error) report, and the decision record.

#### [capstone#agenda] How the presentations run

*Capstone*

- **Expectations and final prep**: the rubric, a last rehearsal, then the first presentations
- **Presentations**: ten minutes each, questions and the attack re-run included
- **Review and closing**: peer feedback, the trainer's review, what next

#### [capstone#rubric] The rubric

*How presentations are scored*

| Item | Value |
| --- | --- |
| Contracts and pipeline | 25% |
| Synthetic data validation | 25% |
| Privacy method and risk | 25% |
| Release decision | 15% |
| Reproducibility | 10% |

> **Show results from at least two measured runs.** A claim without a number is a plan, not a result.

#### [capstone#format] 10 minutes for each defence, questions included

*Format*

- **1 · The request.** Which one, what it needs exactly, and the rules it was tested against.
- **2 · The package.** Method, utility and risk numbers, the decision and its conditions.
- **3 · The live attack.** The assessor names a table; you re-run one attack on it from your repository.

> **Peer feedback.** After each defence, everyone writes one strength, one question and one suggestion.

#### [capstone#running-order] Who presents when

*Running order*

| # | Presenter | Project |
| --- | --- | --- |
| 1 |  |  |
| 2 |  |  |
| 3 |  |  |
| 4 |  |  |
| 5 |  |  |
| 6 |  |  |
| 7 |  |  |
| 8 |  |  |

#### [capstone#final-prep] Final prep · 20 minutes

*Before the first presentation*

Rehearse once, record a backup, try the demo on this screen.

#### [capstone#now-presenting] Defence, questions included

*Now presenting*

#### [capstone#review] What the presentations showed

*Trainer review*

- **Strongest patterns.** What several projects got right.
- **Common gaps.** What most projects would fix next.
- **One surprise.** Something nobody expected.

#### [capstone#what-next] Keep going

*After the course*

- **Follow-up task, within four weeks:** pick one release your organisation made this year and write its decision record as in Lab 4.4
- **Send the trainer** the record, with the residual risk as a measured number, or a line that says it was never measured; remove names and restricted details
- **Your project stays yours:** keep it reproducible and add the next improvement you named today
- **Next in the Academy:** DS-309 goes deeper into privacy on a single table, DS-311 into data contracts and gates

#### [capstone#thanks] Thank you

*SDAIA Academy*

Data Preparation at Scale: Contracts, Synthetic Data and Privacy
