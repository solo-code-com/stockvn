#!/usr/bin/env python3
"""CR-05 + rc3.1: tạo output/valuation_registry.csv (SSOT) từ output/models/*.json."""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

import pandas as pd

from vfi_common import (SOURCE_TAG, cfg, load_close, load_yaml, mos, new_run_id,
                        now_iso, parse_num, path, upside, write_log)
from accounting_risk import evaluate as evaluate_accounting_risk

EXTRACTED_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data_extracted"
)
AR_BLOCKING_SCORE = 60.0

COLUMNS = [
    "ticker", "as_of_date", "fs_period", "score_period", "unit", "sector",
    "price_close", "adtv20", "ma50", "price_adjusted", "shares_out", "shares_as_of", "shares_source",
    "equity_total", "nci", "equity_parent", "bvps", "eps_core", "eps_basis",
    "dps", "payout", "pb", "pe",
    "ke", "g", "ke_fv", "g_fv",
    "fv_bear", "fv_base", "fv_bull", "fv_severe", "w_bear", "w_base", "w_bull",
    "fv_weighted", "fv_used_for_signal", "fv_signal", "mos", "upside",
    "z_score", "z_recomputed", "z_model", "f_score", "signal_label",
    "gate_status", "gate_reason", "model_confidence", "valuation_stance", "stance_reason",
    "invalidation_threshold", "invalidation_basis",
    "ar_status", "ar_score", "ar_grade", "ar_coverage", "ar_reason", "ar_missing",
    "flags", "report_status",
    "method", "version", "run_id", "built_at",
]
REQUIRED = ["ticker", "as_of_date", "fs_period", "score_period", "unit", "sector",
            "method", "version", "equity_total", "nci", "equity_parent", "eps_core",
            "eps_basis", "ke", "g", "fv", "fv_used_for_signal", "z_score", "z_model",
            "f_score", "invalidation_threshold", "invalidation_basis", "sources"]
FV_KEYS = ("bear", "base", "bull")
CORE_SOURCED = ("equity_parent", "eps_core", "dps", "z_score", "f_score")
Z_CONST = {"Z''": 0.0, "Z''-EM": 3.25}
EPS_OK = {"core_ttm", "core_fy_forecast"}
BLOCKING = ("[FV CARRY-FORWARD]", "[FV KHÔNG DÙNG KE/G", "[EPS KHÔNG PHẢI CORE",
            "[Z'' CHƯA TÍNH LẠI]", "[RỦI RO KẾ TOÁN CAO]")


