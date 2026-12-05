# TransDic

<p align="center">
  <img src="assets/icon.png" width="96" alt="TransDic icon">
</p>

<h3 align="center">Dịch Anh ↔ Việt offline cho tài liệu kỹ thuật</h3>

<p align="center">
  <a href="https://github.com/HuoPam06/TransDic/releases/latest">
    <img src="https://img.shields.io/github/v/release/HuoPam06/TransDic?style=for-the-badge&label=TẢI%20BẢN%20MỚI%20NHẤT" alt="Download latest release">
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Model-NLLB--200%201.3B-6A5ACD" alt="NLLB-200">
  <img src="https://img.shields.io/badge/Offline-100%25-2EA043" alt="Offline">
  <img src="https://img.shields.io/badge/Model%20license-CC--BY--NC%204.0-lightgrey" alt="Model license">
</p>

**TransDic** là ứng dụng desktop dịch hai chiều Anh ↔ Việt, chạy **hoàn toàn
offline** trên Windows. Ứng dụng được tối ưu cho tài liệu kỹ thuật phần mềm:
giữ nguyên code, URL, email, đường dẫn, số liệu, tên biến và thuật ngữ chuyên
ngành thay vì để model dịch sai hoặc làm biến dạng chúng.

> Không gửi văn bản lên máy chủ. Không cần GPU. Không cần kết nối mạng sau khi
> đã tải model.

<p align="center">
  <img src="assets/screenshot.png" alt="Giao diện TransDic" width="900">
</p>

---

## Tính năng nổi bật

| | |
|---|---|
| 🔒 **Offline 100%** | Toàn bộ quá trình dịch chạy trên máy. Không API, không telemetry. |
| 🧩 **Bảo vệ code & dữ liệu** | Code trong backtick, fenced code, URL, email, đường dẫn, số, camelCase, snake_case, acronym được giữ nguyên. |
| 📚 **Glossary hai chiều** | Khai báo một lần, dùng được cho cả Anh→Việt và Việt→Anh. Lọc theo lĩnh vực. |
| 🧠 **NLLB-200 1.3B** | Model dịch đa ngữ chất lượng cao, chạy CPU với CTranslate2 int8. |
| 📝 **Giữ bố cục** | Tách câu, giữ newline, bullet, thứ tự đoạn và khoảng trắng. |
| 🛠 **Tự phục hồi** | Phát hiện mất token, bản dịch rỗng/lặp; tự thử lại với tham số khác. |
| 🎛 **Cấu hình linh hoạt** | Beam size, repetition penalty, batch size, domain glossary… chỉnh trong `data/settings.json`. |
| 🌗 **Giao diện PySide6** | Một cửa sổ hai cột, sáng/tối theo Windows, phím tắt đầy đủ. |

---

## Tải về và chạy

