# -*- coding: utf-8 -*-
"""Patch report/bat-dong-san.html to activate company detail links, add Chi Tiết buttons, and update as-of dates."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BDS_FILE = ROOT / "report/bat-dong-san.html"

with open(BDS_FILE, "r", encoding="utf-8") as f:
    c = f.read()

# 1. Update dates
c = c.replace('content="2026-10-19"', 'content="2026-10-28"')
c = c.replace("19/10/2026", "28/10/2026")

# 2. stockTable header
old_th = '<th onclick="sortTable(9)">% 3 Năm</th>'
new_th = '<th onclick="sortTable(9)">% 3 Năm</th>\n                            <th style="text-align:right;">Thao Tác</th>'
if old_th in c and 'Thao Tác</th>' not in c:
    c = c.replace(old_th, new_th, 1)

# 3. renderTable in script
old_render = """                tr.innerHTML = `
                    <td style="color: var(--text-secondary); font-size: 0.8rem;">${item['Phân loại']}</td>
                    <td><span class="sym-badge">${item['Mã CK']}</span></td>
                    <td class="val-mono">${priceFormatted}</td>
                    <td class="val-mono" style="color: var(--text-muted);">${Number(item['Khối lượng phiên']).toLocaleString('vi-VN')}</td>
                    <td class="val-mono">${highFormatted}</td>
                    <td class="val-mono">${lowFormatted}</td>
                    <td><span class="${ddClass}">${dd.toFixed(2)}%</span></td>
                    <td class="val-mono" style="${m1Class}">${m1 > 0 ? '+' : ''}${m1.toFixed(2)}%</td>
                    <td class="val-mono" style="${y1Class}">${y1 > 0 ? '+' : ''}${y1.toFixed(2)}%</td>
                    <td class="val-mono" style="${y3Class}">${y3 > 0 ? '+' : ''}${y3.toFixed(2)}%</td>
                `;"""

new_render = """                const isIdx = item['Phân loại'] === 'CHỈ SỐ THỊ TRƯỜNG';
                const tickerLink = isIdx ? 'index.html' : `companies/${item['Mã CK']}.html`;
                const symHtml = isIdx 
                    ? `<span class="sym-badge">${item['Mã CK']}</span>` 
                    : `<a href="${tickerLink}" class="sym-badge hover:underline font-bold" style="color:var(--color-blue); text-decoration:none;">${item['Mã CK']}</a>`;
                const actionBtn = isIdx
                    ? `<a href="index.html" style="display:inline-block;padding:2px 8px;background:var(--bg-card);border:1px solid var(--border-dashed);color:var(--text-secondary);text-decoration:none;border-radius:4px;font-size:11px;font-weight:600;">Tổng Quan</a>`
                    : `<a href="companies/${item['Mã CK']}.html" style="display:inline-block;padding:2px 8px;background:var(--bg-card);border:1px solid var(--border-dashed);color:var(--color-blue);text-decoration:none;border-radius:4px;font-size:11px;font-weight:600;">Chi Tiết</a>`;

                tr.innerHTML = `
                    <td style="color: var(--text-secondary); font-size: 0.8rem;">${item['Phân loại']}</td>
                    <td>${symHtml}</td>
                    <td class="val-mono">${priceFormatted}</td>
                    <td class="val-mono" style="color: var(--text-muted);">${Number(item['Khối lượng phiên']).toLocaleString('vi-VN')}</td>
                    <td class="val-mono">${highFormatted}</td>
                    <td class="val-mono">${lowFormatted}</td>
                    <td><span class="${ddClass}">${dd.toFixed(2)}%</span></td>
                    <td class="val-mono" style="${m1Class}">${m1 > 0 ? '+' : ''}${m1.toFixed(2)}%</td>
                    <td class="val-mono" style="${y1Class}">${y1 > 0 ? '+' : ''}${y1.toFixed(2)}%</td>
                    <td class="val-mono" style="${y3Class}">${y3 > 0 ? '+' : ''}${y3.toFixed(2)}%</td>
                    <td class="val-mono text-right" style="text-align:right;">${actionBtn}</td>
                `;"""

if old_render in c:
    c = c.replace(old_render, new_render, 1)
    print("Replaced renderTable successfully!")
else:
    print("WARNING: old_render pattern not found!")

# 4. Top 5 Risk
old_risk_th = """                                <th>Mã CK</th>
                                <th>Lĩnh Vực</th>
                                <th>Drawdown 52W</th>
                                <th>Rủi Ro Trọng Yếu</th>"""
new_risk_th = """                                <th>Mã CK</th>
                                <th>Lĩnh Vực</th>
                                <th>Drawdown 52W</th>
                                <th>Rủi Ro Trọng Yếu</th>
                                <th style="text-align:right;">Thao Tác</th>"""
c = c.replace(old_risk_th, new_risk_th, 1)

risk_stocks = [
    ('NVL', 'Áp lực dòng tiền trả nợ TP, dự án kẹt pháp lý tính giá đất'),
    ('DIG', 'Chi phí tài chính cao, tiến độ dự án Long Tân chậm'),
    ('PDR', 'Pha loãng cổ phiếu trả nợ, thanh khoản bán lẻ sơ cấp chậm'),
    ('BCC', 'Lỗ gộp kéo dài, gánh nặng khấu hao & lãi vay dây chuyền'),
    ('DRH', 'Mất khả năng sinh lời, thanh khoản thị giá đóng băng')
]

for sym, desc in risk_stocks:
    old_row_start = f'<td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">{sym}</span></td>'
    new_row_start = f'<td><a href="companies/{sym}.html" style="text-decoration:none;"><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">{sym}</span></a></td>'
    c = c.replace(old_row_start, new_row_start)
    
    # Add Chi Tiet button to row
    old_td_end = f'<td>{desc}</td>\n                            </tr>'
    new_td_end = f'<td>{desc}</td>\n                                <td style="text-align:right;"><a href="companies/{sym}.html" style="display:inline-block;padding:2px 8px;background:var(--bg-card);border:1px solid var(--border-dashed);color:var(--color-rose);text-decoration:none;border-radius:4px;font-size:11px;font-weight:600;">Chi Tiết</a></td>\n                            </tr>'
    c = c.replace(old_td_end, new_td_end)

# 5. Top 5 Defensive
old_def_th = """                                <th>Mã CK</th>
                                <th>Lĩnh Vực</th>
                                <th>Hiệu Suất 3Y</th>
                                <th>Lợi Thế Cốt Lõi</th>"""
new_def_th = """                                <th>Mã CK</th>
                                <th>Lĩnh Vực</th>
                                <th>Hiệu Suất 3Y</th>
                                <th>Lợi Thế Cốt Lõi</th>
                                <th style="text-align:right;">Thao Tác</th>"""
c = c.replace(old_def_th, new_def_th, 1)

def_stocks = [
    ('IDC', 'Quỹ đất cho thuê lớn, tiền mặt dồi dào, cổ tức tiền 30-40%'),
    ('VCB', 'Chất lượng tài sản số 1, tỷ lệ bao phủ nợ xấu (LLR) > 200%'),
    ('VHM', 'Năng lực bán buôn (bulk sales) đối tác ngoại, dòng tiền mặt vượt trội'),
    ('ACG', 'Đầu ngành gỗ nội thất xuất khẩu, dòng tiền ổn định')
]

for sym, desc in def_stocks:
    old_def_cell = f'<td><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">{sym}</span></td>'
    new_def_cell = f'<td><a href="companies/{sym}.html" style="text-decoration:none;"><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">{sym}</span></a></td>'
    c = c.replace(old_def_cell, new_def_cell)
    
    old_td_end = f'<td>{desc}</td>\n                            </tr>'
    new_td_end = f'<td>{desc}</td>\n                                <td style="text-align:right;"><a href="companies/{sym}.html" style="display:inline-block;padding:2px 8px;background:var(--bg-card);border:1px solid var(--border-dashed);color:var(--color-emerald);text-decoration:none;border-radius:4px;font-size:11px;font-weight:600;">Chi Tiết</a></td>\n                            </tr>'
    c = c.replace(old_td_end, new_td_end)

# HPG in def table
old_hpg_desc = 'Dung Quất 2 bứt phá HRC, hưởng lợi tối đa từ đầu tư công. <a href="hpg-deepdive.html" style="color:var(--color-blue); font-weight:700; text-decoration:underline;">[Xem Deep-Dive]</a></td>\n                            </tr>'
new_hpg_desc = 'Dung Quất 2 bứt phá HRC, hưởng lợi tối đa từ đầu tư công. <a href="companies/HPG.html" style="color:var(--color-blue); font-weight:700; text-decoration:underline;">[Xem Chi Tiết]</a></td>\n                                <td style="text-align:right;"><a href="companies/HPG.html" style="display:inline-block;padding:2px 8px;background:var(--bg-card);border:1px solid var(--border-dashed);color:var(--color-emerald);text-decoration:none;border-radius:4px;font-size:11px;font-weight:600;">Chi Tiết</a></td>\n                            </tr>'
c = c.replace(old_hpg_desc, new_hpg_desc)

# Replace legacy deepdive links with companies/*.html
c = c.replace('href="hpg-deepdive.html"', 'href="companies/HPG.html"')
c = c.replace('href="idc-deepdive.html"', 'href="companies/IDC.html"')
c = c.replace('href="vhm-deepdive.html"', 'href="companies/VHM.html"')
c = c.replace('href="mbb-deepdive.html"', 'href="companies/MBB.html"')

# NVL in valuation table
old_nvl_val = '<td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">NVL</span></td>'
new_nvl_val = '<td><a href="companies/NVL.html" style="text-decoration:none;" title="Xem báo cáo chuyên sâu NVL"><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">NVL ↗</span></a></td>'
c = c.replace(old_nvl_val, new_nvl_val)

# Z score table symbols
for sym in ['BCC', 'DRH', 'DIG', 'PDR', 'NVL', 'IDC', 'HPG', 'VHM', 'MBB']:
    # Replace in Z'' table
    c = re.sub(
        r'<td><span class="sym-badge" style="([^"]*)">' + sym + r'</span></td>',
        f'<td><a href="companies/{sym}.html" style="text-decoration:none;"><span class="sym-badge" style="\\1">{sym}</span></a></td>',
        c
    )

# Red Flags table headers (Section 3C / 6)
old_rf_headers = '<th>NVL</th>\n                                <th>DIG</th>\n                                <th>PDR</th>\n                                <th>BCC</th>\n                                <th>HPG</th>\n                                <th>IDC</th>'
new_rf_headers = '<th><a href="companies/NVL.html" style="color:inherit;text-decoration:none;" class="hover:underline">NVL</a></th>\n                                <th><a href="companies/DIG.html" style="color:inherit;text-decoration:none;" class="hover:underline">DIG</a></th>\n                                <th><a href="companies/PDR.html" style="color:inherit;text-decoration:none;" class="hover:underline">PDR</a></th>\n                                <th><a href="companies/BCC.html" style="color:inherit;text-decoration:none;" class="hover:underline">BCC</a></th>\n                                <th><a href="companies/HPG.html" style="color:inherit;text-decoration:none;" class="hover:underline">HPG</a></th>\n                                <th><a href="companies/IDC.html" style="color:inherit;text-decoration:none;" class="hover:underline">IDC</a></th>'
c = c.replace(old_rf_headers, new_rf_headers)

# Appendix A symbols
for sym in ['HPG', 'IDC', 'VHM', 'NVL', 'MBB']:
    c = c.replace(f'<td><span class="sym-badge">{sym}</span></td>', f'<td><a href="companies/{sym}.html" style="text-decoration:none;"><span class="sym-badge">{sym}</span></a></td>')

with open(BDS_FILE, "w", encoding="utf-8") as f:
    f.write(c)

print(f"[OK] Successfully patched {BDS_FILE}!")
