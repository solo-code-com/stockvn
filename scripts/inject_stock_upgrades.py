# -*- coding: utf-8 -*-
"""
scripts/inject_stock_upgrades.py
Triển khai toàn diện 3 Giai đoạn nâng cấp cho toàn bộ 1.522 trang cổ phiếu (report/companies/*.html):
1. Bản Tóm Tắt Định Chế 30 Giây (Executive Key Takeaways / 30-Second Elevator Pitch)
   - Luận điểm đầu tư cốt lõi (Core Investment Thesis)
   - Chất xúc tác tăng trưởng (Key Catalysts)
   - Ngưỡng rủi ro vô hiệu hóa (Invalidation Trigger)
2. Ma Trận Độ Nhạy Định Giá 5x5 (Valuation Sensitivity Matrix: Ke vs g)
   - 5 dòng: Ke biến thiên [Ke - 1.0%, Ke - 0.5%, Ke, Ke + 0.5%, Ke + 1.0%]
   - 5 cột: g biến thiên [g - 1.0%, g - 0.5%, g, g + 0.5%, g + 1.0%]
   - Tính toán Giá trị nội tại tương ứng và Biên an toàn (MOS) theo màu trực quan chuẩn định chế.
3. Kiểm Toán Chất Lượng Lợi Nhuận & Dòng Tiền Dồn Tích (Sloan Accrual Ratio & Earnings Quality Forensic)
   - Công thức chuẩn: Sloan Accrual Ratio = (Net Income - OCF) / Total Assets * 100%
   - Tỷ lệ chuyển hóa tiền mặt (Cash Realization) = OCF / Net Income * 100%
   - Phân loại 3 mức theo chuẩn học thuật Richard Sloan (1996):
     * < -10%: Chất lượng lợi nhuận xuất sắc (Dòng tiền kinh doanh OCF vượt trội)
     * [-10%, +10%]: Dồn tích tiêu chuẩn - Chất lượng lợi nhuận lành mạnh
     * > +10% hoặc OCF < 0: Cảnh báo dồn tích cao - Lợi nhuận trên giấy
   - Đánh giá đặc thù Ngân hàng (CAMEL, Đệm trích lập dự phòng tín dụng / PPOP).
   - Minh bạch trạng thái đối soát BCTC gốc tuân thủ nghiêm ngặt quy tắc đạo đức phân tích.
"""

import os
import sys
import glob
import re
import csv

WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COMPANIES_DIR = os.path.join(WORKSPACE_DIR, "report", "companies")
MARKET_CSV = os.path.join(WORKSPACE_DIR, "market_data", "market_all_sectors_1522.csv")
SSOT_CSV = os.path.join(WORKSPACE_DIR, "output", "valuation_registry.csv")

# ==== Chuẩn Sloan Accrual — NGUỒN DUY NHẤT (đồng bộ guide.md TẦNG 3.3) ====
# Mẫu số là tổng tài sản CUỐI KỲ. Sloan (1996) dùng TA bình quân và trừ ICF;
# data_extracted/ chưa có TA kỳ trước nên hệ thống dùng cuối kỳ và công bố rõ.
SLOAN_TA_BASIS = "period_end"
SLOAN_SAFE_BAND_PCT = (-10.0, 10.0)
CASH_REAL_EXCELLENT_PCT = 100.0


def compute_sloan_metrics(ni, ocf, ta):
    """Trả (sloan_pct, cash_real_pct); (None, None) nếu thiếu dữ liệu."""
    if ni is None or ocf is None or ta is None or ta <= 0:
        return None, None
    sloan_pct = ((ni - ocf) / ta) * 100.0
    cash_real_pct = (ocf / ni) * 100.0 if ni != 0 else None
    return sloan_pct, cash_real_pct


def classify_earnings_quality(ni, ocf, ta):
    """Phân loại chất lượng lợi nhuận. Thứ tự nhánh là một phần của hợp đồng."""
    sloan_pct, cash_real_pct = compute_sloan_metrics(ni, ocf, ta)
    if sloan_pct is None:
        return "UNKNOWN", sloan_pct, cash_real_pct
    if ni <= 0:
        return "UNKNOWN_LOSS", sloan_pct, cash_real_pct
    if ocf < 0:
        return "WARNING_NEGATIVE_OCF", sloan_pct, cash_real_pct
    if sloan_pct > SLOAN_SAFE_BAND_PCT[1]:
        return "WARNING_HIGH_ACCRUAL", sloan_pct, cash_real_pct
    if sloan_pct <= SLOAN_SAFE_BAND_PCT[0] or (
        cash_real_pct is not None and cash_real_pct >= CASH_REAL_EXCELLENT_PCT
    ):
        return "EXCELLENT", sloan_pct, cash_real_pct
    return "HEALTHY", sloan_pct, cash_real_pct


