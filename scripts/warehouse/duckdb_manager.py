#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.0 - DuckDB Columnar Warehouse Manager.
Thay thế việc đọc/ghi hàng nghìn tệp CSV rời rạc bằng DuckDB:
  - Lưu trữ chuỗi thời gian OHLCV 5 năm của 1.522 mã, lịch sử sự kiện quyền (chia tách/cổ tức CP),
    và sổ đăng ký SSOT.
  - Tính toán tức thì (< 50ms) đường MA50, trung vị 20 phiên (chặn lỗi giá ảo), và phân vị định giá lịch sử.
"""

from pathlib import Path
from typing import Any, Dict, List
import duckdb


class StockVNDuckDBWarehouse:
    def __init__(self, db_path: str = "data_warehouse/stockvn.duckdb"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = duckdb.connect(str(self.db_path))
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS symbols_master (
                ticker VARCHAR PRIMARY KEY,
                company_name VARCHAR,
                exchange VARCHAR,
                icb_sector VARCHAR,
                archetype VARCHAR,
                shares_outstanding DOUBLE,
                market_cap_vnd DOUBLE,
                last_ex_date DATE,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS corporate_actions (
                event_id VARCHAR PRIMARY KEY,
                ticker VARCHAR,
                ex_date DATE,
                action_type VARCHAR,        -- 'STOCK_DIVIDEND' | 'BONUS_SHARES' | 'RIGHTS_ISSUE' | 'CASH_DIVIDEND'
                share_ratio DOUBLE,         -- Ví dụ: chia cổ tức 20% bằng CP -> 0.20
                issue_price DOUBLE DEFAULT 0.0,
                cash_per_share DOUBLE DEFAULT 0.0,
                applied BOOLEAN DEFAULT FALSE
            );

            CREATE TABLE IF NOT EXISTS daily_ohlcv (
                ticker VARCHAR,
                trade_date DATE,
                open DOUBLE,
                high DOUBLE,
                low DOUBLE,
                close DOUBLE,
                adj_close DOUBLE,
                volume BIGINT,
                foreign_net_val_vnd DOUBLE DEFAULT 0.0,
                prop_net_val_vnd DOUBLE DEFAULT 0.0,
                PRIMARY KEY (ticker, trade_date)
            );

            CREATE TABLE IF NOT EXISTS ssot_valuations (
                ticker VARCHAR,
                as_of DATE,
                archetype VARCHAR,
                coverage_tier VARCHAR,
                market_price DOUBLE,
                ma50_price DOUBLE,
                bvps_strict DOUBLE,
                eps_core DOUBLE,
                pe_core DOUBLE,
                pb_strict DOUBLE,
                fair_value_base DOUBLE,
                fair_value_bull DOUBLE,
                fair_value_bear DOUBLE,
                fair_value_severe DOUBLE,
                mos_base_pct DOUBLE,
                invalidation_price DOUBLE,
                sloan_ratio DOUBLE,
                z_double_prime DOUBLE,
                camel_score DOUBLE,
                signal_stance VARCHAR,
                gate_reasons VARCHAR,
                flags VARCHAR,
                PRIMARY KEY (ticker, as_of)
            );
        """)

    def compute_technical_and_audit_metrics(self, as_of: str) -> List[Dict[str, Any]]:
        """
        Truy vấn một lần duy nhất cho toàn bộ 1.522 mã tại ngày as_of:
          - Giá đóng cửa điều chỉnh (adj_close)
          - Đường trung bình MA50 (phục vụ Rule R-07)
          - Trung vị giá 20 phiên gần nhất (phục vụ kiểm toán chặn lỗi nhân sai đơn vị giá)
        """
        query = """
            WITH ranked_prices AS (
                SELECT
                    ticker,
                    trade_date,
                    adj_close,
                    ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY trade_date DESC) AS rn
                FROM daily_ohlcv
                WHERE trade_date <= CAST(? AS DATE)
            )
            SELECT
                m.ticker,
                m.icb_sector,
                m.archetype,
                m.shares_outstanding,
                m.market_cap_vnd,
                MAX(CASE WHEN r.rn = 1 THEN r.adj_close END) AS close_price,
                ROUND(AVG(CASE WHEN r.rn <= 50 THEN r.adj_close END), 2) AS ma50_price,
                ROUND(MEDIAN(CASE WHEN r.rn <= 20 THEN r.adj_close END), 2) AS median_20d_price
            FROM symbols_master m
            LEFT JOIN ranked_prices r ON m.ticker = r.ticker AND r.rn <= 50
            GROUP BY m.ticker, m.icb_sector, m.archetype, m.shares_outstanding, m.market_cap_vnd
            ORDER BY m.ticker;
        """
        rows = self.conn.execute(query, [as_of]).fetchall()
        cols = [
            "ticker", "icb_sector", "archetype", "shares_outstanding",
            "market_cap_vnd", "close_price", "ma50_price", "median_20d_price"
        ]
        return [dict(zip(cols, r)) for r in rows]

    def export_ssot_csv(self, as_of: str, out_csv: str = "output/valuation_registry.csv") -> None:
        """Kết xuất sổ đăng ký SSOT CSV chuẩn từ DuckDB để tương thích ngược với bộ kiểm toán."""
        out_path = Path(out_csv)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn.execute(f"""
            COPY (
                SELECT * FROM ssot_valuations
                WHERE as_of = CAST('{as_of}' AS DATE)
                ORDER BY ticker
            ) TO '{out_path.as_posix()}' (HEADER, DELIMITER ',');
        """)

    def seed_from_csv_files(
        self,
        symbols_csv: str = "market_data/symbols_master.csv",
        ssot_csv: str = "output/valuation_registry.csv"
    ) -> None:
        """Nạp dữ liệu hiện có từ CSV vào DuckDB."""
        sym_p = Path(symbols_csv)
        if sym_p.exists():
            self.conn.execute(f"""
                INSERT OR REPLACE INTO symbols_master (ticker, company_name, exchange, shares_outstanding)
                SELECT
                    symbol AS ticker,
                    company_name,
                    exchange,
                    TRY_CAST(REPLACE(REPLACE(CAST(shares_outstanding AS VARCHAR), '.', ''), ',', '') AS DOUBLE) AS shares_outstanding
                FROM read_csv_auto('{sym_p.as_posix()}');
            """)

        all_sec_p = Path("market_data/market_all_sectors_1522.csv")
        if all_sec_p.exists():
            self.conn.execute(f"""
                UPDATE symbols_master
                SET icb_sector = s.sector_name
                FROM read_csv_auto('{all_sec_p.as_posix()}') s
                WHERE symbols_master.ticker = s.symbol;
            """)

        ssot_p = Path(ssot_csv)
        if ssot_p.exists():
            self.conn.execute(f"""
                INSERT OR REPLACE INTO ssot_valuations
                SELECT
                    ticker,
                    TRY_CAST(as_of AS DATE) AS as_of,
                    archetype,
                    coverage_tier,
                    TRY_CAST(market_price AS DOUBLE),
                    TRY_CAST(ma50_price AS DOUBLE),
                    TRY_CAST(bvps_strict AS DOUBLE),
                    TRY_CAST(eps_core AS DOUBLE),
                    TRY_CAST(pe_core AS DOUBLE),
                    TRY_CAST(pb_strict AS DOUBLE),
                    TRY_CAST(fair_value_base AS DOUBLE),
                    TRY_CAST(fair_value_bull AS DOUBLE),
                    TRY_CAST(fair_value_bear AS DOUBLE),
                    TRY_CAST(fair_value_severe AS DOUBLE),
                    TRY_CAST(mos_base_pct AS DOUBLE),
                    TRY_CAST(invalidation_price AS DOUBLE),
                    TRY_CAST(sloan_ratio AS DOUBLE),
                    TRY_CAST(z_double_prime AS DOUBLE),
                    TRY_CAST(camel_score AS DOUBLE),
                    signal_stance,
                    gate_reasons,
                    flags
                FROM read_csv_auto('{ssot_p.as_posix()}');
            """)

    def close(self) -> None:
        self.conn.close()
