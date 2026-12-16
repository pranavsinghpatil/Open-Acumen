# Milestone 3 from `smoke.toml` to perplexity

Start with one page of text. By the end of Milestone 3, that page may have been kept in one training dataset, removed from another, or set aside for validation. If it stays in training, its words become token IDs. Some of those IDs appear in a batch the model uses to practise predicting the next token. After training, the model is scored on held-out pages. This guide follows those handoffs in the order they happen.

The numbers in the small examples are made up for hand calculation. The file names, settings, and execution paths describe DedupBench at commit `342ec30`. [DedupBench source](https://github.com/pranavsinghpatil/dedupbench/tree/342ec3071db903fd539de6f8d83e3a145904afd7)

## 1. The question the experiment asks

Milestone 2 asked which pages were near-copies. Milestone 3 asks **whether changing which pages a small language model sees changes how well it predicts text it was held out from training**.

Train the same kind of model three ways. Give it the same tokenizer, the same training-token budget, and the same validation data each time. Change the training dataset:

| Variant | Pages the model can draw from |
|---|---|
| `raw` | All training pages that survived the shared validation-leakage filter |
| `exact` | The same pool, keeping the first occurrence of each normalized document |
| `minhash` | The exact survivors, keeping one page per detected group of near-copies |

Each variant gets a fresh model for every seed. A seed controls random choices such as the initial weights and the sequence of window draws. Repeating the comparison across seeds gives you a sense of how much results move when those choices change.

## 2. Start at the file open in the editor

TOML is a text format for settings. A line such as `context = 64` assigns a value. A header such as `[model]` says which group the following settings belong to. `ExperimentConfig.load()` reads the file with `tomllib`, converts paths to `Path` objects, and builds three configuration objects. Missing keys get defaults from the corresponding dataclass. Paths are relative to the directory you run the command from.

| Where | Smoke setting | What it controls |
|---|---|---|
| Top level | `name = "smoke"` | Prefix on each run record |
| Top level | `data_dir = "data/smoke"` | Where prepared pages, tokenizer, and token arrays go |
| Top level | `runs_dir = "experiments/smoke"` | Where training writes results |
| Top level | `seeds = [0, 1]` | Two runs per variant, six runs with `--all` |
| `[data]` | `pool_size = 2_000` | Number of FineWeb pages sampled before any split |
| `[data]` | `validation_size = 200` | First 200 sampled pages are set aside. The other 1,800 enter the training pool before filtering |
| `[data]` | `threshold = 0.5` | A shortlisted pair passes the exact shingle Jaccard check at 0.5 or higher |
| `[data]` | `vocab_size = 1024` | Target vocabulary size for the tokenizer |
| `[model]` | `vocab_size = 1024` | Number of embedding rows and possible next-token output scores |
| `[model]` | `context = 64` | Input positions per training window |
| `[model]` | `width = 64` | Internal feature numbers representing each position |
| `[model]` | `heads = 2` | Two parallel attention computations, each with 32 features per head |
| `[model]` | `layers = 2` | Two Transformer blocks applied in sequence |
| `[train]` | `tokens = 200_000` | Requested number of training input positions to process |
| `[train]` | `batch_size = 16` | Number of windows per training update |
| `[train]` | `warmup_steps = 10` | Updates spent raising the learning rate to its configured peak |
| `[train]` | `eval_tokens = 20_000` | Target budget for scoring validation positions, rounded to complete windows |

The smoke file inherits a peak learning rate of `0.001`, a minimum learning-rate setting of `0.0001`, weight decay `0.1`, and model dropout `0.0`. Keep the tokenizer and model vocabulary settings aligned when editing the config. The full config instead samples 60,000 pages, reserves 2,000 for validation, trains three seeds per variant, and requests 30 million training tokens per run with a larger model. Smoke exercises the same path at smaller scale. [Smoke config](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/configs/smoke.toml) · [Full config](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/configs/m3.toml)

## 3. The terminal opens three separate stages

From the root of DedupBench:

```bash
uv run dedupbench prepare --config configs/smoke.toml
uv run dedupbench train --config configs/smoke.toml --variant raw --seed 0 --device cpu
uv run dedupbench train --config configs/smoke.toml --all --device cpu
uv run dedupbench summarise --config configs/smoke.toml
```

The installed `dedupbench` command calls `cli.main()`. The parser reads the subcommand and arguments, loads the config, and dispatches to the experiment code. The single-run command is useful when you want to follow one model first. `--all` then runs all configured variant–seed combinations, skipping any whose result JSON already exists. If you change the experiment settings and want fresh results, give the experiment a fresh output directory. The skip check uses file existence. [Command dispatch](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/cli.py)

The full Colab notebook wraps the same commands. Its opening cells mount Drive, install DedupBench, and point the data and experiment folders at Drive. The prepare cell uses the presence of `minhash.npy` as its skip check. The training cell calls `--all` on the full config, and the last cell prints the summary. The notebook's checkout cell names the original `m3-training` branch. The local commands above use your current checkout. [Colab notebook](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/notebooks/m3_colab.ipynb)

## 4. Prepare, stop one. Get page strings from FineWeb

`prepare()` asks `sample_fineweb()` for 2,000 documents. FineWeb stores pages in Parquet files. A **row group** is a block of rows that Parquet can read separately. Think about the actual inputs and outputs at each operation:

1. List the matching Parquet files in the FineWeb `sample/10BT` subset and sort the paths. This gives a stable starting order for the random draw.
2. Read file metadata and catalogue pairs of `(file path, row group index)`. Metadata tells the sampler how many groups each file has.
3. Shuffle that catalogue with sampling seed 42. For each chosen group, read its `text` column, draw up to 500 row indices without replacement, and keep those page strings. Stop when the sample is full.
4. Shuffle the collected pages once more. The order matters because the next stage takes validation from the front and favors earlier pages when choosing representatives.

This spreads the draw across row groups and avoids loading every column or the entire dataset. The sampler still retains the selected page strings in memory. The sampling seed is separate from the model-training seeds in TOML. Repeatability also depends on using the same source data and ordering. [Sampler](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/data.py)

## 5. Prepare, stop two. Split, check leakage, then build the variants

`build_variants()` first slices off validation. It labels pages with keys like `("val", 0)` and `("train", 0)` because the index alone would be ambiguous. It does one near-duplicate search over the combined pages, then uses the results for two jobs.

### How a pair earns a near-copy score

1. **Normalize text for comparison.** NFKC, lowercase, and collapse whitespace. The stored training pages keep their original text.
2. **Shingle.** Slide a three-word window one word at a time and collect distinct phrases. Those phrase sets are what exact Jaccard measures.
3. **MinHash.** Turn each phrase into a stable numerical ID. For each of 128 shared scoring rules, score all of a page's shingles and save that page's minimum. The result is one 128-number signature per page. Every round's minimum is saved, even if it later differs from another page's.
4. **LSH.** Cut the signature into 32 bands of four numbers. A dictionary groups page IDs under keys made from the band number and the exact bytes of its four scores. A complete matching band at the same position proposes a pair. A set keeps a proposed pair once even if it shares several bands.
5. **Verify.** For each proposed pair, divide the number of shared shingles by the number of distinct shingles in either set. Keep the pair at or above the threshold. Empty shingle sets are excluded from the near-duplicate search. LSH can miss qualifying pairs when none of their bands matches.

MinHash supplies the signature, LSH supplies candidate IDs, and exact Jaccard supplies the score used by the threshold. [Shingles and Jaccard](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/similarity.py) · [MinHash](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/minhash.py) · [LSH and verification](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/lsh.py)

### Walk through one small pool

Suppose page V is held out for validation. Page A is a detected near-copy of V. Pages B and C normalize to the same text, D is a near-copy of B, and E is independent. Assume those are the relevant relationships in the example.

- Remove A from the shared training pool. Seeing a close copy of a validation page could make the validation score look better through repeated text.
- **Raw** keeps B, C, D, E.
- **Exact** keeps B, D, E. The code uses SHA-256 over normalized text as the comparison fingerprint and keeps the first page for each fingerprint.
- **MinHash** keeps B and E. B and D form one detected near-copy group, and B is earlier in the training order.

The grouping code follows links. If B links to D and D links to F, all three belong to the same connected group even if B and F fall below the threshold when compared directly. The helper tracks parent indices and links the larger root to the smaller root, so the earliest page survives. That rule can remove a page with useful unique text. It is a real consequence of choosing whole-page deduplication.

`save_variants()` writes the original pages as JSON Lines under `data/smoke/text/`. One line means one object such as `{"text": "a page"}`. The same folder contains `stats.json` with the counts. A pair count and a removed-page count can differ because multiple pairs can belong to one group. [Variant builder](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/variants.py)

## 6. Prepare, stop three. Teach one tokenizer and use it everywhere

A neural network takes numbers. The tokenizer first learns a mapping between text pieces and integer IDs. **Byte-level BPE** starts with a byte alphabet and learns merges from frequent neighboring pieces. For example, if adjacent pieces corresponding to `l` and `ow` frequently occur together, a learned merge could let them become a single token. Actual merges depend on the training text. A token can cover a whole word, a piece of a word, punctuation, or spacing.

`train_tokenizer()` learns from the raw training variant after leakage filtering. `prepare()` saves that tokenizer and uses it for raw, exact, minhash, and validation. A shared tokenizer means ID 19 refers to the same piece in every run. Training the vocabulary on validation would let held-out text influence preprocessing, so this fit uses training pages only.

`encode_documents()` encodes each page, appends the reserved `<|endoftext|>` ID, and joins the IDs into one long stream. For example, if page A encodes to `[18, 52]`, page B to `[10, 64]`, and the separator ID is `0`, the stream is `[18, 52, 0, 10, 64, 0]`. Windows can cross page boundaries. The separator marks the boundary in the stream, and attention can still see earlier positions within the current window.

The stream is stored as unsigned 16-bit integers in a NumPy `.npy` file. This is a compact on-disk representation for IDs up to 65,535. Training converts selected batches to 64-bit integers for PyTorch indexing and targets. At the end of prepare you have `tokenizer.json`, three training arrays, and one shared `validation.npy`. [Tokenizer](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/tokenizer.py) · [Preparation](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py)

## 7. Train, stop one. Turn the token stream into questions and answers

Follow `raw`, seed 0. `run()` opens `raw.npy` and `validation.npy`, chooses the device, and calls `train()`. `set_seed()` seeds Python and PyTorch and supplies a NumPy generator for callers that need one. The training loop also creates its own seeded PyTorch generator for picking window starts. Seeds help reproduce the setup. Exact numerical agreement across devices and environments can vary.

`sample_batch()` randomly picks 16 start positions from the training stream. At each start it reads 64 inputs and a shifted window of 64 answers. Here is the operation with context 3:

```text
Token stream       [18, 52, 0, 10, 64, 0]
Input x at start 0 [18, 52, 0]
Target y          [52,  0, 10]
```

At input `18`, the expected next ID is `52`. At input `52`, the answer is `0`. At input `0`, the answer is `10`. The model receives the entire input window in one call. Its causal attention keeps earlier positions from reading ahead. The code needs one extra token after the input window to supply its final target.

In smoke, `x` and `y` each have shape `[16, 64]`. There are `16 × 64 = 1,024` target predictions per update. The stream is sampled with replacement, so an offset can be revisited. The loop uses `200_000 // 1_024 = 195` steps, or **199,680 training positions actually processed**. Every variant has the same number of draws, so a shorter stream is sampled more heavily relative to its size. [Batching and budget](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py)

## 8. Train, stop two. Follow one batch through the model

A **tensor** is an array of numbers with a shape. Keep track of the axes as the batch travels. This table uses the smoke settings.

| Operation | Shape | What the result means |
|---|---|---|
| Input token IDs | `[16, 64]` | 16 windows, 64 IDs in each |
| Token and position embeddings added | `[16, 64, 64]` | A 64-number vector per input position |
| One Q, K, or V tensor after head split | `[16, 2, 64, 32]` | Two heads, each with 32 features per position |
| Output of each Transformer block | `[16, 64, 64]` | Updated contextual vectors, ready for the next block |
| Final vocabulary projection | `[16, 64, 1024]` | 1,024 next-token scores for each input position |

### Embeddings give each position a starting vector

The token embedding is a learned table. If the input ID is 18, fetch row 18. The position embedding is a second learned table. If the token sits at position 0 in this window, fetch position row 0. Add the two vectors. One supplies information about which token appeared and the other supplies position within the window. As a window shifts, the same token can appear at a different position.

### Attention lets one position read information from preceding positions

`SelfAttention.forward()` projects each input vector into three vectors. **Query** is used to score what the current position attends to. **Key** is used to compute how well another position matches that query. **Value** contains the numbers that get combined using those attention weights.

For one position in one head, take dot products of its query with the keys, scale by the square root of the head width, mask future positions, then convert the remaining scores into weights with softmax. If the allowed weights were 0.8 and 0.2, the result would be `0.8 × value_one + 0.2 × value_two`. Each head learns its own projections. The code joins the heads and projects their combined output back to width 64. Causal masking means position 0 can attend to itself and position 1 can attend to positions 0 and 1.

### Each block also transforms each position on its own

A layer norm scales a position's features before each sublayer. The first sublayer is attention. The second is a feed-forward network that expands 64 features to 256, applies the nonlinear `GELU` activation, and projects back to 64. Attention exchanges information across positions. The feed-forward network acts independently at each position. Each sublayer adds its output to its input through a **residual connection**, preserving a direct route for the incoming representation. Two blocks repeat that pattern in smoke.

### The vocabulary head turns features into predictions

The final layer norm precedes a linear projection to 1,024 scores called **logits**. Bigger logits imply more probability after softmax. The output head shares its weight table with the token embedding, a choice called **weight tying**. The constructor initializes the linear and embedding weights with small random values. If you call `GPT.forward()` with input IDs alone, you get logits. Training passes the target IDs too, and the function returns mean cross-entropy loss. It flattens the batch and position axes so each prediction row lines up with one target. [Model](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/model.py)

## 9. Train, stop three. Turn a wrong prediction into a weight update

For one position, cross-entropy is the negative natural logarithm of the probability assigned to the correct token. Probability 0.8 costs about 0.22. Probability 0.1 costs about 2.30. The model can improve by increasing the probabilities it assigns to the actual next tokens.

One update in `train()` goes like this:

1. Set the learning rate for this step. Warmup raises it linearly. A cosine schedule then eases it toward the configured minimum.
2. Sample a batch and run the forward pass. The output is one average loss for that batch.
3. Clear old gradients and call backward. Backpropagation calculates how changing each weight would change the loss.
4. Unscale gradients when mixed precision is active and clip their overall norm to 1. Clipping bounds unusually large gradients.
5. Let AdamW update the weights using running gradient statistics, the learning rate, and weight decay. Weight decay applies a small shrinkage to parameters during an update. The next batch sees the updated model.

On CUDA the code uses float16 autocast and loss scaling. Smaller floating-point values can round to zero during gradient calculation, and scaling helps keep them representable. The smoke command above runs on CPU with mixed precision disabled. The saved result describes a completed run. Re-running an unfinished training job starts its model from scratch. [Training loop](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py)

## 10. Validate, save, and read the table

`evaluate()` switches the trained model into evaluation mode and disables gradient recording. It uses consecutive windows from the same shared validation stream for every model. The targets still sit one position ahead. Smoke can score up to `20_000 // 64 = 312` complete windows, or **19,968 predictions**, if enough validation tokens are available. The model's weights receive no updates during evaluation.

Suppose a run reports validation loss `4.65`. Perplexity is `exp(4.65) ≈ 104.6`. Lower validation perplexity means the model assigned higher probability, on average, to the actual held-out tokens. Compare the scores across variants and look at the variation across seeds before crediting a small difference to deduplication.

`run()` saves a JSON record such as `experiments/smoke/smoke-raw-seed0.json`. It includes the config, device, seed, Git commit, UTC timestamp, and metrics. The Git commit identifies the checked-out revision. Uncommitted edits are outside that identifier.

`summarise()` reads the records in the configured run directory, groups them by variant, and prints mean and sample standard deviation for validation loss and perplexity. The number under **Seeds** is the number of records in that group. **Unique train tokens** in the current table means the length of the prepared array, including repeated token IDs. **Epochs** is training positions processed divided by that array length. Since windows are randomly drawn, it is a measure of relative exposure to the stream. The final training loss is saved too, and represents the last sampled training batch.

A smoke run checks that all stages connect. The existing full-run notes report validation perplexity of **104.92 ± 1.82** for raw and exact, and **105.63 ± 0.72** for MinHash, across three seeds each. The notes report identical raw and exact training streams and 37 pages removed by MinHash. This run does not establish a clear performance difference. The observed change is small, the experiment has three seeds per variant, and the three datasets differ by very little. [Recorded results](09-results.md) [Evaluation and metrics](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/train.py) · [Run records](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/reproducibility.py) · [Summary](https://github.com/pranavsinghpatil/dedupbench/blob/342ec30/src/dedupbench/experiment.py)

## Follow the handoffs in the debugger

| Pause in | Look for |
|---|---|
| `ExperimentConfig.load()` | `raw` is the parsed TOML dictionary. `config.data`, `config.model`, and `config.train` carry its settings |
| `build_variants()`, after `find_near_duplicates()` | Look at one pair key. Is it train–train or validation–train? Which later filter uses it? |
| `encode_documents()`, inside the loop | `encoding.ids` belongs to one page. `ids` is the accumulated stream with separators |
| `sample_batch()`, before return | Compare a row of `x` with the same row of `y`. The second input is the first answer |
| `GPT.forward()`, just before cross-entropy | Match the three logits axes to the batch, input positions, and vocabulary |
| `evaluate()`, on the first window batch | Follow the same input–target shift on held-out text and the accumulation of mean loss |

The most concrete first breakpoint is in `sample_batch()`. Find `starts[0]`, check the tokens at that offset, and predict the first three values in `x[0]` and `y[0]`. That is the exact exercise the model repeats across the whole run.

## Check that you can explain the flow

1. **Why does D disappear only from MinHash in the worked example?** The validation filter left D in all variants. D survives exact comparison and then joins B's detected near-copy group.
2. **Could D's wording still influence the MinHash model?** It can influence the shared tokenizer because the tokenizer sees the raw training text. The MinHash training token stream is encoded from its surviving pages.
3. **Why can the validation stream use ID 18 with the same meaning as the training stream?** Both were encoded with the same saved tokenizer.
4. **Why does the first input position in `[18, 52, 0]` have target `52`?** The target array starts one token later. Causal attention prevents that position from reading the input position containing its answer.
5. **Where does the score in the results table come from?** Each model gets its own held-out loss. Perplexity is the exponential of that loss. The summary averages those perplexities across the run records for the variant.
