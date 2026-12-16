# Milestone 3 line by line

Open `experiment.py` next to this guide. We'll leave that file whenever it calls another function and come back when the function returns. Keep asking **“What is in this variable right now?”** Line numbers refer to DedupBench commit `342ec30`. Numbers in the tiny examples are illustrative unless attributed to the smoke config.

```bash
uv run dedupbench prepare --config configs/smoke.toml
uv run dedupbench train --config configs/smoke.toml --variant raw --seed 0 --device cpu
uv run dedupbench summarise --config configs/smoke.toml
```

## 1. Enter at `cli.py`, then open the TOML

**Lines 24–46.** `build_parser()` declares the command vocabulary. The inner `add()` creates a subcommand and makes `--config` required for it. `type=Path` turns the typed filename into a path object. For `train`, `choices=VARIANTS` limits variant names, `type=int` turns the text `"0"` into the integer `0`, and `store_true` turns the presence of `--all` into a Boolean.

**Lines 49–63.** `parse_args()` fills an object. For the first command, `args.command == "prepare"` and `args.config == Path("configs/smoke.toml")`. Line 60 passes that path to `ExperimentConfig.load()`. Line 63 waits for `prepare(config)` to return a dictionary, formats it as JSON, and prints it. [cli.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/cli.py#L24)

**`experiment.py`, lines 35–65.** A dataclass supplies the constructor for its named fields. `frozen=True` prevents reassignment to a field after creation. `@classmethod` gives `load()` the class as `cls`. Line 56 first reads a string from disk, then parses it into a dictionary. For example, `raw["data"]["pool_size"]` is now the integer `2000`. The `**` at line 62 unpacks dictionary entries as keyword arguments. For a tiny example:

```python
settings = {"pool_size": 2000, "validation_size": 200}
data = DataConfig(**settings)
# Equivalent to DataConfig(pool_size=2000, validation_size=200).
```

Fields you omit take that class's defaults. Lines 59–61 make the output paths and turn the seed list into a tuple. Line 57 returns an object through which you can now say `config.data.pool_size`. [experiment.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py#L35)

## 2. `prepare()`, line 83 · Find the page strings

`(source or sample_fineweb)(config.data.pool_size)` has two operations. First pick the callable. The terminal call leaves `source=None`, so it picks `sample_fineweb`. Tests can supply a function that returns fixture pages. Then call the chosen function with `2000`. Finally `list(...)` ensures `documents` is a list of page strings. [experiment.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py#L75)

**`data.py`, lines 49–63.** Validate the counts, then use the supplied filesystem or create a Hugging Face one. `glob(pattern)` finds file paths. `with fs.open(...)` opens a remote file and closes it when the block exits. `metadata.num_row_groups` tells you how many independently readable blocks the file has. If one file had two groups, line 62 would add `(path, 0)` and `(path, 1)`. At this point `row_groups` holds addresses of blocks, and `documents` has yet to be created.

**Lines 65–90.** Seed the random generator and create `documents = []`. `rng.permutation(...)` gives the group indices in shuffled order. Unpack an address into `path, group`. Line 71 reads that group's `text` column into `texts`. Line 72 takes the smallest of the per-group cap, the rows available, and the number still needed. For example, with 1,800 pages collected and 600 in this group, `take = min(500, 600, 200) = 200`.

Line 73 draws unique row indices within the group, sorts those indices, and appends the corresponding strings. Lines 74–76 release the temporary group's data and ask Arrow to release unused memory. Lines 77–83 log when the sample crosses a progress boundary. Lines 84–87 stop when the requested count is reached or raise if the loop exhausts the groups. Lines 89–90 shuffle the final page order and return the list. **Back at line 83, `documents[0]` is now one complete page string.** [data.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/data.py#L36)

## 3. `prepare()`, lines 85–90 · Build three lists out of the same pool

**`variants.py`, lines 82–95.** Confirm there are pages for both splits. `documents[:200]` takes validation, and `documents[200:]` takes the prospective training pool. `enumerate(validation)` yields `(index, text)`. The resulting dictionary has keys such as `("val", 0)` and `("train", 0)`. `|=` adds the training entries to the same dictionary.

When line 93 calls `find_near_duplicates()`, jump into **`lsh.py`**. The function makes each page's normalized shingle set with `shingles()`, skips empty sets, and uses `MinHasher.signature()` to fill a second dictionary under the same keys. `candidate_pairs()` checks signature lengths and divides each signature into bands. `chunk.tobytes()` turns four stored scores into the bytes portion of the dictionary key. `buckets[(band, chunk.tobytes())].append(key)` adds the page ID to that bucket. `combinations(keys, 2)` generates pairs from a bucket, and the set keeps a pair once. Back in `find_near_duplicates()`, `jaccard()` scores only those candidates by dividing shared shingles by distinct shingles in either set. A returned entry can look like `{(("val", 0), ("train", 2)): 0.65}`. The key identifies the two pages. The value is their exact shingle score. [lsh.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/lsh.py#L22)

**Follow the calls inside that search.** In `exact.py` lines 10–13, normalize Unicode first, lowercase, then split and rejoin to collapse whitespace. In `similarity.py` lines 8–15, split into words and loop over the starts of consecutive three-word windows. If `words = ["the", "quick", "brown", "fox"]`, then `words[0:3]` and `words[1:4]` give the two phrases. The set keeps each phrase once. Lines 18–22 compute the exact Jaccard score from the two sets, with a special case for two empty sets.

In `minhash.py` lines 37–43, the constructor creates two arrays of 128 seed-derived coefficients. Lines 23–26 convert each phrase to a deterministic integer with BLAKE2b. In lines 45–53, the scoring expression builds a table whose rows are rules and whose columns are the current page's phrase IDs. In a single cell it calculates `(a[rule] * phrase_id + b[rule]) % PRIME`. `hashed.min(axis=1)` keeps one score per row. The resulting 128 scores are saved under that page's key before LSH slices them. Think of the handoff as `pieces[key]` → `signatures[key]` → bucket membership → candidate pair → exact score. The whole-page `doc_hash()` used below is SHA-256 of the normalized page, a separate operation from scoring individual shingles. [Shingles](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/similarity.py#L8) · [MinHash](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/minhash.py#L23) · [Whole-page hash](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/exact.py#L10)

**`variants.py`, lines 98–103.** Build a set of normalized whole-page SHA-256 hashes for validation. Add exact matches to `leaked`. For each verified pair crossing the split, add the training index. In the example above, add `2`. `clean` now contains the indices allowed in all training variants.

**Lines 106–112.** Walk `clean` in order. Suppose training pages at index 0 and index 1 have the same normalized hash. At index 0, add its hash to `seen` and append `0` to `exact`. At index 1, the hash is already present, so the branch is skipped. `exact` contains original pool indices.

**Lines 115–122.** `position` maps original indices to their positions inside `exact`. If `exact = [0, 3, 4]`, then `position = {0: 0, 3: 1, 4: 2}`. Only training pairs whose two pages survived exact filtering enter `train_pairs`. Translate those endpoints to positions before grouping. A verified pair joining original pages 0 and 3 becomes `(0, 1)`.

**Jump to `_group_leaders()`, lines 50–68.** Start with `leader = [0, 1, 2]`, so every position is its own group. `find(i)` follows parent indices until it reaches a root and shortens the path along the way. For `(0, 1)`, set position 1's parent to 0, giving `[0, 0, 2]`. Back at line 122, keep original page 0 and page 4 because their positions equal their leaders. Page 3 belongs to page 0's group. If another pair connects position 2 to position 1, it joins the same group through root 0.

**Lines 124–139 and 142–160.** Turn indices back into page strings with `pool[i]`. Return the shared validation texts, three training lists, and counts. Back in `prepare()`, line 90 calls `save_variants()`. That creates the output directory, writes each list as one JSON object per line, then writes the counts to `stats.json`. `read_jsonl()` can read those saved strings later. [variants.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/variants.py#L50)

## 4. `prepare()`, lines 100–107 · Convert the pages to token arrays

**`tokenizer.py`, lines 21–35.** Validate the vocabulary bound so token IDs fit the chosen integer type. Create a BPE tokenizer, configure byte-level preparation and decoding, and reserve the end-of-text token. The trainer receives an initial byte alphabet and learns which neighboring pieces to merge from `variants.train["raw"]`. The return value is a fitted tokenizer object.

**Lines 38–51.** Look up the numeric ID of the page separator. `encode_batch()` returns one encoding per text. Imagine the first page produces `[18, 52]` and the second produces `[10, 64]`, with separator ID 0. Line 49 extends the accumulating list with the page's IDs. Line 50 adds one separator. After two pages, `ids = [18, 52, 0, 10, 64, 0]`. Line 51 returns a one-dimensional NumPy array of unsigned 16-bit integers. [tokenizer.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/tokenizer.py#L21)

**Back in `prepare()`.** Line 101 saves the tokenizer itself. Line 102 saves the encoded validation stream. Lines 103–104 save each of the three training streams. Lines 106–107 turn the stats dataclass into a plain dictionary and return it. The CLI finally prints that dictionary. [experiment.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py#L100)

## 5. The next terminal command · Open one run and build its model

**`cli.py`, lines 64–76.** For the command at the top, `jobs = [("raw", 0)]`. The `--all` comprehension is a nested loop instead:

```python
jobs = []
for seed in config.seeds:
    for variant in VARIANTS:
        jobs.append((variant, seed))
```

The job loop unpacks a pair into `variant, seed`. Under `--all`, line 72 checks for the exact expected result filename, and `continue` skips to the next job if it exists. Line 75 calls `run()`. [cli.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/cli.py#L64)

**`experiment.py`, lines 110–128.** `_load_tokens()` calls `np.load()`. `run()` checks the variant and resolves the device, then loads `raw.npy` and `validation.npy` into arrays for `train()`. At this point the model sees token IDs through these arrays. [experiment.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py#L110)

**`train.py`, lines 91–103.** `set_seed()` seeds Python and PyTorch. Its returned NumPy generator is unused in this call. Line 92 creates a separate seeded PyTorch generator for choosing batch starts. Line 93 calls the GPT constructor and moves the model to the device. Lines 94–100 create AdamW and configure optional CUDA mixed precision. Lines 102–103 calculate 195 smoke steps and start a timer. [train.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py#L81)

**`model.py`, lines 31–42, 59–69, 79–98.** Smoke width 64 divides into two heads. The GPT constructor makes a token embedding table, a position table, two registered blocks, a final layer norm, and a vocabulary projection. Each block's constructor creates two norms, one attention module, and a feed-forward stack. Attention's constructor creates a single projection for query, key, and value and another to combine the heads. Line 87 points the output weights at the same parameter as the token embeddings. `self.apply()` visits modules to initialize linear and embedding weights with small random values and linear biases with zero. `num_parameters()` later sums the number of scalar values in the parameters. [model.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/model.py#L23)

## 6. Follow one update into the model and back out

**`train.py`, lines 104–109 and 39–57.** Each iteration sets the learning rate, then calls `sample_batch()`. At step 0 the ten-step warmup gives `0.001 × 1 / 10 = 0.0001`. After warmup the cosine gradually lowers it. `torch.randint()` picks start offsets. To see why the targets are shifted, expand lines 55–56 for one offset:

```python
tokens = [18, 52, 0, 10, 64, 0]
start = 0
context = 3
x_row = tokens[start : start + context]          # [18, 52, 0]
y_row = tokens[start + 1 : start + 1 + context]  # [52, 0, 10]
```

The real function stacks 16 rows of length 64, casts the arrays to 64-bit integers, and converts them to tensors. Back in the training loop, calling `model(x, y)` enters `GPT.forward()`. [train.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py#L39)

**`model.py`, lines 100–108.** Read the input sequence length and check it fits the context. Create position indices `0…63`. Look up the token vectors and add a position vector at each location. `x` is now `[16, 64, 64]`, meaning windows, positions, and features. Line 108 calls each block, passing the previous block's output into the next.

**Inside `Block.forward()`, lines 71–75.** Normalize the input features at each position, call attention, and add its answer back to `x`. Then normalize that updated `x`, run it through the feed-forward stack, and add that answer too. Both additions are valid because the sublayers return the same shape as the input.

**Inside `SelfAttention.forward()`, lines 44–55.** Unpack the tensor's three dimensions. The projection at line 46 turns 64 features into 192, then `split(width, dim=2)` makes three 64-feature tensors. Read line 48 as “for each of Q, K, V, split its feature axis into two heads and move the head axis before the position axis.” Each tensor is now `[16, 2, 64, 32]`. The attention call uses query–key scores to weight values. `is_causal=True` keeps a position from reading later tokens. Line 53 moves the axes back and joins the two heads into width 64. Line 54 applies the final attention projection.

**Back in `GPT.forward()`, lines 109–112.** After both blocks, normalize and score all 1,024 possible next IDs for each position. `logits` is `[16, 64, 1024]`. If targets are present, flatten the first two dimensions so there are 1,024 prediction rows, each with 1,024 vocabulary scores. Flatten the targets to 1,024 expected IDs in the same order. Cross-entropy returns one scalar. That scalar is the value assigned to `loss` back at training line 109. [model.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/model.py#L44)

**`train.py`, lines 110–117.** Clear gradients from previous steps. `backward()` computes how the current loss changes with the weights. Undo loss scaling on CUDA, clip large gradients, and let the optimizer update the weights. The scaler then updates its scaling state when enabled. The log branch reports loss periodically. Step 1 samples new windows and calls the same model with the weights just updated. [train.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py#L104)

## 7. Score the held-out text, then save and summarise

**`train.py`, lines 60–78 and 119–131.** Evaluation disables gradients and switches the model to evaluation mode. Line 67 chooses how many complete windows fit both the file and the budget. Lines 72–75 walk consecutive slices and shift targets by one. Line 76 takes each batch's mean loss times its number of windows. Dividing the sum by the total windows weights the last, possibly smaller batch correctly. The windows all have the same length. Back at line 123, exponentiate validation loss to get perplexity, then return that and the other run metrics. [train.py](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py#L60)

**`experiment.py`, lines 129–136, and `reproducibility.py`, lines 41–77.** `RunRecord(...)` puts config, metrics, and seed together. `config.as_dict()` converts paths to strings and the seed tuple to a list. `**` expands those entries into the record's dictionary alongside this job's variant and device. The record also captures the Git commit and UTC creation time by default. `save()` creates the run directory and writes `smoke-raw-seed0.json`. The CLI receives the record and prints its validation perplexity. [Run records](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/reproducibility.py#L41)

**`experiment.py`, lines 139–164.** When you run `summarise`, read each JSON in the run directory. `RunRecord.load()` parses it and passes its fields back into the constructor. Group records by variant. Then collect each group's losses and perplexities, calculate the mean and sample standard deviation, and append a Markdown row. With just the single command above, expect one raw run. The standard-deviation helper displays zero for that single record. It takes repeated runs to observe spread. [Summary](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py#L139)

If you're starting in the editor, break on **`experiment.py` line 83**. Step over it, inspect `type(documents)` and `documents[0][:100]`, then step into `build_variants()` at line 85. For training, break at **`train.py` line 107**, step over once, and inspect `x[0, :5]` and `y[0, :5]`. Predict the first target before looking. Those two breakpoints show the actual transition from page strings to the questions and answers the model trains on.
