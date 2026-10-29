import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bank_stress import npl_migration  # noqa: E402
from core_earnings import (  # noqa: E402
    core_operating_earnings,
    eps_ttm_core,
    evaluate_core_earnings,
)
from dol_breakeven import (  # noqa: E402
    breakeven_revenue,
    degree_of_operating_leverage,
    hrc_sensitivity,
)
from interest_coverage import (  # noqa: E402
    cash_interest_coverage,
    total_interest_obligation,
)
from monte_carlo import simulate_fv  # noqa: E402


def test_core_earnings_subtracts_one_off_and_tax():
    assert core_operating_earnings(1000.0, 200.0, 0.0, 0.2) == pytest.approx(640.0)


def test_eps_ttm_core_requires_four_quarters():
    assert eps_ttm_core([1.0, 2.0, 3.0], 10.0) is None
    assert eps_ttm_core([1.0, 2.0, 3.0, 4.0], 10.0) == pytest.approx(1.0)


def test_evaluate_core_earnings_blocks_without_one_off():
    r = evaluate_core_earnings(1000.0, None, None, 0.2, None, None)
    assert r.basis == "annualized_6m"
    assert "MISSING_ONE_OFF_ITEMS" in r.blockers


def test_fy_forecast_basis_requires_concrete_eps():
    r = evaluate_core_earnings(1000.0, 0.0, 0.0, 0.2, None, 100.0, has_audited_fy=True)
    assert r.basis == "annualized_6m"
    r2 = evaluate_core_earnings(
        1000.0, 0.0, 0.0, 0.2, None, 100.0, has_audited_fy=True, fy_forecast_eps=2000.0
    )
    assert r2.basis == "core_fy_forecast"


def test_total_interest_obligation_includes_capitalized():
    assert total_interest_obligation(100.0, 50.0) == pytest.approx(150.0)
    assert total_interest_obligation(100.0, None) == pytest.approx(100.0)


def test_cash_interest_coverage():
    assert cash_interest_coverage(1000.0, 100.0) == pytest.approx(11.0)
    assert cash_interest_coverage(1000.0, 0.0) is None


def test_dol_and_breakeven():
    dol = degree_of_operating_leverage(1000.0, 600.0, 300.0)
    assert dol == pytest.approx(4.0)
    assert breakeven_revenue(300.0, 1000.0, 600.0) == pytest.approx(750.0)


def test_hrc_sensitivity_rows():
    rows = hrc_sensitivity(1000.0, 600.0, 300.0, [500.0, 600.0])
    assert len(rows) == 2
    assert rows[1]["hrc_usd"] == 600.0


def test_npl_migration_requires_provision_topup():
    r = npl_migration(
        npl_current=100.0,
        gross_loans=10000.0,
        group2=200.0,
        loan_loss_reserve=80.0,
        migration_rate_group2=0.2,
        real_estate_exposure=500.0,
        migration_rate_real_estate=0.1,
        equity=1000.0,
        rwa=8000.0,
    )
    assert r.new_npl == pytest.approx(190.0)
    assert r.additional_provision == pytest.approx(110.0)
    assert r.new_car == pytest.approx((1000.0 - 110.0) / 8000.0)


def test_monte_carlo_percentiles_ordered():
    r = simulate_fv(30000.0, 0.105, 0.01, 0.03, 0.005, 1.0, 0.05, n=2000, seed=7)
    assert 0 < r["p5"] <= r["p50"] <= r["p95"]
