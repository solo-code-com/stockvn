# -*- coding: utf-8 -*-
import sys, io, os, pandas as pd, numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

df = pd.read_csv('market_data/HPG_history.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.sort_values(by='date').reset_index(drop=True)

df['close_adj'] = df['close'] * 1000 if df['close'].iloc[-1] < 500 else df['close']
df['ma20'] = df['close_adj'].rolling(20).mean()
df['ma50'] = df['close_adj'].rolling(50).mean()
df['ma200'] = df['close_adj'].rolling(200).mean()
df['vol_ma20'] = df['volume'].rolling(20).mean()

delta = df['close_adj'].diff()
gain = delta.clip(lower=0)
loss = -delta.clip(upper=0)
avg_gain = gain.rolling(14).mean()
avg_loss = loss.rolling(14).mean()
rs = avg_gain / avg_loss
df['rsi14'] = 100 - (100 / (1 + rs))

tail_20 = df.tail(20)
print('=== LAST 15 SESSIONS HPG ===')
cols = ['date', 'close_adj', 'volume', 'ma20', 'ma50', 'ma200', 'rsi14']
for idx, r in tail_20.tail(15).iterrows():
    d_str = r['date'].strftime('%Y-%m-%d')
    print(f"{d_str} | Close: {r['close_adj']:6.0f} | Vol: {r['volume']:10,.0f} | MA20: {r['ma20']:6.0f} | MA50: {r['ma50']:6.0f} | MA200: {r['ma200']:6.0f} | RSI: {r['rsi14']:4.1f}")

latest = df.iloc[-1]
print(f"\nLatest Date: {latest['date'].strftime('%Y-%m-%d')}")
print(f"Close: {latest['close_adj']:,.0f} | MA20: {latest['ma20']:,.0f} | MA50: {latest['ma50']:,.0f} | MA200: {latest['ma200']:,.0f}")
print(f"RSI14: {latest['rsi14']:.1f}")
print(f"Vol: {latest['volume']:,.0f} vs Vol MA20: {latest['vol_ma20']:,.0f} ({latest['volume']/latest['vol_ma20']*100:.1f}%)")
