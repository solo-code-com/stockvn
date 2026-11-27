from scripts.engines.construction_engine import (
    evaluate_construction_forensics,
    project_construction_fcf_with_retention,
)
from scripts.engines.forensic_v31_rules import (
    evaluate_r08_goodwill_distortion,
    evaluate_r09_big_bath_and_tax,
    evaluate_r10_off_balance_sheet,
    compute_cfo_value_metrics,
)
from scripts.engines.re_rnav_pb_engine import evaluate_re_investment_lease


def test_construction_engine_vas15_and_tt48():
    res = evaluate_construction_forensics({
        "revenue_ttm": 1000.0,
        "construction_progress_receivable_134": 300.0,  # 30% > 25%
        "overdue_receivables_6m_plus": 200.0,
        "bad_debt_provision_st_137": 20.0,  # thiếu 40 so với 30% * 200 = 60
        "unapproved_completed_cip_241": 150.0,
        "total_equity": 1000.0,
        "non_controlling_interest": 0.0,
    })
    assert "VAS15_HIGH_UNBILLED_PROGRESS_134" in res["flags"]
    assert "UNAPPROVED_SETTLEMENT_RISK_241" in res["flags"]
    assert "TT48_PROVISION_SHORTFALL" in res["flags"]
    assert res["tt48_provision_shortfall"] == 40.0

    fcfs = project_construction_fcf_with_retention([100.0, 120.0, 120.0], [1000.0, 1200.0, 1200.0], retention_rate=0.05)
    assert fcfs == [100.0, 110.0, 120.0]  # năm cuối steady-state không bị kéo giảm


def test_re_investment_lease_deducts_unearned_revenue():
    res = evaluate_re_investment_lease(
        noi_forward=100.0,
        cap_rate=0.08,
        undeveloped_land_value=200.0,
        cash_and_st_inv=300.0,
        total_debt=100.0,
        unearned_rev_st_318=50.0,
        unearned_rev_lt_336=150.0,
        maintenance_capex_21=20.0,
        shares_outstanding=10.0,
    )
    # affo = 80 -> ev = 80/0.08 + 200 = 1200; net_cash = 300 - 100 - 50 - 150 = 0 -> eq = 1200 -> fv = 120
    assert res["fair_value_per_share"] == 120.0


def test_forensic_rules_r08_r09_r10_and_cfo_metrics():
    r08 = evaluate_r08_goodwill_distortion(
        goodwill_269=200.0, intangibles_227=300.0, land_use_rights_2131=200.0,
        total_equity_400=1100.0, nci_429=100.0,
    )
    assert r08["adjusted_goodwill_ratio"] == 0.3  # (200 + (300-200)) / 1000
    assert r08["r08_flag"] == "HIGH_GOODWILL_IMPAIRMENT_RISK"

    r09 = evaluate_r09_big_bath_and_tax(ebt_50=-50.0, current_tax_51=15.0, deferred_tax_52=0.0, csuite_turnover_12m=1, provision_yoy_growth_pct=250.0)
    assert "BIG_BATH_EARNINGS_MANIPULATION_RISK" in r09["flags"]
    assert "NON_DEDUCTIBLE_TAX_ON_LOSS" in r09["flags"]

    r10 = evaluate_r10_off_balance_sheet(base_total_debt=500.0, operating_lease_pv_vas06=100.0, upas_lc_in_311=50.0, associate_guarantees=200.0, consolidated_sub_guarantees=999.0)
    assert r10["base_adjusted_debt"] == 650.0
    assert r10["stress_adjusted_debt"] == 850.0

    cfo_re = compute_cfo_value_metrics("re_developer", ebit=100, etr=0.2, total_debt=500, total_equity=500, cash_and_st_inv=100, cip_242=100, wacc=0.1, dio=900, dso=30, dpo=40)
    assert cfo_re["ccc_days"] is None  # Không tính CCC cho BĐS để bán
    assert cfo_re["roic"] == 0.1  # 80 / (500 + 500 - 100 - 100) = 80/800 = 0.1


def test_proforma_and_pdf_checksum_gate():
    from scripts.quant.proforma_simulator import simulate_proforma_capital_event
    from scripts.quant.pdf_scan_pipeline import verify_accounting_checksum_gate
    from scripts.engines.forensic_v31_rules import enrich_record_with_v31_analytics

    pf = simulate_proforma_capital_event(
        parent_equity_vnd=1000.0, nci_vnd=100.0, shares_outstanding=100.0,
        total_debt_vnd=500.0, cash_and_st_inv_vnd=200.0,
        net_capital_raised_vnd=500.0, new_shares_issued=50.0,
    )
    assert pf["pre_bvps"] == 10.0
    assert pf["proforma_bvps"] == 10.0
    assert pf["dilution_pct"] == 50.0

    ok_gate = verify_accounting_checksum_gate({
        "b01_270_total_assets": 1000.0, "b01_440_total_liab_equity": 1000.0,
        "b01_110_cash": 120.0, "b03_70_ending_cash": 120.0,
    })
    assert ok_gate["checksum_passed"] is True

    bad_gate = verify_accounting_checksum_gate({
        "b01_270_total_assets": 1000.0, "b01_440_total_liab_equity": 950.0,
    })
    assert bad_gate["checksum_passed"] is False

    enriched = enrich_record_with_v31_analytics({"ticker": "VNM", "archetype": "NON_FINANCIAL", "bvps_strict": 16000.0})
    assert enriched["v31_analytics"]["schema_version"] == "3.1.0"
