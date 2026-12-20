# /// script
# requires-python = ">=3.12"
# dependencies = ["polars>=2.0", "numpy>=2.0", "pyyaml>=6.0", "psutil>=7.0"]
# ///
# %% [markdown]
# # Lab 1.3 · Linkage without sharing identifiers
#
# Day 1 · Session 3 (Privacy-preserving linkage across producers) · 25 min.
#
# The readmission study needs to know that the patient discharged by hospital group H2 on Monday
# is the one hospital group H3 admitted on Friday. No identifier may leave a producer. You start from the exact keyed hash
# (already written), then let each producer encode its patients into **Bloom filters** that a
# linkage unit can compare approximately, link them by Dice similarity, return **link identifiers**
# instead of encodings, and finally attack a careless encoding design with nothing but frequencies.
#
# **Reference state.** `data/producers/*.csv` and `data/truth/person_map.csv` (which local patient
# is which synthetic person: only the course has this; a real linkage never does). Nothing from
# another lab.
#
# **Tasks**
# - [ ] 1 · The exact keyed hash, measured (3')
# - [ ] 2 · Encode each patient into a Bloom filter at the producer (7')
# - [ ] 3 · Link by Dice similarity at the linkage unit and choose a threshold (6')
# - [ ] 4 · Return link identifiers, not encodings (4')
# - [ ] 5 · A frequency attack on single-field encodings (5')
# - [ ] ✱ Stretch · The same patient under another project's key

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

import functools
import hashlib
import hmac
import itertools
import re
from collections import Counter, defaultdict

import numpy as np
import polars as pl
import consortium as U

# Who each local patient is at each producer: identifier, name, birth date and sex as each desk typed them.
SPEC = {"H2": ("h2_encounters.csv", "patient_id", "national_id", "full_name", "birth_date", "%Y-%m-%d", "sex", {"M": "M", "F": "F"}),
        "H3": ("h3_encounters.csv", "MRN", "NationalID", "PatientName", "DOB", "%d/%m/%Y", "Gender", {"Male": "M", "Female": "F"}),
        "H1": ("h1_encounters.csv", "pt_id", "nid", "name", "dob", "%Y%m%d", "sex", {"1": "M", "2": "F"})}


def identities(p: str) -> pl.DataFrame:
    f, lid, nid, name, dob, fmt, sex, codes = SPEC[p]
    df = U.load("producers/" + f)
    return df.select(pl.lit(p).alias("producer"), pl.col(lid).alias("local_id"), pl.col(nid).alias("nid"),
                     pl.col(name).alias("name"), pl.col(dob).str.to_date(fmt).alias("birth_date"),
                     pl.col(sex).replace_strict(codes).alias("sex")).unique("local_id").sort("local_id")


def norm_nid(s: str | None) -> str | None:
    """Recall: Arabic-Indic digits to ASCII, digits only, exactly ten digits or nothing."""
    d = re.sub(r"[^0-9]", "", (s or "").translate(U.ARABIC_INDIC))
    return d if len(d) == 10 else None


def norm_name(s: str | None) -> str | None:
    """Recall: lower case, letters only, so that spacing and case variants agree."""
    return None if s is None else re.sub(r"[^a-z]", "", s.lower())


IDS = pl.concat([identities(p) for p in SPEC])
ROWS = IDS.to_dicts()
TRUTH = U.load("truth/person_map.csv")
PERSON = dict(zip(zip(TRUTH["producer"], TRUTH["local_patient_id"]), TRUTH["person_id"]))
by_person = defaultdict(list)
for r in ROWS:
    by_person[PERSON[(r["producer"], r["local_id"])]].append(r)
TRUE_PAIRS = {tuple(sorted((a["local_id"], b["local_id"])))
              for rs in by_person.values() for a, b in itertools.combinations(rs, 2) if a["producer"] != b["producer"]}
print(IDS.group_by("producer").len().sort("producer"), len(TRUE_PAIRS), "true cross-producer pairs")

# A demonstration key for the synthetic case. A real key is generated per project, shared
# by the producers only, never given to the linkage unit or the analysts, and never written in a
# notebook.
PROJECT_KEY = bytes.fromhex("5ea1ed0f" * 8)


