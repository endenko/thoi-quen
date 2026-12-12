"""Test thuật toán them_quen (hàm thuần, không DB).

Chạy: python -m pytest tests -q
"""

from datetime import date, timedelta

from them_quen import algo


def d(s: str) -> date:
    return date.fromisoformat(s)


def test_parse_schedule_and_is_scheduled():
    assert algo.parse_schedule("12345") == {1, 2, 3, 4, 5}
    assert algo.is_scheduled("12345", d("2026-12-14")) is True   # Thứ 2
    assert algo.is_scheduled("12345", d("2026-12-13")) is False  # Chủ nhật


def test_current_streak_daily():
    today = d("2026-12-13")
    checked = {today - timedelta(days=i) for i in range(5)}
    assert algo.current_streak("1234567", checked, today) == 5


def test_today_unchecked_does_not_break_streak():
    today = d("2026-12-13")
    checked = {today - timedelta(days=i) for i in range(1, 4)}  # T12, T11, T10
    assert algo.current_streak("1234567", checked, today) == 3


def test_gap_breaks_streak():
    today = d("2026-12-13")
    checked = {today - timedelta(days=i) for i in [1, 2, 4, 5]}  # thiếu ngày 3
    assert algo.current_streak("1234567", checked, today) == 2


def test_weekday_schedule_skips_weekend():
    # Lịch T2-T6. Chuỗi gồm T6 (11/12) và T5 (12/12)? 12/12/2026 là thứ 7 -> cuối tuần bỏ qua.
    # Chuỗi: 10/12 (T5), 11/12 (T6), rồi Chủ nhật 13/12 hôm nay.
    today = d("2026-12-13")  # CN
    checked = {d("2026-12-10"), d("2026-12-11")}
    assert algo.current_streak("12345", checked, today) == 2


def test_best_streak():
    today = d("2026-12-13")
    checked = {d("2026-12-01"), d("2026-12-02"), d("2026-12-03"),
               d("2026-12-10"), d("2026-12-11")}
    assert algo.best_streak("1234567", checked, today) == 3


def test_score_grows_with_consistency_and_decays_on_miss():
    today = d("2026-12-13")
    perfect = {today - timedelta(days=i) for i in range(30)}
    lazy = {today - timedelta(days=i) for i in range(0, 30, 3)}
    emp = set()
    s_perfect = algo.score("1234567", perfect, today)
    s_lazy = algo.score("1234567", lazy, today)
    assert s_perfect > 90 > s_lazy > 0
    assert algo.score("1234567", emp, today) == 0


def test_heatmap_shape():
    grid = algo.heatmap_weeks({d("2026-12-13")}, d("2026-12-13"), weeks=4)
    assert len(grid) == 4 and all(len(w) == 7 for w in grid)
    # ô chủ nhật của tuần cuối là ngày hôm nay
    assert grid[-1][6] is True


def test_completion_rate():
    assert algo.completion_rate("1234567", {d("2026-12-01"), d("2026-12-03")},
                                 d("2026-12-01"), d("2026-12-04")) == 50.0