1. Mở trang **[Releases](https://github.com/HuoPam06/TransDic/releases/latest)**.
2. Tải file `TransDic-1.2.0.zip`.
3. Giải nén và chạy `TransDic.exe`.

```text
TransDic/
  TransDic.exe
  _internal/                     thư viện Qt, CTranslate2…
  models/nllb-1.3b-ct2-int8/     model dịch (~1,3 GB)
  data/glossary.v6.json          thuật ngữ của bạn
  data/settings.json             tham số dịch
  README.md
```

- Dung lượng zip khoảng **1,3 GB**, sau giải nén khoảng **1,6 GB**.
- Không cần cài Python hay thư viện nào.
- Lần đầu mở, Windows SmartScreen có thể cảnh báo vì file chưa ký số:
  chọn **More info → Run anyway**.

---

## Cách hoạt động

```mermaid
flowchart LR
    A[Văn bản gốc] --> B[Chuẩn hóa NFC<br/>bảo vệ code / URL / số]
    B --> C[Tách câu<br/>giữ newline & bullet]
    C --> D[Glossary v6<br/>khớp hai chiều]
    D --> E[NLLB-200 1.3B<br/>CTranslate2 int8]
    E --> F[Kiểm tra token<br/>retry nếu lỗi]
    F --> G[Hậu xử lý<br/>dấu câu & viết hoa]
    G --> H[Bản dịch]
```

Pipeline xử lý theo từng câu, theo lô. Nếu một câu làm mất token bảo vệ,
ứng dụng tự dịch lại với tham số an toàn hơn; nếu vẫn lỗi, câu gốc được giữ
nguyên và ghi cảnh báo thay vì làm hỏng toàn bộ tài liệu.

---

## Sử dụng

| Phím tắt | Tác dụng |
|---|---|
| `Ctrl+Enter` | Dịch |
| `Ctrl+Shift+S` | Đổi chiều Anh ↔ Việt |
| `Ctrl+Shift+C` | Sao chép bản dịch |
| `Esc` | Huỷ khi đang dịch |
| `Ctrl+=` / `Ctrl+-` | Tăng / giảm cỡ chữ |
| `Ctrl+0` | Về cỡ chữ mặc định |

Chọn chất lượng dịch bằng ô **Cân bằng / Nhanh / Kỹ**:

| Mức | `beam_size` | Khi nào dùng |
|---|---|---|
| Nhanh | 1 | Đoạn ngắn, cần tốc độ |
| Cân bằng | 5 | Mặc định |
| Kỹ | 8 | Câu phức tạp, cần độ chính xác cao |

---

## Glossary chuyên ngành

Glossary giúp model dịch đúng thuật ngữ thay vì dịch theo nghĩa phổ thông.
Ví dụ `myocardial infarction` được giữ là “nhồi máu cơ tim” thay vì “đau tim”.

### Định dạng v6

```json
{
  "version": 6,
  "terms": [
    {
      "en": "myocardial infarction",
      "vi": ["nhồi máu cơ tim"],
      "note": "Tim mạch"
    },
    {
      "en": "pull request",
      "vi": ["pull request"],
      "note": "Quy trình"
    }
  ]
}
```

- `en`: thuật ngữ tiếng Anh.
- `vi`: danh sách biến thể tiếng Việt; phần tử đầu là bản dịch ưu tiên.
- `note`: lĩnh vực, dùng để bật/tắt nhóm thuật ngữ trong menu **Lĩnh vực**.

Các lĩnh vực mặc định: **CNPM, Agile, Thiết kế, Kiểm thử, Quy trình,
Quản lý dự án**. Các lĩnh vực khác có thể bật lại trong menu.

### Tương thích định dạng cũ

File `data/glossary.json` kiểu cũ (`source` / `target`) vẫn đọc được. Để
chuyển sang v6 mà không ghi đè file gốc:

```bat
python tools\convert_glossary_v6.py
```

---

## Cấu hình

Các tham số nằm trong `data/settings.json`:

| Khóa | Mặc định | Ý nghĩa |
|---|---|---|
| `beam_size` | `5` | Số nhánh tìm kiếm |
| `no_repeat_ngram_size` | `3` | Chống lặp cụm từ |
| `repetition_penalty` | `1.1` | Phạt lặp nhẹ |
| `length_penalty` | `1.0` | Cân bằng độ dài bản dịch |
| `max_decoding_length` | `null` | `null` = tự tính theo độ dài câu nguồn |
| `max_input_tokens` | `480` | Giới hạn token mỗi lần dịch |
| `batch_size` | `16` | Số câu mỗi lô |
| `use_glossary` | `true` | Bật/tắt glossary |
| `enabled_domains` | 6 lĩnh vực | Nhóm thuật ngữ được dùng |

Xoá `data/settings.json` để quay về mặc định.

---

## Chạy từ mã nguồn

```bat
pip install -r requirements.txt
python setup_model.py
run.bat
```

Hoặc:

```bat
python -m transdic
```

`setup_model.py` chỉ cần chạy một lần để tải model (~1,3 GB). Sau đó ứng dụng
chạy hoàn toàn offline.

---

## Đánh giá chất lượng

Bộ mẫu nằm trong `eval/samples.json`, gồm các câu Anh↔Việt thuộc chủ đề
kỹ thuật phần mềm. Script xuất bản dịch để đánh giá bằng mắt, không tự cho điểm:

```bat
python eval\run_eval.py
python eval\run_eval.py --limit 5 --beam 1
python eval\run_eval.py --no-glossary
```

Kết quả:

```text
eval/out/results.json
eval/out/results.csv
```

---

## Đóng gói bản phát hành

```bat
powershell -ExecutionPolicy Bypass -File build_release.ps1
```

Script tự động:

1. Kiểm tra cú pháp.
2. Chạy test segmenter và glossary.
3. Build bằng PyInstaller.
4. Chép model, glossary v6 và settings.
5. Chạy `--selftest` trên file `.exe`.
6. Nén zip phát hành.

Kết quả:

```text
dist/TransDic/                  thư mục chạy được
dist/TransDic-<version>.zip     gói phát hành
```

---

## Cấu trúc dự án

```text
transdic/
  paths.py        xác định thư mục dữ liệu (source vs đóng gói)
  tokenizer.py    tokenizer NLLB thuần sentencepiece
  segmenter.py    tách câu, giữ bố cục
  protection.py   bảo vệ code/URL/số + hậu xử lý
  glossary.py     glossary v6/v5, khớp hai chiều
  settings.py     đọc/ghi settings.json
  backend.py      interface backend + NLLB CTranslate2
  pipeline.py     tiền xử lý → batch → retry → ghép lại
  engine.py       API ổn định cho UI/CLI
  downloader.py   tải model lần đầu
  theme.py        bảng màu sáng/tối
  ui.py           giao diện PySide6
app.py            entry point cho PyInstaller
data/             glossary + settings
eval/             bộ mẫu và script đánh giá
tests/            unit test + benchmark
tools/            chuyển glossary, tạo icon
```

---

## Quyết định kỹ thuật

**NLLB-200 1.3B + CTranslate2 int8.** Cân bằng giữa chất lượng và tốc độ
trên CPU, không cần GPU, không cần PyTorch khi chạy.

**Không dùng `transformers`.** `transdic/tokenizer.py` dùng `sentencepiece`
trực tiếp; token id đã được kiểm chứng khớp với tokenizer gốc. Gói cài nhẹ hơn
đáng kể so với kéo theo `torch`.

**Token bảo vệ dạng `QX0ZQ`.** Đã thử nghiệm trên NLLB với nhiều định dạng;
`QX0ZQ` sống sót ổn định với `no_repeat_ngram_size=3`, kể cả khi có nhiều
token trong cùng câu. Token cũ `XQZ…XQZ` vẫn được nhận diện để tương thích.

**Model để cạnh file chạy, không nhúng vào `.exe`.** Build nhanh hơn, người
dùng sửa được glossary, và có thể thay model mà không cần build lại.

**Bản `--onedir` thay vì `--onefile`.** Với model ~1,3 GB, bản onefile sẽ
giải nén toàn bộ ra thư mục tạm mỗi lần mở.

---

## Giới hạn đã biết

- Câu rất dài được chia nhỏ tại ranh giới từ hoặc dấu câu rồi ghép lại.
- Nếu model làm mất token bảo vệ, câu đó được dịch lại không glossary; nếu
  vẫn lỗi, câu gốc được giữ nguyên và ghi cảnh báo.
- Glossary hỗ trợ số nhiều tiếng Anh đơn giản (`requirement(s)`,
  `story/stories`), chưa xử lý bất quy tắc.
- Thuật ngữ trùng nghĩa phổ thông có thể bị “neo” sai nghĩa nếu bật đúng
  lĩnh vực đó.
- Bản `.exe` hiện dành cho Windows 10/11, chưa ký số.

---

## Giấy phép & ghi công

- **NLLB-200** của Meta AI: giấy phép **CC-BY-NC 4.0**, chỉ dùng cho mục
  đích cá nhân / phi thương mại.
- **CTranslate2**: MIT.
- **PySide6 / Qt**: LGPL.
- **SentencePiece**: Apache 2.0.

Mã nguồn giao diện và pipeline trong repository này thuộc về tác giả.
Vui lòng liên hệ trước khi sử dụng cho mục đích thương mại.