def score(pred: set, truth: set = TRUE_PAIRS) -> dict:
    tp = len(pred & truth)
    return {"linked_pairs": len(pred), "correct": tp,
            "precision": round(tp / max(len(pred), 1), 4), "recall": round(tp / max(len(truth), 1), 4)}


# %% [markdown]
# ## 1 · The exact keyed hash, measured (3')
#
# A keyed hash turns an identifier into a fixed code with a secret key: HMAC-SHA-256 of the
# normalised identifier under a project key that the analysts never hold. Run it and read its
# score. Nothing to write here.

# %%
def exact_key(r: dict, key: bytes = PROJECT_KEY) -> str | None:
    v = norm_nid(r["nid"])
    return None if v is None else hmac.new(key, v.encode(), hashlib.sha256).hexdigest()[:32]


groups = defaultdict(list)
for r in ROWS:
    groups[exact_key(r)].append(r)
EXACT = {tuple(sorted((a["local_id"], b["local_id"])))
         for k, rs in groups.items() if k for a, b in itertools.combinations(rs, 2) if a["producer"] != b["producer"]}
rows = [{"method": "exact keyed hash of the identifier", **score(EXACT)}]
print(rows[0])
U.check(rows[0]["precision"] == 1.0 and rows[0]["recall"] < 1.0,
        "exact keys never link strangers here, and they miss every pair with a mistyped identifier")

# %% [markdown]
# 🔍 The missed pairs are typing errors: a transposed digit makes a different hash. An exact key
# cannot be "almost equal". Approximate matching needs an encoding in which similar inputs stay
# similar.

# %% [markdown]
# ## 2 · Encode each patient into a Bloom filter at the producer (7')
#
# A **Bloom filter** here is a row of 1,000 bits, all zero at first. Split each field into
# **bigrams** (pairs of neighbouring characters, with `_` added at both ends), and for each bigram
# set `k` bits whose positions come from a keyed hash. Two records that share most bigrams share
# most bits, so a typing error changes a few bits, not the whole encoding. All fields go into **one**
# filter per patient (a record-level encoding): identifier bigrams with `k = 20`, name and birth
# date bigrams with `k = 10`, sex with `k = 5`.
#
# ✏️ **Exercise** · Write `encode(r)`: return the 1,000 bits as a NumPy array of booleans. Use
# `bigrams` and `positions`; prefix each token with its field (`"id:"`, `"nm:"`, `"db:"`, `"sx:"`)
# so that the same two characters in two fields set different bits.

# %%
L = 1000
K = {"id": 20, "nm": 10, "db": 10, "sx": 5}


def bigrams(s: str) -> list[str]:
    s = f"_{s}_"
    return [s[i:i + 2] for i in range(len(s) - 1)]


@functools.lru_cache(maxsize=None)
def positions(token: str, k: int, key: bytes = PROJECT_KEY) -> tuple[int, ...]:
    """k bit positions for one token, from a keyed hash (double hashing)."""
    d = hmac.new(key, token.encode(), hashlib.sha256).digest()
    h1, h2 = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:16], "big") | 1
    return tuple((h1 + i * h2) % L for i in range(k))


def encode(r: dict, key: bytes = PROJECT_KEY) -> np.ndarray:
    # BEGIN SOLUTION
    bits = np.zeros(L, dtype=bool)
    fields = {"id": norm_nid(r["nid"]) or "", "nm": norm_name(r["name"]) or "",
              "db": r["birth_date"].isoformat(), "sx": None}
    for f, value in fields.items():
        tokens = [r["sex"]] if f == "sx" else bigrams(value)
        for t in tokens:
            bits[list(positions(f"{f}:{t}", K[f], key))] = True
    return bits
    # END SOLUTION


# %%
try:
    BITS = np.stack([encode(r) for r in ROWS])
except NotImplementedError:
    def encode(r, key=PROJECT_KEY):
        bits = np.zeros(L, dtype=bool)
        for f, value in {"id": norm_nid(r["nid"]) or "", "nm": norm_name(r["name"]) or "", "db": r["birth_date"].isoformat()}.items():
            for t in bigrams(value):
                bits[list(positions(f"{f}:{t}", K[f], key))] = True
        bits[list(positions("sx:" + r["sex"], K["sx"], key))] = True
        return bits
    BITS = np.stack([encode(r) for r in ROWS])
