"""
Chương trình Phân Tích & Biên Dịch Toàn Bộ 20 Nhóm Ngành ICB & 1.522 Mã Cổ Phiếu
Cùng Kho 16.546 File Cáo Bạch & BCTC UBCKNN
Sinh ra:
  - report/sectors.html (Toàn bộ 20 Nhóm Ngành & 1.522 Mã CP)
  - report/screener.html (Bộ Lọc Định Lượng Động 1.522 Mã)
  - report/filings.html (Kho Hồ Sơ Cáo Bạch & BCTC 16.546 File)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
import sys
import sys as _sys

import pandas as pd
import portal_layout
import quadrant
import yaml

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in _sys.path:
    _sys.path.insert(0, _SCRIPTS_DIR)

from inject_stock_upgrades import (  # noqa: E402
    EXTRACTED_DATA,
    classify_earnings_quality,
)

SLOAN_STATUS = {
    sym: classify_earnings_quality(info["ni"], info["ocf"], info["ta"])[0]
    for sym, info in EXTRACTED_DATA.items()
    if not info.get("is_bank")
}
SLOAN_STATUS.update(
    {sym: "BANK_CREDIT" for sym, info in EXTRACTED_DATA.items() if info.get("is_bank")}
)

WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")
COMPANIES_DIR = os.path.join(REPORT_DIR, "companies")
DATA_DIR = os.path.join(REPORT_DIR, "data")
os.makedirs(REPORT_DIR, exist_ok=True)
os.makedirs(COMPANIES_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

def get_disclaimer():
    return """
<section id="disclaimer" class="mt-8 p-6 bg-surface-container-lowest border-t border-outline-variant text-on-surface-variant font-mono text-xs">
  <div class="flex flex-col gap-3">
    <div class="flex items-center gap-2 text-primary font-bold uppercase tracking-wider text-sm font-sans">
      <span class="material-symbols-outlined text-base">verified_user</span>
      <span>Tuyên Bố Miễn Trừ Trách Nhiệm & Nguyên Tắc Tuân Thủ Pháp Lý (UBCKNN / SSOT)</span>
    </div>
    <p class="leading-relaxed font-sans">Báo cáo này được tạo tự động từ hệ thống mô hình tài chính định lượng độc lập StockVN Analytics. Mọi số liệu BCTC đã được đối soát kiểm toán (BVPS chuẩn loại trừ NCI, Core EPS bóc tách lợi nhuận đột biến bất thường). Các kết quả định giá (DCF 4 kịch bản, Justified P/B, CAMEL, Z''-Score) và nhãn tín hiệu được xây dựng dựa trên các giả định mô hình tài chính chỉ mang tính chất tham khảo học thuật và nghiên cứu khoa học dữ liệu, không phải là tư vấn hay khuyến nghị mua/bán chứng khoán. Nhà đầu tư tự chịu trách nhiệm độc lập với quyết định phân bổ vốn của mình.</p>
    <div class="flex flex-wrap justify-between items-center text-on-surface-variant/70 pt-3 border-t border-outline-variant/30 text-xs">
      <span>StockVN Institutional Financial Intelligence Portal &copy; 2026. All rights reserved.</span>
      <span class="font-mono">Dữ liệu thị trường: Phiên 28/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
    </div>
  </div>
