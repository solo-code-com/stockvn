# -*- coding: utf-8 -*-
"""Core Operating Earnings engine (v2.2).

Chuẩn hóa lợi nhuận cốt lõi và EPS TTM. Không bịa số: thiếu dữ liệu trả None
kèm lý do để tầng trên gắn blocking flag.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence


@dataclass
class CoreEarningsResult:
    core_earnings: Optional[float]
    eps_ttm_core: Optional[float]
    basis: str
    blockers: list[str]


def core_operating_earnings(
    operating_income: float,
    one_off_gains: float = 0.0,
    one_off_losses: float = 0.0,
    tax_rate: Optional[float] = None,
) -> Optional[float]:
    if operating_income is None:
        return None
    if tax_rate is not None and not (0.0 <= tax_rate < 1.0):
        raise ValueError("tax_rate phải trong [0, 1)")
    core_pretax = float(operating_income) - float(one_off_gains) + float(one_off_losses)
    if tax_rate is None:
        return core_pretax
    return core_pretax * (1.0 - float(tax_rate))


def eps_ttm_core(
    quarterly_core_parent: Sequence[float],
    weighted_average_shares: Optional[float],
) -> Optional[float]:
    if weighted_average_shares is None or weighted_average_shares <= 0:
        return None
    if len(quarterly_core_parent) != 4:
        return None
    if any(v is None for v in quarterly_core_parent):
        return None
    total = sum(float(v) for v in quarterly_core_parent)
    return total / float(weighted_average_shares)


def evaluate_core_earnings(
    operating_income: Optional[float],
    one_off_gains: Optional[float],
    one_off_losses: Optional[float],
    tax_rate: Optional[float],
    quarterly_core_parent: Optional[Iterable[float]],
    weighted_average_shares: Optional[float],
    has_audited_fy: bool = False,
    fy_forecast_eps: Optional[float] = None,
) -> CoreEarningsResult:
    blockers: list[str] = []
    if operating_income is None:
        blockers.append("MISSING_OPERATING_INCOME")
    if one_off_gains is None or one_off_losses is None:
        blockers.append("MISSING_ONE_OFF_ITEMS")
    if tax_rate is None:
        blockers.append("MISSING_NORMALIZED_TAX_RATE")

    quarters = list(quarterly_core_parent) if quarterly_core_parent else []
    eps = eps_ttm_core(quarters, weighted_average_shares)
    if eps is None:
        blockers.append("MISSING_TTM_QUARTERS_OR_SHARES")

    if eps is not None:
        basis = "core_ttm"
    elif has_audited_fy and fy_forecast_eps is not None:
        basis = "core_fy_forecast"
    else:
        basis = "annualized_6m"

    core = None
    if operating_income is not None and one_off_gains is not None and one_off_losses is not None:
        core = core_operating_earnings(
            operating_income, one_off_gains, one_off_losses, tax_rate
        )

    return CoreEarningsResult(
        core_earnings=core,
        eps_ttm_core=eps,
        basis=basis,
        blockers=sorted(set(blockers)),
    )
