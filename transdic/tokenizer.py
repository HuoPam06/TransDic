"""Tokenizer NLLB chi dung sentencepiece.

Khong dung `transformers` vi thu vien do keo theo torch (~2 GB) va rat cham
khi khoi dong. Da kiem chung (tests/test_tokenizer_parity.py) rang cach ma hoa
nay cho ra token id giong het NllbTokenizer cua transformers.

Cau truc id cua NLLB:
    0 <s>   1 <pad>   2 </s>   3 <unk>
    4..255999  cac manh sentencepiece
    256000+    ma ngon ngu va token dac biet khac
"""

from __future__ import annotations

import json
from pathlib import Path

import sentencepiece as spm

BOS = "<s>"
PAD = "<pad>"
EOS = "</s>"
UNK = "<unk>"

SP_SPACE = "\u2581"


class NllbTokenizer:
    """Ma hoa / giai ma van ban theo dung dinh dang NLLB."""

    def __init__(self, model_dir: Path) -> None:
        self.model_dir = Path(model_dir)
        self._sp = spm.SentencePieceProcessor(
            model_file=str(self.model_dir / "sentencepiece.bpe.model")
        )
        self._vocab = self._load_vocab()
        self._ids = {token: index for index, token in enumerate(self._vocab)}

        self._bos = self._ids[BOS]
        self._eos = self._ids[EOS]

    def _load_vocab(self) -> list[str]:
        """Doc tu vung, ho tro ca shared_vocabulary.json va .txt."""
        json_path = self.model_dir / "shared_vocabulary.json"
        if json_path.exists():
            return json.loads(json_path.read_text(encoding="utf-8"))

        txt_path = self.model_dir / "shared_vocabulary.txt"
        if txt_path.exists():
            text = txt_path.read_text(encoding="utf-8")
            return [line for line in text.splitlines() if line != ""]

        raise FileNotFoundError(
            f"Không tìm thấy shared_vocabulary.json/.txt trong {self.model_dir}"
        )

    # ------------------------------------------------------------ thong tin

    @property
    def vocab_size(self) -> int:
        return len(self._vocab)

    def token_to_id(self, token: str) -> int:
        return self._ids.get(token, self._ids[UNK])

    def id_to_token(self, index: int) -> str:
        if 0 <= index < len(self._vocab):
            return self._vocab[index]
        return UNK

    def language_id(self, lang: str) -> int:
        """Id cua ma ngon ngu, vi du 'eng_Latn'. Nem loi neu khong ho tro."""
        if lang not in self._ids:
            raise ValueError(f"Ngôn ngữ không hỗ trợ: {lang}")
        return self._ids[lang]

    # ------------------------------------------------------------ ma hoa

    def encode(self, text: str, src_lang: str | None = None) -> list[str]:
        """Van ban -> danh sach token, co ma ngon ngu o dau va </s> o cuoi."""
        pieces = self._sp.encode(text, out_type=str)
        tokens: list[str] = []
        if src_lang:
            tokens.append(src_lang)
        tokens.extend(pieces)
        tokens.append(EOS)
        return tokens

    def encode_to_ids(self, text: str, src_lang: str | None = None) -> list[int]:
        return [self.token_to_id(t) for t in self.encode(text, src_lang)]

    # ------------------------------------------------------------ giai ma

    def decode(self, tokens: list[str]) -> str:
        """Danh sach token -> van ban, bo qua token dieu khien."""
        pieces = [
            token
            for token in tokens
            if token not in (BOS, EOS, PAD) and not self._is_language_token(token)
        ]
        return self._sp.decode(pieces).strip()

    def decode_ids(self, ids: list[int]) -> str:
        return self.decode([self.id_to_token(i) for i in ids])

    def _is_language_token(self, token: str) -> bool:
        index = self._ids.get(token)
        return index is not None and index >= self._lang_start

    @property
    def _lang_start(self) -> int:
        # Cac ma ngon ngu nam ngay sau phan sentencepiece (256000).
        if not hasattr(self, "_lang_start_cache"):
            piece_count = self._sp.get_piece_size()
            self._lang_start_cache = piece_count
        return self._lang_start_cache
