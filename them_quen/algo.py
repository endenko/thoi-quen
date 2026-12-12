"""them_quen.algo — lõi thuật toán, hàm thuần (không I/O) để dễ test.

Tham khảo ý tưởng (viết lại từ đầu, không sao chép mã):
- Loop Habit Tracker (iSoron/uhabits): "habit score" suy giảm mũ — mỗi ngày
  đúng/không đúng cập nhật score bằng hệ số half-life; vài ngày quên sau chuỗi
  dài không xoá sạch tiến bộ.
- Nguyên tắc "streak là thứ được SUY RA từ dữ liệu check-in, không lưu sẵn"
  (tránh streak bị lệch dữ liệu) — như DailyLoop / uhabits.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

# Số lần lặp để điểm số giảm còn một nửa nếu bỏ hẳn thói quen.
SCORE_HALF_LIFE_DAYS = 13.0


def parse_schedule(schedule: str) -> set[int]:
    """'12345' -> {1,2,3,4,5}. Chỉ nhận các chữ số 1..7."""
    days = {int(ch) for ch in schedule if ch.isdigit() and 1 <= int(ch) <= 7}
    return days or {1, 2, 3, 4, 5, 6, 7}


def is_scheduled(schedule: str, day: date) -> bool:
    return day.isoweekday() in parse_schedule(schedule)


def scheduled_days_between(schedule: str, start: date, end: date) -> list[date]:
    """Các ngày thuộc lịch biểu trong [start, end]."""
    days = []
    d = start
    while d <= end:
        if is_scheduled(schedule, d):
            days.append(d)
        d += timedelta(days=1)
    return days


def current_streak(schedule: str, checked: set[date], today: date) -> int:
    """Chuỗi ngày lịch biểu liên tiếp gần nhất đều hoàn thành.

    Hôm nay chưa check không làm mất chuỗi (còn cả ngày để làm); tính từ
    ngày lịch biểu gần nhất trước/đúng hôm nay.
    """
    days = scheduled_days_between(schedule, today - timedelta(days=3660), today)
    streak = 0
    for d in reversed(days):
        if d in checked:
            streak += 1
        elif d == today:
            continue  # hôm nay chưa làm: chưa tính là gãy
        else:
            break
    return streak


def best_streak(schedule: str, checked: set[date], today: date) -> int:
    if not checked:
        return 0
    first = min(checked)
    days = scheduled_days_between(schedule, first, today)
    best = run = 0
    for d in days:
        if d in checked:
            run += 1
            best = max(best, run)
        else:
            run = 0
    return best


def score(schedule: str, checked: set[date], today: date, half_life: float = SCORE_HALF_LIFE_DAYS) -> float:
    """Habit score 0..100 kiểu Loop Habit Tracker.

    Mỗi ngày lịch biểu: đúng -> score tiến về 1; sai -> score giảm một nửa mỗi
    `half_life` lần lặp liên tiếp. Kết quả quy về thang 0-100.
    """
    if not checked:
        return 0.0
    start = min(checked)
    days = scheduled_days_between(schedule, start, today)
    s = 0.0
    # hệ số mỗi bước: làm đúng thì +half của phần còn thiếu; sai thì × giảm
    for d in days:
        if d in checked:
            s += (1.0 - s) / (half_life / 2.0)
        else:
            s -= s / half_life
        s = max(0.0, min(1.0, s))
    return round(s * 100.0, 1)


def heatmap_weeks(checked: set[date], today: date, weeks: int = 16) -> list[list[bool]]:
    """Lưới (tuần × 7) cho heatmap, tuần kết thúc là tuần chứa `today`."""
    end = today + timedelta(days=7 - today.isoweekday())  # Chủ nhật tuần này
    start = end - timedelta(weeks=weeks - 1, days=6)
    grid = []
    d = start
    for _ in range(weeks):
        row = []
        for _ in range(7):
            row.append(d in checked)
            d += timedelta(days=1)
        grid.append(row)
    return grid


def completion_rate(schedule: str, checked: set[date], start: date, end: date) -> float:
    days = scheduled_days_between(schedule, start, end)
    if not days:
        return 0.0
    done = sum(1 for d in days if d in checked)
    return round(done * 100.0 / len(days), 1)
