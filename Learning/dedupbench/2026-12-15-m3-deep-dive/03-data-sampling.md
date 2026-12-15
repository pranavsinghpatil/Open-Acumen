# 3. `data.py`: picking 60,000 pages from FineWeb

## Why this file exists
We need real web pages to train on. FineWeb's `sample-10BT` subset holds about 10 billion
tokens (~15 million pages), far too many. We want **60,000 pages**, picked fairly from
the whole thing, the same pages every time, without running out of memory.

## Background: how FineWeb is stored
- FineWeb is hosted on **Hugging Face** (a website that stores datasets and models).
- `sample-10BT` is **15 Parquet files** (`000_00000.parquet` … `014_00000.parquet`).
- **Parquet** is a file format for tables. Two features matter for us:
  1. **Columns are stored separately.** Each page has columns like `text`, `url`, `date` and
     `dump`. We can read *only* `text` and skip the rest.
  2. **Rows are stored in blocks called row groups.** Each block holds a run of consecutive
     pages and can be read on its own, without reading the whole file. Our files have
     14,874 row groups in total.
- Pages in a file are roughly ordered by **crawl dump** (the month the web was crawled).
  Reading only the first 60,000 rows would give pages from just one month. We want many months.

## Analogy: a library with 15 bookcases
FineWeb is a library with 15 bookcases (files), each with ~1,000 shelves (row groups).
Books on one shelf were collected in the same month.

To borrow 60,000 books that represent the whole library:
1. Write down every shelf in the library (all 14,874).
2. Shuffle that list with a fixed seed, so the "random" order is the same every time.
3. Walk to shelves in that order. From each shelf, take at most **500** random books.
4. **Carry one shelf at a time.** Put it back before taking the next.
5. Stop at 60,000 books, then shuffle the books themselves.

Step 4 is why memory stays low. Step 3's limit of 500 is why the sample covers ~120
different shelves (and therefore many months) instead of a few.

## The code, piece by piece

```python
FINEWEB_FILES = "datasets/HuggingFaceFW/fineweb/sample/10BT/*.parquet"
SAMPLE_SEED = 42
DOCS_PER_ROW_GROUP = 500
```
**Constants** (fixed settings, written in CAPITALS by convention). `*.parquet` is a
**pattern**: `*` means "any name", so it matches all 15 files.

```python
def peak_memory_gb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 1e9 if sys.platform == "darwin" else peak / 1e6
```
Asks the operating system for the most memory this program has used so far. macOS
("darwin") reports bytes and Linux reports kilobytes, hence the two divisions. This is what
printed `(peak memory 1.0 GB)` in the log.

```python
def sample_fineweb(n, *, seed=42, docs_per_row_group=500, filesystem=None, pattern=FINEWEB_FILES):
```
- `def` defines a **function**: a named, reusable block of code.
- `n` is how many pages we want.
- `*` means the settings after it must be given **by name**, e.g. `seed=7`. This prevents mix-ups.
- `filesystem=None`: normally we read from Hugging Face. Tests pass a *local* filesystem so
  they never touch the internet. Swapping in a stand-in like this is called **dependency
  injection**, and it's how this function has tests that run without network.

```python
fs = filesystem or HfFileSystem()
paths = sorted(fs.glob(pattern))
```
`HfFileSystem` lets us treat Hugging Face like a folder on disk. `glob` lists the files matching
the pattern; `sorted` fixes their order, so results don't depend on the order the server lists them.

```python
for path in paths:
    with fs.open(path, "rb") as f:
        count = pq.ParquetFile(f).metadata.num_row_groups
    row_groups.extend((path, i) for i in range(count))
```
**Write down every shelf.** For each file, read only its **metadata** (a small summary at the
end of the file) to learn how many row groups it has. The result is a list of
`(file, row-group number)` pairs, 14,874 of them.
- `with … as f:` opens the file and **closes it automatically** afterwards, even if something fails.
- `"rb"` = read, binary (not text).

```python
rng = np.random.default_rng(seed)
for index in rng.permutation(len(row_groups)):
```
`rng` is a **random number generator** started from the seed. `permutation` returns all
shelf numbers in a shuffled order, the same order every time for the same seed.

```python
texts = pq.ParquetFile(f).read_row_group(group, columns=["text"])["text"].to_pylist()
```
**Take one shelf off.** Read one row group, **only the `text` column**, and turn it into a
plain Python list of strings. Only this one block is downloaded.

```python
take = min(docs_per_row_group, len(texts), n - len(documents))
documents.extend(texts[i] for i in sorted(rng.choice(len(texts), size=take, replace=False)))
```
Take up to 500 pages, fewer if the shelf is small or we're nearly done.
`rng.choice(..., replace=False)` picks *distinct* random positions.

```python
del texts
gc.collect()
pa.default_memory_pool().release_unused()
```
**Put the shelf back.** Delete the block, ask Python's **garbage collector** to free
unused memory now, and ask PyArrow (the Parquet library) to hand its spare memory back
to the system.

```python
else:
    raise ValueError(...)
```
A `for … else` runs the `else` only if the loop ended **without** `break`, which here means
we ran out of shelves before reaching `n`. That's an error.

```python
order = rng.permutation(len(documents))
return [documents[i] for i in order]
```
Finally, shuffle the pages themselves. This matters: the **first 2,000** pages become the
exam (note 4), and without this shuffle they'd all come from the first 4 shelves.

## What it produced in our run
- `Found 15 files with 14874 row groups`
- 60,000 pages in about 2.5 minutes, at a **peak memory of 1.0 GB**

## Why not the old way?
M1 and M2 used the `datasets` library's **streaming** mode with a shuffle buffer. On Colab it
kept using more memory as it read, and the system killed it at ~30,000 pages (note 10).
Reading row groups ourselves made memory predictable: one block at a time.

## Check questions
1. Why don't we just take the first 60,000 rows of file `000`?
2. What does reading only the `text` column save?
3. Why shuffle the 60,000 pages at the end?
4. Why does the function accept a `filesystem` argument?
