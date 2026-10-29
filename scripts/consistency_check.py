#!/usr/bin/env python3
"""CR-04, CR-05: registry tự nhất quán và HTML đã render khớp registry."""
import sys

import pandas as pd
from bs4 import BeautifulSoup

from vfi_common import (ROOT, cfg, is_percent, iter_files, new_run_id, parse_num,
                        path, write_log)

PCT_FIELDS = {"mos", "upside", "payout", "ke", "g"}
ABS_TOL = {"mos": 0.001, "upside": 0.001, "payout": 0.001, "ke": 0.0005, "g": 0.0005,
           "z_score": 0.01, "f_score": 0.0, "pb": 0.01, "pe": 0.05}
REL_TOL = 0.001


def close(field: str, got: float, exp: float) -> bool:
    if field in ABS_TOL:
        return abs(got - exp) <= ABS_TOL[field] + 1e-12
    return abs(got - exp) <= max(abs(exp) * REL_TOL, 1e-9)


def check_registry(reg: pd.DataFrame, errors: list) -> None:
    for (t, d), g in reg.groupby(["ticker", "as_of_date"]):
        if len(g) > 1:
            errors.append(f"REG {t}@{d}: {len(g)} dòng (SSOT yêu cầu 1)")
    for _, r in reg.iterrows():
        tag = f"REG {r.ticker}@{r.as_of_date}"
        fv_w = r.w_bear * r.fv_bear + r.w_base * r.fv_base + r.w_bull * r.fv_bull
        exp_sig = fv_w if r.fv_used_for_signal == "weighted" else r.fv_base
        checks = [
            ("fv_weighted", r.fv_weighted, fv_w),
            ("fv_signal", r.fv_signal, exp_sig),
            ("mos", r.mos, (r.fv_signal - r.price_close) / r.fv_signal),
            ("upside", r.upside, r.fv_signal / r.price_close - 1),
            ("bvps", r.bvps, r.equity_parent / r.shares_out),
            ("pb", r.pb, r.price_close / r.bvps),
        ]
        for f, got, exp in checks:
            if pd.isna(got) or not close(f, float(got), float(exp)):
                errors.append(f"{tag}: {f}={got} ≠ tính lại {exp:.6g}")


def lookup(reg: pd.DataFrame, t: str, d: str | None):
    g = reg[reg.ticker == t]
    if d:
        g = g[g.as_of_date == d]
    return None if g.empty else g.sort_values("as_of_date").iloc[-1]


def main() -> None:
    c, run_id = cfg(), new_run_id()
    errors, warnings = [], []
    reg_path = path(c["registry"]["path"])
    if not reg_path.exists():
        print("[FAIL CONSISTENCY] chưa có registry — chạy build_valuation_registry.py")
        sys.exit(1)
    reg = pd.read_csv(reg_path, dtype={"ticker": str, "as_of_date": str})
    check_registry(reg, errors)

    meta, mode = c["html"]["as_of_meta"], c["consistency"]["require_vfi"]
    evaluated = False
    for f in iter_files(c["html"]["render_targets"], (".html",)):
        rel = f.relative_to(ROOT)
        soup = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
        nodes = soup.select("[data-vfi]")
        if not nodes and soup.select("[data-pharma-vfi]"):
            continue
        if not nodes:
            (errors if mode == "fail" else warnings).append(f"{rel}: chưa có data-vfi")
            continue
        evaluated = True
        m = soup.find("meta", attrs={"name": meta})
        page_date = m.get("content") if m else None
        if not page_date:
            warnings.append(f"{rel}: thiếu <meta name=\"{meta}\"> → so với bản mới nhất")
        for n in nodes:
            try:
                t, field = n["data-vfi"].split("|")
            except ValueError:
                errors.append(f"{rel}: data-vfi sai định dạng '{n['data-vfi']}'")
                continue
            d = n.get("data-vfi-asof") or page_date
            row = lookup(reg, t, d)
            if row is None or field not in row.index:
                errors.append(f"{rel}: {t}|{field}@{d or 'latest'} không có trong registry")
                continue
            txt = n.get_text(" ", strip=True)
            try:
                v = parse_num(txt)
            except ValueError:
                errors.append(f"{rel}: {t}|{field} không đọc được số '{txt}'")
                continue
            if field in PCT_FIELDS and is_percent(txt):
                v /= 100
            if not close(field, v, float(row[field])):
                errors.append(f"{rel}: {t}|{field} HTML='{txt}' vs REG={row[field]}")

    # ---- Kiểm tra sector registry Dược (data-pharma-vfi) ----
    pharma_checked = 0
    preg_path = path("output/pharma_registry.csv")
    if preg_path.exists():
        preg = pd.read_csv(preg_path, dtype={"symbol": str}).set_index("symbol")
        for f in iter_files(c["html"]["render_targets"], (".html",)):
            rel = f.relative_to(ROOT)
            soup = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
            for n in soup.select("[data-pharma-vfi]"):
                try:
                    sym, field = n["data-pharma-vfi"].split("|")
                except ValueError:
                    errors.append(f"{rel}: data-pharma-vfi sai định dạng '{n['data-pharma-vfi']}'")
                    continue
                if sym not in preg.index or field not in preg.columns:
                    errors.append(f"{rel}: {sym}|{field} không có trong pharma_registry")
                    continue
                txt = n.get_text(" ", strip=True)
                try:
                    v = parse_num(txt)
                except ValueError:
                    errors.append(f"{rel}: {sym}|{field} không đọc được số '{txt}'")
                    continue
                if field in ("mos", "upside") and is_percent(txt):
                    v /= 100
                if not close(field, v, float(preg.at[sym, field])):
                    errors.append(f"{rel}: {sym}|{field} HTML='{txt}' vs PHARMA={preg.at[sym, field]}")
                pharma_checked += 1
    else:
        warnings.append("chưa có output/pharma_registry.csv")

    if errors:
        status = "fail"
    elif not evaluated and pharma_checked == 0:
        status = "not_evaluated"
    else:
        status = "pass"
    log = write_log("consistency", run_id,
                    {"status": status, "errors": errors, "warnings": warnings,
                     "pharma_checked": pharma_checked})
    for w in warnings:
        print("  [WARN]", w)
    if status == "fail":
        print("[FAIL CONSISTENCY]")
        print("\n".join(f"  - {e}" for e in errors))
        sys.exit(1)
    if status == "not_evaluated":
        print("[NOT EVALUATED] HTML↔registry chưa được đối chiếu →", log)
        sys.exit(0)
    print("[PASS CONSISTENCY] →", log)


if __name__ == "__main__":
    main()