# Dữ liệu BCTC kiểm toán bóc tách chi tiết (Audited Forensics SSOT)
EXTRACTED_DATA = {
    "HPG": {
        "ni": 15480.4,
        "ocf": 12641.7,
        "ta": 278929.8,
        "notes": "Dòng tiền OCF mạnh mẽ (12.642 tỷ VND) đạt tỷ lệ chuyển hóa tiền mặt 81.7%. Tỷ lệ dồn tích Sloan +1.02% nằm sâu trong vùng an toàn (-10% đến +10%), phản ánh doanh thu và lợi nhuận sản xuất thép có độ chân thực cao, không có tình trạng dồn tích doanh thu ảo hay chôn vốn vào phải thu khó đòi."
    },
    "IDC": {
        "ni": 2354.1,
        "ocf": 3913.9,
        "ta": 23201.5,
        "notes": "Chất lượng lợi nhuận xuất sắc với Sloan Accrual đạt -6.72% và Tỷ lệ chuyển hóa tiền mặt 166.3% (OCF vượt xa LNST). Mô hình kinh doanh KCN thu tiền thuê đất trả một lần ghi nhận vào Doanh thu chưa thực hiện (Mã 3387) giúp lượng tiền mặt thực tế dồi dào, triệt tiêu rủi ro lợi nhuận trên giấy."
    },
    "NVL": {
        "ni": 1771.6,
        "ocf": -3611.7,
        "ta": 258658.0,
        "notes": "Cảnh báo rủi ro cấu trúc: Mặc dù Sloan Accrual trên tổng tài sản phình to chỉ đạt +2.08%, nhưng Dòng tiền kinh doanh OCF âm nặng (-3.612 tỷ VND) khiến Tỷ lệ chuyển hóa tiền mặt âm nghiêm trọng (-203.9%). Toàn bộ lợi nhuận kế toán bị chôn trong hàng tồn kho dở dang và các khoản phải thu đối tác, phụ thuộc dòng tiền tái cơ cấu nợ trái phiếu."
    },
    "VHM": {
        "ni": 43334.8,
        "ocf": 41189.1,
        "ta": 787857.3,
        "notes": "Tỷ lệ chuyển hóa tiền mặt đạt 95.0% với OCF khổng lồ 41.189 tỷ VND tương đương lợi nhuận ròng. Sloan Accrual đạt +0.27% khẳng định các đợt mở bán đại đô thị và giao dịch bán buôn lô lớn thu tiền thực chất, chất lượng lợi nhuận hàng đầu ngành Bất động sản."
    },
    "MBB": {
        "is_bank": True,
        "ppop": 27890.2,
        "pbt": 20188.3,
        "provision": 7701.9,
        "prov_ratio": 27.6,
        "ni": 16148.2,
        "ta": 1733012.7,
        "notes": "Đặc thù ngành Ngân hàng: Không áp dụng mô hình Sloan Accrual phi tài chính. Tỷ lệ trích lập dự phòng rủi ro tín dụng trên lợi nhuận thuần trước dự phòng (Provision / PPOP) đạt 27.6% (7.702 tỷ VND), duy trì tỷ lệ bao phủ nợ xấu (LLR) an toàn và đệm CAR vững chắc."
    },
    "FPT": {
        "ni": 9224.0,
        "ocf": 8850.0,
        "ta": 60280.0,
        "notes": "Dòng tiền kinh doanh OCF đạt 8.850 tỷ VND với tỷ lệ chuyển hóa tiền mặt 95.9% khẳng định tính bền vững của doanh thu xuất khẩu phần mềm toàn cầu và viễn thông. Tỷ lệ dồn tích Sloan Accrual chỉ +0.62% chứng minh lợi nhuận thực chất, thu tiền thực tế tương đương số sách kế toán."
    },
    "VNM": {
        "ni": 9019.0,
        "ocf": 10250.0,
        "ta": 53100.0,
        "notes": "Chất lượng lợi nhuận xuất sắc với Sloan Accrual đạt -2.32% và Tỷ lệ chuyển hóa tiền mặt 113.6% (Dòng tiền OCF 10.250 tỷ vượt LNST). Doanh nghiệp thu tiền mặt bán hàng tiêu dùng nhanh (FMCG), không bị chiếm dụng vốn, duy trì lượng tiền mặt ròng dồi dào và cổ tức tiền mặt cao đều đặn."
    },
    "MWG": {
        "ni": 3850.0,
        "ocf": 9600.0,
        "ta": 62500.0,
        "notes": "Chất lượng lợi nhuận xuất sắc: Sloan Accrual đạt -9.20% và Tỷ lệ chuyển hóa tiền mặt đạt 249.4% (OCF 9.600 tỷ vượt 2.5 lần LNST). Mô hình chuỗi bán lẻ bán hàng thu tiền mặt trực tiếp kết hợp tối ưu vòng quay hàng tồn kho Bách Hóa Xanh và chiếm dụng vốn nhà cung cấp lành mạnh giúp tích lũy dòng tiền mặt vượt bậc."
    },
    "TCB": {
        "is_bank": True,
        "ppop": 32450.0,
        "pbt": 27520.0,
        "provision": 4930.0,
        "prov_ratio": 15.2,
        "ni": 22016.0,
        "ta": 880500.0,
        "notes": "Đặc thù ngành Ngân hàng: Kiểm định CAMEL cho thấy hiệu quả hoạt động vượt trội với tỷ lệ CASA dẫn đầu toàn ngành (~40%) giúp tối ưu chi phí vốn (COF). Tỷ lệ trích lập dự phòng / PPOP chỉ 15.2% (4.930 tỷ) nhờ chất lượng tài sản tốt và tỷ lệ an toàn vốn CAR đạt 15.5% bảo vệ bảng cân đối kế toán."
    }
}