def num(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return parse_num(x)


def load_master() -> pd.DataFrame:
    m = cfg()["symbols_master"]
    df = pd.read_csv(path(m["path"]), dtype=str)
    df = df.rename(columns={v: k for k, v in m["columns"].items()})
    df["symbol"] = df["symbol"].str.upper().str.strip()
    return df.drop_duplicates("symbol", keep="last").set_index("symbol")


def adtv20(symbol: str):
    m = cfg()["market"]
    f = path(m["daily_dir"]) / m["daily_file_pattern"].format(symbol=symbol)
    if not f.exists():
        return None
    try:
        df = pd.read_csv(f)
        if "close" not in df.columns or "volume" not in df.columns:
            return None
        val = df["close"] * df["volume"] * float(m.get("price_multiplier", 1000))
        return float(val.tail(20).mean() / 1e9)
    except Exception:
        return None


def ma50(symbol: str, window: int = 50, as_of: str = "2026-10-30"):
    """MA50 theo giá đã điều chỉnh, quy về VNĐ (CSV lưu nghìn VNĐ). Hỗ trợ mốc Point-in-Time as_of."""
    m = cfg()["market"]
    f = path(m["daily_dir"]) / m["daily_file_pattern"].format(symbol=symbol)
    if not f.exists():
        return None
    try:
        df = pd.read_csv(f)
        close_col = m.get("close_col", "close")
        if close_col not in df.columns:
            return None
        if as_of and "date" in df.columns:
            df = df[df["date"].astype(str) <= str(as_of)]
        closes = df[close_col].dropna().tail(window)
        if len(closes) < window:
            return None
        return float(closes.mean() * float(m.get("price_multiplier", 1000)))
    except Exception:
        return None


def crossfoot_pass(ticker: str) -> bool:
    pat = cfg()["crossfoot"]["log_pattern"].format(ticker=ticker)
    files = sorted(path(cfg().get("logs_dir", "logs")).glob(pat))
    if not files:
        return False
    try:
        return json.loads(files[-1].read_text(encoding="utf-8")).get("status") == "pass"
    except (OSError, json.JSONDecodeError):
        return False


def params_sourced(mp: dict) -> bool:
    return all(mp[k].get("source") and "ĐIỀN" not in str(mp[k]["source"])
               for k in ("rf", "erp", "crp"))


def load_extracted_payload(ticker):
    """Nạp JSON BCTC bóc tách mới nhất của một mã; None nếu không có."""
    matches = sorted(glob.glob(os.path.join(EXTRACTED_DIR, f"{ticker}_*.json")))
    if not matches:
        return None
    try:
        with open(matches[-1], encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def build_row(m: dict, master: pd.DataFrame, mp: dict, labels: dict, run_id: str):
    errs: list[str] = []
    flags: list[str] = []
    z_optional = m.get("z_model") == "N/A" or m.get("sector") in ("BANK", "INSURANCE", "SECURITIES")
    miss = [
        k for k in REQUIRED
        if m.get(k) in (None, "", {}, []) and not (k == "z_score" and z_optional)
    ]
    if miss:
        return None, [f"thiếu trường: {miss}"], flags
    t, as_of, fv = str(m["ticker"]).upper(), str(m["as_of_date"]), m["fv"]
    if m["unit"] != "VND":
        errs.append("unit phải là VND")
    errs += [f"thiếu fv.{k}" for k in FV_KEYS if fv.get(k) is None]
    if m["fv_used_for_signal"] not in ("base", "weighted"):
        errs.append("fv_used_for_signal phải là base|weighted")
    if t not in master.index:
        errs.append("không có trong symbols_master")
    if errs:
        return None, errs, flags

    r = master.loc[t]
    try:
        shares = num(r.get("shares_outstanding"))
    except ValueError:
        shares = float("nan")
    if not shares > 0:
        errs.append("shares_outstanding không hợp lệ (CR-02)")
    src = str(r.get("shares_source") or "").strip()
    if not src or src.lower() == "nan":
        errs.append("shares_source trống (CR-02)")
    if "BCTC" in src.upper():
        flags.append("[SỐ CP TỪ BCTC]")
    sa = pd.to_datetime(r.get("shares_as_of"), errors="coerce")
    if pd.isna(sa):
        errs.append("shares_as_of không hợp lệ")
    elif (pd.Timestamp(as_of) - sa).days > mp["shares_stale_days"]:
        flags.append("[SỐ CP CẦN CẬP NHẬT]")
    try:
        price = load_close(t, as_of)
    except (FileNotFoundError, KeyError) as e:
        errs.append(f"giá: {e}")

    adtv = adtv20(t)
    ma = ma50(t, int((mp.get("gate") or {}).get("ma50_window", 50)))

    eq, eps = num(m["equity_parent"]), num(m["eps_core"])
    bvps = eq / shares
    srcs = m.get("sources") or {}

    # ---- L1 · CR-02: tách lợi ích cổ đông không kiểm soát ----
    if m.get("equity_total") is None or m.get("nci") is None:
        errs.append("thiếu equity_total/nci (CR-02)")
    else:
        et, nci = num(m["equity_total"]), num(m["nci"])
        if abs(et - nci - eq) > max(1e9, et * 1e-4):
            errs.append(f"equity_parent {eq:,.0f} ≠ equity_total − nci {et - nci:,.0f}")
        if nci == 0 and not SOURCE_TAG.match(str(srcs.get("nci", ""))):
            errs.append("nci = 0 phải có nguồn [PDF:...]")

    # ---- L2 · CR-08/10: EPS phải là core ----
    if m["eps_basis"] not in EPS_OK:
        flags.append(f"[EPS KHÔNG PHẢI CORE:{m['eps_basis']}]")

    # ---- Kịch bản ----
    w = m.get("weights") or mp["default_weights"]
    if not m.get("weights_rationale"):
        flags.append("[TRỌNG SỐ KỊCH BẢN CHƯA CÓ LÝ DO]")
    if abs(sum(w[k] for k in FV_KEYS) - 1) > 1e-6:
        errs.append("tổng trọng số kịch bản ≠ 1")
    fv_w = sum(w[k] * num(fv[k]) for k in FV_KEYS)
    fv_sig = fv_w if m["fv_used_for_signal"] == "weighted" else num(fv["base"])
    sev = fv.get("severe")
    if num(fv["bear"]) > price and sev is None:
        flags.append("[BEAR > THỊ GIÁ: CẦN SEVERE CASE]")
    basis, thr = m["invalidation_basis"], num(m["invalidation_threshold"])
    ref = fv.get(basis) if basis in ("bear", "severe") else None
    if ref is None or abs(thr / num(ref) - 1) > mp["invalidation_tolerance"]:
        flags.append("[NGƯỠNG VÔ HIỆU KHÔNG NHẤT QUÁN]")

    # ---- CR-07: Ke, g ----
    rf = mp["rf"]["value"]
    floor = rf + mp["ke_floor_mult"] * (mp["erp"]["value"] + mp["crp"]["value"])
    ke, g = num(m["ke"]), num(m["g"])
    if ke < floor - 1e-9 and not m.get("ke_override_reason"):
        flags.append(f"[KE DƯỚI SÀN {floor:.2%}]")
    if g > min(mp["g_cap"], rf) + 1e-9:
        errs.append(f"g={g:.2%} > min(g_cap; Rf) (CR-07)")

    # ---- L3 · CR-05/07: FV phải tính từ đúng Ke/g ----
    fi = m.get("fv_inputs") or {}
    ke_fv = g_fv = None
    try:
        ke_fv, g_fv = num(fi["ke"]), num(fi["g"])
        if abs(ke_fv - ke) > 1e-4 or abs(g_fv - g) > 1e-4:
            flags.append(f"[FV KHÔNG DÙNG KE/G HIỆN HÀNH:{ke_fv:.2%}/{g_fv:.2%}]")
    except (KeyError, ValueError):
        flags.append("[FV KHÔNG DÙNG KE/G HIỆN HÀNH:thiếu fv_inputs]")
    if "carryforward" in m["method"].lower().replace("-", "").replace("_", ""):
        flags.append("[FV CARRY-FORWARD]")

    # ---- L4 · CR-13: kịch bản phải có biến số thực ----
    if len(m.get("bear_drivers") or []) < 2:
        flags.append("[BEAR KHÔNG CÓ BIẾN SỐ]")
    if sev is not None and len(m.get("severe_drivers") or []) < 2:
        flags.append("[SEVERE KHÔNG CÓ BIẾN SỐ]")

    # ---- L5 · CR-09: tự tính lại Z'' ----
    z_re = None
    zc = m.get("z_components") or {}
    if m["z_model"] == "N/A":
        flags.append("[Z'' KHÔNG ÁP DỤNG NGÂN HÀNG]")
    elif m["z_model"] not in Z_CONST:
        errs.append(f"z_model không hỗ trợ: {m['z_model']}")
    elif all(k in zc for k in ("x1", "x2", "x3", "x4")):
        z_re = (Z_CONST[m["z_model"]] + 6.56 * num(zc["x1"]) + 3.26 * num(zc["x2"])
                + 6.72 * num(zc["x3"]) + 1.05 * num(zc["x4"]))
        if abs(z_re - num(m["z_score"])) >= 0.01:
            errs.append(f"Z'' báo cáo {m['z_score']} ≠ tính lại {z_re:.2f}")
    else:
        flags.append("[Z'' CHƯA TÍNH LẠI]")

    # ---- Cổ tức ----
    dps, payout = m.get("dps"), None
    if dps is not None and eps > 0:
        payout = num(dps) / eps
        cap = 1.0
        if m.get("fcf_per_share") is not None:
            cap = min(1.0, num(m["fcf_per_share"]) / eps)
        if payout > cap + 1e-9:
            flags.append("[CỔ TỨC VƯỢT KHẢ NĂNG]")

    # ---- CR-06: nguồn ----
    for k in CORE_SOURCED:
        if m.get(k) is not None and not SOURCE_TAG.match(str(srcs.get(k, ""))):
            flags.append(f"[THIẾU NGUỒN:{k}]")
    if errs:
        return None, errs, flags

    # ---- CR-18 + rc3.1 + Signal Gate ----
    z = (None if m.get("z_model") == "N/A" and m.get("z_score") is None
         else (z_re if z_re is not None else num(m["z_score"])))
    mv = mos(fv_sig, price)
    if m["z_model"] == "N/A":
        z_risk = False
    else:
        distress = mp["zpp"]["distress"].get(m["z_model"])
        if distress is None:
            errs.append(f"zpp.distress thiếu {m['z_model']}")
            return None, errs, flags
        z_risk = z < distress and m["sector"] not in mp["zpp"]["reference_only_sectors"]

    prelim = (not crossfoot_pass(t) or not params_sourced(mp) or bool(m.get("data_gaps"))
              or any(f.startswith("[THIẾU NGUỒN") for f in flags))
    report_status = "SƠ BỘ (PRELIMINARY)" if prelim else "ĐÃ KIỂM ĐỊNH"

    gate = mp.get("gate", {})
    gate_reasons = []
    if report_status != "ĐÃ KIỂM ĐỊNH":
        gate_reasons.append("REPORT_NOT_VERIFIED")
    if any(f.startswith(BLOCKING) for f in flags):
        gate_reasons.append("BLOCKING_FLAG")
    if adtv is None or adtv < float(gate.get("adtv_min_bn", 10)):
        gate_reasons.append("ADTV_LOW")
    if gate.get("require_price_ge_ma50", True):
        if ma is None:
            gate_reasons.append("MA50_NOT_AVAILABLE")
        elif price < ma:
            gate_reasons.append("PRICE_BELOW_MA50")
    if mv < float(gate.get("mos_min", 0.25)):
        gate_reasons.append("MOS_LOW")
    if m["sector"] == "BANK":
        bm = m.get("bank_metrics") or {}
        npl = bm.get("npl_ratio")
        llr = bm.get("llr_ratio")
        car = bm.get("car")
        if npl is None:
            gate_reasons.append("BANK_NPL_MISSING")
        elif npl > float(gate.get("bank_npl_max", 0.03)):
            gate_reasons.append("BANK_NPL_HIGH")
        if llr is None:
            gate_reasons.append("BANK_LLR_MISSING")
        elif llr < float(gate.get("bank_llr_min", 0.70)):
            gate_reasons.append("BANK_LLR_LOW")
        if car is None:
            gate_reasons.append("BANK_CAR_MISSING")
        elif car < float(gate.get("bank_car_min", 0.08)):
            gate_reasons.append("BANK_CAR_LOW")
    else:
        if z is not None and z < float(gate.get("z_min", 2.60)):
            gate_reasons.append("Z_LOW")
    gate_status = "PASS" if not gate_reasons else "FAIL"

    # ---- Lớp theo dõi định lượng (không thay thế signal_label) ----
    model_confidence = "VERIFIED" if report_status == "ĐÃ KIỂM ĐỊNH" else "PRELIMINARY"
    is_risk = bool(m.get("red_flags")) or z_risk or mv < 0
    needs_verify = any(r in gate_reasons for r in (
        "BANK_CAR_MISSING", "BANK_NPL_MISSING", "BANK_LLR_MISSING",
        "ADTV_LOW", "Z_LOW", "MA50_NOT_AVAILABLE",
    ))
    if is_risk:
        stance = "RISK_OFF"
    elif gate_status == "PASS":
        stance = "ELIGIBLE"
    elif needs_verify:
        stance = "WATCHLIST_VERIFY"
    elif (m["sector"] != "BANK" and mv >= float(gate.get("mos_min", 0.25))
          and (adtv or 0) >= float(gate.get("adtv_min_bn", 10))
          and (ma is None or price >= ma)):
        stance = "WATCHLIST_HIGH_MOS"
    else:
        stance = "WATCHLIST_NEUTRAL"

    stance_bits = [f"MoS {mv:.1%}"]
    if adtv is not None:
        stance_bits.append(f"ADTV20 {adtv:.1f} tỷ")
    if ma is not None:
        stance_bits.append("giá trên MA50" if price >= ma else "giá dưới MA50")
    if is_risk:
        stance_bits.append("cờ đỏ/MoS âm")
    if "BANK_CAR_MISSING" in gate_reasons:
        stance_bits.append("thiếu CAR/RWA")
    if "Z_LOW" in gate_reasons:
        stance_bits.append("Z'' dưới 2,60")
    if any(r in gate_reasons for r in ("REPORT_NOT_VERIFIED", "BLOCKING_FLAG")):
        stance_bits.append("blocking flag")
    stance_reason = "; ".join(stance_bits)

    if gate_status == "FAIL":
        label = labels["no_signal"]
    elif m.get("red_flags") or z_risk:
        label = labels["risk_filter"]
    elif mv > mp["signal"]["mos_undervalued"]:
        label = labels["undervalued"]
    elif mv >= mp["signal"]["mos_fair_low"]:
        label = labels["fair"]
    else:
        label = labels["overvalued"]

    payload = load_extracted_payload(m.get("ticker") or "")
    if payload is None:
        ar = {"status": "NO_DATA", "reason": "KHÔNG CÓ BCTC BÓC TÁCH", "missing": []}
    else:
        ar = evaluate_accounting_risk(payload, m.get("sector") or "")
    if ar.get("status") == "OK":
        if ar["score"] >= AR_BLOCKING_SCORE:
            flags.append("[RỦI RO KẾ TOÁN CAO]")
        if float(ar.get("coverage") or 0) < 0.99:
            flags.append("[RỦI RO KẾ TOÁN THIẾU THÀNH PHẦN]")

    row = {
        "ticker": t, "as_of_date": as_of, "fs_period": m["fs_period"],
        "score_period": m["score_period"], "unit": "VND", "sector": m["sector"],
        "price_close": price, "adtv20": round(adtv, 2) if adtv is not None else None,
        "ma50": round(ma, 2) if ma is not None else None,
        "price_adjusted": bool(cfg()["market"].get("price_adjusted", False)),
        "shares_out": int(shares), "shares_as_of": sa.date().isoformat(), "shares_source": src,
        "equity_total": num(m["equity_total"]), "nci": num(m["nci"]),
        "equity_parent": eq, "bvps": round(bvps, 2), "eps_core": eps, "eps_basis": m["eps_basis"],
        "dps": num(dps) if dps is not None else None,
        "payout": round(payout, 6) if payout is not None else None,
        "pb": round(price / bvps, 4), "pe": round(price / eps, 4) if eps > 0 else None,
        "ke": ke, "g": g, "ke_fv": ke_fv, "g_fv": g_fv,
        "fv_bear": num(fv["bear"]), "fv_base": num(fv["base"]),
        "fv_bull": num(fv["bull"]), "fv_severe": num(sev) if sev is not None else None,
        "w_bear": w["bear"], "w_base": w["base"], "w_bull": w["bull"],
        "fv_weighted": round(fv_w, 2), "fv_used_for_signal": m["fv_used_for_signal"],
        "fv_signal": round(fv_sig, 2), "mos": round(mv, 6),
        "upside": round(upside(fv_sig, price), 6),
        "z_score": z, "z_recomputed": round(z_re, 6) if z_re is not None else None,
        "z_model": m["z_model"], "f_score": num(m["f_score"]),
        "signal_label": label, "gate_status": gate_status, "gate_reason": ";".join(gate_reasons),
        "model_confidence": model_confidence, "valuation_stance": stance,
        "stance_reason": stance_reason,
        "invalidation_threshold": thr, "invalidation_basis": basis,
        "ar_status": ar.get("status", ""),
        "ar_score": ar.get("score", ""),
        "ar_grade": ar.get("grade", ""),
        "ar_coverage": ar.get("coverage", ""),
        "ar_reason": ar.get("reason", ""),
        "ar_missing": "|".join(ar.get("missing") or []),
        "flags": ";".join(flags),
        "report_status": report_status,
        "method": m["method"], "version": m["version"], "run_id": run_id, "built_at": now_iso(),
    }
    return row, errs, flags


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    c, run_id = cfg(), new_run_id()
    mp = load_yaml("config/market_params.yaml")
    labels = load_yaml(c["compliance"]["terms"])["signal_labels"]
    master = load_master()
    files = sorted(path(c["models"]["dir"]).glob(c["models"]["pattern"]))
    if not files:
        print("[FAIL] không có model output trong", c["models"]["dir"])
        sys.exit(1)

    rows, report = [], {"run_id": run_id, "built_at": now_iso(), "models": {}}
    seen = {}
    for f in files:
        try:
            m = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            report["models"][f.name] = {"errors": [f"JSON lỗi: {e}"], "flags": []}
            continue
        row, errs, flags = build_row(m, master, mp, labels, run_id)
        if row:
            key = (row["ticker"], row["as_of_date"])
            if key in seen:
                errs.append(f"trùng khóa {key} với {seen[key]}")
                row = None
            else:
                seen[key] = f.name
        report["models"][f.name] = {"errors": errs, "flags": flags}
        if row:
            rows.append(row)

    n_err = sum(bool(v["errors"]) for v in report["models"].values())
    if rows and not a.dry_run:
        reg = path(c["registry"]["path"])
        reg.parent.mkdir(parents=True, exist_ok=True)
        new = pd.DataFrame(rows, columns=COLUMNS)
        if reg.exists():
            old = pd.read_csv(reg, dtype={"ticker": str, "as_of_date": str}).reindex(columns=COLUMNS)
            keys = set(zip(new.ticker, new.as_of_date))
            old = old[[k not in keys for k in zip(old.ticker, old.as_of_date)]]
            new = pd.concat([old, new], ignore_index=True)
        tmp = reg.with_suffix(".tmp")
        new.sort_values(["ticker", "as_of_date"]).to_csv(tmp, index=False, encoding="utf-8")
        tmp.replace(reg)

    log = write_log("registry", run_id, report)
    for name, v in report["models"].items():
        status = "ERR " if v["errors"] else "OK  "
        print(f"  {status}{name}  {'; '.join(v['errors'] or v['flags'])}")
    print(f"[{'FAIL' if n_err else 'OK'}] {len(rows)} dòng ghi, {n_err} model lỗi → {log}")
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
