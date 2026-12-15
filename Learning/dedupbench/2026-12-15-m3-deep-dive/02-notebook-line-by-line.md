# 2. The Colab notebook, line by line

**What Colab is:** a free computer from Google that you use through the browser. It gives
you a GPU for a few hours. A **notebook** is a page of **cells**: text cells explain, code
cells run. Each code cell's output appears under it.

**Three kinds of lines in our code cells:**
- Plain Python, e.g. `SAVE = "..."`, runs as Python.
- `!command` runs a **shell command** (as if typed in Terminal), one line at a time.
- `%something` is a **magic command**: a special notebook instruction. `%cd` changes folder;
  `%%bash` at the top turns the whole cell into a shell script.

---

## Text cell: title
States the goal (3 piles × 3 seeds, compared by validation perplexity) and says to pick a
T4 GPU: Runtime → Change runtime type → T4 GPU. Without a GPU, training would take hours.

---

## Cell 1: connect Google Drive

```python
# Persist data and run records on Google Drive.
from google.colab import drive

drive.mount("/content/drive")
SAVE = "/content/drive/MyDrive/dedupbench"
```

| Line / keyword | Meaning |
|---|---|
| `#` | A comment, for humans only; Python ignores it |
| `from google.colab import drive` | Load Colab's Drive tool. `import` = "bring in code someone else wrote" |
| `drive.mount("/content/drive")` | Make your Google Drive appear as a folder at `/content/drive` |
| `SAVE = "..."` | Store the folder path in a variable named `SAVE`, to reuse later |

**Why:** Colab wipes its disk when the session ends or disconnects. Anything saved under
`SAVE` lives in your Drive and survives.

**Output:** `Mounted at /content/drive`, meaning Drive is connected.

---

## Cell 2: get the code, install it, check the GPU

```
REPO = "https://github.com/pranavsinghpatil/dedupbench.git"
!git clone -b m3-training {REPO} /content/dedupbench || git -C /content/dedupbench pull
%cd /content/dedupbench
!pip install -q -e .
!mkdir -p {SAVE}/data {SAVE}/experiments
!rm -rf data experiments && ln -s {SAVE}/data data && ln -s {SAVE}/experiments experiments
!nvidia-smi --query-gpu=name,memory.total --format=csv
```

**Line 1:** `REPO = "..."` is the repository's web address, stored in a variable.

**Line 2:** `!git clone -b m3-training {REPO} /content/dedupbench || git -C /content/dedupbench pull`
- `git clone` downloads a copy of a repository.
- `-b m3-training` takes the `m3-training` branch (where M3 lived before merging).
- `{REPO}`: in a `!` line, `{name}` inserts a Python variable's value.
- `/content/dedupbench` is where to put the copy.
- `||` means "**or else**": run the right side only if the left side failed. A clone fails
  when the folder already exists (a re-run), so instead…
- `git -C /content/dedupbench pull` goes into that folder and downloads the newest commits.
  (`-C folder` = "run git as if you were in this folder".)

**Line 3:** `%cd /content/dedupbench` moves the notebook into the project folder, so later
commands find `configs/m3.toml` and so on.

**Line 4:** `!pip install -q -e .`
- `pip` is Python's package installer.
- `.` means "the project in this folder". pip reads `pyproject.toml` and installs our package
  plus its **dependencies**: `torch` (the deep-learning library), `tokenizers`, `pyarrow`,
  `huggingface-hub`, `numpy`, `fsspec`.
- `-e` (**editable**): use the code straight from this folder instead of copying it, so a
  `git pull` takes effect without reinstalling.
- `-q`: quiet, less output.
- It also creates the **`dedupbench` command**, which the next cells use (defined in
  `pyproject.toml` under `[project.scripts]`).

**Line 5:** `!mkdir -p {SAVE}/data {SAVE}/experiments` creates two folders in Drive.
`-p` = "also create parent folders, and don't complain if they already exist".

**Line 6:** `!rm -rf data experiments && ln -s {SAVE}/data data && ln -s {SAVE}/experiments experiments`
- `rm -rf data experiments` deletes the repo's local `data` and `experiments` folders
  (`-r` = including contents, `-f` = no questions).
- `&&` means "**and then**, only if the previous part worked".
- `ln -s TARGET NAME` makes a **symbolic link**: a shortcut named `NAME` that points to
  `TARGET`. Now `data/` really points into Drive, so everything the code writes to `data/`
  and `experiments/` lands in Drive.

**Line 7:** `!nvidia-smi --query-gpu=name,memory.total --format=csv` asks the NVIDIA driver
which GPU we have and how much memory it has.

**Output you got:**
- `Cloning into '/content/dedupbench'... Receiving objects: 100%` = download done.
- `Installing build dependencies ... done … Building editable for dedupbench` = install done.
- Red `ERROR: pip's dependency resolver … cudf-cu13 … pyarrow` = **harmless**. `cudf` is a
  Colab library we never use; it would prefer an older `pyarrow`.
