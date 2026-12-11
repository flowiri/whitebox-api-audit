#!/usr/bin/env python3
"""Build an API inventory workbook (Vietnamese) from a JSON file.

Usage:
  python build_inventory.py inventory.json out.xlsx
      [--people N] [--names "A,B"] [--granularity menu|screen] [--include-js]
      [--api-list out.txt] [--api-list-xlsx out.xlsx] [--with-host]

See ../references/excel-format.md for the JSON schema and the workbook layout.
Requires openpyxl.
"""
import argparse
import itertools
import json
import re
import sys
from collections import OrderedDict

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

SRC_LABEL = {
    "called": "Đã gọi thực tế (bắt request)",
    "js": "Phát hiện qua phân tích JS bundle (chưa gọi thực tế)",
    "skip": "Cố ý KHÔNG gọi (tác động ngoài / không khôi phục)",
}
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HDR_FILL = PatternFill("solid", fgColor="1F4E78")
GRP_FILL = PatternFill("solid", fgColor="D9E1F2")
FILL = {"js": PatternFill("solid", fgColor="FFF2CC"), "skip": PatternFill("solid", fgColor="F8CBAD")}
YEL = FILL["js"]
WRAP = Alignment(vertical="top", wrap_text=True)
BODY = Font(name="Calibri", size=11)
HEADERS = ["STT", "Menu", "Màn hình (menu con)", "Host", "API", "Component", "Method",
           "UI Flow", "Ghi chú", "Nguồn xác minh", "Vai trò"]
WIDTHS = [6, 22, 30, 28, 60, 22, 9, 46, 70, 34, 24]


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    meta = data.get("meta", {})
    recs = []
    for i, a in enumerate(data.get("apis", []), 1):
        src = a.get("source", "called")
        if src not in SRC_LABEL:
            sys.exit(f"apis[{i}]: source phải là called|js|skip, nhận '{src}'")
        if src == "skip" and not a.get("skip_reason"):
            sys.exit(f"apis[{i}] ({a.get('path')}): source=skip cần skip_reason")
        method = (a.get("method") or "").upper()
        path = a.get("path") or ""
        comp = a.get("component") or (path.strip("/").split("/")[2] if path.startswith("/") and path.count("/") >= 3 else "-")
        note = []
        if a.get("http") and a["http"] != "-":
            note.append(f"HTTP {a['http']}.")
        if a.get("params") and a["params"] != "-":
            note.append(f"Tham số: {a['params']}.")
        if a.get("note"):
            note.append(a["note"])
        recs.append(dict(
            idx=i, menu=a.get("menu", "-"), screen=a.get("screen", "-"), method=method, path=path,
            api=f"{method} {path}" if path.startswith("/") else path, comp=comp,
            flow=a.get("flow", ""), note=" ".join(note), src=src, skip_reason=a.get("skip_reason", ""),
            host=meta.get("host", ""), role=meta.get("role", "")))
    return meta, recs, data.get("test_data", [])


def uniq(rs):
    return len({(m, r["path"]) for r in rs if r["path"].startswith("/") for m in r["method"].split("/")} |
               {(None, r["path"]) for r in rs if not r["path"].startswith("/")})


def style_header(ws, cols, widths):
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR_FILL
        c.alignment = WRAP
        c.border = BORDER
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def body_row(ws, values, fill=None, bold_first=False):
    ws.append(values)
    for c in ws[ws.max_row]:
        c.font = BODY
        c.alignment = WRAP
        c.border = BORDER
        if fill:
            c.fill = fill
    if bold_first:
        ws.cell(ws.max_row, 1).font = Font(bold=True)


def safe_title(wb, title):
    t = re.sub(r"[\[\]:*?/\\]", "-", title)[:31]
    base, n = t, 2
    while t in wb.sheetnames:
        suffix = f" ({n})"
        t = base[:31 - len(suffix)] + suffix
        n += 1
    return t


