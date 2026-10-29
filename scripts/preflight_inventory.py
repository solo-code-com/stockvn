#!/usr/bin/env python3
"""CR-02, CR-03: kiểm kê kho dữ liệu và symbols_master mỗi lần chạy."""
import sys

import pandas as pd

from vfi_common import cfg, load_yaml, new_run_id, now_iso, path, write_log


def scan(name: str, rel: str) -> dict:
    root = path(rel)
    if not root.exists():
        return {"name": name, "path": rel, "exists": False}
    files = [f for f in root.rglob("*") if f.is_file()]
    zero = sorted(str(f.relative_to(root)) for f in files if f.stat().st_size == 0)
    return {"name": name, "path": rel, "exists": True, "files": len(files),
            "zero_byte_count": len(zero), "zero_byte": zero}


def check_master(as_of: pd.Timestamp) -> tuple[dict, list[str]]:
    m = cfg()["symbols_master"]
    col = m["columns"]
    p = path(m["path"])
    res, errs = {"path": m["path"], "exists": p.exists()}, []
    if not p.exists():
        return res, [f"không tìm thấy {m['path']}"]
    df = pd.read_csv(p, dtype=str)
    res["rows"] = len(df)
    missing = [v for v in col.values() if v not in df.columns]
    res["missing_columns"] = missing
    if missing:
        errs.append(f"symbols_master thiếu cột: {missing} (CR-02)")
    sym = col["symbol"]
    if sym in df.columns:
        res["symbols"] = int(df[sym].nunique())
        dup = df.loc[df[sym].duplicated(), sym].tolist()
        if dup:
            errs.append(f"symbol trùng: {dup[:20]}")
        if "status" in df.columns:
            res["status_failed"] = int(df["status"].fillna("").str.upper().str.contains("FAILED").sum())
    if not missing:
        shares = pd.to_numeric(df[col["shares_outstanding"]], errors="coerce")
        src = df[col["shares_source"]].fillna("").str.strip()
        sas = pd.to_datetime(df[col["shares_as_of"]], errors="coerce", dayfirst=False)
        age = (as_of.normalize() - sas.dt.normalize()).dt.days
        res["shares_missing"] = sorted(df.loc[shares.isna() | (shares <= 0), sym].tolist())
        res["shares_no_source"] = sorted(df.loc[src == "", sym].tolist())
        res["shares_as_of_invalid"] = sorted(df.loc[sas.isna(), sym].tolist())
        res["shares_stale_90d"] = sorted(df.loc[age > 90, sym].tolist())
    return res, errs


def main() -> None:
    run_id = new_run_id()
    mp = load_yaml("config/market_params.yaml")
    as_of = pd.Timestamp(mp["as_of"])
    master, errs = check_master(as_of)
    out = {"run_id": run_id, "generated_at": now_iso(), "as_of": mp["as_of"],
           "symbols_master": master,
           "dirs": [scan(d["name"], d["path"]) for d in cfg()["inventory"]["dirs"]],
           "errors": errs}
    for d in out["dirs"]:
        if not d["exists"]:
            errs.append(f"thư mục không tồn tại: {d['path']}")
    log = write_log("inventory", run_id, out)
    for d in out["dirs"]:
        if d["exists"]:
            print(f"  {d['name']:<14} files={d['files']:>7}  zero_byte={d['zero_byte_count']}")
    for k in ("shares_missing", "shares_no_source", "shares_as_of_invalid", "shares_stale_90d"):
        if k in master:
            print(f"  {k:<22} {len(master[k])} mã")
    print(("[FAIL] " + "; ".join(errs)) if errs else "[OK] preflight", "→", log)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