- `Tesla T4, 15360 MiB` = we got an NVIDIA T4 GPU with 15 GB of memory.

---

## Text cell: "1. Prepare the data variants"
Describes Step 1 and warns: let it finish, because Step 2 needs its files.

## Cell 3: Step 1, prepare

```bash
%%bash
# Stops here with an error if preparation does not complete.
set -e
cd /content/dedupbench
test -f data/m3/minhash.npy || dedupbench prepare --config configs/m3.toml
cat data/m3/text/stats.json
```

| Line / keyword | Meaning |
|---|---|
| `%%bash` | Run the whole cell as a shell (bash) script |
| `set -e` | Stop at the first failing command, and make the cell show an error. Without it, a failure would scroll past and Step 2 would run on missing data (which happened in our early runs) |
| `cd /content/dedupbench` | Go to the project folder |
| `test -f data/m3/minhash.npy` | "Does this file exist?" It's the last file `prepare` writes, so if it exists, preparation already finished |
| `\|\| dedupbench prepare …` | Or else: run preparation |
| `--config configs/m3.toml` | Use the settings in this file (see note 8) |
| `cat data/m3/text/stats.json` | Print the counts file |

**Output you got, line by line:**
```
17:57:38 Sampling 60,000 FineWeb documents
17:57:50 Found 15 files with 14874 row groups
17:58:05 Sampled 6,000/60,000 documents (peak memory 0.7 GB)
...
18:00:24 Sampled 60,000/60,000 documents (peak memory 1.0 GB)
```
FineWeb's sample is 15 big files, split into 14,874 blocks ("row groups"). We read random
blocks until we had 60,000 pages. Peak memory stayed at 1 GB (see note 3 and note 10).

```
18:00:24 Building variants: decontamination, exact and near-duplicate removal
18:03:11 Documents kept: raw 58000, exact 58000, minhash 57963
```
About 3 minutes: the exam split, the leakage check, and both kinds of dedup (note 4).

```
18:03:11 Training tokenizer and encoding variants
18:09:08 Prepared data written to data/m3
```
About 6 minutes: learning the dictionary and converting every pile to numbers (note 5).

Then the stats block appears **twice**, once printed by `prepare` and once by `cat`. Same
numbers, harmless duplication:
```json
{ "pool": 60000, "validation": 2000, "train_before_decontamination": 58000,
  "removed_for_leakage": 0, "raw": 58000, "exact": 58000, "minhash": 57963,
  "near_duplicate_pairs": 92 }
```

**Time: 11 minutes.**

---

## Text cell: "2. Train 9 models"
Every run trains on the same 30M tokens; finished runs are skipped on a re-run.

## Cell 4: Step 2, train

```bash
%%bash
set -e
cd /content/dedupbench
dedupbench train --config configs/m3.toml --all
```
`--all` = every pile × every seed. The order is seed 0 (raw, exact, minhash), then seed 1,
then seed 2. If Colab disconnects halfway, re-running continues where it stopped, because
each finished run has saved a record file.

**Output you got:**
```
18:21:00 Training m3-exact-seed1 on cuda
18:21:17 step 183/1831, train loss 6.0402
...
18:23:47 step 1830/1831, train loss 4.5787
```
- `on cuda` = running on the GPU (CUDA is NVIDIA's GPU system).
- `1831` steps = 30,000,000 tokens ÷ (64 snippets × 256 tokens per step).
- `train loss` falls from ~6.0 to ~4.6: the model is getting better at guessing (note 7).
- Each run: about 3 minutes. All 9: about 26 minutes.
- For the same seed, `raw` and `exact` print **identical** loss lines, because they're identical piles.

---

## Text cell: "3. Results"
Lower perplexity is better; a gap only matters if it's bigger than the spread between seeds.

## Cell 5: Step 3, summarise

```bash
%%bash
set -e
cd /content/dedupbench
dedupbench summarise --config configs/m3.toml
```
Reads the 9 run records and prints one row per pile:

```
| Variant | Seeds | Unique train tokens | Epochs | Val loss        | Val perplexity |
| raw     | 3     | 48,052,208          | 0.62   | 4.6531 ± 0.0174 | 104.92 ± 1.82 |
| exact   | 3     | 48,052,208          | 0.62   | 4.6531 ± 0.0174 | 104.92 ± 1.82 |
| minhash | 3     | 48,042,033          | 0.62   | 4.6599 ± 0.0068 | 105.63 ± 0.72 |
```
Each column is explained in note 9.

## Check questions
1. What do `||` and `&&` mean in a shell line?
2. Why does `pip install -e .` make a later `git pull` take effect without reinstalling?
3. Why does Step 1 check for `minhash.npy` specifically?
4. Why does `set -e` matter for Step 2?