PACKED = np.packbits(BITS, axis=1)
ONES = BITS.sum(1)
print(f"{BITS.shape[0]:,} encodings; bits set per patient: median {int(np.median(ONES))} of {L}")
U.check(200 < np.median(ONES) < 600, "about a third of the bits are set: dense enough to compare, sparse enough to tell apart")

# %% [markdown]
# ## 3 · Link by Dice similarity at the linkage unit and choose a threshold (6')
#
# The linkage unit receives encodings only. It compares two filters with the **Dice coefficient**:
# `2 × (bits set in both) / (bits set in the first + bits set in the second)`, 1 for identical
# filters. To avoid comparing every pair, it compares only patients in the same **block**: here a
# keyed hash of the birth year, which the producers send beside the filter.
#
# ✏️ **Exercise** · `dice_block(P)`: given the packed filters of one block (`uint8`, one row per
# patient), return the square matrix of Dice coefficients. `np.bitwise_count` counts the bits of
# each byte.

# %%
def dice_block(P: np.ndarray) -> np.ndarray:
    # BEGIN SOLUTION
    inter = np.bitwise_count(P[:, None, :] & P[None, :, :]).sum(axis=2)
    ones = np.bitwise_count(P).sum(axis=1)
    return 2 * inter / (ones[:, None] + ones[None, :])
    # END SOLUTION


# %%
YEAR = np.array([r["birth_date"].year for r in ROWS])
PROD = np.array([r["producer"] for r in ROWS])
LOCAL = np.array([r["local_id"] for r in ROWS])


def candidate_pairs() -> pl.DataFrame:
    out = []
    for y in np.unique(YEAR):
        idx = np.where(YEAR == y)[0]
        D = dice_block(PACKED[idx])
        a, b = np.triu_indices(len(idx), 1)
        keep = PROD[idx][a] != PROD[idx][b]
        ia, ib = idx[a][keep], idx[b][keep]
        out.append(pl.DataFrame({"a": LOCAL[ia], "b": LOCAL[ib], "dice": D[a, b][keep]}))
    df = pl.concat(out)
    lo, hi = pl.min_horizontal("a", "b"), pl.max_horizontal("a", "b")
    return df.select(lo.alias("a"), hi.alias("b"), "dice")


try:
    CAND = candidate_pairs()
except NotImplementedError:
    def dice_block(P):
        inter = np.bitwise_count(P[:, None, :] & P[None, :, :]).sum(axis=2)
        ones = np.bitwise_count(P).sum(axis=1)
        return 2 * inter / (ones[:, None] + ones[None, :])
    CAND = candidate_pairs()
pairs_at = lambda t: {(a, b) for a, b in CAND.filter(pl.col("dice") >= t).select("a", "b").iter_rows()}
threshold_table = pl.DataFrame([{"threshold": t, **score(pairs_at(t))} for t in (0.70, 0.75, 0.80, 0.85, 0.90, 1.00)])
print(f"{CAND.height:,} comparisons inside birth-year blocks, instead of {len(ROWS) * (len(ROWS) - 1) // 2:,} without blocking")
print(threshold_table)
truth_d = CAND.join(pl.DataFrame(sorted(TRUE_PAIRS), schema=["a", "b"], orient="row"), on=["a", "b"])
print("Dice of true pairs, lowest:", round(truth_d["dice"].min(), 3),
      "| highest Dice of a false pair:", round(CAND.join(truth_d, on=["a", "b"], how="anti")["dice"].max(), 3))

# %% [markdown]
# ✏️ **Exercise** · Choose the threshold you would run. Write it in `THRESHOLD` and say in one
# sentence why, using the two numbers just printed.

# %%
try:
    # BEGIN SOLUTION
    THRESHOLD = 0.85  # true pairs start at about 0.88 and the closest strangers stop below 0.80: 0.85 sits in the gap
    # END SOLUTION
except NotImplementedError:
    THRESHOLD = 0.85
