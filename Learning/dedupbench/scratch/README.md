# Scratch experiments

Small throwaway scripts I used to build intuition. They import the
[dedupbench](https://github.com/pranavsinghpatil/dedupbench) package, so run them from inside
that repo with `uv run python <script>`.

| Script | What it shows |
|---|---|
| [minhash_lottery.py](minhash_lottery.py) | MinHash as a "lottery": the chance two documents pick the same first shingle equals their Jaccard similarity. More rounds → steadier estimate. |
| [lsh_demo.py](lsh_demo.py) | LSH on 6 sentences: only pairs sharing an identical fingerprint chunk get compared. Change `CHUNK_SIZE` and watch pairs get flagged or skipped. |