def api_sheet(wb, title, recs):
    ws = wb.create_sheet(safe_title(wb, title))
    style_header(ws, HEADERS, WIDTHS)
    groups = OrderedDict()
    for r in recs:
        groups.setdefault((r["menu"], r["screen"]), []).append(r)
    stt = 0
    for (menu, screen), items in groups.items():
        ws.append([None, f"{menu} › {screen}"] + [None] * 9)
        for c in ws[ws.max_row]:
            c.fill = GRP_FILL
            c.border = BORDER
        ws.cell(ws.max_row, 2).font = Font(bold=True)
        for r in items:
            stt += 1
            body_row(ws, [stt, r["menu"], r["screen"], r["host"], r["api"], r["comp"], r["method"],
                          r["flow"], r["note"], SRC_LABEL[r["src"]], r["role"]], FILL.get(r["src"]))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def split_parts(recs, people, granularity):
    """Assign whole units (menu or menu›screen) to `people` bins, balancing row counts."""
    key = (lambda r: r["menu"]) if granularity == "menu" else (lambda r: (r["menu"], r["screen"]))
    units = OrderedDict()
    for r in recs:
        units.setdefault(key(r), []).append(r)
    names, sizes = list(units), [len(v) for v in units.values()]
    if len(names) < people:
        sys.exit(f"Chỉ có {len(names)} đơn vị '{granularity}', không chia được cho {people} người; thử --granularity screen")
    best = None
    if people ** len(names) <= 2_000_000:
        for assign in itertools.product(range(people), repeat=len(names)):
            if len(set(assign)) < people or assign[0] != 0:
                continue
            load_ = [0] * people
            for a, s in zip(assign, sizes):
                load_[a] += s
            score = (max(load_) - min(load_), sum(1 for i in range(1, len(assign)) if assign[i] != assign[i - 1]))
            if best is None or score < best[0]:
                best = (score, assign)
        assign = best[1]
    else:  # too many units: contiguous greedy split keeps screens of one menu together
        target, assign, cur, b = sum(sizes) / people, [], 0, 0
        for s in sizes:
            if b < people - 1 and cur >= target * (b + 1) - s / 2:
                b += 1
            assign.append(b)
            cur += s
    parts = [[] for _ in range(people)]
    for n, a in zip(names, assign):
        parts[a].extend(units[n])
    return parts


