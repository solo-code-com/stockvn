from scripts.run_full_uat import (
    run_uat_04_isolated_split_simulation,
    run_uat_05_frontend_app_shell_audit,
)


def test_uat_04_split_simulation_sandbox_passes():
    res = run_uat_04_isolated_split_simulation()
    assert res.status == "PASSED"
    assert res.details["shares_after"] == 120000000
    assert res.details["retroactive_adj_price"] == 50000.0


def test_uat_05_frontend_app_shell_audit(tmp_path):
    mock_html = tmp_path / "index.html"
    mock_html.write_text(
        """
        <html><body>
          <script>
            fetch('api/v1/market_index.json');
            fetch('api/v1/screener_all.json');
            fetch('api/v1/quant/macro_stress.json');
            fetch('api/v1/quant/backtest_5y.json');
          </script>
          <section id="disclaimer">Miễn trừ trách nhiệm công bố thông tin UBCKNN.</section>
        </body></html>
        """,
        encoding="utf-8"
    )
    res = run_uat_05_frontend_app_shell_audit(mock_html)
    assert res.status == "PASSED"
