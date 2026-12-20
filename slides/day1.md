---
course: "Data Preparation at Scale: Contracts, Synthetic Data and Privacy"
code: "DS-405"
version: "2027.4.1"
deck: "day1"
day: 1
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ds-405/slides/day1.html"
---

# Data Preparation at Scale: Contracts, Synthetic Data and Privacy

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
