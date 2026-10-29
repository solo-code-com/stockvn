# -*- coding: utf-8 -*-
"""Monte Carlo valuation distribution (v2.2, optional, off by default)."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "monte_carlo.json"


def simulate_fv(
    base_fv: float,
    ke_mean: float,
    ke_sd: float,
    g_mean: float,
    g_sd: float,
    ebitda_margin_mean: float,
    ebitda_margin_sd: float,
    n: int = 10000,
    seed: int = 42,
) -> Dict[str, float]:
    rng = random.Random(seed)
    samples: List[float] = []
    for _ in range(max(1, int(n))):
        ke = rng.gauss(ke_mean, ke_sd)
        g = rng.gauss(g_mean, g_sd)
        margin = rng.gauss(ebitda_margin_mean, ebitda_margin_sd)
        denom = ke - g
        if denom <= 0.0001:
            continue
        margin_scale = margin / ebitda_margin_mean if ebitda_margin_mean else 1.0
        samples.append(base_fv * margin_scale * (ke_mean - g_mean) / denom)
    if not samples:
        return {"n": 0}
    samples.sort()

    def pct(p: float) -> float:
        idx = min(len(samples) - 1, max(0, int(round(p * (len(samples) - 1)))))
        return round(samples[idx], 2)

    return {
        "n": len(samples),
        "p5": pct(0.05),
        "p25": pct(0.25),
        "p50": pct(0.50),
        "p75": pct(0.75),
        "p95": pct(0.95),
        "mean": round(sum(samples) / len(samples), 2),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Monte Carlo FV (optional, không vào pipeline mặc định)")
    parser.add_argument("--base-fv", type=float, required=True)
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args(argv)
    payload = {
        "assumptions": {
            "ke": "~N(10.5%, 1.0%) [GIẢ ĐỊNH]",
            "g": "~N(3.0%, 0.5%) [GIẢ ĐỊNH]",
            "ebitda_margin": "~N(base, 5%) [GIẢ ĐỊNH]",
        },
        "result": simulate_fv(
            args.base_fv, 0.105, 0.01, 0.03, 0.005, 1.0, 0.05, n=args.n
        ),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Monte Carlo -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
