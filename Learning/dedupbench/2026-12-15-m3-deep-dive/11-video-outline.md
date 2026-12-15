# 11. Demo video outline (≈10–12 minutes)

A scene-by-scene plan. Each scene says what to **show** and what to **say**, using the notes
above as your source. Speak in your own words; these are prompts, not a script.

| # | Scene (time) | Show | Say (the key point) | Notes to revise |
|---|---|---|---|---|
| 1 | Hook (0:30) | The results table | "I removed duplicate pages from training data and the model got… no better. Here's why that's interesting." | 09 |
| 2 | The question (1:00) | README diagram | LLMs train on web data full of copies; everyone deduplicates; does it actually help a small model? | 01 |
| 3 | M1 + M2 recap (1:00) | `exact.py`, `lsh.py` | Exact = identical text via fingerprints; MinHash + LSH = near-copies without comparing every pair. | M1/M2 journal entries |
| 4 | The fair test (1:00) | Flow diagram in note 01 | Same model, same 30M tokens, same seeds: only the data changes. The charger analogy. | 01 |
| 5 | Getting the data (1:30) | `data.py`, Step 1 log | Library analogy: random shelves, 500 books each, one shelf at a time → 1 GB memory. | 03 |
| 6 | Exam + 3 piles (1:30) | `variants.py`, `stats.json` | Lock away 2,000 exam pages; remove leaks; raw / exact / minhash. Friend-circle grouping. | 04 |
| 7 | Text → numbers (1:00) | Tokenizer demo in Colab | BPE = inventing shorthand; 8,192 pieces; same dictionary for everyone. | 05 |
| 8 | The model (1:30) | `model.py` | Predict the next token; attention = look back for clues; 6.9M parameters. | 06 |
| 9 | Training live (1:00) | Step 2 log scrolling | Loss falls from ~6 to ~4.6: the model is learning. Guess → measure → step. | 07 |
| 10 | Results (1:30) | Table | Perplexity ≈ 105; raw = exact exactly (reproducible); minhash gap 0.7 < noise 1.8 → no difference. | 09 |
| 11 | What broke (1:00) | Exit 137 log | OOM at 30k pages; diagnosed; fixed with row-group sampling. | 10 |
| 12 | What's next (0:30) | M2 template examples | Leftover near-copies are templates, so next: remove repeated sections, not whole pages. | 09 |

## Before recording
- [ ] Answer every check question in notes 01–10 out loud.
- [ ] Open one RunRecord JSON from Drive to show on screen.
- [ ] Run the tokenizer snippet from note 05 to show live.
- [ ] Have the GitHub repo and README open in a tab.
