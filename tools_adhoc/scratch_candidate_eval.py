# -*- coding: utf-8 -*-
import sys, io, os, glob, pandas as pd, numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

mkt = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')
for sym in ['MBB', 'HPG', 'VHM', 'TCB', 'ACB', 'IDC']:
    row = mkt[mkt['Mã CK'] == sym]
    if not row.empty:
        r = row.iloc[0]
        print(f"{sym:5s} | Sector: {r['Phân loại']:25s} | Close: {r['Giá đóng cửa (VNĐ)']:8.2f} | DD_52W: {r['% Sụt giảm từ Đỉnh 52W']:6.2f}% | 1M: {r['% Thay đổi 1 Tháng']:6.2f}% | 1Y: {r['% Thay đổi 1 Năm']:6.2f}%")
