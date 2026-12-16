# 00. The journey through Milestone 3

*Start here. One trip through the whole of M3, in the exact order the computer runs it.*

## How to use this guide

Think of M3 as a **country**. Your trip follows the road the data travels, from the first
notebook cell to the final results table.

| Travel word | What it means in code |
|---|---|
| **Region** | A stage of the pipeline (getting data, cleaning it, training…) |
| **House** | A file, e.g. `data.py` |
| **Family member** | A function or class living in that file, e.g. `sample_fineweb` |
| **Their job** | What the function does |
| **Their belief** | *Why* it was written this way: the design choice and the reason |
| **Their neighbours** | Which function it calls next, or who calls it |

Whenever a basic programming idea appears for the first time, there's a **🪧 Signpost** box
that explains it from zero. Skip it if you already know it.

## The route map

```
 STOP 1  The launch pad ........ Colab notebook cells 1–2, pyproject.toml
 STOP 2  The command centre .... cli.py, configs/m3.toml, ExperimentConfig
 STOP 3  The library ........... data.py              (get 60,000 pages)
 STOP 4  The sorting office .... variants.py          (exam + 3 piles)
 STOP 5  The translation bureau  tokenizer.py         (text → numbers)
 STOP 6  The warehouse ......... end of prepare()     (save everything to disk)
 STOP 7  The brain factory ..... model.py             (build the student)
 STOP 8  The school ............ train.py             (the student studies, then sits the exam)
 STOP 9  The records office .... reproducibility.py   (seeds, RunRecord)
 STOP 10 The results hall ...... summarise()          (the final table)
```

Notebook Step 1 (`prepare`) covers stops 2–6. Step 2 (`train`) covers stops 2, 7, 8 and 9.
Step 3 (`summarise`) covers stops 2 and 10.

---

# STOP 1: The launch pad (Colab + `pyproject.toml`)

## Where we are
Before any of our code can run, we need a computer with a GPU, a copy of the code, and the
libraries the code depends on. Colab provides the computer; notebook cells 1 and 2 do the rest.

### 🪧 Signpost: what is a "library"?
A **library** (or **package**) is code someone else wrote, which we reuse instead of
writing it ourselves. `torch` (PyTorch) is a library for neural networks; `numpy` is one for
working with lists of numbers. `import torch` means "load that library so I can use it".

## House: notebook cell 1 (Google Drive)
- **Job:** connect your Google Drive as a folder at `/content/drive`.
- **Belief:** *"Colab forgets everything when it disconnects."* So anything valuable (the
  prepared data, the run results) must live somewhere permanent. Drive is that place.
- **Who it talks to:** cell 2 uses the `SAVE` path it defines.