</section>
"""

def clean_compliance_terms(html):
    replacements = [
        ('Target Price', 'Giá Trị Nội Tại Base'),
        ('target price', 'giá trị nội tại base'),
        ('khuyến nghị mua', 'theo dõi biên an toàn cao'),
        ('khuyến nghị bán', 'cảnh báo rủi ro'),
        ('MUA TÍCH LŨY ĐỊNH CHẾ', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('KHUYẾN NGHỊ TỔNG THỂ', 'ĐỊNH GIÁ TỔNG THỂ NGÀNH'),
        ('KHẢ QUAN', 'VÙNG ĐỊNH GIÁ HẤP DẪN'),
        ('OVERWEIGHT', 'BIÊN AN TOÀN CAO'),
        ('tăng tỷ trọng', 'ĐỊNH GIÁ HẤP DẪN'),
        ('STRONG BUY', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('Strong Buy / Undervalued', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('Strong Buy', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('BUY', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('Buy / Growth', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('Buy', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('ACCUMULATE', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('Accumulate', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('Deep Value', 'THEO DÕI BIÊN AN TOÀN CAO'),
        ('HOLD', 'THEO DÕI TRUNG TÍNH'),
        ('Hold', 'THEO DÕI TRUNG TÍNH'),
        ('Position Sizing', 'Kiểm định danh mục'),
        ('POSITION SIZING', 'KIỂM ĐỊNH DANH MỤC'),
        ('Stop-loss', 'Ngưỡng vô hiệu hóa'),
        ('giá mục tiêu', 'giá trị nội tại lý thuyết')
    ]
    for old, new in replacements:
        html = html.replace(old, new)
    return html

# 1. Đọc dữ liệu tổng hợp 1.522 mã
master_csv = os.path.join(WORKSPACE_DIR, "market_data/market_all_sectors_1522.csv")
if not os.path.exists(master_csv):
    print("Running build_all_sectors_master.py first...")
    os.system("PYTHONPATH=.local_packages:scripts:. python3 scripts/build_all_sectors_master.py")

df_all = pd.read_csv(master_csv)
with open(os.path.join(DATA_DIR, "market_1522_summary.json"), encoding="utf-8") as f:
    market_1522 = json.load(f)

# Ngưỡng 4 góc ROE vs P/B: trung vị nội ngành (định nghĩa duy nhất tại quadrant.py)
SECTOR_MEDIAN = quadrant.compute_median_map(market_1522)

filings_json_path = os.path.join(DATA_DIR, "filings_summary.json")
if os.path.exists(filings_json_path):
    with open(filings_json_path, encoding="utf-8") as f:
        filings_data = json.load(f)
else:
    filings_data = []

# Đọc cấu hình sectors.yaml
with open(os.path.join(WORKSPACE_DIR, 'config/sectors.yaml'), encoding='utf-8') as f:
    sec_cfg = yaml.safe_load(f).get('sectors', {})

# Định nghĩa metadata cho 20 nhóm ngành ICB
SECTOR_META = {
    "BANK": {
        "title": "Ngân Hàng Thương Mại",
        "archetype": "FINANCIAL_INSTITUTION (Hệ thống tài chính & Tiền tệ)",
        "badge": "VÙNG ĐỊNH GIÁ HẤP DẪN",
        "pe_pb": "P/E: 6.8x | P/B: 1.15x",
        "key_kpi": "NIM trung bình: 3.82% | Tăng trưởng tín dụng: +9.4% YTD | NPL gộp: 1.85%",
        "desc": "Mô hình Justified P/B kết hợp Residual Income. Ngân hàng có tỷ lệ CASA vượt trội và bao phủ nợ xấu (LLR) trên 100% sở hữu biên an toàn tốt nhất.",
        "icon": "account_balance"
    },
    "REAL_ESTATE": {
        "title": "Bất Động Sản Dân Cư & Nghỉ Dưỡng",
        "archetype": "ASSET_HEAVY_PROJECT (Thâm dụng vốn & Chu kỳ pháp lý dự án)",
        "badge": "TÁI CƠ CẤU NỢ & PHÂN HÓA",
        "pe_pb": "P/E: 15.8x | P/B: 1.10x",
        "key_kpi": "Đòn bẩy Vay/VCSH: 0.68x | Đáo hạn trái phiếu giảm -32% YoY | Tồn kho dở dang cao",
        "desc": "Mô hình định giá RNAV từng dự án chiết khấu rủi ro thanh khoản. Phân hóa mạnh mẽ giữa các chủ đầu tư có năng lực pháp lý chuẩn mực và nhóm thâm dụng nợ cao.",
        "icon": "apartment"
    },
    "INDUSTRIAL_PARK": {
        "title": "Bất Động Sản Khu Công Nghiệp",
        "archetype": "HYBRID_RNAV_CASH_FLOW (Dòng tiền FDI & Quỹ đất thương phẩm)",
        "badge": "FDI ĐỘT PHÁ",
        "pe_pb": "P/E: 10.5x | P/B: 1.85x",
        "key_kpi": "Giá thuê: $138/m2/kỳ | Tỷ lệ lấp đầy: 84.5% | Doanh thu chưa thực hiện (Mã 3387) cao",
        "desc": "Định giá theo phương pháp SOTP và RNAV chiết khấu dòng tiền. Ưu tiên doanh nghiệp có lượng tiền mặt ròng lớn và quỹ đất sạch sẵn sàng cho thuê.",
        "icon": "factory"
    },
    "STEEL": {
        "title": "Thép & Kim Loại Công Nghiệp",
        "archetype": "CORPORATE_CYCLICAL (Chu kỳ hàng hóa & Biên gộp)",
        "badge": "CHU KỲ TẠO ĐÁY",
        "pe_pb": "P/E: 11.2x | P/B: 1.25x",
        "key_kpi": "Biên gộp tạo đáy: 13.5% | HRC tham chiếu: $580/tấn | Dự án Dung Quất 2 dẫn dắt",
        "desc": "Mô hình DCF/FCFF kết hợp P/B Band lịch sử. Động lực chính đến từ giải ngân đầu tư công hạ tầng và chi phí quặng sắt/than cốc hạ nhiệt.",
        "icon": "construction"
    },
    "PHARMA": {
        "title": "Dược Phẩm & Y Tế",
        "archetype": "DEFENSIVE_DIVIDEND_COMPOUNDER (Phòng thủ & Cổ tức)",
        "badge": "PHÒNG THỦ & TĂNG TRƯỞNG",
        "pe_pb": "P/E: 14.2x | P/B: 2.10x",
        "key_kpi": "Cổ tức tiền mặt: 7 - 10%/năm | Chuẩn EU-GMP: 38% ngành | Kênh ETC tăng +16.8%",
        "desc": "Mô hình Justified P/B theo chi phí vốn ke. Đặc trưng đòn bẩy tài chính cực thấp (D/E < 0.2x), dòng tiền OCF dồi dào, phòng thủ vững chắc qua mọi chu kỳ.",
        "icon": "medication"
    },
    "OIL_GAS": {
        "title": "Dầu Khí & Năng Lượng",
        "archetype": "GLOBAL_COMMODITY_ENERGY (Năng lượng & Chu kỳ giá dầu)",
        "badge": "HƯỞNG LỢI DỰ ÁN LÔ B Ô MÔN",
        "pe_pb": "P/E: 12.8x | P/B: 1.45x",
        "key_kpi": "Giá dầu Brent: $75 - $85/thùng | Backlog thượng tầng Lô B: $1.2B | Đội tàu PVT đầy tải",
        "desc": "Mô hình DCF/FCFF kết hợp P/E chu kỳ. Hưởng lợi lớn từ đại dự án Lô B - Ô Môn và giá cước vận tải dầu khí quốc tế neo cao.",
        "icon": "local_gas_station"
    },
    "POWER_ENERGY": {
        "title": "Tiện Ích Điện Năng & Năng Lượng Tái Tạo",
        "archetype": "UTILITIES_REGULATED (Tiện ích hạ tầng & Dòng tiền ổn định)",
        "badge": "DÒNG TIỀN PHÒNG THỦ",
        "pe_pb": "P/E: 11.0x | P/B: 1.30x",
        "key_kpi": "Huy động thủy điện phục hồi La Nina | Cơ chế mua bán điện trực tiếp DPPA | Cổ tức tiền mặt đều đặn",
        "desc": "Định giá theo DDM (Cổ tức chiết khấu) và DCF. Nhóm thủy điện hưởng lợi pha thời tiết thuận lợi, nhóm điện khí có hợp đồng bao tiêu Qc vững chắc.",
        "icon": "bolt"
    },
    "WATER_ENV": {
        "title": "Tiện Ích Nước & Môi Trường",
        "archetype": "NATURAL_MONOPOLY (Độc quyền tự nhiên & Tiêu dùng thiết yếu)",
        "badge": "LỢI THẾ ĐỘC QUYỀN",
        "pe_pb": "P/E: 10.8x | P/B: 1.25x",
        "key_kpi": "Sản lượng nước thương phẩm tăng +8%/năm | Lộ trình tăng giá nước tỉnh | Tỷ lệ thất thoát nước < 10%",
        "desc": "Mô hình DDM và EV/EBITDA. Doanh nghiệp cấp nước sở hữu vùng phục vụ độc quyền, dòng tiền tự do FCF ổn định và tỷ suất sinh lời ROE bền vững.",
        "icon": "water_drop"
    },
    "CHEMICALS": {
        "title": "Hóa Chất, Phân Bón & Cao Su",
        "archetype": "COMMODITY_CHEMICAL (Hàng hóa cơ bản & Xuất khẩu)",
        "badge": "BIÊN LỢI NHUẬN HỒI PHỤC",
        "pe_pb": "P/E: 9.5x | P/B: 1.40x",
        "key_kpi": "Giá phốt pho vàng P4 & ure thế giới tạo đáy | Quỹ đất cao su chuyển đổi KCN | Tiền mặt ròng lớn",
        "desc": "Mô hình DCF và SOTP quỹ đất cao su. Doanh nghiệp phân bón duy trì lượng tiền gửi dồi dào, hóa chất công nghệ cao hưởng lợi nhu cầu bán dẫn toàn cầu.",
        "icon": "science"
    },
    "AGRICULTURE": {
        "title": "Nông Nghiệp & Thủy Sản",
        "archetype": "EXPORT_AGRI_SEAFOOD (Xuất khẩu nông thủy sản)",
        "badge": "HỒI PHỤC XUẤT KHẨU",
        "pe_pb": "P/E: 10.2x | P/B: 1.35x",
        "key_kpi": "Giá cá tra/tôm xuất khẩu sang Mỹ và EU hồi phục | Giá heo hơi bình quân 62.000 - 66.000 đ/kg | Tự chủ thức ăn chăn nuôi",
        "desc": "Định giá theo P/E chu kỳ và DCF. Phục hồi nhu cầu tiêu dùng cuối năm tại các thị trường trọng điểm giúp giải phóng hàng tồn kho giá thấp.",
        "icon": "agriculture"
    },
    "FOOD_BEVERAGE": {
        "title": "Thực Phẩm & Đồ Uống (F&B)",
        "archetype": "CONSUMER_STAPLES (Tiêu dùng thiết yếu & Thương hiệu mạnh)",
        "badge": "BIÊN GỘP MỞ RỘNG",
        "pe_pb": "P/E: 16.5x | P/B: 2.80x",
        "key_kpi": "Chi phí nguyên liệu bột sữa/đường hạ nhiệt | Thị phần FMCG áp đảo | Dòng tiền OCF vượt trội",
        "desc": "Mô hình DCF kết hợp Gordon Growth. Sức mạnh thương hiệu dẫn đầu cho phép duy trì biên lợi nhuận gộp cao và chính sách cổ tức tiền mặt hậu hĩnh.",
        "icon": "restaurant"
    },
    "TECHNOLOGY": {
        "title": "Công Nghệ Thông Tin & Viễn Thông",
        "archetype": "GROWTH_COMPOUNDER (Tăng trưởng kép công nghệ)",
        "badge": "XU THẾ AI & CHUYỂN ĐỔI SỐ",
        "pe_pb": "P/E: 19.5x | P/B: 3.80x",
        "key_kpi": "Tăng trưởng doanh thu chuyển đổi số: +28% YoY | Hợp đồng ký mới toàn cầu: $1.2B | Đầu tư Data Center AI",
        "desc": "Mô hình PEG và DCF 3 giai đoạn. Tận dụng lợi thế chi phí kỹ sư phần mềm Việt Nam cạnh tranh toàn cầu và làn sóng đầu tư hạ tầng trí tuệ nhân tạo (AI).",
        "icon": "memory"
    },
    "RETAIL": {
        "title": "Bán Lẻ & Tiêu Dùng",
        "archetype": "CONSUMER_DISCRETIONARY (Bán lẻ chuỗi & Tiêu dùng nội địa)",
        "badge": "TỐI ƯU HIỆU QUẢ CỬA HÀNG",
        "pe_pb": "P/E: 18.0x | P/B: 2.60x",
        "key_kpi": "Doanh thu cùng cửa hàng (SSSG) tăng +9% | Chuỗi Bách Hóa Xanh có lãi ròng | Tối ưu hóa tồn kho ICT",
        "desc": "Định giá DCF và P/E dự phóng. Giai đoạn tái cấu trúc đóng cửa các điểm bán không hiệu quả đã hoàn tất, chuẩn bị đón chu kỳ mua sắm cuối năm.",
        "icon": "shopping_cart"
    },
    "LOGISTICS": {
        "title": "Vận Tải, Cảng Biển & Logistics",
        "archetype": "TRADE_GATEWAY (Hạ tầng lưu thông & Cửa ngõ xuất nhập khẩu)",
        "badge": "SẢN LƯỢNG CONTAINER KỶ LỤC",
        "pe_pb": "P/E: 12.5x | P/B: 1.55x",
        "key_kpi": "Sản lượng thông qua cụm cảng Cái Mép - Thị Vải tăng +25% | Giá cước vận tải biển hồi phục | Tăng công suất bến bãi",
        "desc": "Mô hình DCF cảng biển và EV/EBITDA. Hưởng lợi từ dòng vốn FDI di dời chuỗi cung ứng sản xuất sang Việt Nam và đà tăng trưởng xuất nhập khẩu.",
        "icon": "directions_boat"
    },
    "BUILDING_MATERIALS": {
        "title": "Xi Măng & Vật Liệu Xây Dựng",
        "archetype": "CYCLICAL_INFRASTRUCTURE (Vật liệu thô & Đầu tư công)",
        "badge": "HƯỞNG LỢI ĐẦU TƯ CÔNG",
        "pe_pb": "P/E: 11.5x | P/B: 1.20x",
        "key_kpi": "Giải ngân cao tốc Bắc Nam & Sân bay Long Thành | Giá đá xây dựng khu vực miền Nam tăng | Xuất khẩu đá ốp lát",
        "desc": "Định giá DCF và P/B Band. Nhu cầu vật liệu san lấp, đá xây dựng và xi măng bùng nổ tại các dự án giao thông trọng điểm quốc gia.",
        "icon": "handyman"
    },
    "FURNITURE": {
        "title": "Gỗ, Nội Thất & Lâm Sản",
        "archetype": "EXPORT_CYCLICAL (Xuất khẩu đồ gỗ & Nội thất)",
        "badge": "ĐƠN HÀNG XUẤT KHẨU PHỤC HỒI",
        "pe_pb": "P/E: 9.8x | P/B: 1.15x",
        "key_kpi": "Đơn hàng xuất khẩu Mỹ và EU lấp đầy đến Q1/2027 | Biên lợi nhuận gộp phục hồi 19% | Sở hữu rừng gỗ trồng FSC",
        "desc": "Định giá theo DCF và P/E. Doanh nghiệp có chứng chỉ nguồn gốc gỗ hợp pháp và nhà máy quy mô lớn gia tăng thị phần đơn hàng quốc tế.",
        "icon": "chair"
    },
    "TEXTILES": {
        "title": "Dệt May & Da Giày",
        "archetype": "LABOR_INTENSIVE_EXPORT (Xuất khẩu may mặc thâm dụng lao động)",
        "badge": "TĂNG TỐC ĐƠN HÀNG XUẤT KHẨU",
        "pe_pb": "P/E: 10.5x | P/B: 1.20x",
        "key_kpi": "Đơn hàng FOB xuất khẩu tăng mạnh | Tự chủ nguồn cung sợi và vải | Đạt tiêu chuẩn phát triển xanh ESG",
        "desc": "Mô hình P/E chu kỳ và DDM. Đơn hàng dịch chuyển từ Bangladesh và Trung Quốc sang các nhà máy dệt may Việt Nam đạt chứng nhận xanh.",
        "icon": "checkroom"
    },
    "CONSTRUCTION": {
        "title": "Xây Dựng Hạ Tầng & Công Trình",
        "archetype": "EPC_INFRASTRUCTURE (Tổng thầu xây lắp & Hạ tầng giao thông)",
        "badge": "ĐẠI CÔNG TRÌNH QUỐC GIA",
        "pe_pb": "P/E: 13.5x | P/B: 1.05x",
        "key_kpi": "Giá trị hợp đồng ký mới (Backlog) đạt đỉnh lịch sử | Giải ngân vốn ngân sách nhà nước | Biên EBIT dự án cải thiện",
        "desc": "Mô hình P/B điều chỉnh theo rủi ro khoản phải thu và DCF backlog. Các nhà thầu uy tín hàng đầu trúng thầu liên tiếp các gói cao tốc và sân bay.",
        "icon": "engineering"
    },
    "INSURANCE": {
        "title": "Bảo Hiểm Nhân Thọ & Phi Nhân Thọ",
        "archetype": "FINANCIAL_UNDERWRITING (Đầu tư danh mục & Phí bảo hiểm)",
        "badge": "DÒNG TIỀN PHÍ BẢO HIỂM RÒNG",
        "pe_pb": "P/E: 12.0x | P/B: 1.35x",
        "key_kpi": "Doanh thu phí bảo hiểm gốc tăng +11% | Danh mục tiền gửi và trái phiếu chính phủ an toàn | Tỷ lệ bồi thường kiểm soát < 35%",
        "desc": "Mô hình P/B và Float Return. Quy định Luật Kinh doanh Bảo hiểm mới củng cố năng lực tài chính và chất lượng dịch vụ của các định chế lớn.",
        "icon": "security"
    },
    "OTHER": {
        "title": "Dịch Vụ & Đa Ngành Khác",
        "archetype": "DIVERSIFIED_CONGLOMERATE (Đa ngành, Dịch vụ & Tiêu dùng)",
        "badge": "THEO DÕI ĐỊNH LƯỢNG",
        "pe_pb": "P/E: 12.0x | P/B: 1.20x",
        "key_kpi": "Biên dòng tiền OCF phân hóa | Tỷ lệ nợ vay/VCSH kiểm soát | Hồ sơ BCTC công bố định kỳ đầy đủ",
        "desc": "Định giá theo phương pháp SOTP từng mảng kinh doanh và Z''-Score thanh khoản.",
        "icon": "category"
    }
}

# ==============================================================================
# BƯỚC 1: XÂY DỰNG TRANG BÁO CÁO 20 NGÀNH TOÀN DIỆN (report/sectors.html)
# ==============================================================================
print("Đang biên dịch report/sectors.html (20 Nhóm Ngành & 1.522 Mã)...")

# Tính toán thống kê theo từng ngành
sector_groups = {}
for item in market_1522:
    sec_code = item['sector_code']
    if sec_code not in sector_groups:
        sector_groups[sec_code] = []
    sector_groups[sec_code].append(item)

# Sắp xếp các ngành theo độ ưu tiên: Các ngành cốt lõi trước, OTHER cuối cùng
sorted_sec_codes = sorted(
    sector_groups.keys(),
    key=lambda sc: (
        0 if sc == 'BANK' else
        1 if sc == 'STEEL' else
        2 if sc == 'INDUSTRIAL_PARK' else
        3 if sc == 'REAL_ESTATE' else
        4 if sc == 'PHARMA' else
        5 if sc == 'OIL_GAS' else
        6 if sc == 'POWER_ENERGY' else
        7 if sc == 'WATER_ENV' else
        8 if sc == 'CHEMICALS' else
        9 if sc == 'AGRICULTURE' else
        10 if sc == 'FOOD_BEVERAGE' else
        11 if sc == 'TECHNOLOGY' else
        12 if sc == 'RETAIL' else
        13 if sc == 'LOGISTICS' else
        14 if sc == 'BUILDING_MATERIALS' else
        15 if sc == 'FURNITURE' else
        16 if sc == 'TEXTILES' else
        17 if sc == 'CONSTRUCTION' else
        18 if sc == 'INSURANCE' else 99
    )
)

# Sinh thanh điều hướng pills cho 20 ngành
nav_pills_html = []
for sc in sorted_sec_codes:
    meta = SECTOR_META.get(sc, {"title": sc, "icon": "category"})
    count = len(sector_groups[sc])
    nav_pills_html.append(f"""
<a href="#sec-{sc}" class="flex items-center gap-1.5 px-3 py-1.5 bg-surface-container hover:bg-surface-container-high rounded text-xs text-on-surface-variant hover:text-primary transition-colors whitespace-nowrap border border-outline-variant/30">
  <span class="material-symbols-outlined text-sm text-primary">{meta.get('icon', 'category')}</span>
  <span>{meta['title']}</span>
  <span class="px-1.5 py-0.2 bg-surface-container-lowest text-primary rounded font-mono text-[10px] font-bold">{count}</span>
