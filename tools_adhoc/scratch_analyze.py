# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd
import numpy as np
import glob

df = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')

print("=" * 80)
print("TỔNG HỢP HIỆU SUẤT CÁC NHÓM NGÀNH TRONG HỆ SINH THÁI BẤT ĐỘNG SẢN & PHỤ TRỢ (Tính đến 16/10/2026)")
print("=" * 80)

summary = []
for cat, g in df.groupby('Phân loại'):
    dd_mean = g['% Sụt giảm từ Đỉnh 52W'].mean()
    m1_mean = g['% Thay đổi 1 Tháng'].mean()
    y1_mean = g['% Thay đổi 1 Năm'].mean()
    y3_mean = g['% Thay đổi 3 Năm'].mean()
    summary.append({
        'Phân loại': cat,
        'Số lượng DN': len(g),
        'TB Drawdown 52W (%)': round(dd_mean, 2),
        'TB Thay đổi 1M (%)': round(m1_mean, 2),
        'TB Thay đổi 1Y (%)': round(y1_mean, 2),
        'TB Thay đổi 3Y (%)': round(y3_mean, 2)
    })

res_df = pd.DataFrame(summary).sort_values(by='TB Thay đổi 1Y (%)', ascending=True)
print(res_df.to_string(index=False))

print("\n" + "=" * 80)
print("CHI TIẾT TỪNG PHÂN LỚP DOANH NGHIỆP TRỌNG YẾU:")
print("=" * 80)
for cat in res_df['Phân loại']:
    sub = df[df['Phân loại'] == cat]
    print(f"\n--- {cat} ---")
    cols = ['Mã CK', 'Giá đóng cửa (VNĐ)', '% Sụt giảm từ Đỉnh 52W', '% Thay đổi 1 Tháng', '% Thay đổi 1 Năm', '% Thay đổi 3 Năm']
    print(sub[cols].to_string(index=False))