LINKED = pairs_at(THRESHOLD)
rows.append({"method": f"Bloom filter, Dice >= {THRESHOLD}", **score(LINKED)})
match_table = pl.DataFrame(rows)
print(match_table)
U.check(match_table["recall"][1] > match_table["recall"][0], "approximate matching recovers the pairs with a mistyped identifier")
U.check(match_table["precision"][1] >= 0.99, "and links (almost) no strangers")

# %% [markdown]
# 🔍 The planted look-alike pairs share name, birth date and sex. Their identifiers differ in
# almost every bigram, so their Dice stays below 0.77; the closest strangers of all reach 0.80.
# That is why the identifier gets twice the bits of the other fields.

# %% [markdown]
# ## 4 · Return link identifiers, not encodings (4')
#
# The **separation principle**: the linkage unit sees identifying encodings and no clinical
# content; the analysts see clinical content and no identifying data. So the linkage unit returns
# only `(producer, local_id, link_id)`. A link identifier is a random number per person **for this
# project**, so it carries nothing back to the identifier.
#
# ✏️ **Exercise** · `link_map(pairs)`: group the linked pairs into persons (a patient linked to two
# others is one person with all of them) and give each group, and each unlinked patient, a link
# identifier `L` followed by six digits, drawn at random with `RNG`.

# %%
RNG = np.random.default_rng(U.SEED)


def link_map(pairs: set) -> pl.DataFrame:
    # BEGIN SOLUTION
    parent = {lid: lid for lid in LOCAL}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in sorted(pairs):
        parent[find(a)] = find(b)
    roots = sorted({find(x) for x in LOCAL})
    codes = RNG.choice(10 ** 6, size=len(roots), replace=False)
    lid = {r: f"L{c:06d}" for r, c in zip(roots, codes)}
    return pl.DataFrame({"producer": PROD, "local_id": LOCAL, "link_id": [lid[find(x)] for x in LOCAL]})
    # END SOLUTION


# %%
try:
    LINKS = link_map(LINKED)
except NotImplementedError:  # the safety net: connected components by a person key the linkage unit derives
    adj = defaultdict(set)
    for a, b in LINKED:
        adj[a].add(b)
        adj[b].add(a)
    comp = {}
    for start in LOCAL:
        if start in comp:
            continue
        stack = [start]
        while stack:
            x = stack.pop()
            if x not in comp:
                comp[x] = start
                stack.extend(adj[x])
    roots = sorted(set(comp.values()))
    code = dict(zip(roots, RNG.choice(10 ** 6, size=len(roots), replace=False)))
    LINKS = pl.DataFrame({"producer": PROD, "local_id": LOCAL, "link_id": [f"L{code[comp[x]]:06d}" for x in LOCAL]})
out = U.lab_dir("D1_3") / "link_map.csv"
LINKS.write_csv(out)
persons = LINKS["link_id"].n_unique()
print(LINKS.head(4), f"\n{persons:,} persons among {LINKS.height:,} local patients; written to {out.name}")
U.check(set(LINKS.columns) == {"producer", "local_id", "link_id"}, "the output holds no encoding, name, birth date or identifier")
U.check(persons < LINKS.height, "patients seen at two or three groups share one link identifier")

# %% [markdown]
# ## 5 · A frequency attack on single-field encodings (5')
#
# Suppose a careless design encodes **each field in its own filter** and sends them to the linkage
# unit. Equal values give equal filters. An attacker who sees the filters and holds a public table of
# how common each family name is (a census table, a telephone book) can match them by rank: the most
# frequent filter is the most frequent name. Here a fourth register of 5,000 patients has family
# names with a realistic, skewed frequency, and the attacker knows the public ranking.
#
# ✏️ **Exercise** · `rank_attack(filters, public_ranking)`: count identical filters, sort them from
# most to least frequent, and guess that the i-th most frequent filter is the i-th name of the public
# ranking. Return a dictionary from filter (bytes) to guessed name.

