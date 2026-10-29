# -*- coding: utf-8 -*-
import sys, io, os, csv, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd

meta_path = 'downloads_ssc/metadata.csv'
if os.path.exists(meta_path):
    df = pd.read_csv(meta_path)
    # Search for pharma keywords
    keywords = ['dược', 'thuốc', 'y tế', 'pharma', 'mediphar', 'thiết bị y tế']
    pattern = '|'.join(keywords)
    matched = df[df['Tên đơn vị'].str.lower().str.contains(pattern, na=False)]
    print(f"Tìm thấy {len(matched)} đơn vị ngành y dược trong metadata.csv:")
    print(matched[['Mã CK', 'Tên đơn vị', 'Sàn']].drop_duplicates().to_string())
else:
    print("Metadata not found")
