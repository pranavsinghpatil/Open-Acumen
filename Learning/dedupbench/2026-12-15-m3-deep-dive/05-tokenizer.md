# 5. `tokenizer.py`: turning text into numbers

## Why this file exists
A neural network only does arithmetic, so it can't read letters. Every piece of text must
become a list of numbers first. The **tokenizer** decides how text is cut up and which number
each piece gets.

## The options, and why we chose BPE
| Approach | Example: "unhappiness" | Problem |
|---|---|---|
| One number per **character** | u,n,h,a,p,p,i,n,e,s,s = 11 numbers | Sequences get very long, and each number means little |
| One number per **whole word** | "unhappiness" = 1 number | Needs millions of words; any new word ("rizz") is unknown |
| **Subword pieces (BPE)** | "un", "happi", "ness" = 3 numbers | A good middle ground: what GPT models use |

## How BPE (Byte-Pair Encoding) learns its pieces
Analogy: **inventing shorthand while taking notes.** You start by writing every letter. You
notice you keep writing "t" followed by "h", so you invent one symbol for "th". Then "th" + "e"
is common, so "the" gets a symbol. You keep going until you have enough symbols.

BPE does exactly this on our training text:
1. Start with the 256 possible **bytes** (every character on a computer is made of bytes).
   So *any* text can be written, even emoji or Hindi. Nothing is ever "unknown".
2. Count every neighbouring pair of pieces across all the text.
3. Merge the most common pair into a new piece.
4. Repeat until there are **8,192 pieces** (our `vocab_size`).

The result is the **vocabulary**: 8,192 pieces, each with a number from 0 to 8,191.
Common words become one piece; rare words become a few pieces.

## The special separator token
We add one extra piece, `<|endoftext|>`, and put it between pages. It tells the model "one
page ended and an unrelated one begins", so it doesn't try to connect the end of a cooking
page to the start of a football page.

## Why it's trained once, on `raw`
All three piles must be read **with the same dictionary**. If each pile had its own, the
models' scores wouldn't be comparable: a different dictionary changes what "one token" means.
`raw` contains all the training pages, so the dictionary learned from it covers every pile.
The exam pages are *not* used to build it, which keeps the exam unseen.

## The code, piece by piece

```python
tokenizer = Tokenizer(models.BPE())
tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tokenizer.decoder = decoders.ByteLevel()
```
- A BPE tokenizer from the Hugging Face `tokenizers` library (written in Rust, so it's fast).
- The **pre-tokenizer** first converts text to bytes and splits it roughly at spaces, so merges
  never join pieces across two words.
- The **decoder** does the reverse, turning numbers back into readable text.

```python
trainer = trainers.BpeTrainer(
    vocab_size=vocab_size,
    special_tokens=[END_OF_TEXT],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
)
tokenizer.train_from_iterator(texts, trainer=trainer)
```
Learn the merges from our texts until there are `vocab_size` pieces, with `<|endoftext|>`
reserved and all 256 bytes included from the start.

```python
def encode_documents(tokenizer, texts):
    eot = tokenizer.token_to_id(END_OF_TEXT)
    ids = []
    for encoding in tokenizer.encode_batch(list(texts)):
        ids.extend(encoding.ids)
        ids.append(eot)
    return np.array(ids, dtype=np.uint16)
```
Turn every page into numbers and join them into **one long stream**, with `<|endoftext|>`
after each page.

`uint16` = an unsigned 16-bit whole number, which holds values 0 to 65,535. Our numbers only
go up to 8,192, so this uses **2 bytes per token** instead of the usual 8. That's 4× smaller files.

## What it produced in our run
- `data/m3/tokenizer.json`: the learned dictionary.
- `raw.npy`, `exact.npy`: 48,052,208 tokens each. `minhash.npy`: 48,042,033. `validation.npy`.
  (`.npy` is NumPy's format for saving an array of numbers.)
- That's about **830 tokens per page** on average.
- Training the tokenizer and encoding took about 6 minutes.

## Try it yourself (optional)
In Colab after Step 1:
```python
from tokenizers import Tokenizer
tok = Tokenizer.from_file("data/m3/tokenizer.json")
enc = tok.encode("Deduplication makes training data cleaner.")
print(enc.tokens)   # the pieces
print(enc.ids)      # their numbers
```

## Check questions
1. Why not give every word its own number?
2. Why can a byte-level tokenizer never meet an "unknown" character?
3. Why must all three piles use the same tokenizer?
4. What is `<|endoftext|>` for?