# %%
names = [f"al-fulani-{a}{b}" for a in "abcdefgh" for b in "abcdefgh"][:60]
weights = 1 / np.arange(1, 61) ** 1.1
REG = np.random.default_rng(U.SEED + 13).choice(names, size=5000, p=weights / weights.sum())
PUBLIC_RANKING = [n for n, _ in Counter(np.random.default_rng(U.SEED + 14).choice(names, size=200_000, p=weights / weights.sum())).most_common()]


def field_filter(value: str) -> bytes:
    bits = np.zeros(L, dtype=bool)
    for t in bigrams(value):
        bits[list(positions("fam:" + t, 15))] = True
    return np.packbits(bits).tobytes()


FILTERS = [field_filter(v) for v in REG]


def rank_attack(filters: list[bytes], public_ranking: list[str]) -> dict:
    # BEGIN SOLUTION
    ranked = [f for f, _ in Counter(filters).most_common()]
    return dict(zip(ranked, public_ranking))
    # END SOLUTION


# %%
try:
    guess = rank_attack(FILTERS, PUBLIC_RANKING)
except NotImplementedError:
    guess = dict(zip([f for f, _ in Counter(FILTERS).most_common()], PUBLIC_RANKING))
right = sum(guess.get(f) == v for f, v in zip(FILTERS, REG))
top10 = set(PUBLIC_RANKING[:10])
right_top = sum(guess.get(f) == v for f, v in zip(FILTERS, REG) if v in top10)
n_top = sum(v in top10 for v in REG)
record_counts = Counter(PACKED[i].tobytes() for i in range(len(ROWS)))
attack = {"field_level_distinct_filters": len(set(FILTERS)), "records": len(REG),
          "names_revealed": right, "share_revealed": round(right / len(REG), 3),
          "share_revealed_top10_names": round(right_top / n_top, 3),
          "record_level_distinct_filters": len(record_counts), "record_level_largest_group": max(record_counts.values())}
print(attack)
U.check(attack["share_revealed_top10_names"] > 0.8, "single-field filters of common names are read by rank alone")
U.check(attack["record_level_largest_group"] <= 3,
        "a record-level filter repeats only for one person seen at up to three groups: no name frequencies to rank")

# %% [markdown]
# 🔍 The attack never needed the key. Record-level encoding removes this simple attack, and
# published work shows that cleverer pattern attacks on bigram filters still exist: hardening
# (salting with another field, balancing, folding) reduces but does not remove the risk. The filters
# are therefore personal data, held only by the linkage unit, deleted after linkage, never released.

# %% [markdown]
# ## ✱ Stretch · The same patient under another project's key
#
# Encode the first ten patients with another project's key and compute their Dice coefficient with
# their own encodings under this project's key. What does a low value mean for joining two projects'
# data?

# %%
def cross_project() -> list[float]:
    # BEGIN SOLUTION
    other = bytes.fromhex("0b5e55ed" * 8)
    A = np.packbits(np.stack([encode(r) for r in ROWS[:10]]), axis=1)
    B = np.packbits(np.stack([encode(r, other) for r in ROWS[:10]]), axis=1)
    inter = np.bitwise_count(A & B).sum(1)
    return [round(float(x), 2) for x in 2 * inter / (np.bitwise_count(A).sum(1) + np.bitwise_count(B).sum(1))]
    # END SOLUTION


try:
    print(cross_project())
except NotImplementedError:
    print("Stretch not attempted.")

# %% [markdown]
# ## Checkpoint
#
# 1. Why can a Bloom filter link a patient whose identifier was mistyped, when a keyed hash cannot?
# 2. What does the linkage unit return to the analysts, and what does it never return?
# 3. Why did single-field filters fall to an attacker who never had the key?
#
# <details><summary>Answers</summary>
#
# 1. A typing error changes a few bigrams, so a few bits; the Dice coefficient stays high. A hash of the whole value changes completely.
# 2. Link identifiers per producer and local patient. Never the encodings, the identifiers or the similarity scores, which would let analysts re-run the linkage or attack it.
# 3. Equal values give equal filters, so frequencies survive the key. With a public frequency table the ranks give the names away.
# </details>
#
# **Carry forward.** `artifacts/D1_3/link_map.csv`. Days 3 and 4 use the study tables, which already
# carry pseudonymous identifiers.
