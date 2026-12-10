"""富山地方鉄道バスの GTFS(-JP) を、Webページ用のコンパクトな JSON に変換する。

使い方:
    python scripts/build_timetable.py feed.zip docs/data/timetable.json

feed.zip の代わりに、GTFS を展開したフォルダを指定してもよい。
"""
import csv
import io
import json
import sys
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

JST = timezone(timedelta(hours=9))


def open_gtfs(src: Path):
    """GTFS のファイル名 -> 行(dict)のリスト を返す関数を作る。"""
    if src.is_dir():
        def read(name):
            p = src / name
            if not p.exists():
                return []
            with open(p, encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f))
        return read

    zf = zipfile.ZipFile(src)
    names = {Path(n).name: n for n in zf.namelist()}

    def read(name):
        if name not in names:
            return []
        with zf.open(names[name]) as f:
            text = io.TextIOWrapper(f, encoding="utf-8-sig", newline="")
            return list(csv.DictReader(text))
    return read


def to_minutes(t: str):
    """'HH:MM:SS' を 0時からの分に。24時を超える表記(25:10:00など)もそのまま扱う。"""
    t = (t or "").strip()
    if not t:
        return None
    h, m, *_ = t.split(":")
    return int(h) * 60 + int(m)


def build(src: Path, out: Path):
    read = open_gtfs(src)

    # --- 停留所: 同じ名前ののりば(標柱)は1つにまとめる ---
    stop_name_of = {}
    for s in read("stops.txt"):
        name = (s.get("stop_name") or "").strip()
        if name:
            stop_name_of[s["stop_id"]] = name
    names = sorted(set(stop_name_of.values()))
    name_idx = {n: i for i, n in enumerate(names)}

    # --- 路線 ---
    routes, route_idx = [], {}
    for r in read("routes.txt"):
        route_idx[r["route_id"]] = len(routes)
        routes.append([
            (r.get("route_short_name") or "").strip(),
            (r.get("route_long_name") or "").strip(),
        ])

    # --- 行き先 ---
    heads, head_idx = [], {}

    def head(h):
        h = (h or "").strip()
        if h not in head_idx:
            head_idx[h] = len(heads)
            heads.append(h)
        return head_idx[h]

    # --- 運行日 ---
    services = {}
    day_cols = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    for c in read("calendar.txt"):
        services[c["service_id"]] = {
            "days": [int(c.get(d) or 0) for d in day_cols],
            "start": c.get("start_date", ""),
            "end": c.get("end_date", ""),
            "add": [],
            "remove": [],
        }
    for cd in read("calendar_dates.txt"):
        sv = services.setdefault(cd["service_id"], {
            "days": [0] * 7, "start": "", "end": "", "add": [], "remove": []})
        (sv["add"] if cd.get("exception_type") == "1" else sv["remove"]).append(cd["date"])

    # --- 便 ---
    trip_info = {}
    for t in read("trips.txt"):
        if t["route_id"] not in route_idx:
            continue
        trip_info[t["trip_id"]] = (
            route_idx[t["route_id"]],
            head(t.get("trip_headsign")),
            t["service_id"],
        )

    stop_times = {}
    for st in read("stop_times.txt"):
        tid = st["trip_id"]
        if tid not in trip_info or st["stop_id"] not in stop_name_of:
            continue
        minutes = to_minutes(st.get("departure_time")) or to_minutes(st.get("arrival_time"))
        if minutes is None:
            continue
        stop_times.setdefault(tid, []).append(
            (int(st["stop_sequence"]), name_idx[stop_name_of[st["stop_id"]]], minutes))

    trips = []
    for tid, rows in stop_times.items():
        rows.sort()
        flat = []
        for _, s, m in rows:
            flat += [s, m]
        r, h, sid = trip_info[tid]
        # 行き先が空なら終点の停留所名を使う
        if heads[h] == "":
            h = head(names[rows[-1][1]])
        trips.append([r, h, sid, flat])
    trips.sort(key=lambda t: t[3][1] if t[3] else 0)

    feed = (read("feed_info.txt") or [{}])[0]
    data = {
        "generated": datetime.now(JST).strftime("%Y-%m-%d %H:%M"),
        "feed_start": feed.get("feed_start_date", ""),
        "feed_end": feed.get("feed_end_date", ""),
        "feed_version": feed.get("feed_version", ""),
        "stops": names,
        "routes": routes,
        "heads": heads,
        "services": services,
        "trips": trips,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"停留所 {len(names)} / 路線 {len(routes)} / 便 {len(trips)} -> {out} "
          f"({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    build(Path(sys.argv[1]), Path(sys.argv[2]))
