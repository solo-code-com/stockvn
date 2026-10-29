# -*- coding: utf-8 -*-
"""Thư viện dùng chung pipeline VFI v2.1-rc3."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import uuid
from pathlib import Path

import yaml

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
_CFG: dict | None = None


def load_yaml(rel: str) -> dict:
    with open(ROOT / rel, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def cfg() -> dict:
    global _CFG
    if _CFG is None:
        _CFG = load_yaml("config/paths.yaml")
    return _CFG


def path(rel: str) -> Path:
    return (ROOT / rel).resolve()


def now_iso() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def new_run_id() -> str:
    return dt.datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]


def write_log(prefix: str, run_id: str, payload: dict) -> Path:
    d = path(cfg().get("logs_dir", "logs"))
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{prefix}_{run_id}.json"
    f.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return f


def iter_files(targets: list[str], exts: tuple[str, ...]) -> list[Path]:
    """targets: thư mục, file hoặc glob tương đối ROOT."""
    out: set[Path] = set()
    for t in targets:
        cands = sorted(ROOT.glob(t)) if any(ch in t for ch in "*?[") else [ROOT / t]
        for c in cands:
            if c.is_dir():
                out.update(g.resolve() for g in c.rglob("*")
                           if g.is_file() and g.suffix.lower() in exts)
            elif c.is_file() and c.suffix.lower() in exts:
                out.add(c.resolve())
    return sorted(out)


# ---------- Số kiểu Việt Nam: dấu chấm hàng nghìn, dấu phẩy thập phân ----------
_KEEP = re.compile(r"[^\d.,\-]")
_THOUSANDS_DOT = re.compile(r"\.\d{3}(?:\D|$)")


def parse_num(s) -> float:
    """'41,3%'→41.3 · '20.550 đ'→20550 · '1,23x'→1.23 · '−1,83%'→-1.83 · '1.689,84'→1689.84"""
    if s is None:
        raise ValueError("None")
    t = str(s).strip()
    for a, b in (("\u2212", "-"), ("\u2013", "-"), ("\u00a0", ""), (" ", "")):
        t = t.replace(a, b)
    t = _KEEP.sub("", t)
    if not re.search(r"\d", t):
        raise ValueError(f"không có chữ số: {s!r}")
    if _THOUSANDS_DOT.search(t):
        t = t.replace(".", "")
    return float(t.replace(",", "."))


def is_percent(s) -> bool:
    return "%" in str(s)


def fmt_vn(x: float, decimals: int = 0, suffix: str = "") -> str:
    s = f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + suffix


def vfi_span(ticker: str, field: str, value: float, kind: str = "num", decimals: int = 0) -> str:
    """Generator HTML BẮT BUỘC dùng hàm này cho số định giá (CR-05.3)."""
    if kind == "pct":
        txt = fmt_vn(value * 100, 1, "%")
    elif kind == "x":
        txt = fmt_vn(value, 2, "x")
    else:
        txt = fmt_vn(value, decimals)
    return f'<span data-vfi="{ticker}|{field}">{txt}</span>'


def mos(fv: float, price: float) -> float:
    return (fv - price) / fv


def upside(fv: float, price: float) -> float:
    return fv / price - 1


SOURCE_TAG = re.compile(r"^\[(?:(?:CSV|PDF|CBTT):[^\]]+|GIẢ ĐỊNH|ƯỚC TÍNH)\]$")


def load_close(symbol: str, as_of: str) -> float:
    import pandas as pd
    m = cfg()["market"]
    f = path(m["daily_dir"]) / m["daily_file_pattern"].format(symbol=symbol)
    if not f.exists():
        raise FileNotFoundError(str(f))
    df = pd.read_csv(f)
    d = pd.to_datetime(df[m["date_col"]], dayfirst=m.get("dayfirst", False), errors="coerce")
    hit = df.loc[d.dt.normalize() == pd.Timestamp(as_of).normalize(), m["close_col"]]
    if hit.empty:
        raise KeyError(f"{symbol}: không có giá ngày {as_of}")
    return float(hit.iloc[-1]) * float(m.get("price_multiplier", 1))