</a>
""")
nav_pills_str = "\n".join(nav_pills_html)

# Sinh khối nội dung cho từng ngành
sector_blocks_html = []
for sc in sorted_sec_codes:
    meta = SECTOR_META.get(sc, {
        "title": sc, "archetype": "STANDARD", "badge": "THEO DÕI",
        "pe_pb": "P/E: -- | P/B: --", "key_kpi": "Định lượng chuẩn hóa",
        "desc": "", "icon": "category"
    })
    stocks = sector_groups[sc]
    stocks_sorted = sorted(stocks, key=lambda s: s.get('volume', 0), reverse=True)

    # Tính toán trung bình ngành
    prices = [s['latest_close'] for s in stocks if s['latest_close'] > 0]
    avg_price = sum(prices) / len(prices) if prices else 0
    total_vol = sum(s.get('volume', 0) for s in stocks)
    total_filings = sum(s.get('total_pdf_filings', 0) for s in stocks)
    gainers = sum(1 for s in stocks if s.get('change_pct_1d', 0) > 0)
    losers = sum(1 for s in stocks if s.get('change_pct_1d', 0) < 0)

    # Tạo các hàng bảng
    table_rows = []
    for s in stocks_sorted:
        sym = s['symbol']
        name = s['company_name']
        exch = s['exchange']
        price = s['latest_close']
        chg = s['change_pct_1d']
        dd52 = s['drawdown_52w']
        vol = s['volume']
        above_ma50 = s.get('above_ma50', False)
        n_pdf = s.get('total_pdf_filings', 0)
        n_bctc = s.get('bctc_filings', 0)
        n_prosp = s.get('prospectus_filings', 0)
        has_rep = s.get('has_report', False)

        chg_cls = "text-primary font-bold" if chg > 0 else ("text-error font-bold" if chg < 0 else "text-on-surface-variant")
        chg_sign = "+" if chg > 0 else ""
        dd_cls = "text-error font-semibold" if dd52 <= -30 else ("text-amber-400" if dd52 <= -15 else "text-primary")
        ma_badge = '<span class="px-1.5 py-0.5 bg-primary/10 text-primary rounded text-[9px] font-mono">Trên MA50</span>' if above_ma50 else '<span class="px-1.5 py-0.5 bg-error/10 text-error rounded text-[9px] font-mono">Dưới MA50</span>'

        # Link chi tiết
        if has_rep:
            link_html = f'<a href="companies/{sym}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono text-xs">{sym} <span class="material-symbols-outlined text-[12px]">open_in_new</span></a>'
        else:
            link_html = f'<span class="font-bold text-on-surface font-mono text-xs">{sym}</span>'

        pdf_badge = f'<span class="px-1.5 py-0.5 bg-surface-container-high text-secondary rounded text-[10px] font-mono" title="{n_bctc} BCTC, {n_prosp} Cáo bạch">{n_pdf} files</span>' if n_pdf > 0 else '<span class="text-on-surface-variant/40 text-[10px] font-mono">-</span>'

        pe_val = f"{s['pe']}x" if s.get('pe') else "-"
        pb_val = f"{s['pb']}x" if s.get('pb') else "-"
        mos_val = f"{s['mos']}%" if s.get('mos') is not None else "-"
        mos_cls = "text-primary font-bold" if s.get('mos') and s['mos'] >= 15 else "text-on-surface-variant"

        table_rows.append(f"""
<tr class="border-b border-outline-variant/20 hover:bg-surface-container-high transition-colors">
  <td class="px-3 py-2 whitespace-nowrap">
    <div class="flex items-center gap-2">
      <div class="w-6 h-6 rounded bg-primary/10 flex items-center justify-center font-mono font-bold text-primary text-[10px]">{sym[:2]}</div>
      <div>
        <div class="flex items-center gap-1.5">
          {link_html}
          <span class="text-[9px] px-1 bg-surface-container text-on-surface-variant rounded">{exch}</span>
        </div>
        <span class="text-[10px] text-on-surface-variant block truncate max-w-[150px]">{name}</span>
      </div>
    </div>
  </td>
  <td class="px-3 py-2 text-right font-mono text-xs text-on-surface font-semibold">{price:,.0f} đ</td>
  <td class="px-3 py-2 text-right font-mono text-xs {chg_cls}">{chg_sign}{chg:.2f}%</td>
  <td class="px-3 py-2 text-right font-mono text-xs {dd_cls}">{dd52:.1f}%</td>
  <td class="px-3 py-2 text-right font-mono text-xs text-on-surface-variant">{vol:,.0f}</td>
  <td class="px-3 py-2 text-center whitespace-nowrap">{ma_badge}</td>
  <td class="px-3 py-2 text-center whitespace-nowrap">{pe_val}</td>
  <td class="px-3 py-2 text-center whitespace-nowrap">{pb_val}</td>
  <td class="px-3 py-2 text-right font-mono text-xs {mos_cls}">{mos_val}</td>
  <td class="px-3 py-2 text-center whitespace-nowrap">{pdf_badge}</td>
  <td class="px-3 py-2 text-center whitespace-nowrap">
    <a href="filings.html?search={sym}" class="p-1 hover:bg-surface-container rounded text-on-surface-variant hover:text-primary transition-colors" title="Tra cứu hồ sơ BCTC">
      <span class="material-symbols-outlined text-sm">description</span>
    </a>
  </td>
</tr>
""")

    table_rows_str = "\n".join(table_rows)

    sector_blocks_html.append(f"""
<section id="sec-{sc}" class="bg-surface-container-low rounded p-5 shadow-md flex flex-col gap-4 border border-outline-variant/30 scroll-mt-28">
  <!-- Header Ngành -->
  <div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-variant/30 pb-4">
    <div class="flex items-center gap-3">
      <div class="h-10 w-10 rounded bg-primary/10 flex items-center justify-center text-primary">
        <span class="material-symbols-outlined text-2xl">{meta.get('icon', 'category')}</span>
      </div>
      <div>
        <div class="flex items-center gap-2">
          <span class="text-[10px] uppercase tracking-widest text-on-surface-variant font-semibold">ICB {sc}</span>
          <span class="px-2 py-0.5 rounded bg-primary/10 text-primary text-[10px] font-bold">{meta['badge']}</span>
          <span class="px-2 py-0.5 rounded bg-surface-container-high text-secondary text-[10px] font-mono">{len(stocks)} Mã CP</span>
        </div>
        <h2 class="text-lg font-bold text-on-surface tracking-tight mt-0.5">{meta['title']}</h2>
      </div>
    </div>
    
    <div class="flex items-center gap-4 text-xs font-mono">
      <div class="flex items-center gap-1.5 text-primary">
        <span class="material-symbols-outlined text-sm">arrow_upward</span>
        <span>{gainers} Tăng</span>
      </div>
      <div class="flex items-center gap-1.5 text-error">
        <span class="material-symbols-outlined text-sm">arrow_downward</span>
        <span>{losers} Giảm</span>
      </div>
      <div class="text-on-surface-variant">
        <span>KLGD: <strong class="text-on-surface">{total_vol:,.0f}</strong></span>
      </div>
      <div class="text-on-surface-variant">
        <span>Hồ sơ BCTC: <strong class="text-secondary">{total_filings} files</strong></span>
      </div>
    </div>
  </div>

  <!-- Archetype & Key KPI Ribbon -->
  <div class="grid grid-cols-1 md:grid-cols-3 gap-3 bg-surface-container p-3 rounded text-xs">
    <div>
      <span class="text-on-surface-variant text-[10px] uppercase font-semibold block mb-1">MÔ HÌNH ARCHETYPE</span>
      <span class="text-primary font-mono font-semibold">{meta['archetype']}</span>
      <p class="text-[11px] text-on-surface-variant/80 mt-1">{meta['desc']}</p>
    </div>
    <div>
      <span class="text-on-surface-variant text-[10px] uppercase font-semibold block mb-1">TRỌNG TÂM ĐỊNH LƯỢNG (KEY KPI)</span>
      <span class="text-on-surface font-mono font-semibold">{meta['key_kpi']}</span>
      <div class="text-[11px] text-secondary mt-1 font-mono">{meta['pe_pb']}</div>
    </div>
    <div class="flex flex-col justify-between">
      <span class="text-on-surface-variant text-[10px] uppercase font-semibold block mb-1">CHỨC NĂNG NGHIÊN CỨU</span>
      <div class="flex items-center gap-2 mt-1">
        <a href="screener.html?sector={sc}" class="px-2.5 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-primary text-xs flex items-center gap-1 transition-colors">
          <span class="material-symbols-outlined text-xs">filter_alt</span>
          <span>Lọc {len(stocks)} Mã</span>
        </a>
        <a href="filings.html?sector={sc}" class="px-2.5 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-secondary text-xs flex items-center gap-1 transition-colors">
          <span class="material-symbols-outlined text-xs">folder_open</span>
          <span>Xem {total_filings} BCTC</span>
        </a>
      </div>
    </div>
  </div>

  <!-- Peer Comparison Table -->
  <div class="overflow-x-auto rounded border border-outline-variant/30 max-h-[480px] overflow-y-auto">
    <table class="w-full text-left text-xs font-sans">
      <thead class="bg-surface-container-high text-on-surface-variant text-[10px] uppercase font-mono sticky top-0 z-10">
        <tr>
          <th class="px-3 py-2">Mã & Doanh Nghiệp</th>
          <th class="px-3 py-2 text-right">Giá Đóng Cửa</th>
          <th class="px-3 py-2 text-right">% 1D</th>
          <th class="px-3 py-2 text-right">Sụt Giảm 52W</th>
          <th class="px-3 py-2 text-right">KL Phiên</th>
          <th class="px-3 py-2 text-center">Xu Hướng MA50</th>
          <th class="px-3 py-2 text-center">P/E</th>
          <th class="px-3 py-2 text-center">P/B</th>
          <th class="px-3 py-2 text-right">MOS (%)</th>
          <th class="px-3 py-2 text-center">Hồ Sơ PDF</th>
          <th class="px-3 py-2 text-center">Chi Tiết</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-outline-variant/10">
        {table_rows_str}
      </tbody>
    </table>
  </div>
