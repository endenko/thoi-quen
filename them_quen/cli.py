"""them_quen.cli — giao diện dòng lệnh tiếng Việt.

Ví dụ:
  python -m them_quen add "Đọc sách 20 phút" --lich 1234567
  python -m them_quen do "doc sach"            # hôm nay
  python -m them_quen do "doc sach" --ngay 2026-12-12
  python -m them_quen undo "doc sach"
  python -m them_quen ls
  python -m them_quen stats
  python -m them_quen export backup.csv
  python -m them_quen import backup.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date, timedelta

from . import algo, db

THU = {1: "T2", 2: "T3", 3: "T4", 4: "T5", 5: "T6", 6: "T7", 7: "CN"}
BLOCKS = " ░▒▓█"


def _today(args) -> date:
    return date.fromisoformat(args.ngay) if getattr(args, "ngay", None) else date.today()


def _hero(streak: int, best: int, sc: float) -> str:
    if streak == 0:
        return "em bé"
    if streak >= max(21, best):
        return "huyền thoại"
    if streak >= 14:
        return "chiến binh"
    if streak >= 7:
        return "người bền bỉ"
    return "tân binh"


# ----------------------------- commands -----------------------------
def cmd_add(conn, args):
    schedule = "".join(ch for ch in args.lich if ch.isdigit())
    if not schedule:
        sys.exit("Lịch không hợp lệ. Ví dụ: 12345 = thứ 2 đến thứ 6, 135 = T2/T4/T6.")
    try:
        hid = db.add_habit(conn, args.ten, schedule)
    except Exception:
        sys.exit(f"Đã có thói quen tên '{args.ten}' rồi.")
    lich = ", ".join(THU[int(c)] for c in schedule)
    print(f"✓ Đã thêm #{hid} «{args.ten}» — {lich}")


def cmd_do(conn, args):
    h = db.get_habit(conn, args.ten)
    if not h:
        sys.exit(f"Không tìm thấy thói quen '{args.ten}'. Xem `python -m them_quen ls`.")
    day = _today(args)
    added = db.check_in(conn, h["id"], day, args.ghi_chu or "")
    if added:
        print(f"✓ Hoàn thành «{h['name']}» ngày {day.isoformat()}")
    else:
        print(f"· «{h['name']}» đã được đánh dấu ngày {day.isoformat()} trước đó")
    _print_streak_line(conn, h, day)


def cmd_undo(conn, args):
    h = db.get_habit(conn, args.ten)
    if not h:
        sys.exit(f"Không tìm thấy thói quen '{args.ten}'.")
    day = _today(args)
    if db.undo_check_in(conn, h["id"], day):
        print(f"✓ Đã bỏ đánh dấu «{h['name']}» ngày {day.isoformat()}")
    else:
        print(f"· «{h['name']}» chưa có đánh dấu ngày {day.isoformat()}")


def cmd_ls(conn, args):
    habits = db.list_habits(conn)
    if not habits:
        sys.exit("Chưa có thói quen nào. Thêm bằng: python -m them_quen add \"Đọc sách\" --lich 1234567")
    today = date.today()
    print(f"{'#':>2}  {'THÓI QUEN':32s} {'LỊCH':10s} {'HÔM NAY':8s} {'STREAK':>6s}  SCORE")
    print("-" * 74)
    for h in habits:
        checked = db.checked_days(conn, h["id"], since=today - timedelta(days=3660))
        sched = h["schedule"]
        today_mark = "✓" if today in checked else ("·" if algo.is_scheduled(sched, today) else "—")
        st = algo.current_streak(sched, checked, today)
        sc = algo.score(sched, checked, today)
        lich = " ".join(THU[int(c)] for c in parse_ok(sched))
        print(f"{h['id']:>2}  {h['name'][:32]:32s} {lich:10s} {today_mark:^8s} {st:>4d}🔥  {sc:5.1f}")
    print()
    print("✓ = đã làm hôm nay   · = chưa làm   — = hôm nay không thuộc lịch")


def parse_ok(sched: str) -> str:
    return "".join(ch for ch in sched if ch.isdigit())


def cmd_stats(conn, args):
    habits = db.list_habits(conn)
    if not habits:
        sys.exit("Chưa có thói quen nào. Thêm bằng `add` trước nhé.")
    today = date.today()
    print(f"📊 THỐNG KÊ — {today.isoformat()}\n")
    for h in habits:
        checked = db.checked_days(conn, h["id"], since=today - timedelta(days=3660))
        sched = h["schedule"]
        cur = algo.current_streak(sched, checked, today)
        best = algo.best_streak(sched, checked, today)
        sc = algo.score(sched, checked, today)
        rate30 = algo.completion_rate(sched, checked, today - timedelta(days=29), today)
        print(f"«{h['name']}»  ({_hero(cur, best, sc)})")
        print(f"  streak hiện tại {cur} · kỷ lục {best} · score {sc}/100 · 30 ngày qua đạt {rate30}%")
        grid = algo.heatmap_weeks(checked, today, weeks=16)
        header = "".join(f"{THU[i]:>2s} " for i in range(1, 8))
        print("  " + header)
        for week in grid:
            cells = "".join("██  " if c else "·   " for c in week)
            print("   " + cells)
        print()
    total_today = sum(
        1 for h in habits
        if today in db.checked_days(conn, h["id"]) and algo.is_scheduled(h["schedule"], today)
    )
    due_today = sum(1 for h in habits if algo.is_scheduled(h["schedule"], today))
    if due_today:
        print(f"Hôm nay: {total_today}/{due_today} thói quen đã hoàn thành")


def cmd_remove(conn, args):
    h = db.get_habit(conn, args.ten)
    if not h:
        sys.exit(f"Không tìm thấy thói quen '{args.ten}'.")
    if not args.yes:
        ans = input(f"Xoá vĩnh viễn «{h['name']}» và toàn bộ lịch sử? [y/N] ").strip().lower()
        if ans not in ("y", "yes", "có", "co"):
            sys.exit("Đã huỷ.")
    db.remove_habit(conn, h["id"])
    print(f"✓ Đã xoá «{h['name']}»")


def cmd_export(conn, args):
    rows = db.all_checkins(conn)
    with open(args.file, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Thói quen", "Ngày", "Ghi chú"])
        for r in rows:
            w.writerow([r["name"], r["day"], r["note"]])
    print(f"✓ Đã xuất {len(rows)} lượt check-in -> {args.file}")


def cmd_import(conn, args):
    added = skipped = 0
    with open(args.file, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = (row.get("Thói quen") or "").strip()
            day = (row.get("Ngày") or "").strip()
            if not name or not day:
                skipped += 1
                continue
            h = db.get_habit(conn, name)
            if not h:
                hid = db.add_habit(conn, name, "1234567")
                h = conn.execute("SELECT * FROM habits WHERE id=?", (hid,)).fetchone()
            if db.check_in(conn, h["id"], date.fromisoformat(day), row.get("Ghi chú") or ""):
                added += 1
            else:
                skipped += 1
    print(f"✓ Đã nhập {added} lượt, bỏ qua {skipped}")


def _print_streak_line(conn, h, day: date):
    checked = db.checked_days(conn, h["id"], since=day - timedelta(days=3660))
    st = algo.current_streak(h["schedule"], checked, day)
    best = algo.best_streak(h["schedule"], checked, day)
    sc = algo.score(h["schedule"], checked, day)
    extra = " 🎉 kỷ lục mới!" if st == best and st > 1 else ""
    print(f"  → streak {st} ngày · kỷ lục {best} · score {sc}/100{extra}")


# ----------------------------- main -----------------------------
def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python -m them_quen",
        description="Thói Quen — theo dõi thói quen tốt bằng dòng lệnh (SQLite, không AI).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("add", help="Thêm thói quen mới")
    pa.add_argument("ten", help="Tên thói quen")
    pa.add_argument("--lich", default="1234567", help="Các thứ áp dụng, 1=T2 … 7=CN (mặc định cả tuần)")
    pa.set_defaults(fn=cmd_add)

    pd = sub.add_parser("do", help="Đánh dấu đã làm")
    pd.add_argument("ten", help="Tên hoặc id thói quen")
    pd.add_argument("--ngay", help="Ngày YYYY-MM-DD (mặc định hôm nay)")
    pd.add_argument("--ghi-chu", dest="ghi_chu", default="")
    pd.set_defaults(fn=cmd_do)

    pu = sub.add_parser("undo", help="Bỏ đánh dấu")
    pu.add_argument("ten")
    pu.add_argument("--ngay", help="Ngày YYYY-MM-DD (mặc định hôm nay)")
    pu.set_defaults(fn=cmd_undo)

    sub.add_parser("ls", help="Danh sách thói quen + trạng thái hôm nay").set_defaults(fn=cmd_ls)
    sub.add_parser("stats", help="Thống kê chi tiết + heatmap 16 tuần").set_defaults(fn=cmd_stats)

    pr = sub.add_parser("remove", help="Xoá thói quen")
    pr.add_argument("ten")
    pr.add_argument("-y", "--yes", action="store_true")
    pr.set_defaults(fn=cmd_remove)

    pe = sub.add_parser("export", help="Xuất CSV")
    pe.add_argument("file")
    pe.set_defaults(fn=cmd_export)

    pi = sub.add_parser("import", help="Nhập CSV")
    pi.add_argument("file")
    pi.set_defaults(fn=cmd_import)

    args = p.parse_args(argv)
    conn = db.connect()
    try:
        args.fn(conn, args)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
