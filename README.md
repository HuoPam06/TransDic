# TransDic

Ứng dụng dịch Anh ↔ Việt chạy **hoàn toàn offline** trên Windows.

- Model: NLLB-200 1.3B, CTranslate2 int8 (~1,3 GB)
- Chạy CPU thuần, không cần GPU, không gọi mạng sau khi cài
- Tốc độ trên Ryzen 7 8845H: khoảng 1 câu/giây
- Giao diện PySide6, một cửa sổ hai cột, chỉnh được cỡ chữ

## Bản đóng gói (dành cho người dùng)

Giải nén `TransDic-1.2.0.zip`, chạy `TransDic.exe`. Không cần cài Python.

```
TransDic/
  TransDic.exe
  _internal/                     thư viện Qt, CTranslate2…
  models/nllb-1.3b-ct2-int8/     model dịch (~1,3 GB)
  data/glossary.v6.json          thuật ngữ của bạn
  data/settings.json             tham số dịch và lĩnh vực bật sẵn
  README.md
```

Lần đầu mở sẽ mất khoảng 2–4 giây để nạp model.

**Nếu thiếu model** (ví dụ tải bản rút gọn), app tự hỏi và tải về khi có mạng.
Nếu máy không có mạng, chép thư mục `models/` từ máy khác sang.

## Chạy từ mã nguồn

```bat
pip install -r requirements.txt
python setup_model.py     :: chỉ một lần, tải model
run.bat
```

hoặc `python -m transdic`

## Phím tắt

| Phím | Tác dụng |
|---|---|
| `Ctrl+Enter` | Dịch |
| `Ctrl+Shift+S` | Đổi chiều Anh ↔ Việt |
| `Ctrl+Shift+C` | Sao chép bản dịch |
| `Esc` | Huỷ khi đang dịch |
| `Ctrl+=` / `Ctrl+-` | Tăng / giảm cỡ chữ |
| `Ctrl+0` | Về cỡ chữ mặc định |

Cỡ chữ cũng chỉnh được bằng nút `A−` / `A+` ở góc phải; lựa chọn được ghi nhớ.

## Giao diện sáng / tối

Mặc định app theo chế độ sáng/tối của Windows. Nút 🌙 / ☀ ở góc phải
để chuyển tay, lựa chọn được ghi nhớ.

Mọi màu chữ và màu nền đều được khai báo tường minh trong `transdic/theme.py`
thay vì dựa vào palette mặc định của hệ thống — tránh trường hợp Windows ở
dark mode mà app ép nền trắng gây ra chữ trắng trên nền trắng.

## Chất lượng dịch

Ô chọn chất lượng đổi `beam_size`:

| Mức | beam_size | Khi nào dùng |
|---|---|---|
| Nhanh | 1 | Dịch lướt, đoạn ngắn |
| Cân bằng | 5 | Mặc định |
| Kỹ | 8 | Câu phức tạp, cần chính xác |

Các tham số giải mã khác (`no_repeat_ngram_size`, `repetition_penalty`,
`length_penalty`, độ dài giải mã tối đa, kích thước lô) nằm trong
`data/settings.json`. Xoá file này để quay về mặc định.

## Thuật ngữ chuyên ngành

Model NMT không hiểu ngữ cảnh chuyên ngành. Ví dụ `myocardial infarction`
bị dịch thành "đau tim mạch" thay vì "nhồi máu cơ tim". Ứng dụng xử lý bằng
cơ chế bảo vệ thuật ngữ, không cần AI:

1. Quét văn bản, thay thuật ngữ trong glossary bằng `QX0ZQ`, `QX1ZQ`…
2. Dịch phần còn lại
3. Khôi phục thuật ngữ đã định nghĩa (kể cả khi model đổi thứ tự token)

Sửa file `data/glossary.v6.json` (mở bằng Notepad) để thêm thuật ngữ:

```json
{
  "version": 6,
  "terms": [
    { "en": "myocardial infarction", "vi": ["nhồi máu cơ tim"], "note": "Tim mạch" },
    { "en": "pull request", "vi": ["pull request"], "note": "Quy trình" }
  ]
}
```

- `en`: thuật ngữ tiếng Anh.
- `vi`: danh sách biến thể tiếng Việt; phần tử đầu là bản dịch ưu tiên.
- `note`: lĩnh vực. Menu **Lĩnh vực** bật/tắt từng nhóm; mặc định chỉ bật
  CNPM, Agile, Thiết kế, Kiểm thử, Quy trình, Quản lý dự án.

Glossary dùng được **cả hai chiều**: khai báo một lần, dịch Anh→Việt và
Việt→Anh đều được bảo vệ. File cũ `data/glossary.json` (version 1/5 với
`source`/`target`) vẫn đọc được. Bỏ tick ô "Thuật ngữ" để tắt tạm.

