# Milestone 3 deep dive: training a model to test deduplication

These notes explain everything built in Milestone 3: why each piece exists, how it works,
and what our real run printed. They're written to be read in order, one idea per file, and
to work as the script for a demo video.

**The one question M3 answers:** if we remove duplicate pages from training data, does a
small language model learn better?

**The answer we got:** on FineWeb, no measurable difference, because FineWeb is already
clean. That is a real, honest result.

## Read in this order

| # | File | What you'll understand |
|---|---|---|
| ⭐ 0 | [00-the-journey.md](00-the-journey.md) | **Start here.** One continuous trip through M3 in the order the code runs: every file, function and important line, assuming no prior knowledge |
| 1 | [01-big-picture.md](01-big-picture.md) | The whole flow from start to end, and the vocabulary |
| 2 | [02-notebook-line-by-line.md](02-notebook-line-by-line.md) | Every line and keyword of the Colab notebook, and its output |
| 3 | [03-data-sampling.md](03-data-sampling.md) | `data.py`: picking 60,000 pages from FineWeb without crashing |
| 4 | [04-variants.md](04-variants.md) | `variants.py`: the exam split, leakage, and the 3 piles |
| 5 | [05-tokenizer.md](05-tokenizer.md) | `tokenizer.py`: turning text into numbers |
| 6 | [06-model.md](06-model.md) | `model.py`: what the GPT model is and how it predicts |
| 7 | [07-training.md](07-training.md) | `train.py`: how the model learns, and how we score it |
| 8 | [08-glue.md](08-glue.md) | `experiment.py`, `cli.py`, `configs/m3.toml`: how it's all wired |
| 9 | [09-results.md](09-results.md) | Reading the results table, and what it means |
| 10 | [10-problems-we-hit.md](10-problems-we-hit.md) | The crashes, why they happened, how we fixed them |
| 11 | [11-video-outline.md](11-video-outline.md) | A scene-by-scene plan for the demo video |
| 12 | [12-lessons-the-hard-parts.md](12-lessons-the-hard-parts.md) | Perplexity, batches/steps/epochs, the training loop, `data.py` and the model's flow, step by step with runnable examples |
| 13 | [13-from-smoke-to-perplexity.md](13-from-smoke-to-perplexity.md) | Follow the local smoke run from each TOML setting through tokens, tensor shapes, training, and results |
| 14 | [14-m3-line-by-line.md](14-m3-line-by-line.md) | Step through the actual Python lines, inspect variables at each handoff, and expand the compact loops |

Each file ends with **check questions**. If you can answer them out loud, you can explain
that part on camera.
