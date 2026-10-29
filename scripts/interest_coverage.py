# -*- coding: utf-8 -*-
"""Capitalized interest and cash interest coverage (v2.2)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class InterestCoverageResult:
    total_interest_obligation: Optional[float]
    cash_interest_coverage: Optional[float]
    capitalized_interest: Optional[float]
    flags: list[str]


def total_interest_obligation(
    pl_interest_expense: Optional[float],
    capitalized_interest: Optional[float],
) -> Optional[float]:
    if pl_interest_expense is None:
        return None
    if capitalized_interest is None:
        return float(pl_interest_expense)
    return float(pl_interest_expense) + float(capitalized_interest)


def cash_interest_coverage(
    cfo: Optional[float],
    cash_interest_paid: Optional[float],
) -> Optional[float]:
    if cfo is None or cash_interest_paid is None or cash_interest_paid <= 0:
        return None
    return (float(cfo) + float(cash_interest_paid)) / float(cash_interest_paid)


def evaluate_interest(
    pl_interest_expense: Optional[float],
    capitalized_interest: Optional[float],
    cfo: Optional[float],
    cash_interest_paid: Optional[float],
) -> InterestCoverageResult:
    flags: list[str] = []
    if pl_interest_expense is None:
        flags.append("[THIẾU CHI PHÍ LÃI VAY TRÊN P&L]")
    if capitalized_interest is None:
        flags.append("[CHƯA XÁC MINH — LÃI VAY VỐN HÓA]")
    if cash_interest_paid is None:
        flags.append("[CHƯA XÁC MINH — TIỀN LÃI VAY THỰC TRẢ]")
    return InterestCoverageResult(
        total_interest_obligation=total_interest_obligation(
            pl_interest_expense, capitalized_interest
        ),
        cash_interest_coverage=cash_interest_coverage(cfo, cash_interest_paid),
        capitalized_interest=capitalized_interest,
        flags=flags,
    )
