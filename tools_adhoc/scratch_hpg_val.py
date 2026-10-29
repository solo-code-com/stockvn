# -*- coding: utf-8 -*-
import sys, io, numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Dữ liệu BCTC Hợp nhất 6M 2026 của HPG (Đơn vị: Tỷ VNĐ)
# Bảng CĐKT tại 30/06/2026:
TSNH_cuoiky = 119969.0
TSDH_cuoiky = 158960.8
TongTS_cuoiky = 278929.8

TSNH_dauky = 103549.1
TSDH_dauky = 154350.1
TongTS_dauky = 257899.2
TongTS_binhquan = (TongTS_cuoiky + TongTS_dauky) / 2

Tien_cuoiky = 9782.1 + 27473.9 # 37,256 tỷ (Tiền + Tiền gửi ngắn hạn)
PhaiThu_cuoiky = 18040.2
TonKho_cuoiky = 55607.9
TS_dodang_cuoiky = 14620.8 # trong đó XDCB dở dang DQ2: 13,986.8 tỷ

NoNganHan_cuoiky = 105037.1
NoDaiHan_cuoiky = 32376.7
TongNo_cuoiky = 137413.8

VayNganHan_cuoiky = 71433.4
VayDaiHan_cuoiky = 27479.2
TongVayChiuLai = VayNganHan_cuoiky + VayDaiHan_cuoiky # 98,912.6 tỷ

VonCSH_cuoiky = 141516.0
VonGop_cuoiky = 76754.7 # 7,675.5 triệu cổ phiếu
LNST_chuaPP_cuoiky = 54838.3

# Kết quả kinh doanh 6M 2026:
DoanhThuThuan_6M = 108059.7
GiaVon_6M = 89206.9
LoiNhuanGop_6M = 18852.9
DoanhThuTC_6M = 6555.0 # gồm 4,929 tỷ thoái vốn
ChiPhiTC_6M = 3794.6 # lãi vay 2,853.0 tỷ
ChiPhiBanHang_6M = 3062.6
ChiPhiQLDN_6M = 693.7
LN_KinhDoanh_6M = 17859.0
LNTT_6M = 17946.9
LNST_6M = 15480.4
LNST_CDo_Me_6M = 15365.0

# Lưu chuyển tiền tệ 6M 2026:
OCF_6M = 12641.7
CAPEX_6M = 12523.6
FCF_6M = OCF_6M - CAPEX_6M # 118.1 tỷ
ICF_6M = -14443.2 # Lưu chuyển từ đầu tư

# 1. Chuẩn hóa Lợi nhuận (Two-way Core NI)
Lai_thoai_von = 4929.0
Thue_thoai_von = Lai_thoai_von * 0.20 # hoặc 0 nếu chuyển nhượng nội bộ
Lai_thoai_von_sau_thue = Lai_thoai_von - Thue_thoai_von # 3,943.2 tỷ
Normalized_Core_NI_6M = LNST_CDo_Me_6M - Lai_thoai_von_sau_thue # 11,421.8 tỷ

# Dự phóng cả năm 2026:
# 6 tháng cuối năm không có thoái vốn lớn, nhưng DQ2 đóng góp mạnh hơn (sản lượng Q3, Q4 tăng), ước tính Core NI 6T cuối năm ~ 12,500 tỷ
Normalized_Core_NI_2026F = Normalized_Core_NI_6M + 12500.0 # ~ 23,922 tỷ VNĐ
Reported_NI_2026F = LNST_CDo_Me_6M + 12500.0 # ~ 27,865 tỷ VNĐ

# 2. Forensic Metrics
# Sloan Accrual Ratio = (NI - (OCF + ICF)) / Avg Assets
sloan_accrual = (LNST_6M - (OCF_6M + ICF_6M)) / TongTS_binhquan
print(f"Sloan Accrual Ratio (6M): {sloan_accrual * 100:.2f}% (Ngưỡng an toàn < +10%)")

# Altman Z''-Score cho thị trường mới nổi:
# Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4
# X1 = Vốn lưu động ròng / Tổng tài sản = (TSNH - Nợ ngắn hạn) / Tổng tài sản
X1 = (TSNH_cuoiky - NoNganHan_cuoiky) / TongTS_cuoiky
# X2 = LNST chưa phân phối / Tổng tài sản
X2 = LNST_chuaPP_cuoiky / TongTS_cuoiky
# X3 = EBIT / Tổng tài sản (hóa năm = EBIT 6M * 2)
EBIT_6M = LNTT_6M + 2853.0 # LNTT + Chi phí lãi vay = 20,799.9 tỷ
X3 = (EBIT_6M * 2) / TongTS_cuoiky
# X4 = Vốn chủ sở hữu / Tổng nợ phải trả
X4 = VonCSH_cuoiky / TongNo_cuoiky

