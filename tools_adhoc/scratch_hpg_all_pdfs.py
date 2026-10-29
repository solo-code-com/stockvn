# -*- coding: utf-8 -*-
import sys, io, os, glob, pypdf
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

for f in sorted(glob.glob('downloads_ssc/HPG_*.pdf')):
    sz = os.path.getsize(f)
    if sz > 10240:
        try:
            reader = pypdf.PdfReader(f)
            t_pages = sum(1 for p in reader.pages if len(p.extract_text() or '') > 50)
            print(f"{os.path.basename(f)}: size={sz/1024:.0f}KB, pages={len(reader.pages)}, text_pages={t_pages}")
        except Exception as e:
            print(f"{os.path.basename(f)}: error {e}")
