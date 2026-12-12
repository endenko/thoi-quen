# 🔥 Thói Quen (thoi-quen)

Công cụ dòng lệnh **theo dõi thói quen tốt** — chạy ngay, không cần cài gì ngoài Python, dữ liệu nằm trong một file SQLite. Không AI, không tài khoản, không mạng.

> Lấy cảm hứng thuật toán từ [Loop Habit Tracker](https://github.com/iSoron/uhabits) (iSoron, 10k+ ⭐):
> *"Mỗi lần lặp làm thói quen mạnh hơn, mỗi ngày bỏ lỡ làm nó yếu đi — nhưng vài ngày quên sau chuỗi dài không xoá sạch tiến bộ."*
> Repo này viết lại toàn bộ bằng Python, có test cho từng công thức.

## Cài đặt

```bash
git clone <repo-url> && cd thoi-quen
# không cần pip install gì cả — chỉ Python 3.10+
python -m them_quen --help
```

Hoặc cài lệnh toàn cục: `pip install -e .` → dùng `thoi-quen ...`

## Dùng trong 30 giây

```bash
# 1. Thêm thói quen (lịch: 1=T2 … 7=CN)
python -m them_quen add "Đọc sách 20 phút" --lich 1234567
python -m them_quen add "Tập thể dục"      --lich 135

# 2. Hôm nay làm được gì thì tick (gõ không dấu cũng được!)
python -m them_quen do "doc sach"
python -m them_quen do "tap" --ngay 2026-12-12

# 3. Xem tình hình
python -m them_quen ls       # bảng tổng quan + trạng thái hôm nay
python -m them_quen stats    # streak, kỷ lục, score, heatmap 16 tuần

# Sao lưu / khôi phục
python -m them_quen export backup.csv
python -m them_quen import backup.csv
```

Gợi ý đặt alias cho gọn:

```bash
# ~/.bashrc / ~/.zshrc
alias tq='python -m them_quen'
alias done='python -m them_quen do'
```

## "stats" trông như thế này

```
📊 THỐNG KÊ — 2026-12-12

«Đọc sách 20 phút»  (người bền bỉ)
  streak hiện tại 10 · kỷ lục 10 · score 81.2/100 · 30 ngày qua đạt 33.3%
  T2 T3 T4 T5 T6 T7 CN
   ·  ·  ·  ·  ·  ·  ·
   ...
   ·  ·  · ██ ██ ██ ██
  ██ ██ ██ ██ ██ ██  ·
```

## Thuật toán (đều có test)

| Khái niệm | Cách tính |
|---|---|
| **Streak** | Chuỗi **ngày theo lịch biểu** liên tiếp có check-in. Hôm nay chưa tick *không* làm gãy chuỗi. Lịch T2–T6 thì thứ 7, CN tự động được bỏ qua. |
| **Habit score (0–100)** | Mô phỏng kiểu Loop: mỗi ngày đúng, điểm tiến về 100; mỗi ngày lịch biểu bị bỏ, điểm giảm theo half-life 13 lần lặp. Bỏ 1–2 ngày sau chuỗi dài → chỉ mất vài điểm, không về 0. |
| **Kỷ lục** | Streak dài nhất trong toàn bộ lịch sử. |
| **Tỉ lệ đạt 30 ngày** | Số ngày lịch biểu đã tick / số ngày lịch biểu trong 30 ngày. |

Streak **luôn được suy ra từ dữ liệu check-in**, không lưu sẵn — nên sửa/xoá check-in cũ là mọi con số tự cập nhật đúng, không bao giờ lệch.

## Database

```sql
habits(id, name UNIQUE, schedule '1234567', created_at)
checkins(habit_id FK ON DELETE CASCADE, day 'YYYY-MM-DD', note,
         PRIMARY KEY (habit_id, day))   -- mỗi thói quen 1 ngày chỉ 1 check-in
```

Mặc định DB ở `~/.thoi-quen.db`, đổi bằng biến môi trường `THOIQUEN_DB`.

## Chạy test

```bash
python -m pytest tests -q     # 9 test cho các công thức streak/score/heatmap
```

## Giấy phép

MIT