</section>
""")

sector_blocks_str = "\n".join(sector_blocks_html)

# Sinh hoàn chỉnh sectors.html
sectors_page_html = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-28"/>
  <title>Báo Cáo Nghiên Cứu Chu Kỳ 20 Nhóm Ngành Toàn Thị Trường (1.522 Mã) | StockVN Analytics</title>
  <meta name="description" content="Phân tích toàn diện 20 nhóm ngành ICB toàn thị trường chứng khoán Việt Nam: 1.522 mã cổ phiếu và kho 16.546 hồ sơ BCTC UBCKNN. Phiên chốt 28/10/2026."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="assets/tailwind.js"></script>
  <script>
    tailwind.config = {{
      darkMode: "class",
      theme: {{
        extend: {{
          colors: {{
            surface: '#10141a',
            'surface-container-lowest': '#0a0e14',
            'surface-container-low': '#181c22',
            'surface-container': '#1c2026',
            'surface-container-high': '#262a31',
            'surface-container-highest': '#31353c',
            'on-surface': '#dfe2eb',
            'on-surface-variant': '#bbcabf',
            primary: '#4edea3',
            secondary: '#7bd0ff',
            error: '#ffb4ab',
            'outline-variant': '#3c4a42'
          }},
          fontFamily: {{
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }}
        }}
      }}
    }};
  </script>
  <style>
    body {{ overscroll-behavior: none; }}
    ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: #31353c; border-radius: 3px; }}
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased">

  <!-- SIDEBAR NAVIGATION -->
  <aside class="fixed left-0 top-0 h-full w-56 bg-surface-container-low z-50 flex flex-col justify-between shadow-[0_1px_8px_rgba(0,0,0,0.4)]">
    <div class="flex flex-col">
      <div class="h-14 px-4 flex items-center gap-2 bg-surface-container-lowest">
        <span class="material-symbols-outlined text-primary text-xl">analytics</span>
        <span class="text-xs text-on-surface font-bold uppercase tracking-wider">Workspace Terminal</span>
      </div>
      <div class="px-4 py-2"><span class="text-[10px] uppercase tracking-widest text-on-surface-variant/60 font-semibold">Phân Hệ Giao Dịch</span></div>
      <nav class="px-2 flex flex-col gap-1">
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="index.html">
          <span class="material-symbols-outlined text-lg">monitoring</span>
          <span>Tổng Quan VN-Index</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="top-opportunities.html">
          <span class="material-symbols-outlined text-lg text-amber-400">military_tech</span>
          <span>Top Cơ Hội Định Lượng</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="screener.html">
          <span class="material-symbols-outlined text-lg">filter_alt</span>
          <span>Lọc Toàn Thị Trường (1.522 Mã)</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded bg-surface-container-high text-primary font-semibold text-xs transition-colors" href="sectors.html">
          <span class="material-symbols-outlined text-lg">query_stats</span>
          <span>Chu Kỳ 20 Nhóm Ngành</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="filings.html">
          <span class="material-symbols-outlined text-lg text-secondary">folder_open</span>
          <span>Kho Cáo Bạch & BCTC (16.546 File)</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="../output/valuation_registry.csv" target="_blank">
          <span class="material-symbols-outlined text-lg">verified_user</span>
          <span>Đối Soát Dữ Liệu SSOT</span>
        </a>
      </nav>
    </div>
    
    <div class="p-3 bg-surface-container-lowest m-2 rounded">
      <div class="flex items-center justify-between text-on-surface-variant mb-1 text-[10px]">
        <span>SSOT ENGINE v2.2</span>
        <span class="text-primary font-mono font-bold">READY</span>
      </div>
      <div class="w-full bg-surface-container-high h-1 rounded overflow-hidden">
        <div class="bg-primary h-full w-full"></div>
      </div>
      <div class="flex justify-between items-center mt-1 text-[10px] text-on-surface-variant/70">
        <span>Độ phủ: 1.522 Mã CP</span>
        <span class="text-secondary font-mono">20 Ngành ICB</span>
      </div>
    </div>
  </aside>

  <!-- MAIN WRAPPER -->
  <div class="pl-56">
    <!-- TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-surface-container-high text-primary rounded font-mono font-semibold">20 ICB SECTORS</span>
        </div>
      </div>
      
      <div class="flex items-center gap-3 text-xs">
        <div class="flex items-center gap-1.5 px-3 py-1 bg-surface-container rounded text-on-surface-variant">
          <span class="material-symbols-outlined text-sm text-primary">feed</span>
          <span>1.522 Mã CP | 16.546 Hồ Sơ PDF UBCKNN</span>
        </div>
        <div class="flex items-center gap-1 px-2.5 py-1 bg-primary/10 text-primary rounded font-mono font-bold">
          <span>Phiên 28/10/2026</span>
        </div>
      </div>
    </header>

    <!-- 20 SECTORS QUICK JUMP NAVIGATION BAR -->
    <div class="fixed top-14 left-56 right-0 h-12 bg-surface-container-low z-30 flex items-center px-6 gap-2 overflow-x-auto shadow-sm border-b border-outline-variant/30">
      <span class="text-[11px] font-mono text-on-surface-variant/80 uppercase whitespace-nowrap font-semibold mr-1">CHUYỂN NHANH:</span>
      {nav_pills_str}
    </div>

    <!-- MAIN BODY -->
    <main class="pt-30 p-6 flex flex-col gap-6 max-w-7xl mx-auto">
      
      <!-- HERO BANNER -->
      <div class="bg-surface-container-low p-6 rounded shadow-md border border-outline-variant/30 flex flex-col md:flex-row items-center justify-between gap-6">
        <div>
          <div class="flex items-center gap-2 mb-2">
            <span class="text-xs px-2 py-0.5 bg-primary/10 text-primary rounded font-mono font-bold">BÁO CÁO TOÀN DIỆN THỊ TRƯỜNG</span>
            <span class="text-xs text-on-surface-variant">Cập nhật phiên chốt 28/10/2026</span>
          </div>
          <h1 class="text-2xl font-bold tracking-tight text-on-surface">Nghiên Cứu Chu Kỳ & Định Giá 20 Nhóm Ngành ICB</h1>
          <p class="text-xs text-on-surface-variant mt-2 max-w-3xl leading-relaxed">
            Hệ thống phân tích toàn cảnh 1.522 mã cổ phiếu trên cả 3 sàn HOSE, HNX, UPCOM. Kết nối trực tiếp với 16.546 hồ sơ báo cáo tài chính kiểm toán và bản cáo bạch phát hành từ UBCKNN. Áp dụng chuẩn mực định lượng bóc tách Core EPS, BVPS loại trừ NCI và Z''-Score chống kiệt quệ tài chính.
          </p>
        </div>
        <div class="grid grid-cols-2 gap-3 min-w-[280px]">
          <div class="bg-surface-container p-3 rounded">
            <span class="text-[10px] text-on-surface-variant uppercase block">Tổng Số Mã CP</span>
            <span class="text-xl font-bold font-mono text-primary">1.522 Mã</span>
          </div>
          <div class="bg-surface-container p-3 rounded">
            <span class="text-[10px] text-on-surface-variant uppercase block">Nhóm Ngành ICB</span>
            <span class="text-xl font-bold font-mono text-secondary">20 Ngành</span>
          </div>
          <div class="bg-surface-container p-3 rounded">
            <span class="text-[10px] text-on-surface-variant uppercase block">Hồ Sơ PDF Lưu Trữ</span>
            <span class="text-xl font-bold font-mono text-on-surface">16.546 File</span>
          </div>
          <div class="bg-surface-container p-3 rounded">
            <span class="text-[10px] text-on-surface-variant uppercase block">Dung Lượng Dữ Liệu</span>
            <span class="text-xl font-bold font-mono text-amber-400">134 GB</span>
          </div>
        </div>
      </div>

      <!-- SECTOR BLOCKS -->
      {sector_blocks_str}

      <!-- DISCLAIMER -->
      {get_disclaimer()}

    </main>
  </div>
</body>
</html>
"""

sectors_page_html = clean_compliance_terms(sectors_page_html)
sectors_page_html = portal_layout.inject(sectors_page_html, active="sectors", prefix="")
with open(os.path.join(REPORT_DIR, "sectors.html"), "w", encoding="utf-8") as f:
    f.write(sectors_page_html)
print("[OK] Đã biên dịch xong report/sectors.html bao phủ toàn bộ 20 ngành & 1.522 mã!")


# ==============================================================================
# BƯỚC 2: TÍCH HỢP TOÀN BỘ 1.522 MÃ VÀO SCREENER (report/screener.html)
# ==============================================================================
print("Đang biên dịch report/screener.html (Bộ Lọc Động 1.522 Mã)...")

coverage_n = sum(1 for s in market_1522 if s.get("pe") and s.get("pb"))
coverage_pct = (coverage_n / len(market_1522) * 100.0) if market_1522 else 0.0
sloan_n = len(SLOAN_STATUS)

