# -*- coding: utf-8 -*-
"""
Tạo báo cáo đối chiếu số liệu Dược (CSV nhập tay vs BCTC PDF).
Zero-hallucination: chỉ điền pdf_value khi đọc được từ PDF có text layer.
Các mã còn lại ghi UNVERIFIED kèm lý do (PDF scan).
"""
import csv, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = 'market_data/pharma_ecosystem_comparison.csv'
OUT = 'data_extracted/pharma_reconciliation.csv'
FIELDS = ['gross_margin', 'net_margin', 'roe', 'de_ratio', 'cash_balance', 'dividend_rate']

PMC_FILE = 'downloads_ssc/PMC_27032025_000000014688847_EN_AuditedFinancialStatements_2024.pdf'
# Giá trị đọc trực tiếp từ PDF PMC 2024 (trang 9-12), đơn vị tỷ VNĐ / %
PMC_2024 = {
    'gross_margin': 37.58,   # 187.213 / 498.185
    'net_margin': 16.09,     # 80.133 / 498.185
    'roe': 27.67,            # 80.133 / 289.612
    'de_ratio': 0.298,       # Nợ phải trả 86.227 / VCSH 289.612
    'cash_balance': 60.08,   # Tiền & tương đương tiền 60.084
    'dividend_rate': None,   # chưa xác định được số cổ phiếu đang lưu hành
}
PMC_PAGES = {'gross_margin': 11, 'net_margin': 11, 'roe': 10,
             'de_ratio': 10, 'cash_balance': 9, 'dividend_rate': 12}

rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
out = []
for r in rows:
    sym = r['symbol']
    for f in FIELDS:
        csv_val = r.get(f, '')
        if sym == 'PMC':
            pdf_val = PMC_2024.get(f)
            if pdf_val is None:
                out.append([sym, f, csv_val, '', '', '2024', PMC_FILE, PMC_PAGES[f],
                            'UNVERIFIED', 'Không xác định được số cổ phiếu lưu hành để quy đổi cổ tức'])
            else:
                try:
                    diff = round(float(csv_val) - float(pdf_val), 3)
                except Exception:
                    diff = ''
                out.append([sym, f, csv_val, pdf_val, diff, '2024', PMC_FILE, PMC_PAGES[f],
                            'DIFF_PERIOD', 'CSV 2026 vs PDF kiểm toán 2024 — khác kỳ, không kết luận MATCH/DIFF'])
        else:
            out.append([sym, f, csv_val, '', '', '', f'downloads_ssc/{sym}_*.pdf', '',
                        'UNVERIFIED', 'PDF scan (0 text layer) — cần Gemini OCR'])

with open(OUT, 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['symbol', 'field', 'csv_value', 'pdf_value', 'diff', 'pdf_period',
                'source_file', 'page', 'status', 'note'])
    w.writerows(out)

print(f'Wrote {OUT}: {len(out)} rows')
from collections import Counter
print(Counter(x[8] for x in out))
