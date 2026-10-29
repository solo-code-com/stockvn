# -*- coding: utf-8 -*-
import sys, io, os, pandas as pd, numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 1. Đọc lịch sử giá HPG
df_price = pd.read_csv('market_data/daily/HPG.csv') if os.path.exists('market_data/daily/HPG.csv') else pd.read_csv('market_data/HPG_history.csv')
print(f"Tổng số phiên giá: {len(df_price)}")
df_price['date'] = pd.to_datetime(df_price['date'])
df_price = df_price.sort_values(by='date').reset_index(drop=True)

latest_row = df_price.iloc[-1]
latest_price = latest_row['close']
# Check scale
if latest_price < 500:
    scale = 1000
else:
    scale = 1

close_vnd = latest_price * scale
latest_date = latest_row['date'].strftime('%d/%m/%Y')
print(f"Ngày chốt giá: {latest_date} | Thị giá: {close_vnd:,.0f} VNĐ")

# Tính ADTV20, ADTV50
last_20 = df_price.tail(20).copy()
last_50 = df_price.tail(50).copy()

adtv20_vnd = (last_20['close'] * scale * last_20['volume']).mean()
adtv50_vnd = (last_50['close'] * scale * last_50['volume']).mean()
print(f"ADTV20: {adtv20_vnd / 1e9:,.2f} tỷ VNĐ/phiên")
print(f"ADTV50: {adtv50_vnd / 1e9:,.2f} tỷ VNĐ/phiên")

# 52-week High, Low
df_250 = df_price.tail(250).copy()
high_52w = df_250['high'].max() * scale
low_52w = df_250['low'].min() * scale
dd_52w = ((close_vnd - high_52w) / high_52w) * 100
rec_52w = ((close_vnd - low_52w) / low_52w) * 100
print(f"Đỉnh 52W: {high_52w:,.0f} | Đáy 52W: {low_52w:,.0f} | Drawdown: {dd_52w:.2f}% | Recovery: {rec_52w:.2f}%")

# Hiệu suất 1M, 1Y, 3Y
p_1m = df_price.iloc[-22]['close'] * scale
p_1y = df_price.iloc[-250]['close'] * scale
p_3y = df_price.iloc[-750]['close'] * scale
print(f"Hiệu suất 1M: {((close_vnd - p_1m)/p_1m)*100:.2f}% | 1Y: {((close_vnd - p_1y)/p_1y)*100:.2f}% | 3Y: {((close_vnd - p_3y)/p_3y)*100:.2f}%")

# Beta so với VNINDEX
if os.path.exists('market_data/daily/VNINDEX.csv') or os.path.exists('market_data/VNINDEX_history.csv'):
    vni_path = 'market_data/daily/VNINDEX.csv' if os.path.exists('market_data/daily/VNINDEX.csv') else 'market_data/VNINDEX_history.csv'
    df_vni = pd.read_csv(vni_path)
    df_vni['date'] = pd.to_datetime(df_vni['date'])
    m = pd.merge(df_price[['date', 'close']], df_vni[['date', 'close']], on='date', suffixes=('_hpg', '_vni'))
    m['ret_hpg'] = m['close_hpg'].pct_change()
    m['ret_vni'] = m['close_vni'].pct_change()
    m = m.dropna()
    m_1y = m.tail(250)
    cov_1y = np.cov(m_1y['ret_hpg'], m_1y['ret_vni'])[0][1]
    var_vni_1y = np.var(m_1y['ret_vni'])
    beta_1y = cov_1y / var_vni_1y
    vol_hpg_ann = m_1y['ret_hpg'].std() * np.sqrt(250) * 100
    print(f"Beta 1Y so với VNINDEX: {beta_1y:.2f} | Biến động năm (Annualized Vol): {vol_hpg_ann:.2f}%")