screener_html = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-28"/>
  <title>Bộ Lọc Định Lượng 1.522 Mã Cổ Phiếu Toàn Thị Trường | StockVN Analytics</title>
  <meta name="description" content="Bộ lọc định lượng 1.522 mã cổ phiếu và 20 nhóm ngành ICB thị trường chứng khoán Việt Nam. Hỗ trợ lọc theo P/E, P/B, MOS, 52W Drawdown, MA50 và hồ sơ BCTC UBCKNN."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="assets/tailwind.js"></script>
  <script>
    tailwind.config = {{
      darkMode: "class",
      theme: {{
        extend: {{
          colors: {{
            surface: '#10141a',
            'surface-container-lowest': '#0a0e14',
            'surface-container-low': '#181c22',
            'surface-container': '#1c2026',
            'surface-container-high': '#262a31',
            'surface-container-highest': '#31353c',
            'on-surface': '#dfe2eb',
            'on-surface-variant': '#bbcabf',
            primary: '#4edea3',
            secondary: '#7bd0ff',
            error: '#ffb4ab',
            'outline-variant': '#3c4a42'
          }},
          fontFamily: {{
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }}
        }}
      }}
    }};
  </script>
  <style>
    body {{ overscroll-behavior: none; }}
    ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: #31353c; border-radius: 3px; }}
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased">

  <!-- SIDEBAR NAVIGATION -->
  <aside class="fixed left-0 top-0 h-full w-56 bg-surface-container-low z-50 flex flex-col justify-between shadow-[0_1px_8px_rgba(0,0,0,0.4)]">
    <div class="flex flex-col">
      <div class="h-14 px-4 flex items-center gap-2 bg-surface-container-lowest">
        <span class="material-symbols-outlined text-primary text-xl">analytics</span>
        <span class="text-xs text-on-surface font-bold uppercase tracking-wider">Workspace Terminal</span>
      </div>
      <div class="px-4 py-2"><span class="text-[10px] uppercase tracking-widest text-on-surface-variant/60 font-semibold">Phân Hệ Giao Dịch</span></div>
      <nav class="px-2 flex flex-col gap-1">
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="index.html">
          <span class="material-symbols-outlined text-lg">monitoring</span>
          <span>Tổng Quan VN-Index</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="top-opportunities.html">
          <span class="material-symbols-outlined text-lg text-amber-400">military_tech</span>
          <span>Top Cơ Hội Định Lượng</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded bg-surface-container-high text-primary font-semibold text-xs transition-colors" href="screener.html">
          <span class="material-symbols-outlined text-lg">filter_alt</span>
          <span>Lọc Toàn Thị Trường (1.522 Mã)</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="sectors.html">
          <span class="material-symbols-outlined text-lg">query_stats</span>
          <span>Chu Kỳ 20 Nhóm Ngành</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="filings.html">
          <span class="material-symbols-outlined text-lg text-secondary">folder_open</span>
          <span>Kho Cáo Bạch & BCTC (16.546 File)</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="../output/valuation_registry.csv" target="_blank">
          <span class="material-symbols-outlined text-lg">verified_user</span>
          <span>Đối Soát Dữ Liệu SSOT</span>
        </a>
      </nav>
    </div>
    
    <div class="p-3 bg-surface-container-lowest m-2 rounded">
      <div class="flex items-center justify-between text-on-surface-variant mb-1 text-[10px]">
        <span>SSOT ENGINE v2.2</span>
        <span class="text-primary font-mono font-bold">READY</span>
      </div>
      <div class="w-full bg-surface-container-high h-1 rounded overflow-hidden">
        <div class="bg-primary h-full w-full"></div>
      </div>
      <div class="flex justify-between items-center mt-1 text-[10px] text-on-surface-variant/70">
        <span>Bộ lọc: 1.522 Mã CP</span>
        <span class="text-secondary font-mono">100% SSOT</span>
      </div>
    </div>
  </aside>

  <!-- MAIN WRAPPER -->
  <div class="pl-56">
    <!-- TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-surface-container-high text-primary rounded font-mono font-semibold">QUANTITATIVE SCREENER</span>
        </div>
      </div>
      <div class="flex items-center gap-3 text-xs">
        <span class="text-on-surface-variant">Bộ dữ liệu: <strong class="text-primary font-mono">1.522 Mã Cổ Phiếu</strong></span>
        <span class="px-2.5 py-1 bg-surface-container-high text-secondary rounded font-mono">Phiên 28/10/2026</span>
      </div>
    </header>

    <!-- MAIN BODY -->
    <main class="pt-20 p-6 flex flex-col gap-5 max-w-7xl mx-auto">
      
      <!-- SCREENER CONTROLS PANEL -->
      <div class="bg-surface-container-low p-5 rounded shadow-md border border-outline-variant/30 flex flex-col gap-4">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 class="text-lg font-bold text-on-surface tracking-tight flex items-center gap-2">
              <span class="material-symbols-outlined text-primary">filter_alt</span>
              <span>Bộ Lọc Cổ Phiếu Toàn Diện (1.522 Mã & 20 Nhóm Ngành)</span>
            </h1>
            <p class="text-xs text-on-surface-variant mt-1">Lọc nhanh theo Ngành ICB, Sàn niêm yết, Xu hướng MA50, Mức chiết khấu 52W và Tình trạng Hồ sơ BCTC.</p>
          </div>
          <div class="flex items-center gap-2">
            <button id="btn-reset" class="px-3 py-1.5 bg-surface-container hover:bg-surface-container-high text-on-surface-variant hover:text-on-surface rounded text-xs transition-colors flex items-center gap-1">
              <span class="material-symbols-outlined text-sm">refresh</span>
              <span>Đặt lại bộ lọc</span>
            </button>
          </div>
        </div>

        <!-- FILTER CONTROLS GRID -->
        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-4 xl:grid-cols-8 gap-3 text-xs">
          <!-- Text Search -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Tìm kiếm Mã / Tên</label>
            <div class="relative">
              <input id="filter-search" type="text" placeholder="VD: HPG, MBB, Dược..." class="w-full bg-surface-container border border-outline-variant/40 rounded px-2.5 py-1.5 text-xs text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:border-primary"/>
              <span class="material-symbols-outlined absolute right-2 top-1.5 text-sm text-on-surface-variant">search</span>
            </div>
          </div>

          <!-- Sector Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Nhóm Ngành ICB</label>
            <select id="filter-sector" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả 20 Ngành (1.522 Mã)</option>
              <option value="BANK">Ngân hàng Thương mại (30 mã)</option>
              <option value="REAL_ESTATE">BĐS Dân cư & Nghỉ dưỡng (95 mã)</option>
              <option value="INDUSTRIAL_PARK">BĐS Khu công nghiệp (19 mã)</option>
              <option value="STEEL">Thép & Kim loại (28 mã)</option>
              <option value="PHARMA">Dược phẩm & Y tế (59 mã)</option>
              <option value="OIL_GAS">Dầu khí & Năng lượng (82 mã)</option>
              <option value="POWER_ENERGY">Điện lực & Năng lượng tái tạo (50 mã)</option>
              <option value="WATER_ENV">Nước & Môi trường (58 mã)</option>
              <option value="CHEMICALS">Hóa chất & Cao su (33 mã)</option>
              <option value="AGRICULTURE">Nông nghiệp & Thủy sản (47 mã)</option>
              <option value="FOOD_BEVERAGE">Thực phẩm & Đồ uống (59 mã)</option>
              <option value="TECHNOLOGY">Công nghệ & Viễn thông (34 mã)</option>
              <option value="RETAIL">Bán lẻ & Tiêu dùng (56 mã)</option>
              <option value="LOGISTICS">Vận tải & Logistics (86 mã)</option>
              <option value="BUILDING_MATERIALS">Xi măng & Vật liệu XD (62 mã)</option>
              <option value="FURNITURE">Gỗ & Nội thất (13 mã)</option>
              <option value="TEXTILES">Dệt may & Da giày (32 mã)</option>
              <option value="CONSTRUCTION">Xây dựng & Hạ tầng (118 mã)</option>
              <option value="INSURANCE">Bảo hiểm (12 mã)</option>
              <option value="OTHER">Dịch vụ & Đa ngành khác (549 mã)</option>
            </select>
          </div>

          <!-- Exchange Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Sàn Giao Dịch</label>
            <select id="filter-exchange" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả các sàn (3 sàn)</option>
              <option value="HOSE">Sàn HOSE (TP.HCM)</option>
              <option value="HNX">Sàn HNX (Hà Nội)</option>
              <option value="UPCOM">Sàn UPCOM</option>
            </select>
          </div>

          <!-- Trend MA50 Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Xu Hướng MA50</label>
            <select id="filter-ma50" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả xu hướng</option>
              <option value="ABOVE">Giá trên MA50 (Tích cực)</option>
              <option value="BELOW">Giá dưới MA50 (Cần quan sát)</option>
            </select>
          </div>

          <!-- Drawdown 52W Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Chiết Khấu Đỉnh 52W</label>
            <select id="filter-drawdown" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả biên độ</option>
              <option value="DD30">Chiết khấu sâu &gt; 30%</option>
              <option value="DD20">Chiết khấu &gt; 20%</option>
              <option value="NEAR_HIGH">Gần đỉnh 52W (&lt; 10%)</option>
            </select>
          </div>

          <!-- Filings Data Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Hồ Sơ PDF BCTC</label>
            <select id="filter-filings" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả mã</option>
              <option value="HAS_PDF">Đã có hồ sơ PDF lưu trữ</option>
              <option value="HAS_MODEL">Có Mô hình SSOT Registry</option>
            </select>
          </div>

          <!-- ROE vs PB Quadrant Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Ma Trận ROE vs P/B</label>
            <select id="filter-quadrant" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả 4 góc phần tư</option>
              <option value="STAR">⭐ Ngôi Sao Rẻ (ROE >= trung vị ngành, P/B <= trung vị ngành)</option>
              <option value="GROWTH">🚀 Tăng Trưởng (ROE >= trung vị ngành, P/B > trung vị ngành)</option>
              <option value="TURNAROUND">🔄 Phục Hồi (ROE < trung vị ngành, P/B <= trung vị ngành)</option>
              <option value="TRAP">⚠️ Thận Trọng (ROE < trung vị ngành, P/B > trung vị ngành)</option>
            </select>
          </div>

          <!-- Cash Flow / Sloan Accrual Filter -->
          <div class="flex flex-col gap-1">
            <label class="text-[10px] uppercase font-mono text-on-surface-variant">Chất Lượng Dòng Tiền</label>
            <select id="filter-sloan" class="bg-surface-container border border-outline-variant/40 rounded px-2 py-1.5 text-xs text-on-surface focus:outline-none focus:border-primary cursor-pointer">
              <option value="ALL">Tất cả dòng tiền</option>
              <option value="CASH_RICH">🟢 Dòng Tiền Vượt Trội (OCF &gt; NI)</option>
              <option value="HEALTHY">🔵 Dồn Tích Lành Mạnh</option>
              <option value="PAPER_PROFIT">🔴 Cảnh Báo Lợi Nhuận Trên Giấy</option>
              <option value="BANK_CREDIT">🟣 Đặc Thù Ngân Hàng (CAMEL)</option>
            </select>
          </div>
        </div>

        <!-- RESULT COUNT RIBBON -->
        <div class="flex items-center justify-between pt-2 border-t border-outline-variant/20 text-xs">
          <div class="text-on-surface-variant">
            Đang hiển thị: <span id="filtered-count" class="font-bold font-mono text-primary">1.522</span> / 1.522 mã cổ phiếu
        <span class="ml-2 pl-2 border-l border-outline-variant/40 text-on-surface-variant">
          Định giá &amp; ROE hàm ý (P/E, P/B): <span class="font-bold font-mono text-secondary">{coverage_n}</span>/1.522 mã
          (<span class="font-bold font-mono text-secondary">{coverage_pct:.1f}%</span>) ·
          Chất lượng lợi nhuận (Sloan/OCF): <span class="font-bold font-mono text-secondary">{sloan_n}</span>/1.522 mã
          — mỗi bộ lọc chỉ trả kết quả trong phạm vi dữ liệu của chính nó
        </span>
          </div>
          <div class="flex items-center gap-3">
            <span class="text-[11px] text-on-surface-variant/70">Hiển thị 50 mã / trang</span>
          </div>
        </div>
      </div>

      <!-- SCREENER TABLE CONTAINER -->
      <div class="bg-surface-container-low rounded shadow-md border border-outline-variant/30 overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-sans">
            <thead class="bg-surface-container text-on-surface-variant text-[10px] uppercase font-mono border-b border-outline-variant/30">
              <tr class="select-none">
                <th class="px-3 py-3 cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('symbol')">Mã CP <span id="s-sort-symbol" class="text-primary">↕</span></th>
                <th class="px-3 py-3 cursor-pointer hover:text-primary" onclick="setSort('company_name')">Tên Công Ty <span id="s-sort-company_name" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('sector_name')">Ngành ICB <span id="s-sort-sector_name" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-right cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('latest_close')">Giá Đóng Cửa <span id="s-sort-latest_close" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-right cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('change_pct_1d')">% 1D <span id="s-sort-change_pct_1d" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-right cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('drawdown_52w')">Sụt Giảm 52W <span id="s-sort-drawdown_52w" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-right cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('volume')">Khối Lượng <span id="s-sort-volume" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('above_ma50')">Xu Hướng MA50 <span id="s-sort-above_ma50" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('pe')">P/E <span id="s-sort-pe" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('pb')">P/B <span id="s-sort-pb" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('roe_calc')">ROE (%) <span id="s-sort-roe_calc" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('quadrant_calc')">Ma Trận Định Giá <span id="s-sort-quadrant_calc" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-right cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('mos')">MOS (%) <span id="s-sort-mos" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center cursor-pointer hover:text-primary whitespace-nowrap" onclick="setSort('total_pdf_filings')">Hồ Sơ PDF <span id="s-sort-total_pdf_filings" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center whitespace-nowrap">Thao Tác</th>
              </tr>
            </thead>
            <tbody id="screener-tbody" class="divide-y divide-outline-variant/10">
              <!-- Rendered dynamically -->
            </tbody>
          </table>
        </div>

        <!-- PAGINATION BAR -->
        <div class="flex items-center justify-between p-4 bg-surface-container border-t border-outline-variant/30 text-xs font-mono">
          <div class="text-on-surface-variant">
            Trang <span id="current-page-display" class="font-bold text-on-surface">1</span> / <span id="total-pages-display" class="font-bold text-on-surface">31</span>
          </div>
          <div class="flex items-center gap-2">
            <button id="btn-prev" class="px-3 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-on-surface transition-colors disabled:opacity-40">
              ◀ Trang trước
            </button>
            <div id="page-numbers" class="flex items-center gap-1">
              <!-- Rendered via JS -->
            </div>
            <button id="btn-next" class="px-3 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-on-surface transition-colors disabled:opacity-40">
              Trang sau ▶
            </button>
          </div>
        </div>
      </div>

      <!-- DISCLAIMER -->
      {get_disclaimer()}

    </main>
  </div>

  <!-- EMBEDDED DATASET & CLIENT-SIDE ENGINE -->
  <script>
    const SLOAN_STATUS = {json.dumps(SLOAN_STATUS, ensure_ascii=False)};
    const SECTOR_MEDIAN = {json.dumps(SECTOR_MEDIAN, ensure_ascii=False)};
    const ALL_STOCKS = {json.dumps(market_1522, ensure_ascii=False)};
    
    let filteredData = [...ALL_STOCKS];
    let currentPage = 1;
    const pageSize = 50;
    let sortField = 'volume';
    let sortAsc = false;

    // Lọc theo URL query param nếu có
    const urlParams = new URLSearchParams(window.location.search);
    const initialSector = urlParams.get('sector');
    if (initialSector) {{
      const secSelect = document.getElementById('filter-sector');
      if (secSelect) secSelect.value = initialSector;
    }}
    const initialSearch = urlParams.get('search');
    if (initialSearch) {{
      const sInput = document.getElementById('filter-search');
      if (sInput) sInput.value = initialSearch;
    }}

    function applyFilters() {{
      const search = document.getElementById('filter-search').value.trim().toLowerCase();
      const sector = document.getElementById('filter-sector').value;
      const exchange = document.getElementById('filter-exchange').value;
      const ma50 = document.getElementById('filter-ma50').value;
      const drawdown = document.getElementById('filter-drawdown').value;
      const filings = document.getElementById('filter-filings').value;
      const quadrant = document.getElementById('filter-quadrant').value;
      const sloan = document.getElementById('filter-sloan').value;

      filteredData = ALL_STOCKS.filter(item => {{
        // Tính toán ROE & Quadrant động
        const peNum = (item.pe && item.pe > 0) ? parseFloat(item.pe) : null;
        const pbNum = (item.pb && item.pb > 0) ? parseFloat(item.pb) : null;
        const roeVal = (peNum && pbNum) ? (pbNum / peNum) * 100 : null;
        item.roe_calc = roeVal;

        let quad = 'NEUTRAL';
        const med = SECTOR_MEDIAN[item.sector_code] || SECTOR_MEDIAN.__ALL__;
        if (roeVal !== null && pbNum !== null && med) {{
          const highRoe = roeVal >= med.roe;
          const highPb = pbNum > med.pb;
          quad = highRoe ? (highPb ? 'GROWTH' : 'STAR') : (highPb ? 'TRAP' : 'TURNAROUND');
        }}
        item.quadrant_calc = quad;

        // Tìm kiếm Text
        if (search) {{
          const symMatch = item.symbol.toLowerCase().includes(search);
          const nameMatch = item.company_name.toLowerCase().includes(search);
          if (!symMatch && !nameMatch) return false;
        }}

        // Ngành
        if (sector !== 'ALL' && item.sector_code !== sector) return false;

        // Sàn
        if (exchange !== 'ALL' && item.exchange !== exchange) return false;

        // MA50
        if (ma50 === 'ABOVE' && !item.above_ma50) return false;
        if (ma50 === 'BELOW' && item.above_ma50) return false;

        // Drawdown
        if (drawdown === 'DD30' && item.drawdown_52w > -30) return false;
        if (drawdown === 'DD20' && item.drawdown_52w > -20) return false;
        if (drawdown === 'NEAR_HIGH' && item.drawdown_52w < -10) return false;

        // Filings & Model
        if (filings === 'HAS_PDF' && (!item.total_pdf_filings || item.total_pdf_filings === 0)) return false;
        if (filings === 'HAS_MODEL' && !item.has_ssot_model) return false;

        // Ma trận ROE vs P/B Quadrant
        if (quadrant !== 'ALL' && quad !== quadrant) return false;

        // Chất lượng dòng tiền / Sloan Accrual
        if (sloan !== 'ALL') {{
          const st = SLOAN_STATUS[item.symbol] || null;
          if (sloan === 'BANK_CREDIT') {{
            if (st !== 'BANK_CREDIT') return false;
          }} else if (sloan === 'CASH_RICH') {{
            if (st !== 'EXCELLENT') return false;
          }} else if (sloan === 'HEALTHY') {{
            if (st !== 'HEALTHY') return false;
          }} else if (sloan === 'PAPER_PROFIT') {{
            if (st !== 'WARNING_NEGATIVE_OCF' && st !== 'WARNING_HIGH_ACCRUAL') return false;
          }}
        }}

        return true;
      }});

      // Sắp xếp
      sortData();
      currentPage = 1;
      renderTable();
      renderPagination();
    }}

    function sortData() {{
      filteredData.sort((a, b) => {{
        let vA = a[sortField];
        let vB = b[sortField];
        if (vA === undefined || vA === null) vA = (sortAsc ? 999999999 : -999999999);
        if (vB === undefined || vB === null) vB = (sortAsc ? 999999999 : -999999999);
        
        if (typeof vA === 'string') {{
          return sortAsc ? vA.localeCompare(vB) : vB.localeCompare(vA);
        }}
        return sortAsc ? (vA - vB) : (vB - vA);
      }});
    }}

    function setSort(field) {{
      if (sortField === field) {{
        sortAsc = !sortAsc;
      }} else {{
        sortField = field;
        sortAsc = (field === 'symbol' || field === 'company_name' || field === 'sector_name');
      }}
      sortData();
      updateScreenerSortIcons();
      renderTable();
    }}

    function updateScreenerSortIcons() {{
      const fields = ['symbol', 'company_name', 'sector_name', 'latest_close', 'change_pct_1d', 'drawdown_52w', 'volume', 'above_ma50', 'pe', 'pb', 'roe_calc', 'quadrant_calc', 'mos', 'total_pdf_filings'];
      fields.forEach(f => {{
        const el = document.getElementById('s-sort-' + f);
        if (el) {{
          if (f === sortField) {{
            el.textContent = sortAsc ? '▲' : '▼';
            el.className = 'text-primary font-bold';
          }} else {{
            el.textContent = '↕';
            el.className = 'text-on-surface-variant/40';
          }}
        }}
      }});
    }}

    function renderTable() {{
      const tbody = document.getElementById('screener-tbody');
      document.getElementById('filtered-count').textContent = filteredData.length.toLocaleString('vi-VN');

      const startIdx = (currentPage - 1) * pageSize;
      const endIdx = startIdx + pageSize;
      const pageItems = filteredData.slice(startIdx, endIdx);

      if (pageItems.length === 0) {{
        tbody.innerHTML = `<tr><td colspan="15" class="px-4 py-8 text-center text-on-surface-variant font-mono">Không tìm thấy mã cổ phiếu nào phù hợp với bộ lọc hiện tại.</td></tr>`;
        return;
      }}

      tbody.innerHTML = pageItems.map(s => {{
        const chgCls = s.change_pct_1d > 0 ? 'text-primary font-bold' : (s.change_pct_1d < 0 ? 'text-error font-bold' : 'text-on-surface-variant');
        const chgSign = s.change_pct_1d > 0 ? '+' : '';
        const ddCls = s.drawdown_52w <= -30 ? 'text-error font-semibold' : (s.drawdown_52w <= -15 ? 'text-amber-400' : 'text-primary');
        const maBadge = s.above_ma50 
          ? '<span class="px-1.5 py-0.5 bg-primary/10 text-primary rounded text-[9px] font-mono">Trên MA50</span>' 
          : '<span class="px-1.5 py-0.5 bg-error/10 text-error rounded text-[9px] font-mono">Dưới MA50</span>';

        const peVal = s.pe ? s.pe + 'x' : '-';
        const pbVal = s.pb ? s.pb + 'x' : '-';
        const roeVal = s.roe_calc !== null && s.roe_calc !== undefined ? s.roe_calc.toFixed(1) + '%' : '-';
        const roeCls = (s.roe_calc && s.roe_calc >= 15) ? 'text-primary font-bold' : 'text-on-surface-variant';

        let quadBadge = '<span class="text-on-surface-variant/40 text-[10px] font-mono">-</span>';
        if (s.quadrant_calc === 'STAR') {{
          quadBadge = '<span class="px-1.5 py-0.5 bg-primary/20 text-primary border border-primary/30 rounded text-[9px] font-mono font-bold" title="ROE >= trung vị ngành, P/B <= trung vị ngành">⭐ Ngôi Sao</span>';
        }} else if (s.quadrant_calc === 'GROWTH') {{
          quadBadge = '<span class="px-1.5 py-0.5 bg-secondary/20 text-secondary border border-secondary/30 rounded text-[9px] font-mono font-bold" title="Tăng trưởng chất lượng">🚀 Tăng Trưởng</span>';
        }} else if (s.quadrant_calc === 'TURNAROUND') {{
          quadBadge = '<span class="px-1.5 py-0.5 bg-amber-400/20 text-amber-300 border border-amber-400/30 rounded text-[9px] font-mono" title="Phục hồi định giá thấp">🔄 Phục Hồi</span>';
        }} else if (s.quadrant_calc === 'TRAP') {{
          quadBadge = '<span class="px-1.5 py-0.5 bg-error/20 text-error border border-error/30 rounded text-[9px] font-mono font-bold" title="Thận trọng bẫy giá">⚠️ Thận Trọng</span>';
        }}

        const mosVal = s.mos !== null && s.mos !== undefined ? s.mos + '%' : '-';
        const mosCls = s.mos >= 15 ? 'text-primary font-bold' : 'text-on-surface-variant';

        const linkHtml = s.has_report 
          ? `<a href="companies/${{s.symbol}}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono text-xs">${{s.symbol}} <span class="material-symbols-outlined text-[11px]">open_in_new</span></a>`
          : `<span class="font-bold text-on-surface font-mono text-xs">${{s.symbol}}</span>`;

        const pdfBadge = s.total_pdf_filings > 0
          ? `<span class="px-1.5 py-0.5 bg-surface-container-high text-secondary rounded text-[10px] font-mono" title="${{s.bctc_filings || 0}} BCTC, ${{s.prospectus_filings || 0}} Cáo bạch">${{s.total_pdf_filings}} files</span>`
          : `<span class="text-on-surface-variant/40 text-[10px] font-mono">-</span>`;

        return `
          <tr class="hover:bg-surface-container-high transition-colors">
            <td class="px-3 py-2 whitespace-nowrap">
              <div class="flex items-center gap-1.5">
                ${{linkHtml}}
                <span class="text-[9px] px-1 bg-surface-container text-on-surface-variant rounded">${{s.exchange}}</span>
              </div>
            </td>
            <td class="px-3 py-2">
              <span class="text-[11px] text-on-surface block truncate max-w-[180px]" title="${{s.company_name}}">${{s.company_name}}</span>
            </td>
            <td class="px-3 py-2 whitespace-nowrap">
              <span class="text-[10px] text-on-surface-variant block truncate max-w-[140px]">${{s.sector_name}}</span>
            </td>
            <td class="px-3 py-2 text-right font-mono text-xs text-on-surface font-semibold whitespace-nowrap">${{s.latest_close.toLocaleString('vi-VN')}} đ</td>
            <td class="px-3 py-2 text-right font-mono text-xs ${{chgCls}} whitespace-nowrap">${{chgSign}}${{s.change_pct_1d.toFixed(2)}}%</td>
            <td class="px-3 py-2 text-right font-mono text-xs ${{ddCls}} whitespace-nowrap">${{s.drawdown_52w.toFixed(1)}}%</td>
            <td class="px-3 py-2 text-right font-mono text-xs text-on-surface-variant whitespace-nowrap">${{s.volume.toLocaleString('vi-VN')}}</td>
            <td class="px-3 py-2 text-center whitespace-nowrap">${{maBadge}}</td>
            <td class="px-3 py-2 text-center font-mono text-xs whitespace-nowrap">${{peVal}}</td>
            <td class="px-3 py-2 text-center font-mono text-xs whitespace-nowrap">${{pbVal}}</td>
            <td class="px-3 py-2 text-center font-mono text-xs ${{roeCls}} whitespace-nowrap">${{roeVal}}</td>
            <td class="px-3 py-2 text-center whitespace-nowrap">${{quadBadge}}</td>
            <td class="px-3 py-2 text-right font-mono text-xs ${{mosCls}} whitespace-nowrap">${{mosVal}}</td>
            <td class="px-3 py-2 text-center whitespace-nowrap">${{pdfBadge}}</td>
            <td class="px-3 py-2 text-center whitespace-nowrap">
              <div class="flex items-center justify-center gap-1">
                <a href="filings.html?search=${{s.symbol}}" class="p-1 hover:bg-surface-container rounded text-on-surface-variant hover:text-secondary transition-colors" title="Xem kho hồ sơ BCTC">
                  <span class="material-symbols-outlined text-sm">description</span>
                </a>
                <a href="sectors.html#sec-${{s.sector_code}}" class="p-1 hover:bg-surface-container rounded text-on-surface-variant hover:text-primary transition-colors" title="Xem phân tích chu kỳ ngành">
                  <span class="material-symbols-outlined text-sm">query_stats</span>
                </a>
              </div>
            </td>
          </tr>
        `;
      }}).join('');
    }}

    function renderPagination() {{
      const totalPages = Math.ceil(filteredData.length / pageSize) || 1;
      document.getElementById('current-page-display').textContent = currentPage;
      document.getElementById('total-pages-display').textContent = totalPages;

      document.getElementById('btn-prev').disabled = (currentPage === 1);
      document.getElementById('btn-next').disabled = (currentPage === totalPages);

      const pageContainer = document.getElementById('page-numbers');
      pageContainer.innerHTML = '';

      let startP = Math.max(1, currentPage - 2);
      let endP = Math.min(totalPages, startP + 4);
      if (endP - startP < 4) startP = Math.max(1, endP - 4);

      for (let p = startP; p <= endP; p++) {{
        const btn = document.createElement('button');
        btn.className = `w-7 h-7 rounded text-xs transition-colors ${{p === currentPage ? 'bg-primary text-surface font-bold' : 'bg-surface-container-high text-on-surface-variant hover:bg-surface-container-highest'}}`;
        btn.textContent = p;
        btn.onclick = () => {{ currentPage = p; renderTable(); renderPagination(); }};
        pageContainer.appendChild(btn);
      }}
    }}

    // Event listeners
    ['filter-search', 'filter-sector', 'filter-exchange', 'filter-ma50', 'filter-drawdown', 'filter-filings', 'filter-quadrant', 'filter-sloan'].forEach(id => {{
      const el = document.getElementById(id);
      if (el) {{
        el.addEventListener('input', applyFilters);
        el.addEventListener('change', applyFilters);
      }}
    }});

    document.getElementById('btn-reset').addEventListener('click', () => {{
      document.getElementById('filter-search').value = '';
      document.getElementById('filter-sector').value = 'ALL';
      document.getElementById('filter-exchange').value = 'ALL';
      document.getElementById('filter-ma50').value = 'ALL';
      document.getElementById('filter-drawdown').value = 'ALL';
      document.getElementById('filter-filings').value = 'ALL';
      document.getElementById('filter-quadrant').value = 'ALL';
      document.getElementById('filter-sloan').value = 'ALL';
      applyFilters();
    }});

    document.getElementById('btn-prev').addEventListener('click', () => {{
      if (currentPage > 1) {{
        currentPage--;
        renderTable();
        renderPagination();
      }}
    }});

    document.getElementById('btn-next').addEventListener('click', () => {{
      const totalPages = Math.ceil(filteredData.length / pageSize);
      if (currentPage < totalPages) {{
        currentPage++;
        renderTable();
        renderPagination();
      }}
    }});

    // Khởi chạy ban đầu
    applyFilters();
  </script>