def build(args):
    meta, recs, test_data = load(args.input)
    host = meta.get("host", "")
    non_js = [r for r in recs if r["src"] != "js"]
    count = lambda rs, s: sum(r["src"] == s for r in rs)

    wb = Workbook()
    wb.remove(wb.active)

    # 1. Phương pháp & Ghi chú
    ws = wb.create_sheet("Phương pháp & Ghi chú")
    info = [("Hệ thống", meta.get("system", "")), ("Môi trường / tài khoản", f"{host} – vai trò {meta.get('role', '')}")]
    info += [tuple(x) for x in meta.get("info", [])]
    info += [
        ("Màu sắc", "Trắng = đã gọi thực tế & bắt request; Vàng = chỉ phát hiện qua phân tích tĩnh JS; "
                    "Đỏ = có nút trên UI nhưng cố ý không gọi. Dòng xanh nhạt = nhóm Menu › Màn hình."),
        ("Thống kê", f"Tổng {len(recs)} dòng API ({uniq(recs)} API không trùng): {count(recs, 'called')} gọi thực tế, "
                     f"{count(recs, 'js')} chỉ tĩnh (JS), {count(recs, 'skip')} cố ý không gọi. "
                     f"Loại trừ JS-only: {len(non_js)} dòng / {uniq(non_js)} API không trùng."),
    ]
    for k, v in info:
        ws.append([k, v])
        a, b = ws[ws.max_row]
        a.font = Font(bold=True)
        b.font = BODY
        for c in (a, b):
            c.alignment = WRAP
            c.border = BORDER
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 140

    # 2. Phân công
    parts = []
    if args.people:
        pool = recs if args.include_js else non_js
        names = [n.strip() for n in (args.names or "").split(",") if n.strip()]
        names += [f"Người {i}" for i in range(len(names) + 1, args.people + 1)]
        groups = split_parts(pool, args.people, args.granularity)
        for i, rs in enumerate(groups):
            menus = list(OrderedDict.fromkeys(r["menu"] for r in rs))
            title = f"Phần {i + 1}"
            for words in (99, 2, 1):  # shorten menu names until the sheet title fits 31 chars
                t = f"Phần {i + 1} - " + " & ".join(" ".join(m.split()[:words]) for m in menus)
                if len(t) <= 31:
                    title = t
                    break
            parts.append((title, names[i], rs))
        ws = wb.create_sheet("Phân công")
        style_header(ws, ["Phần", "Người phụ trách", "Phạm vi (Menu › Màn hình)", "Số dòng API", "Đã gọi",
                          "Cố ý không gọi", "Chỉ JS", "API không trùng", "Sheet chi tiết"],
                     [30, 16, 70, 12, 10, 14, 10, 14, 32])
        for title, who, rs in parts:
            scope = "\n".join(OrderedDict.fromkeys(f"{r['menu']} › {r['screen']}" for r in rs))
            body_row(ws, [title, who, scope, len(rs), count(rs, "called"), count(rs, "skip"), count(rs, "js"),
                          uniq(rs), title], bold_first=True)
        body_row(ws, ["Tổng", "", "", len(pool), count(pool, "called"), count(pool, "skip"), count(pool, "js"),
                      uniq(pool), ""], GRP_FILL, bold_first=True)
        ws.append([])
        ws.append(["Nguyên tắc chia",
                   f"Chia theo {'mục sidebar' if args.granularity == 'menu' else 'màn hình'} trọn vẹn, cân bằng số dòng API "
                   f"({'gồm' if args.include_js else 'không gồm'} API chỉ phát hiện trong JS)."])
        ws.merge_cells(start_row=ws.max_row, start_column=2, end_row=ws.max_row, end_column=9)
        ws.cell(ws.max_row, 1).font = Font(bold=True)
        ws.cell(ws.max_row, 2).alignment = WRAP
        ws.freeze_panes = "A2"

    # 3-6. API sheets
    api_sheet(wb, "Tổng hợp API", recs)
    api_sheet(wb, "Đã gọi + Cố ý không gọi", non_js)
    for menu in OrderedDict.fromkeys(r["menu"] for r in recs):
        api_sheet(wb, menu, [r for r in recs if r["menu"] == menu])
    for title, _, rs in parts:
        api_sheet(wb, title, rs)

    # 7. Không khôi phục được
    ws = wb.create_sheet("Không khôi phục được")
    style_header(ws, ["STT", "Menu › Màn hình", "Chức năng / API", "Component",
                      "Lý do không thực thi (không khôi phục được / tác động ngoài)", "Trạng thái trong bảng Tổng hợp"],
                 [6, 36, 48, 22, 70, 30])
    for n, r in enumerate([r for r in recs if r["src"] == "skip"], 1):
        body_row(ws, [n, f"{r['menu']} › {r['screen']}", r["api"], r["comp"], r["skip_reason"], "Có (đỏ)"])

    # 8. Dữ liệu test & Dọn dẹp
    ws = wb.create_sheet("Dữ liệu test & Dọn dẹp")
    style_header(ws, ["STT", "Loại", "Tên", "ID", "Trạng thái cuối", "Ghi chú"], [6, 20, 60, 42, 26, 70])
    for n, d in enumerate(test_data, 1):
        body_row(ws, [n, d.get("type", ""), d.get("name", ""), d.get("id", ""), d.get("status", ""), d.get("note", "")],
                 YEL if d.get("remaining") else None)
    ws.freeze_panes = "A2"

    wb.save(args.output)
    print(f"saved {args.output}: {len(recs)} rows, called={count(recs, 'called')} js={count(recs, 'js')} "
          f"skip={count(recs, 'skip')}; non-js={len(non_js)} rows / {uniq(non_js)} unique")
    for title, who, rs in parts:
        print(f"  {title} ({who}): {len(rs)} rows / {uniq(rs)} unique")

    # API list
    if args.api_list or args.api_list_xlsx:
        lines, skipped = [], []
        for r in non_js:
            if not r["path"].startswith("/"):
                skipped.append(r["api"])
                continue
            for m in ([None] if args.with_host else r["method"].split("/")):
                line = f"https://{host}{r['path']}" if args.with_host else f"{m.strip()} {r['path']}"
                if line not in lines:
                    lines.append(line)
        if args.api_list:
            with open(args.api_list, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(lines) + "\n")
        if args.api_list_xlsx:
            lw = Workbook()
            s = lw.active
            s.title = "API"
            s.append(["API"])
            s["A1"].font = Font(bold=True, color="FFFFFF")
            s["A1"].fill = HDR_FILL
            for line in lines:
                s.append([line])
            s.column_dimensions["A"].width = 110
            s.freeze_panes = "A2"
            lw.save(args.api_list_xlsx)
        print(f"api list: {len(lines)} lines" + (f"; bỏ {len(skipped)} dòng chưa có path: {skipped}" if skipped else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--people", type=int, default=0, help="chia việc cho N người")
    p.add_argument("--names", help="tên người phụ trách, ngăn cách bằng dấu phẩy")
    p.add_argument("--granularity", choices=["menu", "screen"], default="menu")
    p.add_argument("--include-js", action="store_true", help="tính cả API chỉ có trong JS khi chia việc")
    p.add_argument("--api-list", help="xuất danh sách 'METHOD /path' ra file txt")
    p.add_argument("--api-list-xlsx", help="xuất danh sách ra Excel 1 cột")
    p.add_argument("--with-host", action="store_true", help="danh sách dạng https://{host}{path}")
    build(p.parse_args())


if __name__ == "__main__":
    main()