Chuyển file cũ sang v6 mà không ghi đè file gốc:

```bat
python tools/convert_glossary_v6.py
```

Lưu ý: tránh khai báo thuật ngữ một từ quá phổ biến (như `server`) nếu nó
xuất hiện ở nghĩa khác trong văn bản của bạn — model sẽ bị "neo" theo glossary.

## Đóng gói bản phát hành

```bat
powershell -ExecutionPolicy Bypass -File build_release.ps1
```

Script tự động: kiểm tra cú pháp → chạy test → PyInstaller → chép model →
chạy tự kiểm tra trên bản .exe → nén zip.

Kết quả:

| Đường dẫn | Nội dung |
|---|---|
| `dist\TransDic\` | thư mục chạy được (~1,6 GB) |
| `dist\TransDic-1.2.0.zip` | gói phát hành (~1,4 GB) |

Kiểm tra bản đóng gói mà không mở cửa sổ:

```bat
dist\TransDic\TransDic.exe --selftest
type dist\TransDic\selftest.log
```

## Cấu trúc mã nguồn

```
transdic/
  paths.py       xác định thư mục dữ liệu (chạy nguồn vs đã đóng gói)
  tokenizer.py   tokenizer NLLB thuần sentencepiece (không cần transformers)
  segmenter.py   tách câu, giữ nguyên bố cục và khoảng trắng
  protection.py  bảo vệ code/URL/số/tên biến và hậu xử lý văn bản
  glossary.py    glossary v6/v5, khớp hai chiều theo lĩnh vực
  settings.py    đọc/ghi data/settings.json
  backend.py     interface backend + NLLB qua CTranslate2
  pipeline.py    tiền xử lý → tách câu → batch → retry → ghép lại
  engine.py      API ổn định cho UI/CLI, bọc backend + pipeline
  downloader.py  tải model lần đầu
  theme.py       bảng màu sáng/tối
  ui.py          giao diện PySide6
app.py           entry point cho PyInstaller
TransDic.spec    cấu hình đóng gói
build_release.ps1
tools/make_icon.py
tools/convert_glossary_v6.py
eval/            bộ mẫu và script chạy đánh giá
tests/           test tách câu, tokenizer, glossary, chất lượng dịch
```

## Đánh giá chất lượng

Bộ mẫu nằm ở `eval/samples.json` (khoảng 30 câu mỗi chiều, chủ đề SWE202c).
Script chỉ xuất bản dịch để chấm bằng mắt, không tự cho điểm:

```bat
python eval\run_eval.py
python eval\run_eval.py --limit 5 --beam 1
python eval\run_eval.py --no-glossary
```

Kết quả ghi vào `eval/out/results.json` và `eval/out/results.csv`.

## Quyết định kỹ thuật

**Không dùng `transformers`.** Thư viện đó kéo theo `torch` (~2 GB) chỉ để lấy
tokenizer. `transdic/tokenizer.py` dùng `sentencepiece` trực tiếp; đã kiểm chứng
token id giống hệt nhau (`tests/test_tokenizer_parity.py`). Gói cài giảm từ
~2,5 GB xuống 246 MB.

**Không nhúng model vào .exe.** Model để cạnh file chạy để: build nhanh,
người dùng sửa được glossary, và có thể thay model mà không build lại.

**Một thư mục (`--onedir`) thay vì một file (`--onefile`).** Với 1,3 GB model,
bản onefile sẽ giải nén toàn bộ ra thư mục tạm mỗi lần mở, chậm và tốn đĩa.

## Giới hạn đã biết

- Câu rất dài (>480 token hoặc >800 ký tự) được chia nhỏ tại ranh giới từ
  hoặc dấu câu rồi ghép lại
- Không dịch được văn bản không có dấu câu kết câu rõ ràng
- Nếu model làm mất token bảo vệ, câu đó được dịch lại không glossary; nếu
  vẫn mất code/URL/số thì giữ nguyên câu gốc và ghi cảnh báo
- Glossary chỉ hỗ trợ số nhiều tiếng Anh đơn giản (`requirement(s)`,
  `story/stories`), chưa có bất quy tắc (`analysis/analyses`)
- Glossary khớp theo từ/cụm; thuật ngữ trùng nghĩa thông thường có thể bị
  "neo" sai nghĩa nếu bật đúng lĩnh vực đó
- NLLB chỉ dùng cho mục đích cá nhân (giấy phép CC-BY-NC 4.0)
- Bản .exe chưa ký số, Windows SmartScreen có thể cảnh báo lần đầu chạy
