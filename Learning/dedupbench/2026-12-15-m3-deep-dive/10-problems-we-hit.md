# 10. Problems we hit, and how we fixed them

Real projects break. These are worth telling in the video: they show debugging, not just a
happy path.

## Problem 1: no progress output
**What we saw:** Step 1 printed nothing for a long time, and then stopped with `^C`. We couldn't
tell whether it was working, stuck or crashed.
**Cause:** the code had no progress messages, so a long silent step looked the same as a
frozen one.
**Fix:** added **logging**, timestamped progress lines (`Sampled 6,000/60,000 documents`,
`step 183/1831, train loss …`). These lines are what later showed *where* it was dying
(Problem 4).
**Lesson:** long-running jobs should always report progress.

## Problem 2: Step 2 ran on missing data
**What we saw:** `FileNotFoundError: No such file or directory: 'data/m3/raw.npy'`.
**Cause:** Step 1 had failed, but the notebook carried on to Step 2 anyway, because a `!`
shell line doesn't stop the notebook when it fails.
**Fix:** run each step as a `%%bash` cell with `set -e`, which stops at the first failure.
**Lesson:** fail loudly and early, instead of letting an error show up somewhere else later.

## Problem 3: a flood of "HTTP Request" lines
**What we saw:** hundreds of `HTTP Request: GET https://huggingface.co/...` lines.
**Cause:** our logging setting turned on *every* library's messages, not just ours.
**Fix:** show only `dedupbench` messages at INFO level; other libraries only show warnings.

## Problem 4 (the big one): killed at 30,000 pages
**What we saw:** three runs died at ~30,000 of 60,000 pages. The first runs showed `^C`; the
next showed `Killed` and **exit status 137**.
**Cause:** exit 137 means the operating system **killed the program for using too much
memory** ("OOM", out of memory). The `datasets` library's streaming mode kept using more memory as it
read. Others have reported the same thing on the Hugging Face forums.
**Diagnosis:** on a local test, the old method used 2.3 GB for 60k synthetic pages; the
new method used 0.4 GB.
**Fix:** a new sampler that reads one Parquet row group at a time, only the `text` column,
and frees it before the next (note 3). On Colab: **peak memory 1.0 GB**, no crash.
**Lesson:** when a process dies with no Python error, check the exit code. 137 = memory.

## Problem 5: Colab still ran the old code
**What we saw:** after the fix, the same crash happened again.
**Cause:** the fix was only on the laptop. Colab downloads the code from **GitHub**, which
still had the old version.
**Fix:** commit + push, then re-run cell 2 (which pulls).
**Lesson:** know *where* your code runs and *which version* it has. A quick check:
`git log --oneline -1`.

## Harmless warnings (ignore them)
- `ERROR: pip's dependency resolver … cudf-cu13 … pyarrow`: a Colab library we don't use.
- `You are sending unauthenticated requests to the HF Hub`: fine for public datasets; an HF
  token would only make downloads faster.

## Check questions
1. What does exit status 137 tell you?
2. Why did adding `set -e` prevent the confusing `raw.npy` error?
3. Why did the fix not work the first time we ran it on Colab?
