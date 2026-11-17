# -*- coding: utf-8 -*-
"""
Unit tests cho Forensic Cross-Footing Auditor (scripts/engines/cross_footing_auditor.py).
Kiểm tra:
- Xác định chuẩn mực kế toán theo niên độ (QD 15, TT 200/202, TT 99).
- Đối soát chéo Cân đối kế toán (Tài sản == Nguồn vốn, Nợ + VCSH == 440).
- Bắt lỗi khi số liệu bị sai lệch hoặc không cân đối.
- Đối soát chéo Kết quả kinh doanh và Lưu chuyển tiền tệ.
- Tính toán hệ số dồn tích Sloan Accruals.
"""
import pytest
from scripts.engines.cross_footing_auditor import CrossFootingAuditor


@pytest.fixture
def auditor():
    return CrossFootingAuditor()


def test_standard_determination_by_fiscal_period(auditor):
    assert auditor.determine_standard("2012") == "QD15_2006"
    assert auditor.determine_standard("2014") == "QD15_2006"
    assert auditor.determine_standard("2015") == "TT200_202_2014"
    assert auditor.determine_standard("2024") == "TT200_202_2014"
    assert auditor.determine_standard("2025") == "TT200_202_2014"
    assert auditor.determine_standard("6T/2026") == "TT99_2025"
    assert auditor.determine_standard("2026") == "TT99_2025"
    assert auditor.determine_standard("Q1/2027") == "TT99_2025"


def test_balance_sheet_footing_pass(auditor):
    metrics = {
        "100": {"value": 500.0},
        "200": {"value": 700.0},
        "270": {"value": 1200.0},
        "300": {"value": 400.0},
        "400": {"value": 800.0},
        "440": {"value": 1200.0},
        "429": {"value": 50.0},
    }
    res = auditor.audit_balance_sheet(metrics, "TT200_202_2014", tolerance=1.0)
    assert res["status"] == "PASS"
    assert len(res["checks"]) >= 3


def test_balance_sheet_footing_fail_discrepancy(auditor):
    # Total Assets (1200) != Total Resources (1250)
    metrics = {
        "100": {"value": 500.0},
        "200": {"value": 700.0},
        "270": {"value": 1200.0},
        "300": {"value": 450.0},
        "400": {"value": 800.0},
        "440": {"value": 1250.0},
    }
    res = auditor.audit_balance_sheet(metrics, "TT200_202_2014", tolerance=1.0)
    assert res["status"] == "FAIL"


def test_income_statement_footing(auditor):
    metrics = {
        "10": {"value": 1000.0},
        "11": {"value": 600.0},
        "20": {"value": 400.0},
        "30": {"value": 250.0},
        "40": {"value": 50.0},
        "50": {"value": 300.0},
        "60": {"value": 240.0},
        "61": {"value": 200.0},
        "62": {"value": 40.0},
    }
    res = auditor.audit_income_statement(metrics, "TT200_202_2014", tolerance=1.0)
    assert res["status"] == "PASS"
    assert len(res["checks"]) == 3


def test_cash_flow_footing(auditor):
    metrics = {
        "20_ocf": {"value": 150.0},
        "30_icf": {"value": -80.0},
        "40_fcf": {"value": -20.0},
        "50_ncf": {"value": 50.0},
    }
    res = auditor.audit_cash_flow(metrics, "TT200_202_2014", tolerance=1.0)
    assert res["status"] == "PASS"


def test_sloan_accrual_anomaly_detection(auditor):
    # NI = 300, OCF = 50, TA = 1000 -> Sloan = (300 - 50) / 1000 = 0.25 > 0.10 (Anomaly!)
    metrics = {
        "60": {"value": 300.0},
        "20_ocf": {"value": 50.0},
        "270": {"value": 1000.0},
    }
    res = auditor.audit_cross_statement_bridges(metrics, "TT200_202_2014")
    assert res["sloan_accruals"] == 0.25
    assert len(res["flags"]) == 1
    assert "SLOAN CAO" in res["flags"][0]