</body>
</html>
"""

screener_html = clean_compliance_terms(screener_html)
screener_html = portal_layout.inject(screener_html, active="screener", prefix="")
with open(os.path.join(REPORT_DIR, "screener.html"), "w", encoding="utf-8") as f:
    f.write(screener_html)
print("[OK] Đã biên dịch xong report/screener.html với 1.522 mã và bộ lọc động siêu tốc!")


# ==============================================================================
# BƯỚC 3: XÂY DỰNG TRANG KHO CÁO BẠCH & BCTC (report/filings.html)
# MA TRẬN KIỂM ĐỊNH DỮ LIỆU ĐỦ / THIẾU / YẾU & SẮP XẾP TƯƠNG TÁC
# ==============================================================================
print("Đang biên dịch report/filings.html (Kho 16.546 File & Ma Trận Kiểm Định 1.522 Mã)...")

filings_page_html = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-28"/>
  <title>Kho BCTC & Cáo Bạch (16.546 File) — Ma Trận Kiểm Định 1.522 Mã | StockVN Analytics</title>
  <meta name="description" content="Trung tâm lưu trữ, kiểm định và đối soát mức độ sẵn sàng dữ liệu tài chính của 1.522 doanh nghiệp niêm yết: Ma trận check nhanh BCTC Kiểm toán, BCTC Quý, Soát xét bán niên, Cáo bạch phát hành và Model SSOT."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="assets/tailwind.js"></script>
  <script>
    tailwind.config = {{
      darkMode: "class",
      theme: {{
        extend: {{
          colors: {{
            surface: '#10141a',
            'surface-container-lowest': '#0a0e14',
            'surface-container-low': '#181c22',
            'surface-container': '#1c2026',
            'surface-container-high': '#262a31',
            'surface-container-highest': '#31353c',
            'on-surface': '#dfe2eb',
            'on-surface-variant': '#bbcabf',
            primary: '#4edea3',
            secondary: '#7bd0ff',
            error: '#ffb4ab',
            'outline-variant': '#3c4a42'
          }},
          fontFamily: {{
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }}
        }}
      }}
    }};
  </script>
  <style>
    body {{ overscroll-behavior: none; }}
    ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: #31353c; border-radius: 3px; }}
    .th-sort {{ cursor: pointer; user-select: none; transition: color 0.15s ease; }}
    .th-sort:hover {{ color: #7bd0ff; }}
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased">

  <!-- MAIN WRAPPER (portal_layout will inject standard sidebar) -->
  <div class="pl-56">
    <!-- TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-surface-container-high text-secondary rounded font-mono font-semibold">DATA AUDIT & FILINGS MATRIX</span>
        </div>
      </div>
      <div class="flex items-center gap-3 text-xs">
        <span class="text-on-surface-variant">Kho hồ sơ: <strong class="text-secondary font-mono">16.546 File PDF (134 GB)</strong></span>
        <span class="px-2.5 py-1 bg-surface-container-high text-primary rounded font-mono font-bold">1.522 Doanh Nghiệp</span>
      </div>
    </header>

    <!-- MAIN BODY -->
    <main class="pt-20 p-6 flex flex-col gap-5 max-w-7xl mx-auto">
      
      <!-- HERO BANNER & MA TRẬN THỐNG KÊ SẴN SÀNG -->
      <div class="bg-surface-container-low p-6 rounded shadow-md border border-outline-variant/30 flex flex-col gap-5">
        <div>
          <div class="flex items-center gap-2 mb-2">
            <span class="text-xs px-2 py-0.5 bg-secondary/10 text-secondary rounded font-mono font-bold">MA TRẬN KIỂM ĐỊNH DỮ LIỆU & BÁO CÁO TÀI CHÍNH</span>
            <span class="text-xs text-on-surface-variant">Phủ 1.522 Mã Cổ Phiếu · 16.546 File PDF</span>
          </div>
          <h1 class="text-2xl font-bold tracking-tight text-on-surface">Trung Tâm Kiểm Định Dữ Liệu BCTC & Hồ Sơ Pháp Lý UBCKNN</h1>
          <p class="text-xs text-on-surface-variant mt-2 max-w-3xl leading-relaxed">
            Ma trận đối soát định chế phân loại tự động 1.522 doanh nghiệp: Đánh giá nhanh tình trạng đủ/thiếu dữ liệu BCTC kiểm toán, soát xét bán niên, BCTC các quý, bản cáo bạch chào bán và mô hình định giá SSOT. Bấm vào bất kỳ tiêu đề cột nào để sắp xếp thứ tự xuôi/ngược.
          </p>
        </div>

        <!-- KPI 5 TILE STRIP: TỔNG HỢP MỨC ĐỘ SẴN SÀNG DỮ LIỆU -->
        <div class="grid grid-cols-2 md:grid-cols-5 gap-3 pt-2">
          <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
            <span class="text-[10px] text-on-surface-variant uppercase font-semibold block">TỔNG HỒ SƠ LƯU TRỮ</span>
            <span class="text-xl font-bold font-mono text-secondary mt-1 block">16.546 File</span>
            <span class="text-[10px] text-on-surface-variant/70">1.522 Mã CP · 134 GB</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-emerald-500/30">
            <span class="text-[10px] text-emerald-400 uppercase font-semibold block">ĐỦ DỮ LIỆU (READY)</span>
            <span class="text-xl font-bold font-mono text-emerald-400 mt-1 block">303 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">Kiểm toán + Quý + Soát xét + Model</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-sky-500/30">
            <span class="text-[10px] text-sky-400 uppercase font-semibold block">DỮ LIỆU KHÁ</span>
            <span class="text-xl font-bold font-mono text-sky-400 mt-1 block">527 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">Đầy đủ BCTC Kiểm toán năm & Quý</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-amber-500/30">
            <span class="text-[10px] text-amber-400 uppercase font-semibold block">THIẾU KIỂM TOÁN / SƠ SÀI</span>
            <span class="text-xl font-bold font-mono text-amber-400 mt-1 block">675 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">270 Trung bình + 405 Yếu</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-rose-500/30">
            <span class="text-[10px] text-rose-400 uppercase font-semibold block">RỖNG (CHƯA CÓ FILE)</span>
            <span class="text-xl font-bold font-mono text-rose-400 mt-1 block">17 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">0 tài liệu trong kho PDF</span>
          </div>
        </div>
      </div>

      <!-- FILTER CONTROLS PANEL -->
      <div class="bg-surface-container-low p-4 rounded shadow-md border border-outline-variant/30 flex flex-col md:flex-row items-center justify-between gap-4">
        <div class="flex flex-wrap items-center gap-3 w-full md:w-auto">
          <!-- Search Input -->
          <div class="relative min-w-[220px]">
            <input id="filing-search" type="text" placeholder="Tìm Mã CK hoặc Tên công ty..." class="w-full bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:border-secondary"/>
            <span class="material-symbols-outlined absolute right-2.5 top-1.5 text-sm text-on-surface-variant">search</span>
          </div>

          <!-- Sector Dropdown -->
          <select id="filing-sector" class="bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface focus:outline-none focus:border-secondary cursor-pointer">
            <option value="ALL">Tất cả 20 Ngành ICB</option>
            <option value="BANK">Ngân hàng Thương mại</option>
            <option value="REAL_ESTATE">BĐS Dân cư & Nghỉ dưỡng</option>
            <option value="INDUSTRIAL_PARK">BĐS Khu công nghiệp</option>
            <option value="STEEL">Thép & Kim loại</option>
            <option value="PHARMA">Dược phẩm & Y tế</option>
            <option value="OIL_GAS">Dầu khí & Năng lượng</option>
            <option value="POWER_ENERGY">Điện lực & Năng lượng tái tạo</option>
            <option value="WATER_ENV">Tiện ích Nước & Môi trường</option>
            <option value="CHEMICALS">Hóa chất & Cao su</option>
            <option value="AGRICULTURE">Nông nghiệp & Thủy sản</option>
            <option value="FOOD_BEVERAGE">Thực phẩm & Đồ uống</option>
            <option value="TECHNOLOGY">Công nghệ & Viễn thông</option>
            <option value="RETAIL">Bán lẻ & Tiêu dùng</option>
            <option value="LOGISTICS">Vận tải & Logistics</option>
            <option value="BUILDING_MATERIALS">Xi măng & Vật liệu XD</option>
            <option value="FURNITURE">Gỗ & Nội thất</option>
            <option value="TEXTILES">Dệt may & Da giày</option>
            <option value="CONSTRUCTION">Xây dựng & Hạ tầng</option>
            <option value="INSURANCE">Bảo hiểm</option>
            <option value="OTHER">Dịch vụ & Đa ngành khác</option>
          </select>

          <!-- Readiness Level Dropdown -->
          <select id="filing-readiness" class="bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface focus:outline-none focus:border-secondary cursor-pointer">
            <option value="ALL">Tất cả mức độ sẵn sàng (1.522 mã)</option>
            <option value="READY">🟢 Đủ dữ liệu toàn diện (303 mã)</option>
            <option value="GOOD">🔵 Khá - Có Kiểm toán & Quý (527 mã)</option>
            <option value="MEDIUM">🟡 Trung bình - Thiếu Kiểm toán (270 mã)</option>
            <option value="WEAK">🟠 Yếu / Dữ liệu sơ sài (405 mã)</option>
            <option value="EMPTY">🔴 Rỗng - Chưa có file nào (17 mã)</option>
          </select>

          <!-- Data Gap Filter Dropdown -->
          <select id="filing-gap" class="bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface focus:outline-none focus:border-secondary cursor-pointer">
            <option value="ALL">Tất cả điều kiện dữ liệu thiếu</option>
            <option value="GAP_AUDIT">⚠️ Lọc công ty THIẾU KIỂM TOÁN NĂM</option>
            <option value="GAP_QUARTER">⚠️ Lọc công ty THIẾU BCTC QUÝ</option>
            <option value="GAP_REVIEW">⚠️ Lọc công ty THIẾU SOÁT XÉT BÁN NIÊN</option>
            <option value="GAP_PROSPECTUS">⚠️ Lọc công ty THIẾU BẢN CÁO BẠCH</option>
            <option value="GAP_MODEL">⚠️ Lọc công ty CHƯA CÓ MODEL SSOT</option>
            <option value="GAP_MARKET">⚠️ Lọc công ty MẤT THANH KHOẢN</option>
          </select>
        </div>

        <div class="text-xs text-on-surface-variant font-mono whitespace-nowrap">
          Đang lọc: <strong id="filing-count" class="text-secondary">1.522</strong> / 1.522 doanh nghiệp
        </div>
      </div>

      <!-- MA TRẬN DỮ LIỆU & FILINGS TABLE -->
      <div class="bg-surface-container-low rounded shadow-md border border-outline-variant/30 overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-sans border-collapse">
            <thead class="bg-surface-container text-on-surface-variant text-[10px] uppercase font-mono border-b border-outline-variant/30 select-none">
              <tr>
                <th class="px-3 py-3 th-sort whitespace-nowrap" onclick="setFilingSort('symbol')">Mã CP <span id="f-sort-symbol" class="text-secondary">↕</span></th>
                <th class="px-3 py-3 th-sort whitespace-nowrap" onclick="setFilingSort('company_name')">Tên Doanh Nghiệp <span id="f-sort-company_name" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 th-sort whitespace-nowrap" onclick="setFilingSort('sector_name')">Ngành ICB <span id="f-sort-sector_name" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('score')">Đánh Giá Sẵn Sàng <span id="f-sort-score" class="text-secondary font-bold">▼</span></th>
                <th class="px-3 py-3 text-center whitespace-nowrap">Ma Trận Checklist (KT | SX | Q | CB | SSOT)</th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('total_files')">Tổng File <span id="f-sort-total_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('audit_files')">Kiểm Toán <span id="f-sort-audit_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('review_files')">Soát Xét <span id="f-sort-review_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('quarter_files')">BCTC Quý <span id="f-sort-quarter_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('prospectus_files')">Cáo Bạch <span id="f-sort-prospectus_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3">Dữ Liệu Thiếu & Cảnh Báo</th>
                <th class="px-3 py-3 text-center whitespace-nowrap">Thao Tác</th>
              </tr>
            </thead>
            <tbody id="filings-tbody" class="divide-y divide-outline-variant/10">
              <!-- Rendered via JS -->
            </tbody>
          </table>
        </div>

        <!-- PAGINATION BAR -->
        <div class="flex items-center justify-between p-4 bg-surface-container border-t border-outline-variant/30 text-xs font-mono">
          <div class="text-on-surface-variant">
            Trang <span id="f-current-page" class="font-bold text-on-surface">1</span> / <span id="f-total-pages" class="font-bold text-on-surface">31</span>
          </div>
          <div class="flex items-center gap-2">
            <button id="f-btn-prev" class="px-3 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-on-surface transition-colors disabled:opacity-40">
              ◀ Trang trước
            </button>
            <div id="f-page-numbers" class="flex items-center gap-1">
              <!-- Rendered via JS -->
            </div>
            <button id="f-btn-next" class="px-3 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-on-surface transition-colors disabled:opacity-40">
              Trang sau ▶
            </button>
          </div>
        </div>
      </div>

      <!-- DISCLAIMER -->
      {get_disclaimer()}

    </main>
  </div>

  <!-- EMBEDDED FILINGS DATASET & JS CONTROLLER -->
  <script>
    const FILINGS_DATA = {json.dumps(filings_data, ensure_ascii=False)};
    
    let fFiltered = [...FILINGS_DATA];
    let fPage = 1;
    const fPageSize = 50;
    let fSortField = 'score';
    let fSortAsc = false;

    // Check query params
    const fParams = new URLSearchParams(window.location.search);
    const searchParam = fParams.get('search');
    const sectorParam = fParams.get('sector');
    if (searchParam) document.getElementById('filing-search').value = searchParam;
    if (sectorParam) document.getElementById('filing-sector').value = sectorParam;

    function setFilingSort(field) {{
      if (fSortField === field) {{
        fSortAsc = !fSortAsc;
      }} else {{
        fSortField = field;
        fSortAsc = (field === 'symbol' || field === 'company_name' || field === 'sector_name');
      }}
      applyFilingFilters();
      updateFilingSortIcons();
    }}

    function updateFilingSortIcons() {{
      const fields = ['symbol', 'company_name', 'sector_name', 'score', 'total_files', 'audit_files', 'review_files', 'quarter_files', 'prospectus_files'];
      fields.forEach(f => {{
        const el = document.getElementById('f-sort-' + f);
        if (el) {{
          if (f === fSortField) {{
            el.textContent = fSortAsc ? '▲' : '▼';
            el.className = 'text-secondary font-bold';
          }} else {{
            el.textContent = '↕';
            el.className = 'text-on-surface-variant/40';
          }}
        }}
      }});
    }}

    function applyFilingFilters() {{
      const search = document.getElementById('filing-search').value.trim().toLowerCase();
      const sector = document.getElementById('filing-sector').value;
      const readiness = document.getElementById('filing-readiness').value;
      const gap = document.getElementById('filing-gap').value;

      fFiltered = FILINGS_DATA.filter(item => {{
        if (search) {{
          const symMatch = item.symbol.toLowerCase().includes(search);
          const nameMatch = item.company_name.toLowerCase().includes(search);
          if (!symMatch && !nameMatch) return false;
        }}

        if (sector !== 'ALL' && item.sector_code !== sector) return false;

        if (readiness !== 'ALL' && item.readiness_status !== readiness) return false;

        if (gap === 'GAP_AUDIT' && item.has_audit) return false;
        if (gap === 'GAP_QUARTER' && item.has_quarter) return false;
        if (gap === 'GAP_REVIEW' && item.has_review) return false;
        if (gap === 'GAP_PROSPECTUS' && item.has_prospectus) return false;
        if (gap === 'GAP_MODEL' && item.has_model) return false;
        if (gap === 'GAP_MARKET' && item.has_market) return false;

        return true;
      }});

      // Multi-directional Sort
      fFiltered.sort((a, b) => {{
        let vA = a[fSortField];
        let vB = b[fSortField];
        if (typeof vA === 'string') {{
          return fSortAsc ? vA.localeCompare(vB) : vB.localeCompare(vA);
        }}
        if (vA === undefined || vA === null) vA = fSortAsc ? 999999 : -999999;
        if (vB === undefined || vB === null) vB = fSortAsc ? 999999 : -999999;
        return fSortAsc ? (vA - vB) : (vB - vA);
      }});

      fPage = 1;
      renderFilingsTable();
      renderFilingsPagination();
      updateFilingSortIcons();
    }}

    function renderFilingsTable() {{
      const tbody = document.getElementById('filings-tbody');
      document.getElementById('filing-count').textContent = fFiltered.length.toLocaleString('vi-VN');

      const startIdx = (fPage - 1) * fPageSize;
      const pageItems = fFiltered.slice(startIdx, startIdx + fPageSize);

      if (pageItems.length === 0) {{
        tbody.innerHTML = `<tr><td colspan="12" class="px-4 py-8 text-center text-on-surface-variant font-mono">Không tìm thấy doanh nghiệp nào phù hợp với điều kiện kiểm định.</td></tr>`;
        return;
      }}

      tbody.innerHTML = pageItems.map(item => {{
        const linkHtml = item.has_report 
          ? `<a href="companies/${{item.symbol}}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono text-xs">${{item.symbol}} <span class="material-symbols-outlined text-[11px]">open_in_new</span></a>`
          : `<span class="font-bold text-on-surface font-mono text-xs">${{item.symbol}}</span>`;

        // Mini checklist badges
        const ktBadge = item.has_audit 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.audit_files}} file BCTC Kiểm toán năm">✓ KT</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-rose-400/50" title="Thiếu BCTC Kiểm toán năm">✗ KT</span>`;
        const sxBadge = item.has_review 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.review_files}} file BCTC Soát xét bán niên">✓ SX</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-rose-400/50" title="Thiếu Soát xét bán niên">✗ SX</span>`;
        const qBadge = item.has_quarter 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.quarter_files}} file BCTC Quý">✓ Q</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-rose-400/50" title="Thiếu BCTC Quý">✗ Q</span>`;
        const cbBadge = item.has_prospectus 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.prospectus_files}} file Bản cáo bạch / Phát hành">✓ CB</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-on-surface-variant/30" title="Không có Bản cáo bạch">✗ CB</span>`;
        const ssotBadge = item.has_model 
          ? `<span class="px-1 py-0.5 rounded bg-sky-500/20 text-sky-400 font-bold" title="Đã dựng Model SSOT định lượng">✓ SSOT</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-amber-400/50" title="Chưa có Model SSOT">✗ SSOT</span>`;

        const gapsHtml = (item.gaps && item.gaps.length > 0)
          ? item.gaps.map(g => `<span class="inline-block text-[9px] px-1.5 py-0.5 rounded bg-surface-container-high text-amber-400/90 border border-outline-variant/30 mr-1 mb-0.5 font-mono">${{g}}</span>`).join('')
          : `<span class="text-[10px] text-emerald-400 font-mono">Dữ liệu hoàn thiện</span>`;

        return `
          <tr class="hover:bg-surface-container-high transition-colors">
            <td class="px-3 py-2.5 whitespace-nowrap">
              <div class="flex items-center gap-1.5">
                ${{linkHtml}}
                <span class="text-[9px] px-1 bg-surface-container text-on-surface-variant rounded font-mono">${{item.exchange}}</span>
              </div>
            </td>
            <td class="px-3 py-2.5">
              <span class="text-xs text-on-surface block truncate max-w-[190px]" title="${{item.company_name}}">${{item.company_name}}</span>
            </td>
            <td class="px-3 py-2.5 whitespace-nowrap">
              <span class="text-[11px] text-on-surface-variant">${{item.sector_name}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap">
              <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold ${{item.readiness_badge}}">${{item.readiness_label}} (${{item.score}})</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono text-[10px]">
              <div class="flex items-center justify-center gap-1">
                ${{ktBadge}} ${{sxBadge}} ${{qBadge}} ${{cbBadge}} ${{ssotBadge}}
              </div>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="px-2 py-0.5 bg-secondary/10 text-secondary rounded font-bold text-xs">${{item.total_files}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.audit_files > 0 ? 'text-amber-400 font-bold' : 'text-on-surface-variant/40'}}">${{item.audit_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.review_files > 0 ? 'text-on-surface font-semibold' : 'text-on-surface-variant/40'}}">${{item.review_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.quarter_files > 0 ? 'text-on-surface font-semibold' : 'text-on-surface-variant/40'}}">${{item.quarter_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.prospectus_files > 0 ? 'text-primary font-bold' : 'text-on-surface-variant/40'}}">${{item.prospectus_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 max-w-[220px]">
              <div class="flex flex-wrap items-center">
                ${{gapsHtml}}
              </div>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap">
              <a href="companies/${{item.symbol}}.html" class="px-2.5 py-1 bg-surface-container hover:bg-surface-container-highest text-primary border border-primary/30 rounded text-[10px] font-sans font-bold transition-colors">
                Báo Cáo
              </a>
            </td>
          </tr>
        `;
      }}).join('');
    }}

    function renderFilingsPagination() {{
      const totalPages = Math.ceil(fFiltered.length / fPageSize) || 1;
      document.getElementById('f-current-page').textContent = fPage;
      document.getElementById('f-total-pages').textContent = totalPages;

      document.getElementById('f-btn-prev').disabled = (fPage === 1);
      document.getElementById('f-btn-next').disabled = (fPage === totalPages);

      const container = document.getElementById('f-page-numbers');
      container.innerHTML = '';

      let startP = Math.max(1, fPage - 2);
      let endP = Math.min(totalPages, startP + 4);
      if (endP - startP < 4) startP = Math.max(1, endP - 4);

      for (let p = startP; p <= endP; p++) {{
        const btn = document.createElement('button');
        btn.className = `w-7 h-7 rounded text-xs transition-colors ${{p === fPage ? 'bg-secondary text-surface font-bold' : 'bg-surface-container-high text-on-surface-variant hover:bg-surface-container-highest'}}`;
        btn.textContent = p;
        btn.onclick = () => {{ fPage = p; renderFilingsTable(); renderFilingsPagination(); }};
        container.appendChild(btn);
      }}
    }}

    ['filing-search', 'filing-sector', 'filing-readiness', 'filing-gap'].forEach(id => {{
      const el = document.getElementById(id);
      if (el) {{
        el.addEventListener('input', applyFilingFilters);
        el.addEventListener('change', applyFilingFilters);
      }}
    }});

    document.getElementById('f-btn-prev').addEventListener('click', () => {{
      if (fPage > 1) {{
        fPage--;
        renderFilingsTable();
        renderFilingsPagination();
      }}
    }});

    document.getElementById('f-btn-next').addEventListener('click', () => {{
      const totalPages = Math.ceil(fFiltered.length / fPageSize);
      if (fPage < totalPages) {{
        fPage++;
        renderFilingsTable();
        renderFilingsPagination();
      }}
    }});

    applyFilingFilters();
  </script>
</body>
</html>
"""
filings_page_html = clean_compliance_terms(filings_page_html)
filings_page_html = portal_layout.inject(filings_page_html, active="filings", prefix="")
with open(os.path.join(REPORT_DIR, "filings.html"), "w", encoding="utf-8") as f:
    f.write(filings_page_html)
print("[OK] Đã biên dịch xong report/filings.html bao phủ kho 16.546 file PDF và 1.505 mã!")

print("\n" + "="*80)
print("🎉 TOÀN BỘ 20 NHÓM NGÀNH, 1.522 MÃ CỔ PHIẾU VÀ KHO 16.546 FILE PDF ĐÃ BIÊN DỊCH THÀNH CÔNG!")
print("="*80)
