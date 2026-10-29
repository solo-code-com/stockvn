# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd

bds = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')
pharma = pd.read_csv('market_data/pharma_ecosystem_comparison.csv')

cols_bds = ['Mã CK', 'Giá đóng cửa (VNĐ)', '% Thay đổi 1 Tháng', '% Thay đổi 1 Năm', '% Thay đổi 3 Năm', '% Sụt giảm từ Đỉnh 52W']

print("="*80)
print("1. BẤT ĐỘNG SẢN KHU CÔNG NGHIỆP:")
print("="*80)
kcn = bds[bds['Phân loại'] == 'BẤT ĐỘNG SẢN KHU CÔNG NGHIỆP']
print(kcn[cols_bds].to_string(index=False))

print("\n" + "="*80)
print("2. TOP DOANH NGHIỆP THÉP & NGÂN HÀNG HÀNG ĐẦU:")
print("="*80)
top_industrial = bds[bds['Mã CK'].isin(['HPG', 'HSG', 'NKG', 'VCB', 'TCB', 'MBB', 'ACB', 'VHM', 'KDH', 'NLG'])]
print(top_industrial[cols_bds].to_string(index=False))

print("\n" + "="*80)
print("3. TOP DOANH NGHIỆP DƯỢC PHẨM:")
print("="*80)
cols_pharma = ['symbol', 'close_price', 'gross_margin', 'roe', 'de_ratio', 'dividend_yield', 'pe', 'chg_1y', 'chg_3y', 'drawdown_52w']
print(pharma[cols_pharma].to_string(index=False))