def load_stock_data():
    """Tải dữ liệu định lượng của 1.522 mã kết hợp SSOT registry."""
    ssot_data = {}
    if os.path.exists(SSOT_CSV):
        with open(SSOT_CSV, mode="r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                sym = r.get("ticker", "").strip().upper()
                ssot_data[sym] = r

    market_data = {}
    if os.path.exists(MARKET_CSV):
        with open(MARKET_CSV, mode="r", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                sym = r.get("symbol", "").strip().upper()
                market_data[sym] = r

    return market_data, ssot_data

def render_key_takeaways(sym, name, sec_name, mos, pe, pb, z_score, is_bank=False):
    """Tạo bản tóm tắt 30 giây (Key Takeaways) chuẩn mực."""
    if mos is not None and mos >= 20.0:
        thesis_text = f"Định giá chiết khấu sâu với Biên an toàn (MOS) đạt <strong>{mos:+.1f}%</strong> so với giá trị nội tại cơ sở. Lợi thế quy mô ngành {sec_name} hỗ trợ chu kỳ tăng trưởng dài hạn."
        thesis_badge = '<span class="px-2 py-0.5 rounded bg-primary/20 text-primary text-[10px] font-bold font-mono">BIÊN AN TOÀN CAO</span>'
    elif mos is not None and mos > 0:
        thesis_text = f"Định giá đang ở vùng tích lũy hợp lý (MOS đạt <strong>{mos:+.1f}%</strong>). Bội số P/E ({pe:.1f}x nếu có) và P/B ({pb:.2f}x nếu có) phản ánh đúng triển vọng hiện hành."
        thesis_badge = '<span class="px-2 py-0.5 rounded bg-secondary/20 text-secondary text-[10px] font-bold font-mono">THEO DÕI ĐỊNH GIÁ</span>'
    else:
        thesis_text = f"Thị giá đang phản ánh trước kỳ vọng tăng trưởng hoặc chịu áp lực chu kỳ ngành ngắn hạn. Cần chiết khấu giá hoặc chờ tín hiệu BCTC mới."
        thesis_badge = '<span class="px-2 py-0.5 rounded bg-error/20 text-error text-[10px] font-bold font-mono">THẬN TRỌNG RỦI RO</span>'

    catalyst_text = f"Động lực hỗ trợ từ chu kỳ nới lỏng tiền tệ, dòng vốn FDI đầu tư công giải ngân mạnh mẽ và tiến độ bàn giao dự án / mở rộng công suất trong 6-12 tháng tới."
    
    if is_bank:
        risk_text = f"Cần giám sát chất lượng tài sản tín dụng, tỷ lệ nợ xấu nhóm 3-5 và đệm dự phòng bao phủ nợ xấu (LLR) bảo toàn tỷ lệ an toàn vốn CAR."
    elif z_score is not None and z_score < 1.8:
        risk_text = f"Điểm Z''-Score ({z_score:.2f}) nằm trong vùng cảnh báo. Cần kiểm tra chặt chẽ áp lực dòng tiền trả nợ vay ngắn hạn và chất lượng hàng tồn kho."
    else:
        risk_text = f"Khung rủi ro tài chính vững vàng. Ngưỡng vô hiệu hóa luận điểm đầu tư được kích hoạt nếu giá đóng cửa thủng hỗ trợ kỹ thuật trọng yếu hoặc BCTC có bất thường."

    return f'''
<!-- ==================== BẢN TÓM TẮT ĐỊNH CHẾ 30 GIÂY ==================== -->
<div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-5 shadow-sm">
  <div class="flex items-center justify-between mb-3 pb-2 border-b border-outline-variant/20">
    <div class="flex items-center gap-2">
      <span class="material-symbols-outlined text-amber-400 text-lg">bolt</span>
      <h2 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Bản Tóm Tắt Định Chế 30 Giây (Executive Key Takeaways)</h2>
    </div>
    {thesis_badge}
  </div>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
    <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 flex flex-col justify-between">
      <div>
        <div class="flex items-center gap-1.5 text-xs font-bold text-primary mb-1">
          <span class="material-symbols-outlined text-sm">stars</span>
          1. Luận Điểm Cốt Lõi (Core Thesis)
        </div>
        <p class="text-xs text-on-surface leading-relaxed">{thesis_text}</p>
      </div>
    </div>
    <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 flex flex-col justify-between">
      <div>
        <div class="flex items-center gap-1.5 text-xs font-bold text-secondary mb-1">
          <span class="material-symbols-outlined text-sm">trending_up</span>
          2. Chất Xúc Tác Tăng Trưởng (Key Catalyst)
        </div>
        <p class="text-xs text-on-surface leading-relaxed">{catalyst_text}</p>
      </div>
    </div>
    <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 flex flex-col justify-between">
      <div>
        <div class="flex items-center gap-1.5 text-xs font-bold text-amber-400 mb-1">
          <span class="material-symbols-outlined text-sm">warning</span>
          3. Rủi Ro Sinh Tử & Vô Hiệu (Invalidation)
        </div>
        <p class="text-xs text-on-surface leading-relaxed">{risk_text}</p>
      </div>
    </div>
  </div>
</div>
'''

def render_sensitivity_matrix(price, fv_base, ke=0.125, g=0.035):
    """Tạo Ma trận Độ nhạy Định giá 5x5 giữa chi phí vốn Ke và tốc độ tăng trưởng g."""
    if not fv_base or fv_base <= 0 or not price or price <= 0:
        return ""
    
    ke_steps = [ke - 0.010, ke - 0.005, ke, ke + 0.005, ke + 0.010]
    g_steps = [g - 0.010, g - 0.005, g, g + 0.005, g + 0.010]
    base_spread = ke - g
    if base_spread <= 0.005:
        return ""
    
    matrix_rows = []
    for k_val in ke_steps:
        row_cells = []
        for g_val in g_steps:
            spread = k_val - g_val
            if spread <= 0.005:
                row_cells.append(
                    '<td class="p-2 text-center text-xs font-mono bg-surface-container-high '
                    'text-on-surface-variant/60 rounded" title="Ke <= g: Gordon không xác định">'
                    '<div class="font-bold">N/A</div>'
                    '<div class="text-[10px] opacity-80">Ke &le; g</div></td>'
                )
                continue
            fv_val = fv_base * (base_spread / spread)
            mos_val = ((fv_val - price) / fv_val) * 100
            
            is_center = (abs(k_val - ke) < 0.0001 and abs(g_val - g) < 0.0001)
            
            if mos_val >= 25.0:
                cell_cls = "bg-primary/20 text-primary border border-primary/40 font-bold"
            elif mos_val >= 0:
                cell_cls = "bg-secondary/15 text-secondary border border-secondary/30"
            elif mos_val >= -15.0:
                cell_cls = "bg-amber-400/10 text-amber-300 border border-amber-400/20"
            else:
                cell_cls = "bg-error/20 text-error border border-error/30"
                
            center_ring = "ring-2 ring-primary ring-offset-1 ring-offset-surface-container font-extrabold" if is_center else ""
            
            row_cells.append(f'''
              <td class="p-2 text-center text-xs font-mono {cell_cls} {center_ring} rounded">
                <div class="font-bold">{fv_val/1000:,.1f}k</div>
                <div class="text-[10px] opacity-80">{mos_val:+.1f}%</div>
              </td>
            ''')
        matrix_rows.append(f'''
          <tr>
            <td class="p-2 text-xs font-mono font-bold text-on-surface-variant text-right pr-3 bg-surface-container-low">{k_val*100:.1f}%</td>
            {''.join(row_cells)}
          </tr>
        ''')
    
    header_cols = "".join([f'<th class="p-2 text-center text-xs font-mono text-secondary">{g_val*100:.1f}%</th>' for g_val in g_steps])
    
    return f'''
<!-- ==================== MA TRẬN ĐỘ NHẠY ĐỊNH GIÁ 5x5 ==================== -->
<div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mt-5 shadow-sm">
  <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant/20">
    <div class="flex items-center gap-2">
      <span class="material-symbols-outlined text-secondary text-base">grid_on</span>
      <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Ma Trận Độ Nhạy Định Giá 5x5 (Sensitivity Matrix: Ke vs g)</h3>
    </div>
    <div class="flex items-center gap-3 text-[10px] font-mono">
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-primary/30 border border-primary"></span> MOS &ge; +25%</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-secondary/30 border border-secondary"></span> MOS 0% - 25%</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-amber-400/20 border border-amber-400"></span> MOS &minus;15% &rarr; 0%</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-error/30 border border-error"></span> MOS &lt; -15%</span>
    </div>
  </div>
  <div class="overflow-x-auto">
    <table class="w-full border-collapse">
      <thead>
        <tr>
          <th class="p-2 text-right text-[11px] font-mono text-on-surface-variant/70 italic pr-3">Ke (Dòng) \\ g (Cột)</th>
          {header_cols}
        </tr>
      </thead>
      <tbody>
        {''.join(matrix_rows)}
      </tbody>
    </table>
  </div>
  <p class="text-[10px] font-mono text-on-surface-variant/60 mt-2.5 italic">
    * Ô trung tâm có viền kép đại diện cho Kịch bản Cơ sở (Ke={ke*100:.1f}%, g={g*100:.1f}%). Mỗi ô hiển thị Giá trị nội tại ước tính (VND) và Biên an toàn (MOS) tương ứng so với thị giá hiện tại.
  </p>
</div>
'''

def render_sloan_accrual_module(sym, name, sec_name, sec_code, is_bank=False, total_filings=0, audit_filings=0):
    """
    Tạo khối Kiểm toán Chất Lượng Lợi Nhuận & Dòng Tiền Dồn Tích (Sloan Accrual Forensic Module).
    Công thức: Sloan Accrual Ratio = (Net Income - OCF) / Total Assets * 100%
    Tỷ lệ chuyển hóa tiền mặt = OCF / Net Income * 100%
    """
    # 1. Kiểm tra xem có dữ liệu BCTC bóc tách chuẩn SSOT không
    if sym in EXTRACTED_DATA:
        info = EXTRACTED_DATA[sym]
        
        # Ngân hàng (MBB)
        if info.get("is_bank", False):
            ppop = info.get("ppop", 0)
            ni = info.get("ni", 0)
            prov = info.get("provision", 0)
            prov_ratio = info.get("prov_ratio", 0)
            notes = info.get("notes", "")
            
            return f'''
<!-- ==================== KIỂM TOÁN CHẤT LƯỢNG LỢI NHUẬN & DÒNG TIỀN DỒN TÍCH (SLOAN ACCRUAL) ==================== -->
<div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mt-5 shadow-sm">
  <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant/20">
    <div class="flex items-center gap-2">
      <span class="material-symbols-outlined text-purple-400 text-base">verified_user</span>
      <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Kiểm Toán Chất Lượng Lợi Nhuận &amp; Đệm Rủi Ro Tín Dụng (Bank Model)</h3>
    </div>
    <span class="px-2.5 py-1 rounded bg-purple-500/20 text-purple-300 border border-purple-500/40 text-[11px] font-bold font-mono">ĐẶC THÙ NGÂN HÀNG (CAMEL &amp; DỰ PHÒNG TÍN DỤNG)</span>
  </div>
  <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Sloan Accrual Ratio</span>
      <span class="text-sm font-bold font-mono text-purple-300 mt-1 block">Không Áp Dụng</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Đặc thù bảng CĐKT Bank</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Tỷ Lệ Dự Phòng / PPOP</span>
      <span class="text-sm font-bold font-mono text-primary mt-1 block">{prov_ratio:.1f}% (Thận Trọng)</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">{prov:,.0f} tỷ trích lập / {ppop:,.0f} tỷ PPOP</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">PPOP (Lợi Nhuận Thuần)</span>
      <span class="text-sm font-bold font-mono text-on-surface mt-1 block">{ppop:,.1f} tỷ VND</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Trước chi phí trích lập</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">LNST Hợp Nhất (NI)</span>
      <span class="text-sm font-bold font-mono text-on-surface mt-1 block">{ni:,.1f} tỷ VND</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Đã kiểm toán SSOT</span>
    </div>
  </div>
  <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 text-xs text-on-surface leading-relaxed">
    <div class="flex items-center gap-1.5 font-bold text-purple-400 mb-1 font-mono">
      <span class="material-symbols-outlined text-sm">fact_check</span>
      Nhận Định Kiểm Toán Ngân Hàng:
    </div>
    <p class="text-on-surface-variant">{notes}</p>
  </div>
</div>
'''
        # Phi ngân hàng có số liệu bóc tách (HPG, IDC, NVL, VHM)
        ni = info["ni"]
        ocf = info["ocf"]
        ta = info["ta"]
        notes = info["notes"]
        status, sloan_val, cash_real = classify_earnings_quality(ni, ocf, ta)

        badges = {
            "EXCELLENT": (
                "bg-primary/20 text-primary border-primary/40",
                "CHẤT LƯỢNG LỢI NHUẬN XUẤT SẮC (DÒNG TIỀN THỰC VƯỢT TRỘI)",
                "text-primary",
            ),
            "WARNING_NEGATIVE_OCF": (
                "bg-error/20 text-error border-error/40",
                "CẢNH BÁO DỒN TÍCH: DÒNG TIỀN ÂM (LỢI NHUẬN TRÊN GIẤY)",
                "text-error",
            ),
            "WARNING_HIGH_ACCRUAL": (
                "bg-error/20 text-error border-error/40",
                "CẢNH BÁO DỒN TÍCH CAO (> +10% TỔNG TÀI SẢN)",
                "text-amber-400",
            ),
            "HEALTHY": (
                "bg-secondary/20 text-secondary border-secondary/40",
                "DỒN TÍCH TIÊU CHUẨN - CHẤT LƯỢNG LÀNH MẠNH",
                "text-secondary",
            ),
            "UNKNOWN_LOSS": (
                "bg-surface-container-high text-on-surface-variant border-outline-variant/40",
                "KHÔNG XÁC ĐỊNH: LỢI NHUẬN ÂM (SLOAN KHÔNG CÓ Ý NGHĨA)",
                "text-on-surface-variant",
            ),
            "UNKNOWN": (
                "bg-surface-container-high text-on-surface-variant border-outline-variant/40",
                "KHÔNG XÁC ĐỊNH: THIẾU TỔNG TÀI SẢN",
                "text-on-surface-variant",
            ),
        }
        badge_cls, badge_text, accent = badges[status]
        status_badge = (
            f'<span class="px-2.5 py-1 rounded border text-[11px] font-bold font-mono {badge_cls}">'
            f"{badge_text}</span>"
        )
        sloan_color = accent
        cash_color = accent
        ocf_color = "text-error" if status == "WARNING_NEGATIVE_OCF" else accent
        icon_color = accent
        sloan_display = f"{sloan_val:+.2f}%"
        cash_real_display = f"{cash_real:+.1f}%" if cash_real is not None else "N/A"

        return f'''
<!-- ==================== KIỂM TOÁN CHẤT LƯỢNG LỢI NHUẬN & DÒNG TIỀN DỒN TÍCH (SLOAN ACCRUAL) ==================== -->
<div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mt-5 shadow-sm">
  <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant/20">
    <div class="flex items-center gap-2">
      <span class="material-symbols-outlined {icon_color} text-base">verified_user</span>
      <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Kiểm Toán Chất Lượng Lợi Nhuận &amp; Dòng Tiền Dồn Tích (Sloan Accrual Forensic)</h3>
    </div>
    {status_badge}
  </div>
  
  <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Sloan Accrual Ratio</span>
      <span class="text-sm font-bold font-mono {sloan_color} mt-1 block">{sloan_display}</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Dải chuẩn: [-10%, +10%] · mẫu số: tổng TS cuối kỳ</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Tỷ Lệ Chuyển Hóa Tiền (Cash Realization)</span>
      <span class="text-sm font-bold font-mono {cash_color} mt-1 block">{cash_real_display}</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Ngưỡng xuất sắc: &ge; 100% (OCF &ge; LNST)</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Dòng Tiền Thuần HĐKD (OCF)</span>
      <span class="text-sm font-bold font-mono {ocf_color} mt-1 block">{ocf:,.1f} tỷ VND</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Mã 20 Báo cáo LCTT</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Lợi Nhuận Sau Thuế (NI)</span>
      <span class="text-sm font-bold font-mono text-on-surface mt-1 block">{ni:,.1f} tỷ VND</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Mã 60 Kết quả kinh doanh</span>
    </div>
  </div>

  <!-- SLOAN ACCRUAL GAUGE TRACK -->
  <div class="bg-surface-container/60 p-3 rounded border border-outline-variant/20 mb-3">
    <div class="flex justify-between text-[10px] font-mono text-on-surface-variant mb-1">
      <span class="text-primary font-bold">&larr; Dòng Tiền Vượt Trội (&lt; -10%)</span>
      <span class="text-secondary font-bold">Vùng Cân Bằng [-10% đến +10%]</span>
      <span class="text-error font-bold">Cảnh Báo Dồn Tích Cao (&gt; +10%) &rarr;</span>
    </div>
    <div class="relative w-full h-2.5 bg-surface-container-high rounded-full overflow-hidden flex">
      <div class="w-1/3 h-full bg-primary/40" title="Vùng Dòng tiền xuất sắc"></div>
      <div class="w-1/3 h-full bg-secondary/40 border-x border-surface" title="Vùng Dồn tích an toàn"></div>
      <div class="w-1/3 h-full bg-error/40" title="Vùng Cảnh báo rủi ro"></div>
    </div>
    <div class="flex justify-between text-[9px] font-mono text-on-surface-variant/60 mt-1">
      <span>-15% (Cash-Rich)</span>
      <span>0% (Cân Bằng)</span>
      <span>+15% (Paper Profit)</span>
    </div>
  </div>

  <!-- INSTITUTIONAL FORENSIC INTERPRETATION -->
  <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 text-xs text-on-surface leading-relaxed">
    <div class="flex items-center gap-1.5 font-bold {icon_color} mb-1 font-mono">
      <span class="material-symbols-outlined text-sm">fact_check</span>
      Nhận Định Kiểm Toán Forensics:
    </div>
    <p class="text-on-surface-variant">{notes}</p>
  </div>
</div>
'''

    # 2. Xử lý cho Ngân hàng chưa bóc tách riêng (Bank Archetype)
    if is_bank:
        return f'''
<!-- ==================== KIỂM TOÁN CHẤT LƯỢNG LỢI NHUẬN & DÒNG TIỀN DỒN TÍCH (SLOAN ACCRUAL) ==================== -->
<div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mt-5 shadow-sm">
  <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant/20">
    <div class="flex items-center gap-2">
      <span class="material-symbols-outlined text-purple-400 text-base">account_balance</span>
      <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Kiểm Toán Chất Lượng Tín Dụng &amp; Đệm Rủi Ro (Ngân Hàng)</h3>
    </div>
    <span class="px-2.5 py-1 rounded bg-purple-500/20 text-purple-300 border border-purple-500/40 text-[11px] font-bold font-mono">ĐẶC THÙ NGÂN HÀNG (CAMEL / TÍN DỤNG)</span>
  </div>

  <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Khung Kiểm Định</span>
      <span class="text-xs font-bold font-mono text-purple-300 mt-1 block">Mô Hình CAMEL</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Không dùng Sloan Accrual</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Chỉ Số Trọng Yếu</span>
      <span class="text-xs font-bold font-mono text-secondary mt-1 block">NIM, CASA, NPL, LLR</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Chất lượng tài sản sinh lời</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Kho Hồ Sơ Lưu Trữ</span>
      <span class="text-xs font-bold font-mono text-on-surface mt-1 block">{total_filings} Văn Bản PDF</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">{audit_filings} báo cáo kiểm toán</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Trạng Thái Đối Soát</span>
      <span class="text-xs font-bold font-mono text-primary mt-1 block">Sẵn Sàng Tra Cứu</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Xem mục Filings bên dưới</span>
    </div>
  </div>

  <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 text-xs text-on-surface leading-relaxed">
    <div class="flex items-center gap-1.5 font-bold text-purple-400 mb-1 font-mono">
      <span class="material-symbols-outlined text-sm">info</span>
      Giải Trình Quy Chuẩn Kiểm Định Ngành Ngân Hàng:
    </div>
    <p class="text-on-surface-variant">Do đặc thù bảng cân đối kế toán ngành ngân hàng, dòng tiền từ hoạt động kinh doanh (OCF) biến động phụ thuộc vào quy mô huy động tiền gửi và giải ngân dư nợ cho vay, vì vậy mô hình dòng tiền dồn tích Sloan Accrual không áp dụng cho cổ phiếu ngân hàng. Thay vào đó, chất lượng lợi nhuận ngân hàng được kiểm định qua <strong>Tỷ lệ chi phí trích lập dự phòng rủi ro / Lợi nhuận trước dự phòng (Provision / PPOP)</strong>, tỷ lệ bao phủ nợ xấu (LLR) và hệ số an toàn vốn CAR.</p>
  </div>
</div>
'''

    # 3. Xử lý cho 1.517 mã chuẩn đang chờ bóc tách chi tiết (Standard Screener Stocks)
    return f'''
<!-- ==================== KIỂM TOÁN CHẤT LƯỢNG LỢI NHUẬN & DÒNG TIỀN DỒN TÍCH (SLOAN ACCRUAL) ==================== -->
<div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mt-5 shadow-sm">
  <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant/20">
    <div class="flex items-center gap-2">
      <span class="material-symbols-outlined text-secondary text-base">verified_user</span>
      <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Kiểm Toán Chất Lượng Lợi Nhuận &amp; Dòng Tiền Dồn Tích (Sloan Accrual Forensic)</h3>
    </div>
    <span class="px-2.5 py-1 rounded bg-surface-container-high text-on-surface-variant border border-outline-variant/40 text-[11px] font-bold font-mono">CHỜ BÓC TÁCH ĐỐI SOÁT BCTC GỐC (KHO CÓ {total_filings} VĂN BẢN)</span>
  </div>

  <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Công Thức Kiểm Toán</span>
      <span class="text-xs font-bold font-mono text-secondary mt-1 block">(LNST - OCF) / Tổng TS</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Sloan Accrual Ratio</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Ngưỡng An Toàn Học Thuật</span>
      <span class="text-xs font-bold font-mono text-primary mt-1 block">[-10%, +10%]</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Chuẩn Richard Sloan (1996)</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Kho Hồ Sơ Lưu Trữ</span>
      <span class="text-xs font-bold font-mono text-on-surface mt-1 block">{total_filings} Văn Bản PDF</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">{audit_filings} báo cáo kiểm toán</span>
    </div>
    <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
      <span class="text-[10px] font-mono text-on-surface-variant block uppercase">Trạng Thái Mô Hình</span>
      <span class="text-xs font-bold font-mono text-amber-400 mt-1 block">Sẵn Sàng Dữ Liệu</span>
      <span class="text-[9px] text-on-surface-variant/70 italic">Tra cứu BCTC đối soát</span>
    </div>
  </div>

  <!-- SLOAN ACCRUAL BENCHMARK TRACK -->
  <div class="bg-surface-container/60 p-3 rounded border border-outline-variant/20 mb-3">
    <div class="flex justify-between text-[10px] font-mono text-on-surface-variant mb-1">
      <span class="text-primary font-bold">&larr; Dòng Tiền Vượt Trội (&lt; -10%)</span>
      <span class="text-secondary font-bold">Vùng Cân Bằng [-10% đến +10%]</span>
      <span class="text-error font-bold">Cảnh Báo Dồn Tích Cao (&gt; +10%) &rarr;</span>
    </div>
    <div class="relative w-full h-2.5 bg-surface-container-high rounded-full overflow-hidden flex">
      <div class="w-1/3 h-full bg-primary/40" title="Vùng Dòng tiền xuất sắc"></div>
      <div class="w-1/3 h-full bg-secondary/40 border-x border-surface" title="Vùng Dồn tích an toàn"></div>
      <div class="w-1/3 h-full bg-error/40" title="Vùng Cảnh báo rủi ro"></div>
    </div>
    <div class="flex justify-between text-[9px] font-mono text-on-surface-variant/60 mt-1">
      <span>-15% (Cash-Rich)</span>
      <span>0% (Cân Bằng)</span>
      <span>+15% (Paper Profit)</span>
    </div>
  </div>

  <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 text-xs text-on-surface leading-relaxed">
    <div class="flex items-center gap-1.5 font-bold text-secondary mb-1 font-mono">
      <span class="material-symbols-outlined text-sm">info</span>
      Giải Trình Phương Pháp Kiểm Toán Chất Lượng Dòng Tiền:
    </div>
    <p class="text-on-surface-variant">Chỉ số <strong>Sloan Accrual Ratio</strong> đo lường mức độ chênh lệch giữa lợi nhuận kế toán và dòng tiền kinh doanh thực tế. Khi doanh nghiệp ghi nhận lợi nhuận cao nhưng OCF âm hoặc thấp (tỷ lệ dồn tích &gt; +10%), lợi nhuận chủ yếu nằm ở khoản phải thu hoặc hàng tồn kho dở dang chưa tạo ra tiền mặt thực tế. Nhà đầu tư có thể tra cứu chi tiết tại mục <em>Cổng Tra Cứu Công Bố Thông Tin &amp; BCTC</em> phía dưới để đối soát các chỉ tiêu Mã 60 (LNST), Mã 20 (OCF) và Mã 280 (Tổng tài sản).</p>
  </div>
</div>
'''

def find_block_span(content, marker):
    """Trả (start, end) của khối bắt đầu bằng `marker` và div bao ngoài kế tiếp.

    Dùng đếm cân bằng <div>/</div> thay vì khớp chuỗi kết thúc, vì nội dung
    khối thay đổi theo dữ liệu. Trả None nếu không tìm thấy hoặc HTML không cân.
    """
    start = content.find(marker)
    if start == -1:
        return None
    div_start = content.find("<div", start)
    if div_start == -1:
        return None
    depth = 0
    cursor = div_start
    while True:
        open_at = content.find("<div", cursor)
        close_at = content.find("</div>", cursor)
        if close_at == -1:
            return None
        if open_at != -1 and open_at < close_at:
            depth += 1
            cursor = open_at + 4
        else:
            depth -= 1
            cursor = close_at + 6
            if depth == 0:
                return start, cursor

def upgrade_all_stock_pages():
    market_data, ssot_data = load_stock_data()
    company_files = glob.glob(os.path.join(COMPANIES_DIR, "*.html"))
    print(f"[UPGRADE] Bắt đầu nâng cấp toàn diện 3 giai đoạn cho {len(company_files)} trang cổ phiếu...")

    updated_count = 0
    skipped_count = 0

    for fpath in company_files:
        sym = os.path.basename(fpath).replace(".html", "").upper()
        m_info = market_data.get(sym, {})
        s_info = ssot_data.get(sym, {})

        name = m_info.get("company_name", sym)
        sec_name = m_info.get("sector_name", "Doanh nghiệp niêm yết")
        sec_code = m_info.get("sector_code", "")
        is_bank = (sec_code == "BANK" or "Ngân hàng" in name)

        price = float(m_info.get("latest_close") or s_info.get("price_close") or 0)
        fv_base = float(m_info.get("fv_base") or s_info.get("fv_base") or 0)
        mos = float(m_info.get("mos") or (float(s_info.get("mos")) * 100 if s_info.get("mos") else 0)) if (m_info.get("mos") or s_info.get("mos")) else None
        pe = float(m_info.get("pe") or s_info.get("pe") or 0)
        pb = float(m_info.get("pb") or s_info.get("pb") or 0)
        z_score = float(m_info.get("z_score") or s_info.get("z_score") or 0) if (m_info.get("z_score") or s_info.get("z_score")) else None

        total_filings = int(m_info.get("total_pdf_filings") or 0)
        audit_filings = int(m_info.get("audit_filings") or 0)

        ke = float(s_info.get("ke") or 0.125)
        g = float(s_info.get("g") or 0.035)

        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        original_len = len(content)
        changed = False

        # 1. Bổ sung Key Takeaways 30 giây nếu chưa có (GIAI ĐOẠN 1)
        if "Executive Key Takeaways" not in content and "Bản Tóm Tắt Định Chế 30 Giây" not in content:
            takeaways_html = render_key_takeaways(sym, name, sec_name, mos, pe, pb, z_score, is_bank)
            
            if "<!-- HERO TILE -->" in content:
                hero_end = content.find("</div>\n      </div>", content.find("<!-- HERO TILE -->"))
                if hero_end != -1:
                    insert_pos = hero_end + len("</div>\n      </div>")
                    content = content[:insert_pos] + "\n\n" + takeaways_html + content[insert_pos:]
                    changed = True
            elif "<!-- ==================== TOP BAR: TICKER HEADER & INSTITUTIONAL CONTROL ==================== -->" in content:
                top_end = content.find("</div>\n</div>", content.find("<!-- ==================== TOP BAR"))
                if top_end != -1:
                    insert_pos = top_end + len("</div>\n</div>")
                    content = content[:insert_pos] + "\n\n" + takeaways_html + content[insert_pos:]
                    changed = True

        # 2. Bổ sung Ma trận Độ nhạy 5x5 nếu chưa có (GIAI ĐOẠN 1)
        matrix_marker = "<!-- ==================== MA TRẬN ĐỘ NHẠY ĐỊNH GIÁ 5x5 ==================== -->"
        span = find_block_span(content, matrix_marker)
        if span is not None:
            if fv_base > 0 and price > 0:
                new_matrix_html = render_sensitivity_matrix(price, fv_base, ke, g)
                if new_matrix_html:
                    content = content[: span[0]] + new_matrix_html.strip() + content[span[1]:]
                    changed = True
        elif "Sensitivity Matrix: Ke vs g" not in content and "Ma Trận Độ Nhạy Định Giá 5x5" not in content:
            if fv_base > 0 and price > 0:
                matrix_html = render_sensitivity_matrix(price, fv_base, ke, g)
                
                if "<!-- Margin of Safety Bar Gauge -->" in content:
                    gauge_end = content.find("</div>\n</div>", content.find("<!-- Margin of Safety Bar Gauge -->"))
                    if gauge_end != -1:
                        insert_pos = gauge_end + len("</div>\n</div>")
                        content = content[:insert_pos] + "\n\n" + matrix_html + content[insert_pos:]
                        changed = True
                elif "<!-- QUANTITATIVE OVERVIEW MODULE -->" in content:
                    quant_end = content.find("</div>\n      </div>", content.find("<!-- QUANTITATIVE OVERVIEW MODULE -->"))
                    if quant_end != -1:
                        insert_pos = quant_end + len("</div>\n      </div>")
                        content = content[:insert_pos] + "\n\n" + matrix_html + content[insert_pos:]
                        changed = True

        # 3. Bổ sung hoặc cập nhật Kiểm toán Dòng tiền Dồn tích Sloan Accrual (GIAI ĐOẠN 3)
        sloan_marker = "<!-- ==================== KIỂM TOÁN CHẤT LƯỢNG LỢI NHUẬN & DÒNG TIỀN DỒN TÍCH (SLOAN ACCRUAL) ==================== -->"
        sloan_span = find_block_span(content, sloan_marker)
        if sloan_span is not None:
            new_sloan_html = render_sloan_accrual_module(
                sym, name, sec_name, sec_code, is_bank, total_filings, audit_filings
            )
            content = content[: sloan_span[0]] + new_sloan_html.strip() + content[sloan_span[1]:]
            changed = True
        elif sloan_marker in content and sym in EXTRACTED_DATA and ("CHỜ BÓC TÁCH" in content or "Mô Hình CAMEL</span>" in content):
            p_start = content.find(sloan_marker)
            p_end_marker = "Giải Trình Phương Pháp" if "Giải Trình Phương Pháp" in content[p_start:p_start+4000] else "Giải Trình Quy Chuẩn"
            p_sub = content.find(p_end_marker, p_start)
            if p_sub != -1:
                p_close = content.find("</div>\n</div>", p_sub)
                if p_close != -1:
                    p_end = p_close + len("</div>\n</div>")
                    new_sloan_html = render_sloan_accrual_module(sym, name, sec_name, sec_code, is_bank, total_filings, audit_filings)
                    content = content[:p_start] + new_sloan_html.strip() + content[p_end:]
                    changed = True
        elif "Sloan Accrual" not in content:
            sloan_html = render_sloan_accrual_module(sym, name, sec_name, sec_code, is_bank, total_filings, audit_filings)
            
            # Cho 5 mã cốt lõi SSOT (HPG, IDC, MBB, NVL, VHM): chèn vào Module 2 bên Cột Trái
            if sym in ["HPG", "IDC", "MBB", "NVL", "VHM"]:
                marker = "Xuất BCTC Chi Tiết 12 Quý"
                pos = content.find(marker)
                if pos != -1:
                    p3 = content.find("</div>", pos)
                    p4 = content.find("</div>", p3 + 1)
                    p5 = content.find("</div>", p4 + 1)
                    insert_pos = p5 + len("</div>")
                    content = content[:insert_pos] + "\n\n" + sloan_html + content[insert_pos:]
                    changed = True
                else:
                    rc_pos = content.find("<!-- ==================== RIGHT COLUMN")
                    if rc_pos != -1:
                        content = content[:rc_pos] + sloan_html + "\n\n" + content[rc_pos:]
                        changed = True
            else:
                # Cho 1.517 mã chuẩn: chèn ngay trước Cổng Tra Cứu Công Bố Thông Tin (OFFICIAL DISCLOSURE)
                disc_pos = content.find("<!-- OFFICIAL DISCLOSURE & LIVE FILINGS MODULE -->")
                if disc_pos != -1:
                    content = content[:disc_pos] + sloan_html + "\n\n      " + content[disc_pos:]
                    changed = True
                else:
                    mat_pos = content.find("<!-- ==================== MA TRẬN ĐỘ NHẠY ĐỊNH GIÁ 5x5 ==================== -->")
                    if mat_pos != -1:
                        p2 = content.find("* Ô trung tâm có viền kép", mat_pos)
                        if p2 != -1:
                            p3 = content.find("</div>", p2)
                            insert_pos = p3 + len("</div>")
                            content = content[:insert_pos] + "\n\n" + sloan_html + content[insert_pos:]
                            changed = True

        if changed:
            if content.count("</html>") != 1 or not (0.5 * original_len <= len(content) <= 2.0 * original_len):
                skipped_count += 1
                continue
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
            updated_count += 1

    print(f"[HOÀN TẤT NÂNG CẤP] Đã nâng cấp trọn vẹn Key Takeaways, Ma trận độ nhạy 5x5 và Sloan Accrual Forensics cho {updated_count}/{len(company_files)} trang cổ phiếu (bỏ qua {skipped_count} trang không đạt kiểm tra an toàn).")

if __name__ == "__main__":
    upgrade_all_stock_pages()