## House: notebook cell 2 (get code, install, connect folders)
1. `git clone … || git pull` → download our repository (or update it if it's already there).
2. `%cd /content/dedupbench` → step inside it.
3. `pip install -q -e .` → install our project. **This reads `pyproject.toml`** (next house).
4. `mkdir` + `ln -s` → make `data/` and `experiments/` shortcuts that point into Drive.
5. `nvidia-smi` → confirm we got a GPU (`Tesla T4, 15360 MiB`).

## House: `pyproject.toml` (the project's ID card)
Every Python project has an ID card that says what it is called, what it needs, and what
commands it provides.

```toml
[project]
name = "dedupbench"
requires-python = ">=3.11"
dependencies = [
    "fsspec>=2024.6",        # a common way to open files anywhere (disk, web, Hugging Face)
    "huggingface-hub>=0.24", # talk to Hugging Face, where FineWeb lives
    "numpy>=2.0",            # fast arrays of numbers
    "pyarrow>=17.0",         # read Parquet files (FineWeb's format)
    "tokenizers>=0.20",      # build and run the BPE tokenizer
    "torch>=2.4",            # neural networks + GPU
]

[project.scripts]
dedupbench = "dedupbench.cli:main"
```
- **Family member: `dependencies`.** The shopping list. `pip` installs each one.
  `>=2.0` means "version 2.0 or newer".
- **Family member: `[project.scripts]`.** This one line **creates the `dedupbench`
  command**. It says: when someone types `dedupbench`, run the function `main` inside
  the file `dedupbench/cli.py`. That's how the notebook can just type
  `dedupbench prepare …`.
- **Belief:** *"Write down everything the project needs, so anyone can install it with one
  command."* Without this, every user would have to guess which libraries to install.

**Next on the road:** the notebook types `dedupbench prepare --config configs/m3.toml`,
which takes us to `cli.py`'s `main`.

---

# STOP 2: The command centre (`cli.py`, `configs/m3.toml`, `ExperimentConfig`)

## Where we are
Every one of the three notebook steps enters the program through the **same door**:
`main()` in `cli.py`. It reads what you typed, loads the settings, and sends you to the
right department.

### 🪧 Signpost: what is a function?
A **function** is a named recipe. You define it once with `def name(inputs):` and then
**call** it as often as you like with `name(values)`. It can **return** a result.
```python
def double(x):
    return x * 2
double(5)   # → 10
```

### 🪧 Signpost: CLI, arguments, flags
A **CLI** (command-line interface) is a program you run by typing. In
`dedupbench train --config configs/m3.toml --all`:
`train` is a **subcommand** (which job), and `--config …` and `--all` are **flags**
(options). Some flags carry a value (`--config` takes a file path), others are on/off
switches (`--all`).

## House: `cli.py`

### Family member: `build_parser()`
- **Job:** describe which commands and flags exist, so typed words can be understood.
- How it looks (shortened):
  ```python
  parser = argparse.ArgumentParser(prog="dedupbench", ...)
  commands = parser.add_subparsers(dest="command")
  add("prepare", ...)                     # dedupbench prepare --config FILE
  train = add("train", ...)               # dedupbench train --config FILE ...
  train.add_argument("--variant", choices=VARIANTS)   # raw / exact / minhash
  train.add_argument("--seed", type=int)
  train.add_argument("--all", action="store_true")    # on/off switch
  train.add_argument("--device")                       # cuda or cpu
  add("summarise", ...)                   # dedupbench summarise --config FILE
  ```
- `argparse` is Python's built-in tool for reading command-line words. `choices=VARIANTS`
  means it rejects anything except `raw`, `exact`, `minhash`. `type=int` turns the text
  `"0"` into the number `0`.
- **Belief:** *"Reject bad input at the door, with a clear message."* A typo like
  `--variant minhsh` is refused immediately, instead of failing 10 minutes later.

### Family member: `main(argv)`, the receptionist
```python
args = parser.parse_args(argv)          # understand what was typed
if args.command is None:                # typed just "dedupbench"? show help
    parser.print_help(); return 0
logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(message)s", ...)
logging.getLogger("dedupbench").setLevel(logging.INFO)
config = ExperimentConfig.load(args.config)      # read configs/m3.toml
if args.command == "prepare":   print(json.dumps(prepare(config), indent=2))
elif args.command == "train":   ... run(...) for each job ...
else:                           print(summarise(config.runs_dir))
```
- **Logging lines.** Set up the timestamped messages (`18:21:17 step 183/1831…`).
  The **belief** is *"show our progress, hide other libraries' chatter"*: only messages from
  `dedupbench` are shown at the INFO level, and everything else only if it's a warning.
  (This is what removed the flood of HTTP lines.)
- **The `train` branch:**
  ```python
  if args.all:
      jobs = [(v, s) for s in config.seeds for v in VARIANTS]
  ```
  Build the to-do list: for each seed (0, 1, 2), for each pile (raw, exact, minhash), giving
  9 jobs. Then, for each job:
  ```python
  if args.all and (config.runs_dir / f"{config.name}-{variant}-seed{seed}.json").exists():
      print("... already complete, skipping"); continue
  record = run(config, variant, seed, device=args.device)
  ```
  **Belief:** *"never redo finished work."* If the result file for this job already exists,
  skip it. That's why a disconnected Colab can just re-run.

### 🪧 Signpost: list comprehension
`[(v, s) for s in seeds for v in VARIANTS]` is a compact way to build a list. It's the same as:
```python
jobs = []
for s in seeds:
    for v in VARIANTS:
        jobs.append((v, s))
```
`(v, s)` is a **tuple**: a small fixed group of values, here a pair.

## House: `configs/m3.toml` (the settings sheet)
Every number that controls the experiment lives here, in one place: how many pages, the
dedup threshold, model size, training length. **Belief:** *"settings are data, not code."*
To try a different setting you edit one line here, and the run record later stores exactly
which settings were used.

## House: `ExperimentConfig` (in `experiment.py`)
### 🪧 Signpost: class and dataclass
A **class** is a blueprint for an object that bundles data (and sometimes functions). A
**dataclass** is a class that just *holds named values*, like a labelled form:
```python
@dataclass(frozen=True)
class DataConfig:
    pool_size: int = 60_000
    validation_size: int = 2_000
    threshold: float = 0.5
    vocab_size: int = 8192
```
`pool_size: int = 60_000` means: a field called `pool_size`, which must be a whole number
(`int`), defaulting to 60,000. `frozen=True` means the form can't be edited after it's filled
in, so no code can secretly change a setting mid-run. The `@dataclass` line above the class
is a **decorator**: it adds behaviour to the class automatically.

- **Family members:** `DataConfig`, `ModelConfig` (in `model.py`), `TrainConfig`
  (in `train.py`), all gathered inside `ExperimentConfig` together with `name`,
  `data_dir`, `runs_dir`, `seeds`.
- **`ExperimentConfig.load(path)`** reads the TOML file with Python's built-in `tomllib`,
  then fills each form: `DataConfig(**raw["data"])`. The `**` unpacks a dictionary into
  named fields: `{"pool_size": 60000}` becomes `pool_size=60000`. A misspelt setting raises an
  error straight away. **Belief:** *"a typo in settings should stop the run, not be ignored."*

**Next on the road:** for `prepare`, `main` calls `prepare(config)` in `experiment.py`.
Its first act is to visit the library.

---

# STOP 3: The library (`data.py`)

## Where we are
`prepare()` needs 60,000 real web pages. It calls `sample_fineweb(60_000)`.

## The landscape: FineWeb
- **Hugging Face** is a website that hosts datasets. **FineWeb** is a cleaned collection of
  web pages from **Common Crawl**, a project that downloads the public web every month or so.
  Each monthly download is called a **dump**.
- We use the `sample-10BT` subset: about 10 billion tokens, stored as **15 Parquet files**.
- **Parquet** stores a table cleverly:
  1. **Columns are stored separately**, so you can read just the `text` column and skip
     `url`, `date` and the rest.
  2. **Rows are grouped into "row groups"**, blocks of consecutive rows that can be read on
     their own. Our 15 files contain **14,874 row groups**.
- Pages inside a file are roughly in dump order, so neighbouring pages come from the
  same month.

## House: `data.py`

### Family member: the constants
```python
FINEWEB_FILES = "datasets/HuggingFaceFW/fineweb/sample/10BT/*.parquet"
SAMPLE_SEED = 42
DOCS_PER_ROW_GROUP = 500
```
Fixed settings in CAPITALS (a naming habit for "don't change me"). `*` in the path is a
**wildcard** meaning "any name", so it matches all 15 files.

### Family member: `peak_memory_gb()`
- **Job:** ask the operating system "what's the most memory this program has used?"
- **Belief:** *"if memory might be a problem, measure it and print it."* This is what printed
  `(peak memory 1.0 GB)` in your log. It exists because of the crash story (note 10).

### Family member: `sample_fineweb(n, *, seed, docs_per_row_group, filesystem, pattern)`
**Job:** return `n` page texts, picked fairly from all over FineWeb, in random order.

**Belief 1:** *"Spread the sample out."* Taking the first 60,000 rows would give one month of
the web. Taking ≤500 pages from each of ~120 random row groups gives many months.
**Belief 2:** *"Hold only one block in memory at a time."* The old method crashed from
memory; this one can't grow.
**Belief 3:** *"Same seed, same sample."* So the experiment can be repeated exactly.

Walking through it:
```python
if n < 1: raise ValueError(...)
```
**Guard checks:** refuse nonsense input (asking for 0 pages) with a clear error.

```python
fs = filesystem or HfFileSystem()
paths = sorted(fs.glob(pattern))
```
`HfFileSystem()` lets us treat Hugging Face like a folder. `glob` lists the files matching
the pattern, and `sorted` puts them in a fixed order. (`filesystem or …` means "use the
filesystem given to me; if none was given, use Hugging Face". Tests give a fake local one so
they never need the internet.)

```python
row_groups = []
for path in paths:
    with fs.open(path, "rb") as f:
        count = pq.ParquetFile(f).metadata.num_row_groups
    row_groups.extend((path, i) for i in range(count))
```
Make a list of **every** row group as `(file, number)` pairs. Only each file's small
**metadata** (its table of contents) is read here, not the pages. Result: 14,874 pairs.

### 🪧 Signpost: `with … as f:`
Opens something (here a file) and **guarantees it gets closed** afterwards, even if an
error happens inside. Like a door that shuts behind you automatically.

```python
rng = np.random.default_rng(seed)
for index in rng.permutation(len(row_groups)):
```
`rng` is a random number generator started from the seed. `permutation(14874)` returns
the numbers 0…14873 in a shuffled order, the **same** shuffle every time with seed 42.

```python
    path, group = row_groups[index]
    with fs.open(path, "rb") as f:
        texts = pq.ParquetFile(f).read_row_group(group, columns=["text"])["text"].to_pylist()
```
Download **one** row group, **only** its `text` column, and turn it into a normal Python
list of strings.

```python
    take = min(docs_per_row_group, len(texts), n - len(documents))
    documents.extend(texts[i] for i in sorted(rng.choice(len(texts), size=take, replace=False)))
```
Decide how many to take: 500, or fewer if the block is small or we're nearly done. Then pick
that many **different** random positions (`replace=False` = no repeats) and keep those pages.

```python
    del texts
    gc.collect()
    pa.default_memory_pool().release_unused()
```
Throw the block away and free its memory **now**. `gc` is Python's garbage collector, the
cleaner that frees unused memory. The PyArrow line hands Arrow's spare memory back to the system.

```python
    if <crossed another 10%>: logger.info("Sampled %s/%s documents (peak memory %.1f GB)", ...)
    if len(documents) == n: break
else:
    raise ValueError(...)
```
Report progress every 10%. Stop once we have `n`. The `else` attached to a `for` runs only
if the loop finished **without** `break`, which means we ran out of row groups before reaching
`n`: an error.

```python
order = rng.permutation(len(documents))
return [documents[i] for i in order]
```
Shuffle the final pages too. **Why:** the next stop takes the *first* 2,000 as the exam.
Without this shuffle, the exam would come only from the first 4 row groups we visited.

**In your run:** `Found 15 files with 14874 row groups` → 60,000 pages in ~2.5 minutes,
peak memory 1.0 GB.

**Next on the road:** `prepare()` hands the 60,000 pages to `build_variants()`.

---

# STOP 4: The sorting office (`variants.py`)

## Where we are
We hold 60,000 pages in random order. Here they're sorted into **one exam** and **three
reading piles**. This is the only stop where your M1 and M2 code is used.

## The ideas this house believes in
1. **The exam must be unseen.** Score a model on pages it trained on and you measure
   memory, not understanding. So 2,000 pages are locked away first.
2. **No leaked questions.** A training page that copies an exam page is a leaked question.
   It gets removed from **every** pile, so the piles stay comparable.
3. **One search, used twice.** Finding near-duplicates is the slowest job, so we do it once
   over all 60,000 pages and reuse the result for both the leakage check and the `minhash` pile.
4. **Piles are nested.** `minhash` ⊆ `exact` ⊆ `raw`. Each pile is the previous one with
   something more removed, so differences between them have a clear cause.

## House: `variants.py`

### Family member: `VARIANTS = ("raw", "exact", "minhash")`
The official names of the three piles, used everywhere (CLI choices, file names, the table).

### Family members: `VariantStats` and `Variants` (dataclasses)
`VariantStats` is the tally sheet (pool, validation, removed_for_leakage, raw, exact, minhash,
near_duplicate_pairs), which becomes `stats.json`. `Variants` is the delivery box: the exam
list, the three piles (a **dictionary** from name to list of pages), and the tally sheet.

### 🪧 Signpost: list, dictionary, set
- **List** `[a, b, c]`: an ordered row of items. `pages[0]` is the first.
- **Dictionary** `{"raw": [...], "exact": [...]}`: a lookup from a **key** to a **value**.
- **Set** `{a, b}`: a bag of unique items, with a very fast "is X in here?" check.

### Family member: `build_variants(documents, *, validation_size, threshold, k=3, num_perm=128, bands=32, seed=42)`
The head of the house. Five jobs, in order:

**Job 1: split off the exam.**
```python
validation = list(documents[:validation_size])   # first 2,000
pool = list(documents[validation_size:])         # remaining 58,000
```
`documents[:2000]` is **slicing**: items 0 up to (not including) 2000.

**Job 2: one near-duplicate search over everything.**
```python
keyed = {("val", i): text for i, text in enumerate(validation)}
keyed |= {("train", i): text for i, text in enumerate(pool)}
pairs = find_near_duplicates(keyed, threshold=threshold, k=k, num_perm=num_perm, bands=bands, seed=seed)
```
Each page gets a name tag, e.g. `("val", 5)` or `("train", 812)`, so we always know which side
it's on. `enumerate` gives each item with its position number. `|=` merges two dictionaries.

**This calls your M2 code**, `find_near_duplicates` in `lsh.py`, the neighbouring village we
already toured in M2:
1. `shingles(text, k=3)` cuts each page into overlapping 3-word pieces (after M1's normalising).
2. `MinHasher(num_perm=128)` makes a 128-number fingerprint per page.
3. `candidate_pairs(signatures, bands=32)`: LSH puts pages in buckets and only pages sharing
   a bucket get compared.
4. `jaccard(...)` gives the real similarity for each candidate pair; we keep pairs ≥ 0.5.

It returns a dictionary such as `{(("train", 12), ("train", 907)): 0.63, ...}`.
**Why 0.5?** In M2, FineWeb had no pairs at all at 0.7 or above, so a usual 0.8 threshold
would remove nothing.

**Job 3: the leakage check.**
```python
validation_hashes = {doc_hash(text) for text in validation}
leaked = {i for i, text in enumerate(pool) if doc_hash(text) in validation_hashes}
for left, right in pairs:
    if {left[0], right[0]} == {"val", "train"}:
        leaked.add(left[1] if left[0] == "train" else right[1])
clean = [i for i in range(len(pool)) if i not in leaked]
```
- `doc_hash` is **your M1 code** (`exact.py`): normalise the text (Unicode NFKC, lowercase,
  squash spaces), then take a SHA-256 fingerprint. Identical text → identical fingerprint.
- First catch exact copies of exam pages, then near-copies (a pair with one `val` side and
  one `train` side → remember the train side).
- `clean` = training pages that survived. **This is the `raw` pile.** In your run: 0 leaked,
  so 58,000.

**Job 4: the `exact` pile.**
```python
seen = set()
exact = []
for i in clean:
    fingerprint = doc_hash(pool[i])
    if fingerprint not in seen:
        seen.add(fingerprint)
        exact.append(i)
```
Walk through the pages; keep one only if its fingerprint is new. The first copy wins.
In your run: no repeats, so still 58,000.

**Job 5: the `minhash` pile.**
```python
position = {doc: pos for pos, doc in enumerate(exact)}
train_pairs = [(position[l[1]], position[r[1]]) for l, r in pairs
               if l[0] == r[0] == "train" and l[1] in position and r[1] in position]
leaders = _group_leaders(len(exact), train_pairs)
minhash = [doc for pos, doc in enumerate(exact) if leaders[pos] == pos]
```
Keep only the near-duplicate pairs where **both** pages are training pages that survived
`exact`. Group them, then keep one page per group. In your run: 92 pairs, 37 pages removed,
leaving **57,963**.

### Family member: `_group_leaders(size, pairs)`, the friend-circle finder
**Belief:** *"near-duplicates come in groups, not just pairs."* If A≈B and B≈C, all three
are one group, even if A and C aren't similar enough on their own. Keep the earliest one.
```python
leader = list(range(size))     # at first, everyone is their own leader
def find(i):                   # follow the chain of leaders to the top
    while leader[i] != i:
        leader[i] = leader[leader[i]]   # shortcut: point closer to the top (keeps chains short)
        i = leader[i]
    return i
for a, b in pairs:             # join two groups: the smaller number becomes leader
    root_a, root_b = find(a), find(b)
    if root_a != root_b:
        leader[max(root_a, root_b)] = min(root_a, root_b)
return [find(i) for i in range(size)]
```
This is a famous algorithm called **union-find**. The name `_group_leaders` starts with `_`,
a Python habit meaning "private helper, used only inside this file".

### Family members: `save_variants` and `read_jsonl`
Write `validation.jsonl`, `raw.jsonl`, `exact.jsonl`, `minhash.jsonl` (one `{"text": ...}`
per line) and `stats.json` into `data/m3/text/`. **Belief:** *"keep a human-readable copy."*
You can open these files and read the actual pages each model learned from.

**Next on the road:** the model can't read text, so `prepare()` takes the piles to the
translation bureau.

---

# STOP 5: The translation bureau (`tokenizer.py`)

## Where we are
A neural network only does arithmetic on numbers. Every page must become a list of numbers
first. That's the tokenizer's job.

## The belief: subword pieces
Cut by single letters and sequences get very long, with each number meaning little. Cut by
whole words and you need millions of words, and new words are unknown. The middle way is
**subword pieces**: common words become one piece, rare words a few pieces.

## How the dictionary is learned (BPE)
Like inventing shorthand while taking notes:
1. Start with the 256 possible **bytes**, the building blocks of all computer text. Any
   text, any language, any emoji can be written with these, so nothing is ever unknown.
2. Find the most common **neighbouring pair** of pieces in all the training text and merge
   it into a new piece ("t"+"h" → "th").
3. Repeat (e.g. "th"+"e" → "the", " "+"the" → " the") until there are **8,192 pieces**.

## House: `tokenizer.py`

### Family member: `END_OF_TEXT = "<|endoftext|>"`
A special piece placed **between pages**. **Belief:** *"tell the model where one page ends,"*
so it doesn't try to continue a recipe with a football report.

### Family member: `TokenArray = NDArray[np.uint16]`
A **type alias**: a short name for "a NumPy array of 16-bit whole numbers". `uint16` holds
0–65,535, plenty for ids up to 8,191, and uses 2 bytes per token instead of 8.

### Family member: `train_tokenizer(texts, vocab_size)`
```python
if not 256 < vocab_size <= 65_536: raise ValueError(...)
tokenizer = Tokenizer(models.BPE())
tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tokenizer.decoder = decoders.ByteLevel()
trainer = trainers.BpeTrainer(vocab_size=vocab_size, special_tokens=[END_OF_TEXT],
                              initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), ...)
tokenizer.train_from_iterator(texts, trainer=trainer)
return tokenizer
```
- The guard: the vocabulary must be bigger than the 256 bytes and fit in `uint16`.
- **Pre-tokenizer:** turn text into bytes and split at word boundaries first, so merges
  never glue two words together.
- **Decoder:** the reverse direction, numbers back to readable text.
- **Trainer:** learn merges until there are 8,192 pieces, with `<|endoftext|>` reserved and
  all 256 bytes included.
- **Belief:** *"one dictionary for everyone."* It's trained once, on the `raw` pile only, and
  then used for every pile and the exam. Different dictionaries would make scores incomparable.
  The exam pages are not used to build it, so the exam stays unseen.

### Family member: `encode_documents(tokenizer, texts)`
```python
eot = tokenizer.token_to_id(END_OF_TEXT)
ids = []
for encoding in tokenizer.encode_batch(list(texts)):
    ids.extend(encoding.ids)
    ids.append(eot)
return np.array(ids, dtype=np.uint16)
```
Turn every page into numbers and glue them into **one long stream**, with the separator after
each page. `encode_batch` processes many pages in parallel (fast, because the library is
written in Rust).

**In your run:** about 6 minutes for this stop. The `raw` stream has **48,052,208** tokens,
about 830 per page.

---

# STOP 6: The warehouse (end of `prepare()` in `experiment.py`)

## Where we are
Everything built so far is saved to disk, so training (Step 2) can load it without redoing
any of it.

```python
tokenizer.save(str(config.data_dir / "tokenizer.json"))
np.save(config.data_dir / "validation.npy", encode_documents(tokenizer, variants.validation))
for name in VARIANTS:
    np.save(config.data_dir / f"{name}.npy", encode_documents(tokenizer, variants.train[name]))
logger.info("Prepared data written to %s", config.data_dir)
stats: dict[str, int] = asdict(variants.stats)
return stats
```
- `config.data_dir / "tokenizer.json"`: the `/` joins folder and file names (a `Path` feature).
- `.npy` is NumPy's file format for an array. One file per pile, plus the exam.
- `f"{name}.npy"` is an **f-string**: `{name}` is replaced by the variable's value, e.g. `raw.npy`.
- `asdict(...)` turns the tally sheet into a plain dictionary, which `main` prints as JSON.
  `stats: dict[str, int]` is only a label for mypy ("this is a dictionary of words to whole numbers"); Python itself ignores it.

**What's in the warehouse (`data/m3/`, really your Drive):**
```
text/validation.jsonl  text/raw.jsonl  text/exact.jsonl  text/minhash.jsonl  text/stats.json
tokenizer.json
validation.npy  raw.npy  exact.npy  minhash.npy      ← these feed the school
```
**Belief:** *"prepare once, train many times."* Step 1 took 11 minutes; nine training runs
reuse its output for free. And because the last file written is `minhash.npy`, the notebook
checks for it to decide whether Step 1 can be skipped.

---

> ### 🪧 Signpost: what is a *tensor* and a *shape*?
> A **tensor** is PyTorch's word for a box of numbers, the same idea as a NumPy array but able
> to live on the GPU and to remember how it was computed (so it can learn).
> Its **shape** says how the box is arranged:
> - `(5,)` is a row of 5 numbers.
> - `(64, 256)` is a grid: 64 rows (one per text snippet) of 256 numbers (one per token).
> - `(64, 256, 256)` is a stack: for each of the 64 snippets, for each of its 256 tokens,
>   a list of 256 numbers that describes that token.
>
> Reading shapes is the single most useful skill for understanding `model.py`. Every line
> below either keeps the shape or changes it in one clear way.

> ### 🪧 Signpost: CPU, GPU and `.to(device)`
> The **CPU** is a few very clever workers; the **GPU** (Colab's T4) is thousands of simple
> workers who all do the same sum at once. Neural networks are millions of identical
> multiply-and-add sums, so the GPU does them roughly 20–50× faster.
> A tensor lives in one place. `x.to("cuda")` copies it onto the GPU ("cuda" is NVIDIA's name
> for its GPU system). The model and its inputs must be in the **same** place, or PyTorch
> refuses to compute.

---

# STOP 7: The brain factory (`model.py`)

## Where we are
Step 2 of the notebook runs `dedupbench train --config configs/m3.toml --all`. The command
centre (`cli.py`) turns `--all` into a list of 9 jobs:
```python
jobs = [(v, s) for s in config.seeds for v in VARIANTS]
```
`[(raw,0), (exact,0), (minhash,0), (raw,1), ...]`. For each job it calls `run(...)`
(we visit `run` at the end of STOP 8). The first thing a job needs is a **student**: a brand
new, empty brain. This house builds it.

**What the house believes:** *"the student must be identical for every pile."* The model is
the measuring instrument. If it changed between `raw` and `minhash`, we could not tell
whether a difference came from the data or from the instrument.

## The big idea in one paragraph
The model plays one game: **read some tokens, guess the next one.** Given
`the cat sat on the`, it outputs a score for each of the 8,192 tokens in its vocabulary,
and the score for `mat` should be high. It does this at **every** position at once:
after `the` guess `cat`, after `the cat` guess `sat`, and so on. That is 256 guessing
exercises per snippet for the price of one.

## The journey of one snippet through the factory (shapes)
```
token ids               (64, 256)          64 snippets × 256 token ids
 → token embedding      (64, 256, 256)     each id becomes a list of 256 numbers ("meaning")
 + position embedding   (64, 256, 256)     add "I am the 5th word" information
 → 6 × Block            (64, 256, 256)     each block refines every token's list, same shape
 → final LayerNorm      (64, 256, 256)     tidy the numbers
 → head                 (64, 256, 8192)    a score for every possible next token
 → cross-entropy        one number         how wrong were the guesses (the loss)
```
Keep this map in mind. Everything below is one of these arrows.

## Family member 1: `ModelConfig` (the blueprint)
```python
@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = 8192
    context: int = 256
    layers: int = 6
    heads: int = 8
    width: int = 256
    dropout: float = 0.0
```
| Field | Plain meaning | Why this value |
|---|---|---|
| `vocab_size` 8192 | how many different tokens exist | must equal the tokenizer's vocabulary from STOP 5 |
| `context` 256 | how many tokens the model reads at once | short enough for a T4 to be fast |
| `layers` 6 | how many Blocks are stacked | more = deeper thinking, more compute |
| `heads` 8 | how many separate "attention spotlights" per Block | lets it track several relationships at once |
| `width` 256 | how many numbers describe each token | the size of each token's "meaning list" |
| `dropout` 0.0 | randomly switching off parts during training | off: we train for less than one epoch, so there is no memorising to fight |

```python
    def __post_init__(self) -> None:
        if self.width % self.heads:
            raise ValueError(...)
```
`__post_init__` runs right after the blueprint is filled in. `%` is "remainder after
division". The 256 numbers are shared out equally between 8 heads (32 each); if they didn't
divide evenly, the blueprint is impossible, so we stop with a clear message instead of a
confusing crash later. **Belief:** *fail early, fail loudly.*

## Family member 2: `SelfAttention` (the "who should I listen to?" room)
**The problem it solves.** The word `it` in "the dog chased the ball because it was
bouncing" means the ball. To know that, the token `it` must **look back** at earlier tokens
and decide which ones matter. Attention is that looking back.

**Analogy: a meeting where everyone may only listen to people who spoke before them.**
Each token prepares three things:
- a **query** (Q): "what am I looking for?" (`it` asks: "which noun am I?")
- a **key** (K): "what do I offer?" (`ball` says: "I'm a bouncy object")
- a **value** (V): "what I'll tell you if you pick me"

Each token compares its query with every earlier token's key. Good matches get a big share
of attention; the token then collects a weighted mix of those tokens' values.

```python
self.qkv = nn.Linear(config.width, 3 * config.width)
self.out = nn.Linear(config.width, config.width)
```
- `nn.Linear(a, b)` is a learnable "mixing machine": it takes `a` numbers and produces `b`
  numbers, each a weighted sum of the inputs. The weights are what training adjusts.
- `qkv` makes Q, K and V in one go (256 → 768 = 3 × 256), which is faster than three machines.
- `out` mixes the collected result back into a clean 256-number list.

```python
def forward(self, x):
    batch, length, width = x.shape
    q, k, v = self.qkv(x).split(width, dim=2)
```
`forward` is what happens when data flows through. `x.shape` is `(64, 256, 256)`; the three
names unpack it. `.split(width, dim=2)` cuts the 768 numbers into three pieces of 256: Q, K, V.

```python
    q, k, v = (t.view(batch, length, self.heads, -1).transpose(1, 2) for t in (q, k, v))
```
The **heads** step. `.view(64, 256, 8, -1)` reshapes each token's 256 numbers into 8 groups of
32 (`-1` means "work it out": 256 / 8 = 32). `.transpose(1, 2)` swaps two axes so each head is
handled as its own separate meeting: shape `(64, 8, 256, 32)`. Eight heads = eight spotlights;
one might learn grammar ("which verb goes with this subject"), another topic, another
punctuation. Nobody tells them what to specialise in; training discovers it.

```python
    y = F.scaled_dot_product_attention(q, k, v, is_causal=True, dropout_p=...)
```
This one PyTorch call does the whole meeting: compare queries to keys, turn the scores into
shares that add up to 1, collect the values. `is_causal=True` is the **"no peeking" rule**:
token 5 may only listen to tokens 1–5, never 6 onwards. Without it the model would just read
the answer (the next word) and learn nothing. "Scaled" means the scores are divided by
√32 so they don't get huge and make the shares lopsided.

```python
    y = y.transpose(1, 2).contiguous().view(batch, length, width)
    result = self.out(y)
```
Undo the head split: put the 8 groups of 32 back together into 256 numbers per token
(`.contiguous()` just lays the numbers out neatly in memory so `.view` is allowed), then mix
with `out`. Shape is back to `(64, 256, 256)`. Same shape in, same shape out.

## Family member 3: `Block` (one floor of thinking)
```python
self.norm1 = nn.LayerNorm(config.width)
self.attention = SelfAttention(config)
self.norm2 = nn.LayerNorm(config.width)
self.feed_forward = nn.Sequential(
    nn.Linear(config.width, 4 * config.width),
    nn.GELU(),
    nn.Linear(4 * config.width, config.width),
    nn.Dropout(config.dropout),
)
```
A Block has two rooms: **attention** (tokens talk to each other) and **feed-forward** (each
token thinks alone about what it just heard).
- `LayerNorm`: rescales each token's 256 numbers so they have an average of 0 and a similar
  spread. Analogy: adjusting the volume before a recording so nothing is too quiet or too loud.
  It keeps training stable.
- `nn.Sequential(...)`: "do these in order".
- Feed-forward: widen 256 → 1024 numbers, apply `GELU`, shrink back to 256. Widening gives the
  token room to "think"; shrinking keeps the shape fixed for the next floor.
- `GELU`: a gentle on/off switch. Small/negative signals are mostly turned off, big ones pass.
  Without a switch like this, stacking Linear machines would collapse into one big Linear
  machine, and the model could only learn straight-line relationships.

```python
def forward(self, x):
    x = x + self.attention(self.norm1(x))
    result = x + self.feed_forward(self.norm2(x))
```
The `x + ...` is the **residual connection**. Each room **adds a note** to the token's list
instead of rewriting it. Analogy: editing a document with tracked changes rather than retyping
it from scratch each time; the original is never lost. This is why deep networks can train at
all: the learning signal can flow straight down the `x +` path to the earliest layers.
"Pre-norm" means we normalise **before** each room (`norm1(x)`), which is the stable GPT-2 style.

## Family member 4: `GPT` (the whole student)
```python
self.token_embedding = nn.Embedding(config.vocab_size, config.width)
self.position_embedding = nn.Embedding(config.context, config.width)
self.blocks = nn.ModuleList(Block(config) for _ in range(config.layers))
self.final_norm = nn.LayerNorm(config.width)
self.head = nn.Linear(config.width, config.vocab_size, bias=False)
self.head.weight = self.token_embedding.weight  # weight tying, as in GPT-2
self.apply(self._init_weights)
```
- `nn.Embedding(8192, 256)`: a **lookup table** with 8,192 rows, one per token, each row 256
  numbers. Token id 517 → fetch row 517. At the start the rows are random; training moves
  similar words (`cat`, `dog`) to similar rows.
- `position_embedding`: another table, 256 rows, one per seat number (0–255). Attention by
  itself can't tell order ("dog bites man" vs "man bites dog" look the same), so we add
  "I'm in seat 3" information to each token.
- `nn.ModuleList(Block(config) for _ in range(6))`: six identical-looking floors (each with
  its own weights). `_` means "I don't need the counter". `ModuleList` tells PyTorch "these
  are part of the model, train them too".
- `head`: turns each token's final 256 numbers into 8,192 scores, one per possible next token.
- **Weight tying**: `head.weight = token_embedding.weight` makes the output machine and the
  input lookup table **the same numbers**. Analogy: one dictionary used both to read words and
  to write them. It saves 2,097,152 parameters (about a quarter of the model) and usually
  helps quality. **Belief:** *borrow what works from GPT-2.*
- `self.apply(self._init_weights)`: visit every part and set its starting numbers.

```python
@staticmethod
def _init_weights(module):
    if isinstance(module, nn.Linear | nn.Embedding):
        nn.init.normal_(module.weight, mean=0.0, std=0.02)
    if isinstance(module, nn.Linear) and module.bias is not None:
        nn.init.zeros_(module.bias)
```
- `@staticmethod`: a function that lives in the class but doesn't need `self`.
- `isinstance(module, A | B)`: "is this part a Linear or an Embedding?"
- Starting weights are small random numbers (a bell curve around 0, spread 0.02). Small so
  that the first guesses are close to "every token equally likely", not wildly confident.
  Biases (the "+ constant" part of a Linear) start at 0.
- **This is where the seed matters.** These random numbers come from PyTorch's random
  generator, which `set_seed` fixed. Same seed → same starting brain.

```python
def num_parameters(self) -> int:
    return sum(p.numel() for p in self.parameters())
```
Count every learnable number. `numel()` = "number of elements". Our student has
**6,901,760** parameters:
```
token table      8192 × 256           = 2,097,152   (shared with head)
position table    256 × 256           =    65,536
one Block                             =   789,760   × 6 = 4,738,560
final LayerNorm                       =       512
                                       ------------
                                        6,901,760
```
(For scale: GPT-2 small has 124 million; ours is ~18× smaller.)

```python
def forward(self, tokens, targets=None):
    length = tokens.shape[1]
    if length > self.config.context:
        raise ValueError(...)
    positions = torch.arange(length, device=tokens.device)
    x = self.token_embedding(tokens) + self.position_embedding(positions)
    for block in self.blocks:
        x = block(x)
    logits = self.head(self.final_norm(x))
    if targets is None:
        return logits
    return F.cross_entropy(logits.view(-1, logits.size(-1)), targets.reshape(-1))
```
This is the shapes map from the top of this stop, in code:
- `torch.arange(length)` = `[0, 1, 2, ..., 255]`, the seat numbers, created on the same device
  as the tokens.
- Look up meanings + positions, add them, pass through 6 floors, tidy, score.
- **logits** = the raw scores (any number, not yet probabilities).
- If no answers (`targets`) are given, return the scores (useful for generating text later).
- If answers are given, return the **loss** with `cross_entropy`. `.view(-1, 8192)` flattens
  `(64, 256, 8192)` into `(16384, 8192)`: 16,384 separate guessing exercises. Cross-entropy
  asks, for each one: "what probability did you give the **correct** next token?" and
  scores it as `-log(probability)`. Gave it 100%? Loss 0. Gave it 1%? Loss 4.6. The result is
  the average over all 16,384.

**Check yourself:** a random brand-new student spreads probability evenly over 8,192 tokens,
so its loss is about `log(8192) ≈ 9.0`. Our trained students end at about **4.65**.

---

> ### 🪧 Signpost: what is a *gradient* and *backward*?
> After the loss is computed, PyTorch can work out, for **each** of the 6.9 million numbers,
> "if I nudged you up a tiny bit, would the loss go up or down, and how much?" That answer is
> the **gradient**. Computing all of them is called the **backward pass** (`loss.backward()`).
> Analogy: you're blindfolded on a hillside and want to reach the valley. The gradient is
> feeling the slope under your feet. The **optimiser** then takes a small step downhill.
> The **learning rate** is the size of that step.

> ### 🪧 Signpost: the decorator `@torch.no_grad()`
> A decorator (the `@` line above a function) wraps the function with extra behaviour.
> `@torch.no_grad()` says "inside this function, don't keep the notes needed for gradients".
> We use it for the exam: we only want to **measure**, not learn, so this saves memory and time.

---

# STOP 8: The school (`train.py`, then `run()` in `experiment.py`)

## Where we are
We have a blank student (STOP 7) and the warehouse of token streams (STOP 6). The school
teaches the student from **one** pile, then gives it the shared exam.

**What the school believes (from its top docstring):** *"Every run is trained on the same
number of tokens regardless of the size of its variant."* Same study time for every
student, whichever pile they read. Only the pile differs. That is what makes it a fair test.

## Family member 1: `TrainConfig` (the timetable)
```python
@dataclass(frozen=True)
class TrainConfig:
    tokens: int = 30_000_000
    batch_size: int = 64
    learning_rate: float = 1e-3
    min_learning_rate: float = 1e-4
    warmup_steps: int = 100
    weight_decay: float = 0.1
    eval_tokens: int = 1_000_000

    def steps(self, context: int) -> int:
        return max(1, self.tokens // (self.batch_size * context))
```
- `30_000_000`: the underscores are just for reading, like commas. Every student reads 30
  million tokens in total.
- `batch_size` 64: snippets studied together in one step (one "page of flashcards").
- `1e-3` means 0.001; `1e-4` means 0.0001. Step sizes, explained below.
- `weight_decay` 0.1: every step, gently shrink all weights a little. Analogy: a tax on
  extreme opinions; it stops any single weight growing huge and keeps the student general.
- `eval_tokens`: the exam covers 1 million validation tokens.
- `steps`: `//` is division that throws away the remainder. One step reads
  64 × 256 = 16,384 tokens, so 30,000,000 // 16,384 = **1,831 steps**. `max(1, ...)` makes
  sure a tiny test config still gets at least one step.

## Family member 2: `learning_rate` (the step-size schedule)
```python
def learning_rate(step, total, config):
    if step < config.warmup_steps:
        return config.learning_rate * (step + 1) / config.warmup_steps
    progress = (step - config.warmup_steps) / max(1, total - config.warmup_steps)
    cosine = 0.5 * (1 + math.cos(math.pi * min(1.0, progress)))
    return config.min_learning_rate + cosine * (config.learning_rate - config.min_learning_rate)
```
Three phases, like driving a car through town:
1. **Warm-up (steps 0–99):** pull away gently. The step size grows from 0.00001 to 0.001.
   At the very start the weights are random and the gradients are wild; big steps now could
   throw the student somewhere terrible.
2. **Cruise and slow down (steps 100–1,830):** the step size follows a smooth cosine curve
   from 0.001 down to 0.0001. `progress` goes 0 → 1; `cos(π × progress)` goes 1 → −1, so
   `cosine` goes 1 → 0.
3. **Arrive (the end):** small, careful steps to settle into the bottom of the valley
   instead of bouncing around it.

This schedule doesn't depend on the data, so it's identical for all 9 runs.

## Family member 3: `sample_batch` (dealing the flashcards)
```python
def sample_batch(tokens, context, batch_size, generator):
    if len(tokens) <= context:
        raise ValueError(...)
    starts = torch.randint(len(tokens) - context, (batch_size,), generator=generator).tolist()
    x = np.stack([tokens[s : s + context] for s in starts]).astype(np.int64)
    y = np.stack([tokens[s + 1 : s + 1 + context] for s in starts]).astype(np.int64)
    return torch.from_numpy(x), torch.from_numpy(y)
```
- `torch.randint(N, (64,), generator=...)`: pick 64 random starting points in the 48-million
  token stream. The `generator` is our own seeded dice, so **the same seed deals the same
  flashcards** in the same order.
- `tokens[s : s + 256]`: a 256-token window starting at `s` (the question).
- `tokens[s + 1 : s + 257]`: the same window **shifted one to the right** (the answers).

```
x (question):  the  cat  sat  on   the
y (answer):    cat  sat  on   the  mat
```
At each position, the answer is simply the next token. No human labelling is needed; the
text labels itself. This is why language models can learn from raw web pages.
- `np.stack` piles the 64 windows into a `(64, 256)` grid.
- `.astype(np.int64)`: our files store tokens as small `uint16` (to save space), but PyTorch's
  lookup tables want 64-bit whole numbers.
- `torch.from_numpy`: hand the NumPy grid over to PyTorch without copying.

**Belief:** random windows mean the student never sees pages in a fixed order and can't
learn "what usually comes after page 41".

## Family member 4: `evaluate` (the exam)
```python
@torch.no_grad()
def evaluate(model, tokens, max_tokens, device):
    context = model.config.context
    windows = min((len(tokens) - 1) // context, max(1, max_tokens // context))
    ...
    model.eval()
    total = 0.0
    for start in range(0, windows * context, 64 * context):
        stop = min(start + 64 * context, windows * context)
        x = torch.from_numpy(tokens[start:stop].astype(np.int64)).view(-1, context)
        y = torch.from_numpy(tokens[start + 1 : stop + 1].astype(np.int64)).view(-1, context)
        total += model(x.to(device), y.to(device)).item() * x.shape[0]
    model.train()
    return total / windows
```
- **Not random.** The exam cuts the validation stream into **consecutive, non-overlapping**
  windows, from the beginning. Every student gets **exactly the same questions**. (Training
  is random practice; the exam is a fixed paper.)
- `windows`: how many 256-token windows fit, capped at 1,000,000 // 256 = 3,906.
- `model.eval()` / `model.train()`: switch the model into "exam mode" and back (turns things
  like dropout off; here it's a good habit more than a necessity).
- The loop marks the exam 64 windows at a time so it fits in GPU memory.
- `.view(-1, context)`: reshape a long strip of tokens into rows of 256.
- `model(x, y)` returns the average loss for that chunk; `.item()` turns a one-number tensor
  into a plain Python number. Multiplying by the number of windows and dividing by the total
  at the end gives a fair average over the whole exam.
- The answer is the **validation loss**. Perplexity is `exp(loss)`, computed later.

## Family member 5: `train` (the term itself)
This is the heart of the whole milestone. Read it as a story.

**Before term starts:**
```python
set_seed(seed)  # fixes weight initialisation and batch order
generator = torch.Generator().manual_seed(seed)
model = GPT(model_config).to(device)
optimizer = torch.optim.AdamW(
    model.parameters(), lr=train_config.learning_rate, weight_decay=train_config.weight_decay
)
use_amp = device.startswith("cuda")
scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
steps = train_config.steps(model_config.context)
started = time.perf_counter()
```
1. Fix the dice (`set_seed`) so the starting brain is repeatable; make a separate seeded dice
   (`generator`) for dealing flashcards.
2. Build a fresh student and move it to the GPU.
3. Hire a coach: **AdamW**, the optimiser that takes the downhill steps. "Adam" adapts the
   step for each weight separately (weights that keep getting pushed the same way get
   confident, steadier steps); "W" is the weight-decay tax done the correct way.
4. **Mixed precision** (`use_amp`): on the GPU, do most sums with 16-bit numbers instead of
   32-bit. Analogy: rounding to fewer decimal places to calculate twice as fast. The danger
   is that very tiny gradients round to zero. The **GradScaler** multiplies the loss by a big
   number before the backward pass so the gradients stay visible, then divides them back
   afterwards. On CPU (the tests) it's all switched off.
5. `steps` = 1,831. `time.perf_counter()` starts a stopwatch.

**Every one of the 1,831 steps:**
```python
for step in range(steps):
    for group in optimizer.param_groups:
        group["lr"] = learning_rate(step, steps, train_config)
    x, y = sample_batch(train_tokens, model_config.context, train_config.batch_size, generator)
    with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=use_amp):
        loss = model(x.to(device), y.to(device))
    optimizer.zero_grad(set_to_none=True)
    scaler.scale(loss).backward()
    scaler.unscale_(optimizer)
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    scaler.step(optimizer)
    scaler.update()
```
| Line | What happens | Analogy |
|---|---|---|
| set `group["lr"]` | tell the coach today's step size | check the speed limit for this stretch of road |
| `sample_batch` | deal 64 random flashcards | today's practice page |
| `with torch.autocast(...)` | inside this block, use fast 16-bit sums | rough maths for speed |
| `loss = model(x, y)` | **forward pass**: guess, then score the guesses | sit the practice page and mark it |
| `zero_grad` | wipe yesterday's gradients | clean the whiteboard (PyTorch adds gradients up otherwise) |
| `scale(loss).backward()` | **backward pass**: compute all 6.9M gradients | feel the slope under every foot |
| `unscale_` | divide the gradients back to true size | undo the magnifying glass |
| `clip_grad_norm_(..., 1.0)` | if the total gradient is huge, shrink it to size 1 | a speed governor: one weird batch can't throw the student off a cliff |
| `scaler.step(optimizer)` | the coach updates all weights one small step downhill | **the actual learning** |
| `scaler.update()` | adjust the magnifying glass for next time | |

```python
    if (step + 1) % max(1, steps // 10) == 0:
        logger.info("step %d/%d, train loss %.4f", step + 1, steps, loss.item())
```
Every 183 steps (a tenth of the term), print a progress line. These are the
`step 183/1831, train loss ...` lines you saw in Colab.

**After term ends: the exam and the report card**
```python
val_loss = evaluate(model, validation_tokens, train_config.eval_tokens, device)
seen = steps * train_config.batch_size * model_config.context
return {
    "val_loss": val_loss,
    "val_perplexity": math.exp(val_loss),
    "final_train_loss": float(loss.item()),
    "parameters": float(model.num_parameters()),
    "steps": float(steps),
    "train_tokens_seen": float(seen),
    "train_tokens_unique": float(len(train_tokens)),
    "epochs": seen / len(train_tokens),
    "seconds": time.perf_counter() - started,
}
```
| Report-card line | Meaning | Your raw seed-0 run, roughly |
|---|---|---|
| `val_loss` | average exam loss | ≈ 4.65 |
| `val_perplexity` | `exp(loss)`: "as unsure as choosing between N tokens" | ≈ 105 |
| `final_train_loss` | loss on the last practice page | a little different from val |
| `parameters` | size of the brain | 6,901,760 |
| `steps` | how many steps | 1,831 |
| `train_tokens_seen` | 1,831 × 16,384 | 29,999,104 |
| `train_tokens_unique` | size of this pile | 48,052,208 (minhash 48,042,033) |
| `epochs` | seen ÷ unique: how many times through the pile | **0.62** |
| `seconds` | stopwatch | ~180 on a T4 |

**The most important line for understanding your result is `epochs = 0.62`.** Each student
read only 62% of its pile, never repeating anything. A duplicate only hurts if you see it
**again**. With 37 removed pages out of 58,000 and no repeats, there was almost nothing for
deduplication to fix.

## Family member 6: `run` (the school secretary, in `experiment.py`)
```python
def run(config, variant, seed, device=None):
    if variant not in VARIANTS:
        raise ValueError(...)
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    logger.info("Training %s-%s-seed%d on %s", config.name, variant, seed, device)
    metrics = train(
        _load_tokens(config.data_dir / f"{variant}.npy"),
        _load_tokens(config.data_dir / "validation.npy"),
        model_config=config.model, train_config=config.train, seed=seed, device=device,
    )
    record = RunRecord(
        name=f"{config.name}-{variant}-seed{seed}",
        seed=seed,
        config={**config.as_dict(), "variant": variant, "device": device},
        metrics=metrics,
    )
    record.save(config.runs_dir)
    return record
```
The secretary doesn't teach. It:
1. checks the pile name is real (`raw`, `exact` or `minhash`);
2. picks the GPU if there is one (`a or b` means "use `a` unless it's empty, then `b`");
3. fetches the right pile and the exam from the warehouse (`np.load`, wrapped in `_load_tokens`);
4. sends the student to school (`train`);
5. files the report card as a `RunRecord` (next stop) named like `m3-raw-seed0`.
   `{**config.as_dict(), "variant": ...}` means "copy every setting, then add two more".

Back in `cli.py`, the loop prints `m3-raw-seed0: val perplexity 104.xx` and moves to the next
job. With `--all`, a job whose record file already exists is **skipped**, so if Colab
disconnects you can re-run Step 2 and it picks up where it stopped. **Belief:** *never redo
finished work.*

---

# STOP 9: The records office (`reproducibility.py`)

## Where we are
This house was built in **M1** and lives on from there. M3 made **one small change** in it (see
below). Its belief is the project's Rule 4: *"save every experiment"*, so any number in the
final report can be traced back to exactly the code and settings that produced it.

## Family member 1: `set_seed` (the dice-fixer)
```python
def set_seed(seed: int) -> np.random.Generator:
    if seed < 0:
        raise ValueError(...)
    random.seed(seed)
    torch.manual_seed(seed)
    return np.random.default_rng(seed)
```
Computers don't make truly random numbers; they run a formula that **looks** random, starting
from a number called the **seed**. Same seed → same "random" sequence, every time.
Analogy: a shuffled deck that you can re-shuffle into exactly the same order whenever you like.
- `random.seed`: Python's own dice.
- `torch.manual_seed`: PyTorch's dice, which decides the student's **starting weights**.
  **This is what M3 changed**: in M1 it was wrapped in a `try: import torch` and only ran if
  torch happened to be installed; now torch is a main dependency, so it's imported at the top
  of the file and called directly.
- returns a NumPy generator for code that wants its own dice.

**Why 3 seeds (0, 1, 2)?** One seed = one particular starting brain and one particular order of
flashcards. Some starts are luckier than others. Running 3 seeds per pile shows how much the
result wobbles **by luck alone**. That wobble is the `± 1.82` in your table.

And remember: `raw` and `exact` contained **identical** pages (0 exact duplicates were found),
so with the same seed they produced **identical** numbers. That is the seed system working
perfectly: same data + same seed = same result, to the last decimal.

## Family member 2: `current_git_commit` (the version stamp)
```python
def current_git_commit(repo_dir=None):
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_dir,
                                capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()
```
- `subprocess.run([...])` runs a terminal command from inside Python. `git rev-parse HEAD`
  prints the ID of the commit the code is currently on (for your run: `342ec30...`).
- `capture_output=True, text=True`: catch what it prints, as text.
- `check=True`: treat a failure as an error.
- `try / except`: "try this; if git isn't installed (`OSError`) or this isn't a git folder
  (`CalledProcessError`), don't crash, just return `None`".
- `.strip()` removes the newline at the end.

Analogy: the "printed on" date stamped on a medicine box. If a result looks odd months later,
you can check out that exact commit and see exactly what code produced it.

## Family member 3: `RunRecord` (the report card on file)
```python
@dataclass(frozen=True)
class RunRecord:
    name: str
    seed: int
    config: dict[str, Any]
    metrics: dict[str, float] = field(default_factory=dict)
    git_commit: str | None = field(default_factory=current_git_commit)
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
```
- `frozen=True`: once written, a record can't be changed. A report card shouldn't be edited
  after it's signed.
- `field(default_factory=...)`: "if nobody gives a value, call this function to make one".
  So `git_commit` stamps itself automatically, and `created_at` records the time
  (`lambda: ...` is a tiny one-line function; `UTC` is world time, so it's the same wherever
  you run it).

```python
def save(self, directory):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{self.name}.json"
    path.write_text(json.dumps(asdict(self), indent=2, sort_keys=True) + "\n")
    return path

@classmethod
def load(cls, path):
    return cls(**json.loads(path.read_text()))
```
- `save`: make the folder if needed (`exist_ok=True` = "fine if it's already there"), then write
  the record as neat JSON (`indent=2` for readability, `sort_keys=True` so the order is always
  the same). Your 9 files are `m3-raw-seed0.json` … `m3-minhash-seed2.json` in
  `experiments/m3/` (on your Drive).
- `load`: the reverse. `@classmethod` means "called on the class, not on one record", i.e.
  `RunRecord.load(path)`. `cls(**dict)` builds a record from a dictionary, using each key as
  a field name.

**Belief:** *a result without its settings and code version is just a rumour.*

---

# STOP 10: The results hall (`summarise()` in `experiment.py`)

## Where we are
Step 3 of the notebook runs `dedupbench summarise --config configs/m3.toml`. All 9 report
cards are on file. This house reads them and prints the one table that answers the question.

## Family member 1: `_stdev` (the wobble meter)
```python
def _stdev(values):
    return statistics.stdev(values) if len(values) > 1 else 0.0
```
**Standard deviation** = "how far, on average, are the results from their own average".
Small = the seeds agree; big = luck matters a lot. You need at least 2 values to measure
spread, so with 1 value we return 0. The `_` at the start of the name means "a helper for
this file only".

## Family member 2: `summarise` (the table maker)
```python
def summarise(runs_dir):
    by_variant = defaultdict(list)
    for path in sorted(runs_dir.glob("*.json")):
        record = RunRecord.load(path)
        by_variant[record.config["variant"]].append(record)
```
- `runs_dir.glob("*.json")`: find every file ending in `.json` (`*` = "anything").
- `sorted(...)`: always in the same order, so the output is repeatable.
- `defaultdict(list)`: a dictionary that creates an empty list the first time you use a new
  key. So the report cards get sorted into three trays: `raw`, `exact`, `minhash`.

```python
    lines = [
        "| Variant | Seeds | Unique train tokens | Epochs | Val loss | Val perplexity |",
        "|---|---|---|---|---|---|",
    ]
    for variant in [v for v in VARIANTS if v in by_variant]:
        records = by_variant[variant]
        losses = [r.metrics["val_loss"] for r in records]
        ppls = [r.metrics["val_perplexity"] for r in records]
        lines.append(
            f"| {variant} | {len(records)} "
            f"| {records[0].metrics['train_tokens_unique']:,.0f} "
            f"| {records[0].metrics['epochs']:.2f} "
            f"| {statistics.mean(losses):.4f} ± {_stdev(losses):.4f} "
            f"| {statistics.mean(ppls):.2f} ± {_stdev(ppls):.2f} |"
        )
    return "\n".join(lines)
```
- The table is written in **Markdown** (the `|` table format GitHub displays nicely).
- `[v for v in VARIANTS if v in by_variant]`: go through the trays in the fixed order
  raw → exact → minhash, skipping any that have no runs yet.
- For each tray: collect the 3 losses and 3 perplexities, then print mean ± spread.
- Format codes inside `{...}`: `:,.0f` = thousands commas, no decimals (`48,052,208`);
  `:.2f` = 2 decimals; `:.4f` = 4 decimals.
- `"\n".join(lines)`: glue the lines together with line breaks.

## The answer you got (Val loss column left out to keep it short)
```
| Variant | Seeds | Unique train tokens | Epochs | Val perplexity |
| raw     | 3     | 48,052,208          | 0.62   | 104.92 ± 1.82  |
| exact   | 3     | 48,052,208          | 0.62   | 104.92 ± 1.82  |
| minhash | 3     | 48,042,033          | 0.62   | 105.63 ± 0.72  |
```
How to read it like a scientist:
1. **raw = exact exactly.** Not a bug: the exact sorter found 0 duplicates, so both piles were
   the same pages, and with the same seeds the runs were identical.
2. **minhash is 0.7 higher, but the wobble is 1.8.** The difference is smaller than the noise
   from luck alone, so we **cannot** say MinHash helped or hurt. This is a **null result**.
3. **Why null?** Two reasons we can point to in the table: only 37 of 58,000 pages (0.06%)
   were removed, and at 0.62 epochs no page was read twice anyway.
4. **A null result is still a result.** It says: *on a FineWeb sample this size, at this
   training budget, document-level dedup changes nothing measurable, because FineWeb is
   already well deduplicated.* That's honest, and it points to the next experiment
   (more epochs, a dirtier source, or the template-aware idea).

---

# The whole journey on one page

```
Colab Step 0–1   install, clone, link Drive              (STOP 1)
     │
dedupbench prepare --config configs/m3.toml             (STOP 2: cli.py reads m3.toml)
     │
     ├─ data.sample_fineweb      60,000 real pages       (STOP 3: library)
     ├─ variants.build_variants  exam 2,000 + raw/exact/minhash piles, leakage removed
     │                                                    (STOP 4: sorting office)
     ├─ tokenizer                learn 8,192 tokens, turn text into number streams
     │                                                    (STOP 5: translation bureau)
     └─ np.save                  data/m3/*.npy            (STOP 6: warehouse)
     │
dedupbench train --all     9 jobs = 3 piles × 3 seeds
     │   for each job, run():
     ├─ GPT(ModelConfig)         blank 6.9M-parameter student (STOP 7: brain factory)
     ├─ train()                  1,831 steps of: deal → guess → mark → slope → step
     ├─ evaluate()               the same fixed exam for everyone (STOP 8: school)
     └─ RunRecord.save           report card + seed + commit (STOP 9: records office)
     │
dedupbench summarise       mean ± spread per pile     (STOP 10: results hall)
     │
     ▼
raw 104.92 ± 1.82 · exact 104.92 ± 1.82 · minhash 105.63 ± 0.72  →  null result
```

## Check questions (answer in your own words, no code needed)
1. Why must the model be built from the same `ModelConfig` for every pile?
2. In `sample_batch`, why is `y` just `x` shifted by one token? Why does this mean no human
   has to label the data?
3. What would go wrong if `is_causal` were `False`?
4. Training batches are random, but the exam windows are not. Why is that the right way round?
5. What are the three phases of the learning-rate schedule, and why start small?
6. If you trained for 5 epochs instead of 0.62, would you expect deduplication to matter more
   or less? Why?
7. `raw` and `exact` gave identical numbers. Which two facts together explain that?
8. Someone shows you `m3-minhash-seed1.json` a year from now. Which field lets you find the
   exact code that produced it, and why is that useful?