altman_z = 6.56 * X1 + 3.26 * X2 + 6.72 * X3 + 1.05 * X4
print(f"Altman Z''-Score: {altman_z:.2f} (Vùng an toàn > 2.6, Rủi ro phá sản nếu < 1.1)")

# BVPS và P/B
so_cp = 7675.465855 # triệu cổ phiếu
BVPS = (VonCSH_cuoiky * 1e9) / (so_cp * 1e6)
ThiGia = 20900.0
PB_current = ThiGia / BVPS
print(f"BVPS: {BVPS:,.0f} VNĐ | Thị giá: {ThiGia:,.0f} VNĐ | P/B hiện tại: {PB_current:.2f}x")

# EPS Core 2026F và P/E
EPS_Core_2026F = (Normalized_Core_NI_2026F * 1e9) / (so_cp * 1e6)
PE_Core = ThiGia / EPS_Core_2026F
EPS_Reported_2026F = (Reported_NI_2026F * 1e9) / (so_cp * 1e6)
PE_Reported = ThiGia / EPS_Reported_2026F
print(f"EPS Core 2026F: {EPS_Core_2026F:,.0f} VNĐ | P/E Core: {PE_Core:.2f}x")
print(f"EPS Reported 2026F: {EPS_Reported_2026F:,.0f} VNĐ | P/E Reported: {PE_Reported:.2f}x")

# Định giá Mid-cycle DCF & Justified Multiples
# WACC parameters
Rf = 0.030 # 3.0% (TPCP VN 10 năm)
ERP_CRP = 0.090 # 9.0%
beta = 0.85 # Beta chuẩn hóa chu kỳ dài hạn (beta thực nghiệm 1Y là 0.69)
Ke = Rf + beta * ERP_CRP # 3.0% + 0.85 * 9% = 10.65%
Kd_after_tax = 0.065 * (1 - 0.20) # 5.2%
target_D_E = 0.40 # Cấu trúc vốn mục tiêu nợ ròng / equity
w_e = 1 / (1 + target_D_E) # 71.4%
w_d = target_D_E / (1 + target_D_E) # 28.6%
WACC = w_e * Ke + w_d * Kd_after_tax # 0.714 * 10.65% + 0.286 * 5.2% = 9.09%
g = 0.035 # 3.5% tăng trưởng dài hạn bền vững

print(f"Ke: {Ke*100:.2f}% | WACC: {WACC*100:.2f}%")

# Định giá P/B mục tiêu theo ROE bền vững (Justified P/B):
# Sustainable ROE mid-cycle = 18.5%
ROE_sustainable = 0.185
Justified_PB = (ROE_sustainable - g) / (Ke - g)
Target_Price_PB = BVPS * Justified_PB
print(f"Justified P/B (ROE=18.5%, g=3.5%, Ke=10.65%): {Justified_PB:.2f}x -> Target Price P/B: {Target_Price_PB:,.0f} VNĐ")

# Mid-cycle Target P/E = 9.5x - 10.5x
Target_Price_PE = EPS_Core_2026F * 10.0
print(f"Target Price Mid-cycle P/E (10.0x): {Target_Price_PE:,.0f} VNĐ")

# Giá trị hợp lý Base (Tổng hợp 50% P/B + 50% DCF/PE):
Fair_Value_Base = (Target_Price_PB + Target_Price_PE) / 2
print(f"Fair Value Base Case: {Fair_Value_Base:,.0f} VNĐ")

# Lợi suất ròng kỳ vọng (Net Expected Return sau thuế phí):
# Net Return = (Target * (1 - 0.0025) + DPS * (1 - 0.05)) / (Current * (1 + 0.0015)) - 1
DPS = 1000.0 # Cổ tức tiền mặt dự kiến 1,000 đ/cp (10% mệnh giá)
net_return = (Fair_Value_Base * (1 - 0.0025) + DPS * (1 - 0.05)) / (ThiGia * (1 + 0.0015)) - 1
mos = (Fair_Value_Base - ThiGia) / Fair_Value_Base
print(f"Biên an toàn (MoS): {mos*100:.2f}% | Lợi suất ròng kỳ vọng: {net_return*100:.2f}%")
