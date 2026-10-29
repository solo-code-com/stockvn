# -*- coding: utf-8 -*-
"""Bank NPL migration stress (v2.2).

Tính NPL sau dịch chuyển nhóm nợ, phần trích lập bổ sung để duy trì LLR >= 100%
và tác động CAR. Tham số dịch chuyển là kịch bản, không phải mặc định SSOT.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class NplMigrationResult:
    new_npl: float
    new_npl_ratio: Optional[float]
    additional_provision: float
    new_llr: Optional[float]
    new_car: Optional[float]
    flags: list[str]


def npl_migration(
    npl_current: float,
    gross_loans: float,
    group2: float,
    loan_loss_reserve: float,
    migration_rate_group2: float,
    real_estate_exposure: float,
    migration_rate_real_estate: float,
    equity: Optional[float] = None,
    rwa: Optional[float] = None,
    required_llr: float = 1.0,
) -> NplMigrationResult:
    flags: list[str] = []
    migrated = float(group2) * float(migration_rate_group2) + float(
        real_estate_exposure
    ) * float(migration_rate_real_estate)
    new_npl = float(npl_current) + migrated
    new_npl_ratio = new_npl / float(gross_loans) if gross_loans else None

    target_provision = new_npl * float(required_llr)
    additional_provision = max(0.0, target_provision - float(loan_loss_reserve))
    new_llr = float(loan_loss_reserve) / new_npl if new_npl else None

    new_car = None
    if equity is not None and rwa is not None and rwa > 0:
        new_car = (float(equity) - additional_provision) / float(rwa)
    else:
        flags.append("[THIẾU RWA/CAR — KHÔNG TÍNH ĐƯỢC CAR STRESS]")

    return NplMigrationResult(
        new_npl=round(new_npl, 4),
        new_npl_ratio=round(new_npl_ratio, 6) if new_npl_ratio is not None else None,
        additional_provision=round(additional_provision, 4),
        new_llr=round(new_llr, 6) if new_llr is not None else None,
        new_car=round(new_car, 6) if new_car is not None else None,
        flags=flags,
    )
