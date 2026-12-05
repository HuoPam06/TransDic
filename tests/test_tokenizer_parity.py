"""So sanh tokenizer cua transformers voi sentencepiece thuan.

Neu giong het thi co the bo han transformers + torch khoi goi cai dat
(tiet kiem ~2 GB va thoi gian khoi dong).
"""

import json
import sys
from pathlib import Path

import sentencepiece as spm
from transformers import NllbTokenizer

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

tok = NllbTokenizer.from_pretrained(str(MODEL), src_lang="eng_Latn")
sp = spm.SentencePieceProcessor(model_file=str(MODEL / "sentencepiece.bpe.model"))

print("sp vocab size:", sp.get_piece_size())
print("hf vocab size:", tok.vocab_size)

vocab_json = MODEL / "shared_vocabulary.json"
if vocab_json.exists():
    vocab = json.loads(vocab_json.read_text(encoding="utf-8"))
else:
    vocab = (MODEL / "shared_vocabulary.txt").read_text(encoding="utf-8").splitlines()
print("shared_vocabulary entries:", len(vocab))
print("first 5:", vocab[:5])
print("last 5:", vocab[-5:])

print("\nspecial token ids:")
for name in ("bos_token", "eos_token", "pad_token", "unk_token"):
    t = getattr(tok, name)
    print(f"  {name}: {t!r} id={tok.convert_tokens_to_ids(t)}")

print("\nlang token ids:")
for lang in ("eng_Latn", "vie_Latn"):
    print(f"  {lang}: {tok.convert_tokens_to_ids(lang)}")

samples = [
    "The patient was admitted with acute myocardial infarction.",
    "Please restart the server after deployment.",
    "Bệnh nhân nhập viện vì nhồi máu cơ tim cấp.",
    "Cost is $5.50 per unit. Total: 100 units.",
    "Dr. Smith left at 5 p.m.",
    "Tiếng Việt có dấu đầy đủ: ắ ộ ữ ỹ đ",
]

print("\n--- so sanh ---")
all_ok = True
for text in samples:
    for lang in ("eng_Latn", "vie_Latn"):
        tok.src_lang = lang
        hf_ids = tok.encode(text)
        hf_tokens = tok.convert_ids_to_tokens(hf_ids)

        sp_tokens = [lang] + sp.encode(text, out_type=str) + ["</s>"]
        sp_ids = [tok.convert_tokens_to_ids(t) for t in sp_tokens]

        same = hf_ids == sp_ids
        all_ok = all_ok and same
        print(f"{'OK  ' if same else 'DIFF'} [{lang}] {text[:42]!r}")
        if not same:
            print("   hf:", hf_ids)
            print("   sp:", sp_ids)

print("\nall identical:", all_ok)

print("\n--- decode ---")
ids = tok.encode("The patient was admitted.")
tokens = tok.convert_ids_to_tokens(ids)
print("tokens:", tokens)
print("hf decode:", repr(tok.decode(ids)))
print("sp decode:", repr(sp.decode([t for t in tokens if not t.startswith("__")])))

sys.exit(0 if all_ok else 1)
