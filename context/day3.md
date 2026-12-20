---
course: "Data Preparation at Scale: Contracts, Synthetic Data and Privacy"
code: "DS-405"
version: "2027.4.1"
deck: "day3"
day: 3
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ds-405/slides/day3.html"
---

# Data Preparation at Scale: Contracts, Synthetic Data and Privacy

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
