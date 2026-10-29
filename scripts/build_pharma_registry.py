# -*- coding: utf-8 -*-
"""
SSOT ngành Dược (sector registry) từ pharma_ecosystem_comparison.csv.
Mô hình: Justified P/B = (ROE − g)/(Ke − g); FV = BVPS_implied × Justified P/B.
Lưu ý: input CSV là nhập tay, chưa đối chiếu PDF; không có số CP → không suy ra equity_total.
"""
import datetime as dt
import sys
import uuid

import pandas as pd

ROOT = None
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from vfi_common import load_yaml  # noqa: E402

SRC = ROOT / "market_data/pharma_ecosystem_comparison.csv"
OUT = ROOT / "output/pharma_registry.csv"
KE = 0.102   # sàn CR-07: 3% + 0.8×(7%+2%)
G = 0.03


def adtv20(symbol):
    f = ROOT / f"market_data/{symbol}_history.csv"
    if not f.exists():
        return None
    try:
        h = pd.read_csv(f)
        val = h["close"] * h["volume"] * 1000
        return float(val.tail(20).mean() / 1e9)
    except Exception:
        return None


def main():
    mp = load_yaml("config/market_params.yaml")
    labels = load_yaml("config/compliance_terms.yaml")["signal_labels"]
    df = pd.read_csv(SRC)
    master_path = ROOT / "market_data/symbols_master.csv"
    shares_map = {}
    if master_path.exists():
        master = pd.read_csv(master_path, dtype=str)
        for _, mr in master.iterrows():
            so = str(mr.get("shares_outstanding") or "").strip()
            if not so or so.lower() == "nan":
                continue
            try:
                shares_val = int(float(so.replace(".", "").replace(",", "")))
            except ValueError:
                continue
            shares_map[str(mr.get("symbol", "")).upper()] = (
                shares_val,
                str(mr.get("shares_source") or "").strip(),
            )
    rows = []
    run_id = dt.datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]
    for _, r in df.iterrows():
        price = float(r["close_price"])
        pe = float(r["pe"]) if pd.notna(r["pe"]) else None
        pb = float(r["pb"]) if pd.notna(r["pb"]) else None
        roe = float(r["roe"]) / 100.0
        g = G
        adtv = adtv20(r["symbol"])
        if adtv is None or adtv < 1:
            liq = 0.20
        elif adtv < 5:
            liq = 0.10
        elif adtv < 10:
            liq = 0.05
        elif adtv < 50:
            liq = 0.01
        else:
            liq = 0.0
        ke_eff = KE + liq
        eps = price / pe if pe and pe > 0 else None
        bvps = price / pb if pb and pb > 0 else None
        just_pb = max(0.0, (roe - g) / (ke_eff - g)) if ke_eff > g else 0.0
        val_ok = just_pb >= 0.2
        fv = bvps * just_pb if (bvps and val_ok) else None
        mos = (fv - price) / fv if fv and fv > 0 else None
        up = fv / price - 1 if fv and price > 0 else None
        gate = mp.get("gate", {})
        gate_reasons = ["REPORT_NOT_VERIFIED"]
        if adtv is None or adtv < float(gate.get("adtv_min_bn", 10)):
            gate_reasons.append("ADTV_LOW")
        if mos is None:
            gate_reasons.append("MOS_MISSING")
        elif mos < float(gate.get("mos_min", 0.25)):
            gate_reasons.append("MOS_LOW")
        gate_reasons.append("Z_MISSING")
        gate_status = "PASS" if not gate_reasons else "FAIL"
        shares_out, shares_src = shares_map.get(str(r["symbol"]).upper(), (None, ""))
        flags = ["[CSV NHẬP TAY]", "[CHƯA ĐỐI CHIẾU PDF]", "[THIẾU SỐ CP]",
                 "[CHƯA CROSS-FOOT]", "[KE/G CHƯA NGUỒN]"]
        if shares_out:
            flags = [f for f in flags if f != "[THIẾU SỐ CP]"]
            flags.append(f"[SỐ CP: {shares_src or 'CHƯA RÕ NGUỒN'}]")
        if liq > 0:
            flags.append(f"[LIQ PREMIUM +{liq*100:.1f}%]")
        if not val_ok:
            flags.append("[JUSTIFIED P/B < 0.2: KHÔNG ĐỊNH GIÁ]")
        if mos is not None and mos < -1:
            flags.append("[MOS < -100%: CHỈ ĐỊNH TÍNH]")
        if gate_status == "FAIL" or fv is None:
            label = labels["no_signal"]
        elif mos is not None and mos > 0.20:
            label = labels["undervalued"]
        elif mos is not None and mos >= 0:
            label = labels["fair"]
        else:
            label = labels["overvalued"]
        rows.append({
            "symbol": r["symbol"], "name": r["name"], "exchange": r["exchange"],
            "segment": r["segment"], "price": price, "pe": pe, "pb": pb,
            "roe": roe, "de_ratio": r["de_ratio"], "dividend_yield": r["dividend_yield"],
            "eps_implied": round(eps, 2) if eps else None,
            "bvps_implied": round(bvps, 2) if bvps else None,
            "shares_outstanding": shares_out,
            "shares_source": shares_src or None,
            "justified_pb": round(just_pb, 4),
            "fv_base": round(fv, 0) if fv else None,
            "mos": round(mos, 6) if mos is not None else None,
            "upside": round(up, 6) if up is not None else None,
            "adtv20": round(adtv, 2) if adtv is not None else None,
            "gate_status": gate_status,
            "gate_reason": ";".join(gate_reasons),
            "signal_label": label,
            "flags": ";".join(flags),
            "report_status": "SƠ BỘ (PRELIMINARY)",
            "as_of_date": r["date"], "method": "JustifiedPB",
            "ke": KE, "ke_eff": round(ke_eff, 6), "liq_premium": liq,
            "g": g, "version": "2.2.0",
            "run_id": run_id, "built_at": dt.datetime.now().isoformat(timespec="seconds"),
        })
    out = pd.DataFrame(rows).sort_values("mos", ascending=False, na_position="last")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False, encoding="utf-8")
    print(f"[OK] {OUT}: {len(out)} dòng")
    print(out[["symbol", "price", "pe", "pb", "roe", "fv_base", "mos", "upside"]].to_string(index=False))


if __name__ == "__main__":
    main()
