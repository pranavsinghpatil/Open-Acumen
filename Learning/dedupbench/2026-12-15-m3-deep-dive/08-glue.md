# 8. The glue: `configs/m3.toml`, `experiment.py`, `cli.py`, run records

## Why these exist
The previous files are the building blocks. These three wire them together so that:
- every setting lives in **one file**;
- the experiment runs as **three short commands**;
- every result is **saved with the exact settings and code version** that produced it.

That last point is the difference between "I got 104.9 once" and a result anyone can check.

## `configs/m3.toml`: all the settings
**TOML** is a simple settings-file format: `key = value`, grouped in `[sections]`.

```toml
name = "m3"
data_dir = "data/m3"          # where prepared data goes
runs_dir = "experiments/m3"   # where run records go
seeds = [0, 1, 2]

[data]
pool_size = 60_000
validation_size = 2_000
threshold = 0.5
vocab_size = 8192

[model]                       # ~7M parameters
context = 256
layers = 6
heads = 8
width = 256
vocab_size = 8192

[train]
tokens = 30_000_000
batch_size = 64
learning_rate = 1e-3
min_learning_rate = 1e-4
warmup_steps = 100
weight_decay = 0.1
eval_tokens = 1_000_000
```
To try a bigger model, edit this file, not the code. `configs/smoke.toml` is a tiny version
that runs on a laptop CPU in about a minute, just to check that nothing is broken.

## `experiment.py`: the three steps as functions

**`ExperimentConfig.load(path)`** reads the TOML file into the config classes
(`DataConfig`, `ModelConfig`, `TrainConfig`). A typo such as `layer = 6` fails immediately
instead of being silently ignored.

**`prepare(config)`**, i.e. Step 1:
1. `sample_fineweb(60000)` → pages (note 3)
2. `build_variants(...)` → exam + 3 piles, saved as JSONL (note 4)
3. `train_tokenizer(raw)` → the dictionary, saved as `tokenizer.json` (note 5)
4. `encode_documents(...)` → `validation.npy`, `raw.npy`, `exact.npy`, `minhash.npy`
5. returns the stats

**`run(config, variant, seed)`**, i.e. one training run:
1. pick `cuda` if a GPU exists, else `cpu`
2. load that pile's tokens + the exam tokens
3. `train(...)` → metrics (note 7)
4. save a **RunRecord**, e.g. `experiments/m3/m3-raw-seed0.json`

**`summarise(runs_dir)`**, i.e. Step 3: reads every RunRecord, groups them by pile, and prints
**mean ± standard deviation** per pile.

## RunRecord: the lab notebook entry
From `reproducibility.py` (written during project setup). Each run's JSON file contains:
- `name`, `seed`;
- `config`: every setting, plus which pile and device;
- `metrics`: val loss, perplexity, steps, tokens, epochs, seconds;
- `git_commit`: the exact code version;
- `created_at`: when it ran.

Your 9 records are in Google Drive at `MyDrive/dedupbench/experiments/m3/`. Open one: it's
plain text.

## `cli.py`: the `dedupbench` command
**CLI** = command-line interface, a program you run by typing a command.
`pyproject.toml` connects the word `dedupbench` to `cli.py`'s `main()` function.

```
dedupbench prepare   --config configs/m3.toml
dedupbench train     --config configs/m3.toml --all          # or --variant raw --seed 0
dedupbench summarise --config configs/m3.toml
```
- `argparse` (Python's built-in tool) reads the words you typed: the **subcommand**
  (`prepare`/`train`/`summarise`) and the **flags** (`--config`, `--all`…).
- `--all` → list every (pile, seed) pair, skip any whose record file already exists, and run
  the rest. That's why a disconnected Colab can just re-run.
- **Logging:** prints our progress lines with a timestamp (`18:21:17 step 183/1831…`) and
  hides chatter from other libraries (that's what removed the flood of HTTP lines).

## How a command travels
```
you type:  dedupbench train --config configs/m3.toml --all
  → cli.main()            reads the words, loads the config
  → experiment.run()      × 9, skipping finished ones
      → train.train()     the loop (note 7) using model.GPT (note 6)
      → RunRecord.save()  writes experiments/m3/m3-<pile>-seed<n>.json
```

## Tests: how we know each piece works
Every file has a matching test file in `tests/` (80 tests, 100% of lines covered). Examples:
- `test_model.py` checks that changing a *future* token never changes earlier predictions
  (no peeking).
- `test_train.py` checks that the same seed gives exactly the same result twice.
- `test_variants.py` checks that a training copy of an exam page is removed from all piles.
- `test_data.py` checks the sampler on small fake Parquet files, without internet.

`make check` runs them all, plus style and type checks. GitHub runs the same on every push (CI).

## Check questions
1. Where would you change the model's size, and why not in the code?
2. What makes a result traceable to the exact code that produced it?
3. Why can `train --all` be safely re-run after a disconnect?
