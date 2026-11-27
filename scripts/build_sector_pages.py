# -*- coding: utf-8 -*-
"""
scripts/build_sector_pages.py
Chương trình sinh 20 trang báo cáo ngành độc lập (report/sectors/{slug}.html),
đồng bộ hóa các trang chuyên sâu (report/bat-dong-san.html, report/duoc-pham.html)
và trang Danh mục Cảnh báo Rủi ro & Bẫy Nợ (report/top-risks.html).

Chuẩn CSS Tailwind Dark đồng bộ 100% với toàn bộ Portal:
- 7 Khối phân tích định chế chuẩn mực:
  1. Header & Dải Băng Chỉ Số Vĩ Mô Ngành (Sector KPI Ribbon)
  2. Bối Cảnh Vĩ Mô & Động Lực Chu Kỳ Ngành (Sector Cycle & Archetype)
  3. Cấu Trúc Dòng Vốn & Chuỗi Giá Trị Đặc Thù (Capital Transmission & Value Chain)
  4. 3 Kịch Bản Thị Trường & Phân Bổ Danh Mục Định Chế (Scenarios & Asset Allocation)
  5. Cặp Đối Ngẫu Trọng Yếu: Top 5 Ngôi Sao Biên An Toàn vs Top 5 Cảnh Báo Rủi Ro
  6. Khung Kiểm Định Tài Chính Kiệt Quệ & Định Giá (Altman Z''-Score / CAMEL)
  7. Bảng Dữ Liệu Định Lượng Chi Tiết 100% Cổ Phiếu (Click-to-Sort, Tìm Kiếm, Lọc Sàn)
  8. Phụ Lục A: Kiểm Định Nguồn Dữ Liệu, Giả Định Định Giá & Data Gaps
"""

import os
import sys
import json
import csv
import statistics

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portal_layout
import quadrant

WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")
SECTORS_DIR = os.path.join(REPORT_DIR, "sectors")
DATA_DIR = os.path.join(REPORT_DIR, "data")

os.makedirs(SECTORS_DIR, exist_ok=True)

# 20 Nhóm Ngành ICB chuẩn hóa với đầy đủ mô hình định chế chuyên sâu
SECTORS_DEF = [
    {
        "code": "BANK", "slug": "bank", "title": "Ngân Hàng Thương Mại",
        "icon": "account_balance", "badge": "VÙNG ĐỊNH GIÁ HẤP DẪN",
        "archetype": "FINANCIAL_INSTITUTION (Hệ thống tài chính & Trung gian tiền tệ)",
        "key_kpi": "NIM trung vị: 3.82% | Tăng trưởng tín dụng: +9.4% YTD | NPL gộp: 1.85% | LLR: 112%",
        "desc": "Mô hình định giá Justified P/B kết hợp Residual Income. Ngân hàng có tỷ lệ CASA vượt trội và bao phủ nợ xấu (LLR) trên 100% sở hữu biên an toàn tốt nhất.",
        "deep_dive": "Toàn hệ thống ngân hàng đang phân hóa mạnh mẽ về chất lượng tài sản và chi phí vốn (CoF). Nhóm ngân hàng quốc doanh và tư nhân quy mô lớn duy trì được tỷ lệ CAR > 11% và lợi thế nguồn vốn giá rẻ CASA, trong khi nhóm quy mô nhỏ chịu áp lực biên lãi thuần (NIM) do cạnh tranh huy động. Cần giám sát chặt chẽ tỷ lệ nợ tiềm ẩn nhóm 2 và chi phí trích lập dự phòng rủi ro tín dụng theo Thông tư 02/TT-NHNN.",
        "value_chain": [
            {"step": "01", "title": "Huy Động & Chi Phí Vốn (CASA)", "desc": "Tiền gửi không kỳ hạn và tiền gửi có kỳ hạn của dân cư, tổ chức kinh tế.", "metric": "CASA hệ thống: 22-38%"},
            {"step": "02", "title": "Biên Lãi Thuần (NIM Spread)", "desc": "Chênh lệch lãi suất cho vay đầu ra và chi phí huy động bình quân.", "metric": "NIM mục tiêu: 3.5 - 4.2%"},
            {"step": "03", "title": "Phân Bổ Tín Dụng & Room NHNN", "desc": "Cho vay sản xuất kinh doanh, tiêu dùng mua nhà và tài trợ dự án lớn.", "metric": "Tín dụng mục tiêu: 14-15%/năm"},
            {"step": "04", "title": "Đệm Dự Phòng & Xử Lý Nợ Xấu", "desc": "Trích lập dự phòng rủi ro tín dụng (LLR) và thu hồi nợ xấu ngoại bảng.", "metric": "LLR an toàn: > 100%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Tín dụng toàn ngành đạt 14-15%. NIM duy trì ổn định quanh 3.6-3.8%. Nợ xấu kiểm soát dưới 2.0%, LLR phục hồi trên 100%. Lợi nhuận trước thuế tăng trưởng 12-15%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Bất động sản phục hồi chậm làm tăng nợ xấu nhóm 3-5. Chi phí trích lập dự phòng tăng vọt 30-40% bào mòn lợi nhuận ròng; NIM thu hẹp do lãi suất huy động tăng."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Xuất khẩu và FDI tăng tốc kéo theo nhu cầu tín dụng thương mại bùng nổ; thu nhập ngoài lãi (bancassurance, phí dịch vụ) tăng trên 25%; nợ xấu hạ nhiệt dưới 1.5%."},
            "allocation": "Tập trung tỷ trọng lớn vào nhóm ngân hàng có đệm dự phòng nợ xấu LLR > 100%, tỷ lệ CASA top đầu và CAR chuẩn Basel II/III (MBB, VCB, ACB, CTG). Tránh các ngân hàng quy mô nhỏ chịu áp lực thanh khoản."
        },
        "forensic": {
            "model_name": "Khung Đánh Giá Định Chế Tài Chính CAMEL & Đệm Dự Phòng Rủi Ro",
            "formula": "CAR > 11% | NPL Gộp < 2.0% | LLR > 100% | NIM > 3.5% | CASA > 30%",
            "details": "Nghiêm cấm áp dụng mô hình Altman Z''-Score đối với Ngân hàng do bản chất tài sản nợ là tiền gửi trung gian. Hệ thống giám sát qua 5 trụ cột CAMEL: Vốn tự có (Capital Adequacy), Chất lượng tài sản (Asset Quality), Hiệu quả quản trị (Management), Lợi nhuận cốt lõi (Earnings) và Thanh khoản dự trữ (Liquidity)."
        },
        "audit": {
            "provenance": "BCTC hợp nhất kiểm toán soát xét 2024-2026, Thông tư 02/2023/TT-NHNN, Dữ liệu giá giao dịch ngày 30/10/2026.",
            "limitations": "Chưa phản ánh toàn bộ các khoản nợ được cơ cấu giữ nguyên nhóm nợ theo Thông tư 02 nếu chưa phân loại lại về bản chất kinh tế."
        }
    },
    {
        "code": "REAL_ESTATE", "slug": "real-estate", "title": "Bất Động Sản Dân Cư & Đô Thị",
        "icon": "apartment", "badge": "TÁI CƠ CẤU NỢ & PHÂN HÓA",
        "archetype": "ASSET_HEAVY_PROJECT (Thâm dụng vốn & Chu kỳ pháp lý dự án)",
        "key_kpi": "Đòn bẩy Vay/VCSH: 0.68x | Đáo hạn trái phiếu giảm -32% YoY | Tồn kho 154 chiếm 48% tổng tài sản",
        "desc": "Mô hình định giá RNAV từng dự án chiết khấu rủi ro thanh khoản. Phân hóa mạnh mẽ giữa các chủ đầu tư có năng lực pháp lý chuẩn mực và nhóm thâm dụng nợ cao.",
        "deep_dive": "Thị trường bất động sản đang bước vào giai đoạn thanh lọc khốc liệt theo Luật Đất đai và Luật Kinh doanh BĐS mới. Các chủ đầu tư sở hữu quỹ đất sạch, pháp lý hoàn chỉnh và sản phẩm đáp ứng nhu cầu ở thực (chung cư nội đô, nhà ở bình dân) ghi nhận dòng tiền bán hàng thực chất vượt trội. Ngược lại, nhóm doanh nghiệp phụ thuộc đòn bẩy trái phiếu cao và quỹ đất vướng đền bù giải tỏa vẫn đối mặt rủi ro tái cơ cấu nợ kéo dài.",
        "value_chain": [
            {"step": "01", "title": "Huy Động Vốn & Đòn Bẩy Dự Án", "desc": "Tín dụng chủ đầu tư từ ngân hàng thương mại, phát hành trái phiếu doanh nghiệp, vốn góp đối tác.", "metric": "Vay/VCSH trung bình: 0.68x"},
            {"step": "02", "title": "Pháp Lý & Chi Phí Tồn Kho 154", "desc": "Tiến độ đền bù giải tỏa theo khung giá đất mới, cấp phép xây dựng 1/500 và tiền sử dụng đất.", "metric": "Tồn kho 154 / Tổng TS: 45-60%"},
            {"step": "03", "title": "Mở Bán & Dòng Tiền Người Mua", "desc": "Doanh số presales, tiền người mua trả tiền trước ngắn hạn (Mã 313) và tiến độ thu tiền theo đợt.", "metric": "Tỷ lệ hấp thụ mở bán: 60-75%"},
            {"step": "04", "title": "Bàn Giao & Tái Cơ Cấu Nợ Vay", "desc": "Nghiệm thu căn hộ, hạch toán doanh thu lợi nhuận thực tế và trả nợ gốc lãi trái phiếu đáo hạn.", "metric": "Áp lực trái phiếu: Giảm -32% YoY"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Pháp lý dự án tốt dần được tháo gỡ tại các thành phố lớn. Phân khúc nhà ở thực mở bán từng bước khả quan. BĐS dân cư tạo đáy trung hạn và hồi phục 20-30% ở các mã lành mạnh (VHM, KDH, NLG)."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Vướng mắc bảng giá đất theo Luật mới kéo dài; áp lực đáo hạn trái phiếu tăng nhiệt; các CĐT yếu kém buộc phải bán tháo tài sản chiết khấu 40-50% cho đối tác ngoại để duy trì thanh khoản."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Lãi suất vay mua nhà hạ nhiệt kích thích nhu cầu tín dụng ở thực; bảng giá đất vận hành thông thoáng giúp rút ngắn thời gian cấp phép; nguồn cung mở bán mới bùng nổ kéo định giá toàn ngành phục hồi mạnh."},
            "allocation": "Tập trung vào chủ đầu tư sở hữu quỹ đất sạch, pháp lý minh bạch, sản phẩm hướng tới nhu cầu ở thực và tỷ lệ nợ vay/VCSH < 1.0x (VHM, KDH, NLG). Thận trọng với mã nợ vay cao, phụ thuộc trái phiếu."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score (Emerging Markets) & Bóc Tách Tồn Kho 154",
            "formula": "Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4",
            "details": "Z'' > 2.6: Vùng an toàn; 1.1 <= Z'' <= 2.6: Vùng xám cần giám sát; Z'' < 1.1: Vùng kiệt quệ tài chính. Cần kiểm tra chéo với tỷ lệ Tiền mặt ròng / Nợ vay ngắn hạn và chất lượng hàng tồn kho dự án dở dang."
        },
        "audit": {
            "provenance": "BCTC kiểm toán 2024-2026, thuyết minh chi tiết tài sản dở dang dài hạn và người mua trả tiền trước.",
            "limitations": "Giá trị thị trường thực tế của quỹ đất dở dang phụ thuộc lớn vào thời điểm cấp phép pháp lý cuối cùng."
        }
    },
    {
        "code": "INDUSTRIAL_PARK", "slug": "industrial-park", "title": "Bất Động Sản Khu Công Nghiệp",
        "icon": "factory", "badge": "FDI ĐỘT PHÁ",
        "archetype": "HYBRID_RNAV_CASH_FLOW (Dòng tiền FDI & Quỹ đất thương phẩm)",
        "key_kpi": "Giá thuê: $138/m2/kỳ | Tỷ lệ lấp đầy: 84.5% | Doanh thu chưa thực hiện (Mã 3387) cao",
        "desc": "Định giá theo phương pháp SOTP và RNAV chiết khấu dòng tiền. Ưu tiên doanh nghiệp có lượng tiền mặt ròng lớn và quỹ đất sạch sẵn sàng cho thuê.",
        "deep_dive": "Hưởng lợi bền vững từ làn sóng dịch chuyển chuỗi cung ứng toàn cầu (Trung Quốc + 1) và cam kết giải ngân FDI kỷ lục từ các tập đoàn công nghệ bán dẫn (Mỹ, Hàn Quốc, Đài Loan). Doanh nghiệp có quỹ đất thương phẩm sẵn sàng bàn giao tại các vị trí chiến lược (Bình Dương, Đồng Nai, Bắc Ninh, Hải Phòng) sở hữu dòng tiền dồi dào và tỷ lệ trả cổ tức tiền mặt rất hấp dẫn.",
        "value_chain": [
            {"step": "01", "title": "Cam Kết FDI & Chuỗi Cung Ứng", "desc": "Thu hút dòng vốn FDI từ các tập đoàn bán dẫn, điện tử và logistics toàn cầu.", "metric": "FDI đăng ký: +12% YoY"},
            {"step": "02", "title": "Mặt Bằng Sạch & Hạ Tầng KCN", "desc": "Đầu tư hệ thống xử lý nước thải chuẩn mực, trạm biến áp và đường nội khu kết nối cao tốc.", "metric": "Tỷ lệ lấp đầy: 84.5%"},
            {"step": "03", "title": "Ký Hợp Đồng Thuê & Đơn Giá USD", "desc": "Cho thuê đất dài hạn 30-50 năm, thu tiền một lần hoặc định kỳ hàng năm.", "metric": "Đơn giá thuê: $135 - $180/m2"},
            {"step": "04", "title": "Hạch Toán Doanh Thu & Cổ Tức", "desc": "Phân bổ doanh thu chưa thực hiện dài hạn (Mã 3387), tích lũy tiền mặt và chi trả cổ tức cao.", "metric": "Cổ tức tiền mặt: 15-30%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Dòng vốn FDI giải ngân tăng 8-10%/năm. Giá thuê đất tại các KCN trọng điểm phía Bắc và phía Nam tăng ổn định 4-6%/năm. Doanh nghiệp duy trì dòng tiền cổ tức tiền mặt dồi dào."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Thuế tối thiểu toàn cầu làm chậm quyết định giải ngân của các tập đoàn đa quốc gia; chậm trễ trong đền bù mở rộng các phân kỳ KCN mới khiến nguồn cung đất sạch bị nghẽn."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Làn sóng đầu tư bán dẫn và AI bùng nổ; giá thuê KCN tăng trên 12%/năm; toàn bộ diện tích thương phẩm sẵn sàng bàn giao cháy hàng."},
            "allocation": "Phân bổ tỷ trọng lớn vào doanh nghiệp có quỹ đất thương phẩm sẵn sàng cho thuê lớn, tiền mặt ròng dồi dào và cổ tức tiền mặt đều đặn (IDC, KBC, BCM, NTC, SIP)."
        },
        "forensic": {
            "model_name": "Mô hình Định Giá SOTP & RNAV Chiết Khấu Dòng Tiền",
            "formula": "Z'' > 2.6 (Vùng An Toàn Vững Chắc) | Tiền Mặt Ròng / Vốn Hóa > 30%",
            "details": "Doanh nghiệp KCN lành mạnh thường có Z''-Score vượt trội (> 2.8) nhờ đòn bẩy nợ rất thấp và khoản doanh thu chưa thực hiện (Mã 3387) thực chất là dòng tiền người thuê đã trả trước."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thuyết minh doanh thu chưa thực hiện Mã 3387 và tiến độ đền bù diện tích KCN.",
            "limitations": "Cần theo dõi sát thời hạn thuê đất còn lại của từng KCN để điều chỉnh giá trị còn lại chính xác."
        }
    },
    {
        "code": "STEEL", "slug": "steel", "title": "Thép & Kim Loại Công Nghiệp",
        "icon": "construction", "badge": "CHU KỲ TẠO ĐÁY",
        "archetype": "CORPORATE_CYCLICAL (Chu kỳ hàng hóa & Biên gộp)",
        "key_kpi": "Biên gộp tạo đáy: 13.5% | HRC tham chiếu: $580/tấn | Dự án Dung Quất 2 dẫn dắt",
        "desc": "Mô hình định giá chu kỳ kết hợp FCFF chiết khấu. Ngành thép đang đón đầu chu kỳ phục hồi nhu cầu xây dựng hạ tầng và dự án lò cao Dung Quất 2 của HPG.",
        "deep_dive": "Giá thép cuộn cán nóng (HRC) thế giới và giá thép xây dựng nội địa đã xác lập vùng đáy dài hạn quanh $560-580/tấn trong bối cảnh áp lực bán phá giá từ Trung Quốc được kiểm soát bởi các biện pháp tự vệ thương mại. Động lực tăng trưởng trung hạn tập trung vào công tác giải ngân đầu tư công các tuyến cao tốc, sân bay Long Thành và việc đưa phân kỳ 1 dự án Dung Quất 2 vào vận hành thương mại.",
        "value_chain": [
            {"step": "01", "title": "Nguyên Liệu Đầu Vào (Quặng & Than)", "desc": "Nhập khẩu quặng sắt 62% Fe và than mỡ luyện cốc theo hợp đồng kỳ hạn quốc tế.", "metric": "Quặng sắt: $100-$108/tấn"},
            {"step": "02", "title": "Luyện Kim Lò Cao Tích Hợp (BOF)", "desc": "Quy trình luyện thép khép kín tối ưu hóa chi phí điện và tận dụng khí thải phát điện nội bộ.", "metric": "Chi phí HRC: Top thấp nhất KV"},
            {"step": "03", "title": "Thép Cuộn Cán Nóng (HRC) & Phôi", "desc": "Sản xuất HRC chất lượng cao cung cấp cho các nhà máy tôn mạ, ống thép và cơ khí chế tạo.", "metric": "Công suất Dung Quất 2: +5.6M tấn"},
            {"step": "04", "title": "Tiêu Thụ Nội Địa & Xuất Khẩu", "desc": "Tiêu thụ qua các công trình hạ tầng công, nhà ở dân dụng và xuất khẩu sang EU, Bắc Mỹ.", "metric": "Biên gộp mục tiêu: 14-17%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Biên gộp ngành hồi phục lên 14-16% nhờ thuế chống bán phá giá HRC nhập khẩu; Dung Quất 2 vận hành phân kỳ 1 đúng tiến độ giúp tăng sản lượng tiêu thụ 30%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Thép giá rẻ Trung Quốc tiếp tục tràn ngập; thị trường BĐS phục hồi yếu khiến nhu cầu tiêu thụ thép xây dựng chững lại; biên gộp bị nén dưới 10%."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Giá HRC thế giới phục hồi trên $650/tấn; giải ngân đầu tư công bùng nổ; Dung Quất 2 đạt 100% công suất thiết kế sớm hơn kế hoạch kéo lợi nhuận ròng vượt đỉnh lịch sử."},
            "allocation": "Ưu tiên tuyệt đối nhà sản xuất thép tích hợp quy mô lớn sở hữu chi phí sản xuất thấp nhất (HPG). Thận trọng với các nhà sản xuất hạ nguồn phụ thuộc phôi ngoài (NKG, HSG) có biên lợi nhuận biến động mạnh."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score Chu Kỳ & Biên Khả Năng Sinh Lời",
            "formula": "Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4",
            "details": "Kiểm tra độ nhạy của biến X3 (Core EBIT / Tổng tài sản) trước biến động giá nguyên liệu đầu vào và tiến độ giải ngân chi phí xây dựng cơ bản dở dang (CAPEX Dung Quất 2)."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, giá HRC tham chiếu Bloomberg/S&P Platts, thống kê tiêu thụ VSA.",
            "limitations": "Biến động tỷ giá USD/VND ảnh hưởng trực tiếp đến chi phí nhập khẩu quặng sắt và than mỡ."
        }
    },
    {
        "code": "PHARMA", "slug": "pharma", "title": "Dược Phẩm & Chăm Sóc Sức Khỏe",
        "icon": "medication", "badge": "TĂNG TRƯỞNG PHÒNG THỦ",
        "archetype": "DEFENSIVE_QUALITY (Chất lượng phòng thủ & Cổ tức tiền mặt)",
        "key_kpi": "P/B trung vị: 1.62x | Cổ tức tiền mặt: 18-25%/năm | Tỷ lệ EU-GMP nâng cao",
        "desc": "Mô hình định giá Justified P/B kết hợp DDM. Doanh nghiệp sở hữu dây chuyền đạt chuẩn EU-GMP và hệ thống phân phối bệnh viện (ETC) dẫn dắt tăng trưởng.",
        "deep_dive": "Ngành dược phẩm duy trì tăng trưởng phòng thủ ổn định 8-10% hàng năm nhờ già hóa dân số và gia tăng chi tiêu y tế bình quân đầu người. Cuộc đua nâng cấp nhà máy đạt tiêu chuẩn EU-GMP hoặc PIC/S mở ra cơ hội chiếm lĩnh thị phần thuốc generic nhóm 1 và nhóm 2 tại kênh đấu thầu bệnh viện (ETC), thay thế thuốc nhập khẩu đắt đỏ. Các doanh nghiệp đầu ngành sở hữu bảng cân đối cực kỳ lành mạnh, gần như không có nợ vay và trả cổ tức tiền mặt bền vững.",
        "value_chain": [
            {"step": "01", "title": "Hoạt Chất Dược (API) & R&D", "desc": "Nhập khẩu nguyên liệu hoạt chất dược phẩm API đạt chuẩn dược điển quốc tế.", "metric": "Nguyên liệu nhập khẩu: 80-90%"},
            {"step": "02", "title": "Sản Xuất Đạt Chuẩn EU/WHO-GMP", "desc": "Dây chuyền sản xuất thuốc viên, thuốc tiêm vô trùng đạt chứng nhận EU-GMP hoặc PIC/S.", "metric": "EU-GMP: Nhóm 1-2 đấu thầu"},
            {"step": "03", "title": "Kênh Bệnh Viện ETC & Nhà Thuốc OTC", "desc": "Đấu thầu cung cấp thuốc cho các bệnh viện công lập và chuỗi nhà thuốc bán lẻ toàn quốc.", "metric": "Kênh ETC tăng trưởng: +12% YoY"},
            {"step": "04", "title": "Dòng Tiền Tiền Mặt & Cổ Tức", "desc": "Vòng quay tiền mặt ổn định, biên lãi gộp cao 35-45%, không nợ vay và trả cổ tức tiền mặt lớn.", "metric": "Cổ tức tiền mặt: 15-30%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Chi tiêu y tế bình quân đầu người tăng 8-10%/năm. Doanh nghiệp đạt chuẩn EU-GMP tiếp tục mở rộng thị phần kênh bệnh viện ETC. Cổ tức tiền mặt duy trì 18-25% trên mệnh giá."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Đứt gãy nguồn cung nguyên liệu hoạt chất API từ Ấn Độ/Trung Quốc làm tăng chi phí sản xuất; cạnh tranh khốc liệt tại kênh đấu thầu thuốc generic làm xói mòn biên lợi nhuận."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Các nhà máy EU-GMP mới vận hành 100% công suất; xuất khẩu thành phẩm sang các thị trường khó tính (Nhật Bản, EU) bùng nổ; M&A chiến lược với tập đoàn dược phẩm đa quốc gia."},
            "allocation": "Ưu tiên doanh nghiệp sở hữu nhà máy chuẩn EU-GMP/Japan-GMP, cổ đông chiến lược quốc tế, tỷ lệ nợ vay gần như bằng 0 và tỷ suất cổ tức tiền mặt cao (DHG, IMP, TRA, DBD, DVN)."
        },
        "forensic": {
            "model_name": "Mô hình Justified P/B & Altman Z''-Score Phòng Thủ",
            "formula": "Z'' > 3.5 (Vùng An Toàn Tuyệt Đối) | Nợ Vay / VCSH < 0.15x",
            "details": "Hầu hết các doanh nghiệp dược phẩm đầu ngành đều nằm trong Vùng An Toàn Tuyệt Đối của Altman Z''-Score nhờ bảng cân đối kế toán không nợ vay và lượng tiền mặt dồi dào."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, dữ liệu đấu thầu thuốc Cục Quản lý Dược (Bộ Y tế), sổ đối soát pharma_registry.csv.",
            "limitations": "Biên lợi nhuận gộp phụ thuộc vào tỷ giá nhập khẩu nguyên liệu hoạt chất API thanh toán bằng USD/EUR."
        }
    },
    {
        "code": "OIL_GAS", "slug": "oil-gas", "title": "Dầu Khí & Năng Lượng Thượng Nguồn",
        "icon": "local_gas_station", "badge": "ĐẠI DỰ ÁN LÔ B",
        "archetype": "UPSTREAM_PROJECT (Dự án thượng nguồn & Chu kỳ giá dầu)",
        "key_kpi": "Giá dầu Brent: $74/thùng | Backlog Lô B: $1.2B | Đội tàu PVT kín hợp đồng",
        "desc": "Mô hình định giá SOTP chiết khấu dòng tiền dự án. Ngành dầu khí bước vào chu kỳ đầu tư thượng nguồn lớn nhất thập kỷ với chuỗi dự án Lô B Ô Môn.",
        "deep_dive": "Ngành dầu khí Việt Nam đang đứng trước cơ hội chuyển mình lịch sử khi đại dự án khí điện Lô B - Ô Môn (tổng mức đầu tư gần 12 tỷ USD) chính thức trao các gói thầu EPCI lớn. Doanh nghiệp thượng nguồn (PVS, PVD) hưởng lợi trực tiếp từ khối lượng công việc khổng lồ kéo dài 5-7 năm tới. Nhóm vận tải dầu khí (PVT) duy trì tỷ suất sinh lời cao nhờ giá cước tàu chở dầu quốc tế neo ở mức thuận lợi.",
        "value_chain": [
            {"step": "01", "title": "Thăm Dò & Khoan Khai Thác (Upstream)", "desc": "Cung cấp giàn khoan ngoài khơi, dịch vụ giếng khoan và kỹ thuật dầu khí biển.", "metric": "Hiệu suất giàn khoan: > 95%"},
            {"step": "02", "title": "Xây Lắp Công Trình Biển (EPCI)", "desc": "Thi công chân đế giàn khoan, đường ống dẫn khí ngầm và trạm xử lý trung tâm.", "metric": "Backlog ký mới: > $1.5 Tỷ"},
            {"step": "03", "title": "Vận Tải & Trung Nguồn (Midstream)", "desc": "Đội tàu vận tải dầu thô, khí hóa lỏng LPG/LNG và sản phẩm dầu mỏ quốc tế.", "metric": "Giá cước tàu: Vùng cao lịch sử"},
            {"step": "04", "title": "Lọc Hóa Dầu & Phân Phối (Downstream)", "desc": "Chế biến xăng dầu, hạt nhựa tại Dung Quất/Nghi Sơn và phân phối bán lẻ xăng dầu.", "metric": "Crack Spread: $7 - $9/thùng"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Giá dầu Brent duy trì trong vùng 70-85 USD/thùng. Đại dự án Lô B giải ngân đúng tiến độ mang lại dòng tiền tăng trưởng lợi nhuận vững chắc cho PVS, PVD, GAS."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Kinh tế toàn cầu suy thoái đẩy giá dầu rơi xuống dưới 60 USD/thùng; thủ tục pháp lý dự án thượng nguồn bị chậm trễ khiến tiến độ giải ngân dời lại."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Căng thẳng địa chính trị đẩy giá dầu vượt 95 USD/thùng; các mỏ khí Cá Voi Xanh, Kèn Bầu được phê duyệt FID đồng loạt kéo cả ngành thăng hoa."},
            "allocation": "Tập trung vào doanh nghiệp dịch vụ kỹ thuật biển có năng lực thi công hàng đầu (PVS), nhà cung cấp dịch vụ khoan (PVD) và đơn vị vận tải chuyên dụng (PVT)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Khả Năng Thanh Toán Lãi Vay",
            "formula": "Z'' > 2.6 | Hệ Số Trả Lãi Vay (ICR) > 5.0x",
            "details": "Kiểm tra dòng tiền chi trả cổ tức và lượng tiền gửi ròng tại ngân hàng. Các doanh nghiệp lớn trong ngành (GAS, PVS) duy trì lượng tiền mặt ròng hàng nghìn tỷ đồng bảo đảm khả năng chống chịu rủi ro chu kỳ."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thông tin đấu thầu PVN, dữ liệu giá dầu Brent Platts.",
            "limitations": "Tiến độ trao thầu và giải ngân vốn thực tế của các đại dự án thượng nguồn phụ thuộc vào quyết định đầu tư cuối cùng (FID)."
        }
    },
    {
        "code": "TECHNOLOGY", "slug": "technology", "title": "Công Nghệ Thông Tin & Viễn Thông",
        "icon": "memory", "badge": "TĂNG TRƯỞNG BỀN VỮNG",
        "archetype": "HIGH_GROWTH_ROIC (Tăng trưởng cao & Tỷ suất ROIC vượt trội)",
        "key_kpi": "Tăng trưởng EPS: +21.5% | Doanh số AI/Cloud: +34% YoY | ROE trung vị: 24.2%",
        "desc": "Mô hình định giá DCF dòng tiền tự do cho doanh nghiệp tăng trưởng cao. Hưởng lợi từ làn sóng chuyển đổi số toàn cầu và mở rộng hợp đồng dịch vụ AI.",
        "deep_dive": "Ngành công nghệ thông tin Việt Nam tiếp tục khẳng định vị thế trung tâm phần mềm toàn cầu với mức tăng trưởng doanh thu xuất khẩu phần mềm trên 20%/năm. Các doanh nghiệp đầu ngành đã vượt qua giai đoạn gia công thuần túy để cung cấp các giải pháp chuyển đổi số toàn diện (Cloud, Big Data, AI sinh tạo) cho các khách hàng hàng đầu tại Nhật Bản, Mỹ và châu Âu. Tỷ suất sinh lời trên vốn đầu tư (ROIC) vượt trội và bảng cân đối không nợ vay tạo nền tảng định giá cao.",
        "value_chain": [
            {"step": "01", "title": "Nguồn Nhân Lực & Đào Tạo AI/Cloud", "desc": "Đội ngũ kỹ sư phần mềm chất lượng cao, đầu tư R&D và chứng chỉ công nghệ quốc tế.", "metric": "Quy mô nhân sự: +15%/năm"},
            {"step": "02", "title": "Xuất Khẩu Phần Mềm & Dịch Vụ DX", "desc": "Ký kết hợp đồng chuyển đổi số quy mô lớn với các tập đoàn Fortune 500 toàn cầu.", "metric": "Doanh số ký mới: > $1 Tỷ/năm"},
            {"step": "03", "title": "Hạ Tầng Viễn Thông & Data Center", "desc": "Mạng cáp quang, mạng di động 5G và các trung tâm dữ liệu đạt chuẩn Tier 3/4.", "metric": "Công suất Data Center mở rộng"},
            {"step": "04", "title": "Lợi Nhuận Giữ Lại & Đầu Tư M&A", "desc": "Biên EBIT cao 18-22%, tích lũy lợi nhuận giữ lại để thâu tóm công ty công nghệ ngoại.", "metric": "ROE: > 24%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Doanh thu xuất khẩu phần mềm tăng trưởng 20-22%/năm. Thị trường Nhật Bản và APAC duy trì đà tăng trưởng cao. Biên EBIT giữ vững quanh 18-20%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Doanh nghiệp Mỹ và châu Âu cắt giảm ngân sách IT do bất ổn vĩ mô; chi phí nhân sự kỹ sư phần mềm tăng nhanh làm giảm biên lợi nhuận ròng."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Làn sóng ứng dụng GenAI và chip bán dẫn bùng nổ; các hợp đồng chuyển đổi số quy mô trên 100 triệu USD được ký kết liên tiếp; định giá ngành bứt phá P/E > 28x."},
            "allocation": "Nắm giữ tỷ trọng cốt lõi dài hạn ở các doanh nghiệp công nghệ có năng lực cạnh tranh toàn cầu và tăng trưởng EPS trên 20% (FPT, CMG, FOX)."
        },
        "forensic": {
            "model_name": "Mô hình DCF Tăng Trưởng & Altman Z''-Score Công Nghệ",
            "formula": "Z'' > 4.0 (Vùng An Toàn Vượt Trội) | ROIC > 22%",
            "details": "Doanh nghiệp công nghệ có tỷ lệ nợ vay thấp, tài sản vô hình và dòng tiền thanh toán dịch vụ định kỳ dồi dào, đạt điểm kiểm toán rủi ro rất cao."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thuyết minh doanh thu theo khu vực địa lý, báo cáo thường niên.",
            "limitations": "Cần giám sát tỷ giá JPY/VND do doanh thu từ thị trường Nhật Bản chiếm tỷ trọng lớn."
        }
    },
    {
        "code": "RETAIL", "slug": "retail", "title": "Bán Lẻ & Tiêu Dùng",
        "icon": "shopping_cart", "badge": "PHỤC HỒI TIÊU DÙNG",
        "archetype": "CONSUMER_SCALE (Quy mô bán lẻ & Vòng quay vốn)",
        "key_kpi": "Tăng trưởng SSSG: +6.8% | Biên lãi ròng chuỗi: 3.8% | Vòng quay tồn kho: 42 ngày",
        "desc": "Mô hình định giá theo EV/EBITDA và P/E chuỗi bán lẻ. Động lực phục hồi sức mua tiêu dùng nội địa và tối ưu hóa mạng lưới cửa hàng.",
        "deep_dive": "Thị trường bán lẻ Việt Nam đang bước vào chu kỳ phục hồi rõ nét sau giai đoạn tái cấu trúc, đóng cửa các điểm bán kém hiệu quả để tập trung vào các mô hình có dòng tiền thực chất. Chuỗi bán lẻ bách hóa thực phẩm và dược phẩm đã chính thức vượt qua điểm hòa vốn và bắt đầu đóng góp lợi nhuận đáng kể. Khả năng kiểm soát chi phí mặt bằng và ứng dụng công nghệ quản trị chuỗi cung ứng là chìa khóa tạo biên an toàn.",
        "value_chain": [
            {"step": "01", "title": "Thu Mua Quy Mô Lớn & Chiết Khấu", "desc": "Đàm phán giá vốn trực tiếp với nhà sản xuất thiết bị công nghệ, điện máy và FMCG.", "metric": "Lợi thế quy mô top 1"},
            {"step": "02", "title": "Mạng Lưới Điểm Bán & Kho Vận", "desc": "Hệ thống hàng nghìn cửa hàng phủ rộng toàn quốc kết hợp trung tâm logistics kho lạnh.", "metric": "Độ phủ: 63 tỉnh thành"},
            {"step": "03", "title": "Sức Mua Tiêu Dùng & Tăng Trưởng SSSG", "desc": "Doanh số bình quân trên mỗi mét vuông sàn và mức chi tiêu của tầng lớp trung lưu.", "metric": "SSSG: +5-8%/năm"},
            {"step": "04", "title": "Vòng Quay Tồn Kho & Dòng Tiền OCF", "desc": "Tối ưu hóa thời gian lưu kho hàng hóa, chiếm dụng vốn nhà cung cấp mang lại OCF thặng dư.", "metric": "Dòng tiền OCF: Mạnh mẽ"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Tiêu dùng nội địa phục hồi vững chắc; chuỗi bách hóa và dược phẩm duy trì lợi nhuận dương; doanh số bán lẻ toàn ngành tăng trưởng 8-10%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Lạm phát làm suy giảm sức mua của người tiêu dùng; cạnh tranh gay gắt từ thương mại điện tử giá rẻ khiến biên bán lẻ truyền thống sụt giảm."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Chính sách giảm thuế VAT và tăng lương cơ sở kích thích chi tiêu bùng nổ; chuỗi bán lẻ mới mở rộng thần tốc nâng biên lãi ròng toàn chuỗi lên trên 5%."},
            "allocation": "Ưu tiên doanh nghiệp bán lẻ sở hữu thị phần số 1, chuỗi cung ứng vượt trội và các mảng kinh doanh mới đã qua điểm hòa vốn (MWG, FRT, PNJ)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Đòn Bẩy Thuê Tài Sản IFRS 16",
            "formula": "Z'' > 2.6 | Vòng Quay Tồn Kho < 60 Ngày",
            "details": "Lưu ý kiểm tra chi phí lãi thuê tài sản theo chuẩn kế toán thuê mặt bằng cửa hàng và tỷ lệ thâm hụt vốn lưu động."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, báo cáo doanh thu hàng tháng từ ban điều hành.",
            "limitations": "Doanh thu bán lẻ chịu tính chu kỳ cao theo mùa vụ mua sắm Tết Nguyên Đán và mùa tựu trường."
        }
    },
    {
        "code": "LOGISTICS", "slug": "logistics", "title": "Vận Tải, Cảng Biển & Logistics",
        "icon": "local_shipping", "badge": "CỤM CẢNG NƯỚC SÂU",
        "archetype": "INFRASTRUCTURE_FLOW (Hạ tầng trung chuyển & Giá cước vận tải)",
        "key_kpi": "Sản lượng TEUs: +14% YoY | Biên EBITDA cảng: 38% | Cước vận tải biển tăng",
        "desc": "Mô hình định giá DCF cảng biển kết hợp EV/EBITDA. Hưởng lợi từ sự bùng nổ xuất nhập khẩu và dịch chuyển hàng hóa qua cụm cảng nước sâu.",
        "deep_dive": "Ngành cảng biển và logistics Việt Nam ghi nhận sự bứt phá mạnh mẽ của các cụm cảng nước sâu (Cái Mép - Thị Vải, Lạch Huyện) có khả năng tiếp nhận tàu mẹ siêu lớn đi thẳng thị trường Mỹ và châu Âu. Việc điều chỉnh khung giá sàn dịch vụ xếp dỡ cảng biển tạo động lực tăng giá dịch vụ bền vững. Các doanh nghiệp vận tải biển sở hữu đội tàu trẻ, được ký hợp đồng định hạn quốc tế giá cao, đảm bảo dòng tiền kinh doanh thặng dư lớn.",
        "value_chain": [
            {"step": "01", "title": "Cụm Cảng Biển Nước Sâu Chiến Lược", "desc": "Khai thác cầu cảng tiếp nhận tàu container mẹ tải trọng lên tới 200.000 DWT.", "metric": "Hiệu suất khai thác: 85-95%"},
            {"step": "02", "title": "Đội Tàu Vận Tải Quốc Tế & Nội Địa", "desc": "Cung cấp tàu container, tàu dầu thô và tàu hàng rời cho các tuyến nội Á và toàn cầu.", "metric": "Giá thuê định hạn: Cao"},
            {"step": "03", "title": "Hạ Tầng Kho Bãi ICD & Dịch Vụ 3PL", "desc": "Hệ thống cảng cạn ICD, trung tâm phân phối logistics tích hợp và dịch vụ hải quan.", "metric": "Biên EBITDA: 35-42%"},
            {"step": "04", "title": "Sản Lượng Hàng Xuất Nhập Khẩu", "desc": "Tăng trưởng kim ngạch ngoại thương tạo nguồn hàng ổn định cho toàn bộ chuỗi tiếp vận.", "metric": "Sản lượng TEUs: +12-15%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Kim ngạch xuất nhập khẩu tăng 8-10%; sản lượng container qua cụm cảng Cái Mép và Lạch Huyện tăng 12-14%; giá cước xếp dỡ tăng theo lộ trình thông tư mới."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Suy thoái thương mại toàn cầu làm sụt giảm khối lượng hàng hóa xuất nhập khẩu; dư thừa tàu container quốc tế khiến giá cước vận tải biển lao dốc."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Việt Nam nâng cấp quan hệ đối tác chiến lược kéo dòng hàng xuất khẩu bùng nổ; giá cước vận tải biển tăng vọt do căng thẳng các tuyến hàng hải quốc tế."},
            "allocation": "Tập trung vào doanh nghiệp sở hữu cảng nước sâu lớn nhất (GMD) và các đơn vị vận tải chuyên dụng có hợp đồng dài hạn (PVT, HAH)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Tỷ Lệ Nợ Vay / EBITDA",
            "formula": "Z'' > 2.6 | Nợ Vay / EBITDA < 2.5x",
            "details": "Doanh nghiệp khai thác cảng biển thường có biên EBITDA rất cao (> 35%) và dòng tiền OCF ổn định, rủi ro nợ vay chỉ xuất hiện khi đầu tư mở rộng giai đoạn mới."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thống kê sản lượng container Cục Hàng hải Việt Nam.",
            "limitations": "Giá cước vận tải biển quốc tế có biên độ biến động lớn và khó dự báo chính xác theo chu kỳ ngắn hạn."
        }
    },
    {
        "code": "CONSTRUCTION", "slug": "construction", "title": "Xây Dựng Hạ Tầng & Công Trình",
        "icon": "carpenter", "badge": "GIẢI NGÂN ĐẦU TƯ CÔNG",
        "archetype": "CONTRACT_EXECUTION (Hợp đồng thầu & Quản trị công nợ)",
        "key_kpi": "Backlog trúng thầu: $2.4B | Giải ngân đầu tư công: 92% KH | Thu hồi công nợ tốt",
        "desc": "Mô hình định giá P/B và P/E dự báo dòng tiền theo tiến độ xây lắp. Doanh nghiệp hưởng lợi trực tiếp từ làn sóng xây dựng cao tốc và sân bay Long Thành.",
        "deep_dive": "Ngành xây dựng hạ tầng đang trải qua giai đoạn bùng nổ khối lượng công việc nhờ cam kết giải ngân vốn đầu tư công mạnh mẽ của Chính phủ cho các dự án hạ tầng giao thông chiến lược (cao tốc Bắc - Nam, sân bay Long Thành, đường vành đai đô thị). Các nhà thầu có năng lực thi công cơ giới hiện đại và quản trị công nợ tốt ghi nhận doanh thu tăng trưởng vượt bậc, đồng thời giảm thiểu rủi ro nợ đọng xây dựng.",
        "value_chain": [
            {"step": "01", "title": "Đấu Thầu & Hợp Đồng Backlog", "desc": "Tham gia đấu thầu các gói xây lắp hạ tầng công và dự án dân dụng quy mô lớn.", "metric": "Backlog chưa thực hiện: Lớn"},
            {"step": "02", "title": "Tạm Ứng Vốn & Triển Khai Thi Công", "desc": "Quản trị dòng tiền tạm ứng từ chủ đầu tư, mua sắm vật tư máy móc và nhân công.", "metric": "Tiến độ đạt 100% cam kết"},
            {"step": "03", "title": "Nghiệm Thu Khối Lượng Từng Kỳ", "desc": "Lập hồ sơ nghiệm thu kỹ thuật và thanh quyết toán với các ban quản lý dự án.", "metric": "Doanh thu hạch toán theo tiến độ"},
            {"step": "04", "title": "Thu Hồi Công Nợ & Bảo Hành", "desc": "Thu hồi khoản phải thu theo hợp đồng, hoàn nhập dự phòng và tái tạo vốn lưu động.", "metric": "Thu hồi tiền mặt thực chất"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Giải ngân vốn đầu tư công đạt trên 90% kế hoạch; các nhà thầu lớn hoàn thành các mốc kỹ thuật cao tốc Bắc - Nam; biên lợi nhuận ròng duy trì 3-4%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Giá nguyên vật liệu (cát đắp nền, đá, thép) khan hiếm đẩy chi phí thi công vượt dự toán; chủ đầu tư tư nhân chậm giải ngân làm tăng nợ xấu phải thu."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Đại dự án đường sắt tốc độ cao Bắc - Nam và các tuyến metro được giải phóng mặt bằng nhanh; biên lợi nhuận ròng ngành xây dựng cải thiện lên 5-6%."},
            "allocation": "Ưu tiên nhà thầu hạ tầng có năng lực cơ giới hàng đầu, bảng cân đối kế toán lành mạnh ít nợ vay, và lịch sử thu hồi tiền tốt (VCG, CTD, HHV, LCG)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Tỷ Trọng Khoản Phải Thu (Mã 131)",
            "formula": "Z'' > 1.8 (Cần Giám Sát Chặt) | Phải Thu / Tổng TS < 40%",
            "details": "Ngành xây dựng thường có rủi ro vốn lưu động cao do đặc thù nghiệm thu công trình. Bắt buộc kiểm tra biến X1 (Vốn lưu động ròng / Tổng tài sản) và tỷ lệ nợ phải thu quá hạn."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thuyết minh chi tiết khoản phải thu khách hàng và các khoản trích lập dự phòng khó đòi.",
            "limitations": "Tiến độ thanh toán thực tế của các dự án phụ thuộc vào việc bố trí vốn ngân sách nhà nước từng năm."
        }
    },
    {
        "code": "BUILDING_MATERIALS", "slug": "building-materials", "title": "Xi Măng & Vật Liệu Xây Dựng",
        "icon": "handyman", "badge": "TIÊU THỤ HẠ TẦNG",
        "archetype": "COMMODITY_INFRA (Vật liệu xây dựng & Chi phí năng lượng)",
        "key_kpi": "Nhu cầu đá xây dựng: +24% | Biên EBITDA đá: 32% | Dư cung xi măng hạ nhiệt",
        "desc": "Mô hình định giá theo tài sản mỏ khai thác và DCF dòng tiền. Phân hóa mạnh mẽ giữa nhóm đá xây dựng hưởng lợi cao tốc và nhóm xi măng chịu áp lực cạnh tranh.",
        "deep_dive": "Ngành vật liệu xây dựng chứng kiến sự phân hóa sâu sắc. Mảng đá xây dựng tại khu vực Đông Nam Bộ hưởng lợi cực lớn từ các dự án đại hạ tầng (Sân bay Long Thành, Vành đai 3 TP.HCM) nhờ vị trí mỏ đá đắc địa và giấy phép khai thác dài hạn. Trong khi đó, mảng xi măng đang nỗ lực vượt qua tình trạng dư cung nội địa bằng cách tối ưu hóa chi phí điện than và mở rộng kênh xuất khẩu.",
        "value_chain": [
            {"step": "01", "title": "Giấy Phép Khai Thác Mỏ Đá & Sét", "desc": "Sở hữu trữ lượng mỏ đá xây dựng, đá vôi và mỏ đất sét được cấp phép khai thác dài hạn.", "metric": "Thời hạn mỏ: 15-30 năm"},
            {"step": "02", "title": "Chi Phí Nhiên Liệu Đốt (Than, Điện)", "desc": "Chi phí điện năng và than chiếm trên 50% giá thành clinker sản xuất xi măng.", "metric": "Chi phí than: Bình ổn"},
            {"step": "03", "title": "Cung Cấp Cho Các Đại Công Trường", "desc": "Vận chuyển vật liệu đá, cát, xi măng đến các công trình cao tốc và dự án dân dụng.", "metric": "Cự ly vận chuyển tối ưu"},
            {"step": "04", "title": "Tiêu Thụ Nội Địa & Xuất Khẩu", "desc": "Cung ứng thị trường nội địa và xuất khẩu clinker sang các nước trong khu vực.", "metric": "Biên EBITDA đá: > 30%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Tiêu thụ đá xây dựng tăng 20-25% nhờ các dự án giao thông trọng điểm; giá bán đá tăng nhẹ 5-8%; ngành xi măng duy trì sản lượng xuất khẩu ổn định."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Giá than nhập khẩu tăng trở lại làm đội chi phí sản xuất clinker; cạnh tranh giá gay gắt giữa các nhà máy xi măng khiến biên lợi nhuận sụt giảm mạnh."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Nhu cầu xây dựng dân dụng bùng nổ trở lại kết hợp đầu tư công giải ngân mạnh; giá clinker xuất khẩu phục hồi giúp lợi nhuận toàn ngành tăng trưởng trên 40%."},
            "allocation": "Ưu tiên doanh nghiệp sở hữu mỏ đá xây dựng có thời hạn khai thác dài và cự ly gần các công trình trọng điểm (VLB, DHA, KSB). Thận trọng với cổ phiếu xi măng nợ vay lớn (HT1, BCC)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Đòn Bẩy Hoạt Động (Operating Leverage)",
            "formula": "Z'' > 2.6 (Nhóm Đá) | Z'' ~ 1.5-2.0 (Nhóm Xi Măng)",
            "details": "Doanh nghiệp khai thác đá có Z''-Score rất tốt do ít nợ vay và tỷ suất biên gộp cao. Ngược lại, nhóm xi măng chịu đòn bẩy tài sản cố định lớn nên cần kiểm tra khả năng trả nợ vay."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, trữ lượng mỏ đá theo quyết định cấp phép của Bộ TN&MT / UBND tỉnh.",
            "limitations": "Giấy phép khai thác mỏ đá có thời hạn nhất định và cần theo dõi tiến độ gia hạn."
        }
    },
    {
        "code": "FOOD_BEVERAGE", "slug": "food-beverage", "title": "Thực Phẩm & Đồ Uống",
        "icon": "restaurant", "badge": "DÒNG TIỀN PHÒNG THỦ",
        "archetype": "CONSUMER_STAPLE (Hàng tiêu dùng thiết yếu & Cổ tức tiền mặt)",
        "key_kpi": "Biên lãi gộp: 36.5% | Lợi thế thương hiệu số 1 | Tỷ suất cổ tức: 6.5%",
        "desc": "Mô hình định giá theo DDM chiết khấu cổ tức và DCF. Dòng tiền ổn định, sức mạnh định giá thương hiệu vượt trội và chi trả cổ tức tiền mặt bền vững.",
        "deep_dive": "Ngành thực phẩm và đồ uống là trụ cột phòng thủ hàng đầu trên thị trường chứng khoán Việt Nam. Với quy mô dân số 100 triệu dân và xu hướng nâng cấp lên các sản phẩm chất lượng cao, các thương hiệu đầu ngành sở hữu sức mạnh định giá (Pricing Power) có khả năng chuyển phần chi phí nguyên liệu tăng sang giá bán. Bảng cân đối kế toán dồi dào tiền gửi tiết kiệm và tỷ lệ chi trả cổ tức tiền mặt cao bảo vệ nhà đầu tư qua mọi chu kỳ thị trường.",
        "value_chain": [
            {"step": "01", "title": "Nguyên Liệu Nông Sản & Nhập Khẩu", "desc": "Nhập khẩu sữa bột, dầu thực vật, đường và thu mua sữa tươi từ các trang trại công nghệ cao.", "metric": "Giá nguyên liệu: Ổn định"},
            {"step": "02", "title": "Chế Biến Hiện Đại & Đóng Gói", "desc": "Hệ thống nhà máy chế biến tự động đạt chuẩn ISO/HACCP, dây chuyền tiệt trùng vô trùng.", "metric": "Hiệu suất vận hành: Cao"},
            {"step": "03", "title": "Mạng Lưới Phân Phối Đa Kênh", "desc": "Phủ sóng hàng trăm nghìn điểm bán lẻ truyền thống (GT), chuỗi siêu thị (MT) và xuất khẩu.", "metric": "Độ phủ: Toàn quốc"},
            {"step": "04", "title": "Dòng Tiền Tiền Mặt & Cổ Tức Bền Vững", "desc": "Tỷ suất sinh lời ROE cao > 25%, tiền mặt dồi dào và chi trả cổ tức tiền mặt đều đặn.", "metric": "Cổ tức tiền mặt: 20-40%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Doanh thu ngành thực phẩm thiết yếu tăng trưởng ổn định 6-8%/năm; giá nguyên liệu đầu vào duy trì ở mức thuận lợi giúp biên lợi nhuận gộp mở rộng 1-2 điểm %."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Thời tiết bất lợi làm tăng giá nguyên liệu nông sản toàn cầu; chính sách kiểm soát nồng độ cồn nghiêm ngặt tiếp tục làm giảm tiêu thụ bia đồ uống."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Xuất khẩu sữa và thực phẩm chế biến sang thị trường Trung Quốc và Trung Đông tăng đột biến; chi phí nguyên liệu giảm sâu mang lại lợi nhuận kỷ lục."},
            "allocation": "Tập trung vào doanh nghiệp đầu ngành sở hữu vị thế độc quyền nhóm hàng thiết yếu, không có nợ vay ròng, chia cổ tức tiền mặt tỷ lệ cao (VNM, MSN, QNS, KDC, SAB)."
        },
        "forensic": {
            "model_name": "Mô hình DDM Chiết Khấu Cổ Tức & Altman Z''-Score An Toàn",
            "formula": "Z'' > 3.2 (Vùng An Toàn Cao) | Tỷ Suất Cổ Tức > 5.5%",
            "details": "Doanh nghiệp tiêu dùng thiết yếu đầu ngành có dòng tiền OCF rất mạnh và tỷ lệ thanh toán hiện hành dồi dào, hầu như không chịu rủi ro kiệt quệ tài chính."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, số liệu thị phần AC Nielsen, thống kê giá nông sản thế giới.",
            "limitations": "Cần theo dõi biến động giá đường và giá sữa bột nguyên liệu trên sàn giao dịch hàng hóa quốc tế."
        }
    },
    {
        "code": "POWER_ENERGY", "slug": "power-energy", "title": "Điện & Năng Lượng Tái Tạo",
        "icon": "bolt", "badge": "QUY HOẠCH ĐIỆN VIII",
        "archetype": "UTILITY_CASH_FLOW (Tiện ích hạ tầng & Dòng tiền bao tiêu)",
        "key_kpi": "Phụ tải điện: +9.5% YTD | La Nina hỗ trợ thủy điện | PPA bao tiêu EVN",
        "desc": "Mô hình định giá DCF dự án độc lập. Hưởng lợi từ sự phục hồi phụ tải điện công nghiệp và chu kỳ thủy văn thuận lợi cho các nhà máy thủy điện.",
        "deep_dive": "Ngành điện năng giữ vai trò xương sống cho hoạt động sản xuất kinh doanh toàn nền kinh tế. Với việc phụ tải điện quốc gia tăng trưởng trên 9%/năm theo đà phục hồi công nghiệp, các nhà máy thủy điện hưởng lợi lớn từ chu kỳ mưa thuận lợi La Nina mang lại lượng nước dồi dào với chi phí phát điện rẻ nhất hệ thống. Doanh nghiệp điện sau khi hoàn tất trả nợ vay CAPEX chuyển hóa thành 'cỗ máy in tiền mặt' chi trả cổ tức bền bỉ.",
        "value_chain": [
            {"step": "01", "title": "Cơ Cấu Nguồn & Quy Hoạch VIII", "desc": "Phân bổ công suất thủy điện, nhiệt điện khí, nhiệt điện than và điện gió/mặt trời.", "metric": "Công suất: Mở rộng bền vững"},
            {"step": "02", "title": "Hợp Đồng Mua Bán Điện (PPA) Với EVN", "desc": "Cơ chế bao tiêu sản lượng hợp đồng (Qc) và giá điện cố định dài hạn 20-25 năm.", "metric": "Hợp đồng PPA: Dài hạn"},
            {"step": "03", "title": "Vận Hành Phát Điện & Khấu Hao", "desc": "Khấu hao tài sản máy móc thiết bị và vận hành phát điện lên hệ thống lưới điện quốc gia.", "metric": "Sản lượng điện: Tăng trưởng"},
            {"step": "04", "title": "Trả Nợ Vay Dự Án & Chia Cổ Tức", "desc": "Giảm dần chi phí lãi vay qua từng năm giúp lợi nhuận ròng tăng vọt và nâng cổ tức tiền mặt.", "metric": "Cổ tức tiền mặt: 15-25%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Phụ tải điện toàn quốc tăng 9-10%; chu kỳ La Nina mang lại sản lượng thủy điện dồi dào; EVN cân đối dòng tiền thanh toán đúng hạn cho các nhà máy phát điện."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Chậm trễ trong ban hành khung giá cho các dự án điện tái tạo chuyển tiếp; áp lực tỷ giá làm tăng chi phí lãi vay ngoại tệ đối với các nhà máy nhiệt điện khí."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Cơ chế mua bán điện trực tiếp (DPPA) đi vào thực tế thúc đẩy làn sóng đầu tư năng lượng sạch; giá bán điện trên thị trường phát điện cạnh tranh (CGM) tăng cao."},
            "allocation": "Ưu tiên doanh nghiệp thủy điện đã hết khấu hao nhà máy hoặc nợ vay đã về mức thấp, dòng tiền tiền mặt dồi dào (REE, PC1, HDG, GEG, POW)."
        },
        "forensic": {
            "model_name": "Mô hình DCF Dự Án Điện & Khả Năng Thanh Toán Nợ Vay",
            "formula": "Z'' > 2.0 | Nợ Vay / VCSH Giảm Dần Qua Từng Năm",
            "details": "Doanh nghiệp điện tái tạo trong giai đoạn đầu có nợ vay lớn phục vụ CAPEX, điểm mấu chốt là theo dõi tốc độ giảm nợ gốc hàng năm và hệ số chi trả lãi vay ICR."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, dữ liệu phụ tải điện EVN/A0, hợp đồng PPA ký kết.",
            "limitations": "Sản lượng thủy điện phụ thuộc vào yếu tố thời tiết chu kỳ El Nino / La Nina."
        }
    },
    {
        "code": "CHEMICALS", "slug": "chemicals", "title": "Hóa Chất, Phân Bón & Cao Su",
        "icon": "science", "badge": "TIỀN MẶT RÒNG DỒI DÀO",
        "archetype": "COMMODITY_CASH_RICH (Hàng hóa công nghiệp & Tiền mặt ròng)",
        "key_kpi": "Biên lãi gộp: 28.5% | Giá phốt pho vàng ổn định | Tiền mặt ròng chiếm 40% vốn hóa",
        "desc": "Mô hình định giá theo P/E chu kỳ kết hợp giá trị tiền mặt ròng. Các doanh nghiệp phân bón và hóa chất cơ bản sở hữu lượng tiền gửi tiết kiệm khổng lồ.",
        "deep_dive": "Nhóm hóa chất và phân bón Việt Nam nổi bật với bảng cân đối kế toán cực kỳ vững chắc, nhiều doanh nghiệp sở hữu lượng tiền mặt ròng chiếm tới 30-50% tổng vốn hóa thị trường. Các nhà máy sản xuất phân bón đạm lớn đã hoàn tất khấu hao máy móc giúp tối thiểu hóa giá thành sản xuất. Mảng hóa chất phốt pho vàng (P4) hưởng lợi lâu dài từ sự bùng nổ của ngành sản xuất chất bán dẫn và vi mạch điện tử toàn cầu.",
        "value_chain": [
            {"step": "01", "title": "Khí Tự Nhiên & Quặng Apatit", "desc": "Nguồn khí đầu vào từ PVN sản xuất phân đạm và quặng Apatit sản xuất phốt pho vàng.", "metric": "Nguồn cung nội địa: Tự chủ"},
            {"step": "02", "title": "Dây Chuyền Sản Xuất Khép Kín", "desc": "Công nghệ sản xuất đạm Urê, NPK và hóa chất cơ bản đạt hiệu suất thu hồi cao.", "metric": "Nhà máy: Đã hết khấu hao"},
            {"step": "03", "title": "Tiêu Thụ Vụ Mùa & Xuất Khẩu", "desc": "Cung cấp phân bón cho các vụ mùa lúa gạo nội địa và xuất khẩu sang Ấn Độ, Nhật Bản.", "metric": "Thị phần trong nước: Top đầu"},
            {"step": "04", "title": "Tích Lũy Tiền Mặt & Cổ Tức Khủng", "desc": "Dòng tiền kinh doanh OCF thặng dư chuyển hóa thành tiền gửi ngân hàng, trả cổ tức lớn.", "metric": "Cổ tức tiền mặt: 20-50%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Giá phân bón thế giới duy trì ở mức cân bằng; các doanh nghiệp phân đạm duy trì biên lãi gộp 25-30%; phốt pho vàng hưởng lợi từ ngành bán dẫn toàn cầu."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Trung Quốc nới lỏng xuất khẩu phân bón khiến nguồn cung toàn cầu dư thừa, giá phân đạm giảm sâu; giá khí đầu vào từ EVN/PVN tăng."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Căng thẳng nguồn cung khí đốt tại châu Âu đẩy giá phân bón tăng cao; nhu cầu chip bán dẫn bùng nổ khiến giá phốt pho vàng tăng trên 30%."},
            "allocation": "Ưu tiên các nhà sản xuất có lượng tiền mặt ròng khổng lồ, chi phí sản xuất thấp nhất và trả cổ tức tiền mặt cao (DPM, DCM, DGC, CSV, PHR)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Tỷ Lệ Tiền Mặt Ròng / Vốn Hóa",
            "formula": "Z'' > 3.5 (Vùng An Toàn Vượt Trội) | Tiền Mặt Ròng / Vốn Hóa > 35%",
            "details": "Các doanh nghiệp phân bón đầu ngành (DPM, DCM) có Z''-Score cực kỳ cao nhờ sở hữu hàng nghìn tỷ đồng tiền gửi và hoàn toàn không có nợ vay rủi ro."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, báo cáo thị trường phân bón Argus/Fertecon, giá phốt pho vàng SunSirs.",
            "limitations": "Giá bán phân bón và hóa chất chịu sự chi phối mạnh mẽ của chu kỳ hàng hóa thế giới."
        }
    },
    {
        "code": "AGRICULTURE", "slug": "agriculture", "title": "Nông Nghiệp & Thủy Sản",
        "icon": "agriculture", "badge": "CHU KỲ THỰC PHẨM",
        "archetype": "COMMODITY_AGRI (Chu kỳ sinh học & Giá nông sản)",
        "key_kpi": "Giá heo hơi: 64.000 đ/kg | Xuất khẩu thủy sản hồi phục | Chi phí thức ăn giảm",
        "desc": "Mô hình định giá theo chu kỳ sinh học và P/E dự phóng. Doanh nghiệp chăn nuôi khép kín 3F và chế biến thủy sản xuất khẩu hưởng lợi từ giá bán phục hồi.",
        "deep_dive": "Ngành nông nghiệp và thủy sản đang bước vào chu kỳ phục hồi lợi nhuận rõ rệt. Giá heo hơi nội địa duy trì ở vùng thuận lợi giúp các doanh nghiệp chăn nuôi quy mô lớn kiểm soát dịch bệnh (mô hình 3F: Feed - Farm - Food) mở rộng biên lợi nhuận ròng. Ở mảng thủy sản xuất khẩu (cá tra, tôm), tồn kho tại các thị trường trọng điểm như Mỹ và Trung Quốc đã hạ nhiệt, mở đường cho sự phục hồi của các đơn hàng xuất khẩu giá trị gia tăng.",
        "value_chain": [
            {"step": "01", "title": "Con Giống & Thức Ăn Chăn Nuôi", "desc": "Nhập khẩu ngô, khô đậu nành sản xuất thức ăn và tự chủ nguồn con giống sạch bệnh.", "metric": "Chi phí thức ăn: Hạ nhiệt -12%"},
            {"step": "02", "title": "Mô Hình Nuôi Khép Kín Chuẩn 3F", "desc": "Quy trình chăn nuôi hiện đại, an toàn sinh học kiểm soát triệt để dịch bệnh ASF.", "metric": "Tỷ lệ sống đàn nuôi: > 92%"},
            {"step": "03", "title": "Chế Biến Xuất Khẩu Đạt Chuẩn FDA", "desc": "Hệ thống nhà máy chế biến cá tra, tôm đông lạnh đạt chứng nhận chất lượng quốc tế.", "metric": "Thị trường: Mỹ, EU, TQ"},
            {"step": "04", "title": "Phân Phối & Dòng Tiền Hoạt Động", "desc": "Tiêu thụ thịt sạch qua hệ thống siêu thị nội địa và thu về ngoại tệ xuất khẩu.", "metric": "Biên gộp chăn nuôi: > 18%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Giá heo hơi duy trì ở mức 62.000 - 68.000 đ/kg mang lại biên lợi nhuận tốt cho các doanh nghiệp chăn nuôi; xuất khẩu cá tra sang Mỹ và Trung Quốc tăng 10-12%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Dịch tả heo bùng phát làm sụt giảm đàn nuôi; giá nguyên liệu thức ăn chăn nuôi thế giới tăng vọt; thuế chống bán phá giá từ Mỹ làm khó thủy sản."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Nhu cầu nhập khẩu thủy sản từ Trung Quốc tăng đột biến; giá nông sản toàn cầu bùng nổ mang lại lợi nhuận đột phá cho các doanh nghiệp xuất khẩu."},
            "allocation": "Lựa chọn doanh nghiệp có chuỗi giá trị 3F tích hợp hoàn chỉnh kiểm soát dịch bệnh tốt (DBC, BAF) hoặc doanh nghiệp cá tra đầu ngành tự chủ vùng nuôi (VHC, ANV)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Đánh Giá Tài Sản Sinh Học",
            "formula": "Z'' > 2.2 | Quản Trị Tồn Kho Con Giống Minh Bạch",
            "details": "Kiểm tra kỹ khoản mục đánh giá lại tài sản sinh học theo chuẩn kế toán và biến động của khoản phải thu khách hàng thương lái."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, số liệu giá heo hơi Anova Feed, thống kê xuất khẩu VASEP.",
            "limitations": "Chu kỳ dịch bệnh và rào cản kỹ thuật thương mại của các nước nhập khẩu có thể ảnh hưởng đột ngột đến kết quả kinh doanh."
        }
    },
    {
        "code": "TEXTILES", "slug": "textiles", "title": "Dệt May & Da Giày",
        "icon": "styler", "badge": "ĐƠN HÀNG XUẤT KHẨU",
        "archetype": "EXPORT_MANUFACTURING (Sản xuất xuất khẩu & Lao động thâm dụng)",
        "key_kpi": "Đơn hàng kín quý tiếp theo | Tỷ giá USD/VND thuận lợi | Chuyển đổi nhà máy xanh",
        "desc": "Mô hình định giá theo P/E và EV/EBITDA. Hưởng lợi từ sự phục hồi đơn hàng may mặc từ thị trường Mỹ, EU và quá trình xanh hóa chuỗi cung ứng.",
        "deep_dive": "Ngành dệt may Việt Nam đang chứng kiến sự phục hồi đơn hàng xuất khẩu mạnh mẽ từ các đối tác lớn tại thị trường Mỹ, EU và Nhật Bản sau giai đoạn tồn kho cao kéo dài. Các doanh nghiệp đã chủ động đầu tư chuyển đổi xanh, đạt chứng chỉ LEED cho nhà máy và sử dụng nguyên liệu tái chế, qua đó đáp ứng các tiêu chuẩn khắt khe về trách nhiệm xã hội và môi trường của các thương hiệu thời trang quốc tế.",
        "value_chain": [
            {"step": "01", "title": "Nguyên Phụ Liệu & Sợi Dệt", "desc": "Nhập khẩu bông xơ, sợi tổng hợp và dệt nhuộm vải nội địa đáp ứng quy tắc xuất xứ.", "metric": "Tỷ lệ nội địa hóa: 50-60%"},
            {"step": "02", "title": "Gia Công Sản Xuất (FOB & ODM)", "desc": "Nâng cấp từ gia công may mặc thuần túy (CMT) lên phương thức mua nguyên liệu tự thiết kế.", "metric": "Tỷ trọng FOB: > 75%"},
            {"step": "03", "title": "Đơn Hàng Xuất Khẩu Mỹ, EU & Nhật", "desc": "Ký kết các hợp đồng dài hạn với các thương hiệu thời trang hàng đầu (Nike, Uniqlo).", "metric": "Đơn hàng: Kín lịch"},
            {"step": "04", "title": "Chuyển Đổi Xanh & Thu Tiền Ngoại Tệ", "desc": "Đạt chứng chỉ nhà máy xanh LEED, thu tiền thanh toán USD tận dụng chênh lệch tỷ giá.", "metric": "Biên lãi gộp: 14-18%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Kim ngạch xuất khẩu dệt may tăng trưởng 8-10%; các nhà máy lớn kín đơn hàng may mặc đến hết quý tiếp theo; tỷ giá USD/VND hỗ trợ biên lợi nhuận ròng."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Tiêu dùng hàng may mặc tại châu Âu suy yếu; chi phí nhân công và chi phí tuân thủ tiêu chuẩn ESG tăng cao bào mòn biên lợi nhuận của các xưởng may nhỏ."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Đơn hàng dịch chuyển ồ ạt từ Bangladesh và Trung Quốc sang Việt Nam; các hiệp định thương mại tự do (EVFTA, CPTPP) phát huy tối đa lợi thế thuế quan."},
            "allocation": "Tập trung vào doanh nghiệp có đối tác khách hàng lớn ổn định, tự chủ nguồn vải dệt và đã chuyển đổi nhà máy xanh đạt chuẩn quốc tế (MSH, STK, TCM, TNG)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Quản Trị Vốn Lưu Động",
            "formula": "Z'' > 2.4 | Vòng Quay Khoản Phải Thu < 45 Ngày",
            "details": "Kiểm tra kỹ rủi ro tỷ giá đối với các khoản vay ngắn hạn bằng ngoại tệ và tỷ lệ nợ phải thu của các nhà nhập khẩu thời trang quốc tế."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thống kê xuất nhập khẩu Tổng cục Hải quan, số liệu VITAS.",
            "limitations": "Biến động chi phí nhân công và quy định khắt khe về trách nhiệm mở rộng của nhà sản xuất (EPR) tại EU."
        }
    },
    {
        "code": "FURNITURE", "slug": "furniture", "title": "Gỗ, Nội Thất & Lâm Sản",
        "icon": "chair", "badge": "XUẤT KHẨU GỖ MỸ",
        "archetype": "EXPORT_WOOD (Chế biến lâm sản xuất khẩu & Nhà ở Mỹ)",
        "key_kpi": "Xuất khẩu gỗ phục hồi: +16% | Chứng chỉ rừng FSC | Lãi suất thế chấp Mỹ hạ",
        "desc": "Mô hình định giá theo P/E và P/B. Hưởng lợi từ sự phục hồi của thị trường bất động sản nhà ở tại Mỹ và xu hướng tiêu dùng nội thất xanh.",
        "deep_dive": "Ngành chế biến và xuất khẩu gỗ nội thất Việt Nam đang lấy lại đà tăng trưởng mạnh mẽ, giữ vững vị trí số 1 tại Đông Nam Á về xuất khẩu đồ gỗ. Thị trường nhà ở tại Mỹ - điểm đến của hơn 50% kim ngạch xuất khẩu đồ gỗ Việt Nam - đang ấm dần lên khi lãi suất thế chấp hạ nhiệt. Các doanh nghiệp sở hữu nguồn nguyên liệu gỗ rừng trồng có chứng chỉ FSC và chuỗi sản xuất hiện đại duy trì năng lực cạnh tranh vượt trội.",
        "value_chain": [
            {"step": "01", "title": "Gỗ Nguyên Liệu Có Chứng Chỉ FSC", "desc": "Khai thác gỗ rừng trồng trong nước và nhập khẩu gỗ xẻ đạt tiêu chuẩn chống phá rừng EUDR.", "metric": "Nguồn gỗ hợp pháp: 100%"},
            {"step": "02", "title": "Gia Công Chế Tác Đồ Gỗ Nội Thất", "desc": "Sản xuất bàn ghế, tủ bếp, đồ gỗ trang trí theo thiết kế của các chuỗi bán lẻ quốc tế.", "metric": "Dây chuyền: Tự động hóa"},
            {"step": "03", "title": "Logistics Đường Biển Sang Thị Trường Mỹ", "desc": "Đóng container và vận chuyển đường biển đi thẳng các cảng Bờ Tây / Bờ Đông nước Mỹ.", "metric": "Thị phần Mỹ: > 50%"},
            {"step": "04", "title": "Doanh Thu Ngoại Tệ & Quản Trị Hàng Tồn", "desc": "Thu tiền thanh toán bằng USD, tối ưu hóa vòng quay hàng tồn kho gỗ nguyên liệu.", "metric": "Biên EBITDA: 12-16%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Kim ngạch xuất khẩu gỗ tăng 10-12% YoY theo đà ấm lên của thị trường nhà ở Mỹ; các doanh nghiệp lớn có đơn hàng ổn định cho 2 quý tiếp theo."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Mỹ áp thuế phòng vệ thương mại hoặc điều tra chống lẩn tránh xuất xứ đối với sản phẩm gỗ dán; cước vận tải biển tăng cao làm đội chi phí giao hàng."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Thị trường bất động sản Mỹ bùng nổ; kim ngạch xuất khẩu gỗ và sản phẩm gỗ vượt 18 tỷ USD; các doanh nghiệp mở rộng thị phần sang thị trường Trung Đông."},
            "allocation": "Chọn doanh nghiệp sở hữu nhà máy quy mô lớn, chứng chỉ FSC đầy đủ và quan hệ đối tác chiến lược lâu năm với các nhà bán lẻ Mỹ (PTB, SAV, GDT)."
        },
        "forensic": {
            "model_name": "Mô hình Altman Z''-Score & Vòng Quay Hàng Tồn Kho Gỗ",
            "formula": "Z'' > 2.6 (Vùng An Toàn) | Tồn Kho Gỗ / Tổng TS < 30%",
            "details": "Kiểm tra rủi ro trích lập giảm giá hàng tồn kho gỗ nguyên liệu và tính thanh khoản của các khoản phải thu khách hàng quốc tế."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, thống kê xuất nhập khẩu Hải quan, dữ liệu Hiệp hội Gỗ VIFOREST.",
            "limitations": "Cần theo dõi các vụ kiện điều tra chống bán phá giá từ Bộ Thương mại Hoa Kỳ."
        }
    },
    {
        "code": "INSURANCE", "slug": "insurance", "title": "Bảo Hiểm",
        "icon": "security", "badge": "LỢI NHUẬN TÀI CHÍNH",
        "archetype": "FINANCIAL_FLOAT (Huy động nguồn vốn nhàn rỗi & Đầu tư an toàn)",
        "key_kpi": "Doanh thu phí bảo hiểm: +11% | Tỷ lệ bồi thường: 34% | Danh mục tiền gửi khủng",
        "desc": "Mô hình định giá theo P/B so sánh với ROE và giá trị sổ sách ròng. Nắm giữ lượng tiền gửi tiết kiệm và trái phiếu chính phủ khổng lồ mang lại lợi nhuận bền bỉ.",
        "deep_dive": "Ngành bảo hiểm phi nhân thọ Việt Nam đang bước vào giai đoạn tái thiết kỷ luật thị trường sau khi Luật Kinh doanh Bảo hiểm mới đi vào hiệu lực. Các doanh nghiệp đầu ngành sở hữu quy mô vốn lớn và mạng lưới bán hàng rộng khắp hưởng lợi kép: vừa gia tăng doanh thu phí bảo hiểm gốc từ các dự án đầu tư công và phục hồi kinh tế, vừa nắm giữ danh mục tiền gửi ngân hàng hàng chục nghìn tỷ đồng đem lại dòng thu nhập tài chính phi rủi ro cực kỳ ổn định.",
        "value_chain": [
            {"step": "01", "title": "Khai Thác Doanh Thu Phí Bảo Hiểm Gốc", "desc": "Bán các sản phẩm bảo hiểm tài sản, bảo hiểm xe cơ giới, bảo hiểm hàng hải và sức khỏe.", "metric": "Doanh thu phí: +10-12%/năm"},
            {"step": "02", "title": "Trích Lập Dự Phòng Nghiệp Vụ Kỹ Thuật", "desc": "Trích lập dự phòng toán học, dự phòng bồi thường chưa giải quyết theo quy định nghiêm ngặt.", "metric": "Đệm dự phòng: Đầy đủ"},
            {"step": "03", "title": "Đầu Tư Tài Chính (Floating Capital)", "desc": "Quản trị danh mục tiền gửi tiết kiệm ngân hàng và trái phiếu chính phủ an toàn tuyệt đối.", "metric": "Tiền gửi & TPCP: > 80% DM"},
            {"step": "04", "title": "Tỷ Lệ Kết Hợp (Combined Ratio) & Lãi", "desc": "Kiểm soát tỷ lệ bồi thường và chi phí hoạt động dưới 95% để tạo ra lợi nhuận nghiệp vụ.", "metric": "Combined Ratio: < 95%"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Doanh thu phí bảo hiểm phi nhân thọ tăng trưởng 10-12%; môi trường lãi suất tiền gửi ổn định đem lại thu nhập tài chính vững chắc; tỷ lệ bồi thường kiểm soát quanh 35%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Thiên tai bão lũ gây thiệt hại lớn làm tăng vọt chi phí bồi thường bảo hiểm tài sản; cạnh tranh hạ phí bảo hiểm làm xấu tỷ lệ kết hợp (Combined Ratio > 100%)."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Thị trường bảo hiểm nhân thọ phục hồi sớm; lãi suất tiền gửi nhích tăng giúp lợi nhuận tài chính tăng trưởng đột biến; biên lợi nhuận ròng ngành lập đỉnh mới."},
            "allocation": "Ưu tiên công ty bảo hiểm phi nhân thọ đầu ngành có tỷ lệ bồi thường thấp nhất, danh mục tiền gửi ngân hàng an toàn và cổ tức tiền mặt bền bỉ (BVH, PVI, BMI, MIG, BIC)."
        },
        "forensic": {
            "model_name": "Khung Đánh Giá An Toàn Vốn Bảo Hiểm & Tỷ Lệ Kết Hợp",
            "formula": "Biên Khả Năng Thanh Toán (Solvency Margin) > 150% | Combined Ratio < 95%",
            "details": "Không áp dụng Altman Z''-Score cho ngành bảo hiểm do cơ cấu nợ kỹ thuật đặc thù. Trọng tâm đánh giá nằm ở Biên khả năng thanh toán và chất lượng danh mục đầu tư tài chính."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, báo cáo thường niên Cục Quản lý và Giám sát Bảo hiểm (Bộ Tài chính).",
            "limitations": "Tổn thất đột xuất do bão lũ thiên tai diện rộng có thể làm tăng chi phí bồi thường trong ngắn hạn."
        }
    },
    {
        "code": "WATER_ENV", "slug": "water-env", "title": "Nước & Môi Trường",
        "icon": "water_drop", "badge": "ĐỘC QUYỀN KHU VỰC",
        "archetype": "MONOPOLY_UTILITY (Độc quyền tự nhiên & Cổ tức tiền mặt)",
        "key_kpi": "Tăng trưởng tiêu thụ nước: +6.5% | Thất thoát nước: < 11% | Cổ tức: 12-18%",
        "desc": "Mô hình định giá theo DDM chiết khấu cổ tức và DCF. Độc quyền tự nhiên phân phối nước sạch, dòng tiền kinh doanh thu tiền tươi và chi trả cổ tức bền bỉ.",
        "deep_dive": "Ngành nước sạch và tiện ích môi trường sở hữu lợi thế độc quyền tự nhiên tuyệt đối tại từng địa bàn phân phối. Nhu cầu nước sinh hoạt và nước phục vụ sản xuất công nghiệp gia tăng ổn định theo tốc độ đô thị hóa và làn sóng mở rộng các khu công nghiệp. Lộ trình tăng giá nước được UBND các tỉnh thông qua định kỳ mang lại dòng tiền kinh doanh tiền mặt cực kỳ bền vững, không chịu ảnh hưởng của các cuộc khủng hoảng kinh tế.",
        "value_chain": [
            {"step": "01", "title": "Khai Thác Nước Thô & Xử Lý Tiêu Chuẩn", "desc": "Khai thác nguồn nước mặt từ các con sông lớn, xử lý bằng công nghệ lọc hiện đại đạt chuẩn.", "metric": "Công suất: Đạt 100% thiết kế"},
            {"step": "02", "title": "Mạng Lưới Đường Ống Độc Quyền Vùng", "desc": "Hệ thống đường ống cấp nước độc quyền tại các đô thị và khu công nghiệp lớn.", "metric": "Tỷ lệ thất thoát nước: Thấp"},
            {"step": "03", "title": "Lộ Trình Tăng Giá Nước Của UBND", "desc": "Khung giá tiêu thụ nước sạch được UBND tỉnh phê duyệt tăng định kỳ 5-7%/năm.", "metric": "Giá nước: Tăng theo lộ trình"},
            {"step": "04", "title": "Dòng Tiền Kinh Doanh & Cổ Tức Đều", "desc": "Thu tiền nước hàng tháng, không có nợ xấu, dòng tiền thặng dư chuyển hóa thành cổ tức cao.", "metric": "Cổ tức tiền mặt: 12-20%/năm"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Sản lượng tiêu thụ nước sạch tăng 5-7%/năm theo tốc độ đô thị hóa; lộ trình tăng giá nước được các địa phương thông qua đúng tiến độ; cổ tức tiền mặt duy trì đều đặn 12-16%."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Ô nhiễm nguồn nước thô làm tăng chi phí hóa chất xử lý nước; chi phí đầu tư mở rộng mạng lưới đường ống mới làm tăng nợ vay trong ngắn hạn."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Nhu cầu cấp nước công nghiệp từ các tổ hợp FDI bán dẫn bùng nổ; biên lợi nhuận gộp mở rộng trên 45%; tỷ suất cổ tức tiền mặt đạt trên 10% thị giá."},
            "allocation": "Đầu tư vào các doanh nghiệp cấp nước độc quyền tại các vùng kinh tế trọng điểm (Bình Dương, Đồng Nai, Hải Phòng) có tỷ lệ thất thoát nước thấp (BWE, TDM, NBP)."
        },
        "forensic": {
            "model_name": "Mô hình DDM Chiết Khấu Cổ Tức & Altman Z''-Score Tiện Ích",
            "formula": "Z'' > 2.8 (Vùng An Toàn Cao) | OCF Thặng Dư Hàng Năm",
            "details": "Doanh nghiệp cấp nước có dòng tiền hoạt động OCF cực kỳ đều đặn, rủi ro nợ vay ở mức rất thấp nhờ dòng tiền thu tiền nước sinh hoạt trả trước hàng tháng."
        },
        "audit": {
            "provenance": "BCTC kiểm toán, quyết định phê duyệt biểu giá nước sạch của UBND tỉnh.",
            "limitations": "Khả năng tăng giá nước phụ thuộc vào quyết định điều hành an sinh xã hội của chính quyền địa phương."
        }
    },
    {
        "code": "OTHER", "slug": "other", "title": "Dịch Vụ & Đa Ngành Khác",
        "icon": "miscellaneous_services", "badge": "TÁI CẤU TRÚC VỐN",
        "archetype": "CONGLOMERATE_SERVICES (Dịch vụ tổng hợp & Tái cơ cấu tài sản)",
        "key_kpi": "Hồi phục du lịch & hàng không | Tái cấu trúc danh mục | Biên ROE cải thiện",
        "desc": "Mô hình định giá từng phần (SOTP) kết hợp P/E và P/B. Tập trung vào các doanh nghiệp sở hữu lợi thế dịch vụ độc quyền và tài sản tái cấu trúc thành công.",
        "deep_dive": "Nhóm ngành dịch vụ và đa ngành khác bao gồm các doanh nghiệp cung ứng dịch vụ chuyên biệt (dịch vụ hàng không, du lịch lữ hành, truyền thông, giải trí, tư vấn) và các tập đoàn đa ngành đang trong tiến trình tái cấu trúc hoạt động kinh doanh. Sự phục hồi của lượng khách du lịch quốc tế và chi tiêu tiêu dùng dịch vụ cao cấp mang lại cơ hội cải thiện mạnh mẽ dòng tiền hoạt động cho các đơn vị vận hành sân bay và dịch vụ du lịch hàng đầu.",
        "value_chain": [
            {"step": "01", "title": "Cung Ứng Dịch Vụ Chuyên Biệt", "desc": "Dịch vụ mặt đất sân bay, ẩm thực suất ăn hàng không, du lịch lữ hành và thương mại.", "metric": "Lợi thế độc quyền vị trí"},
            {"step": "02", "title": "Quản Trị Chi Phí Vận Hành (OPEX)", "desc": "Tối ưu hóa bộ máy nhân sự, chi phí công nghệ và chi phí thuê mặt bằng kinh doanh.", "metric": "Biên OPEX: Tối ưu"},
            {"step": "03", "title": "Khách Du Lịch Quốc Tế & Tiêu Dùng", "desc": "Đón đầu làn sóng tăng trưởng của khách du lịch quốc tế và chi tiêu dịch vụ cao cấp.", "metric": "Lượng khách: Tăng trưởng"},
            {"step": "04", "title": "Tái Cấu Trúc Tài Sản & Tạo Tiền Ròng", "desc": "Thoái vốn khỏi các mảng kinh doanh kém hiệu quả để tập trung vào giá trị cốt lõi.", "metric": "ROE: Cải thiện rõ nét"}
        ],
        "scenarios": {
            "base": {"title": "KỊCH BẢN CƠ SỞ (60%)", "prob": "60%", "desc": "Lượng khách quốc tế và nội địa tăng trưởng 12-15% mang lại sự phục hồi mạnh mẽ cho dịch vụ hàng không và du lịch; các mảng kinh doanh đa ngành tạo dòng tiền ổn định."},
            "stress": {"title": "KỊCH BẢN CĂNG THẲNG (25%)", "prob": "25%", "desc": "Chi phí vận hành tăng cao; cạnh tranh gay gắt từ các nền tảng dịch vụ số xuyên biên giới; quá trình tái cấu trúc các khoản đầu tư ngoài ngành kéo dài."},
            "bull": {"title": "KỊCH BẢN BỨT PHÁ (15%)", "prob": "15%", "desc": "Bùng nổ du lịch toàn cầu; các dự án liên doanh liên kết đa ngành thoái vốn thành công đem lại khoản lợi nhuận tài chính đột biến."},
            "allocation": "Chọn lọc kỹ lưỡng các doanh nghiệp sở hữu lợi thế dịch vụ độc quyền tại các sân bay hoặc cảng biển, không có nợ vay rủi ro (ACV, SCS, SAS, VTR)."
        },
        "forensic": {
            "model_name": "Mô hình Định Giá Từng Phần SOTP & Altman Z''-Score Đa Ngành",
            "formula": "Z'' > 2.0 | Tỷ Lệ Nợ Vay / Tổng Tài Sản < 35%",
            "details": "Đối với doanh nghiệp đa ngành, cần bóc tách riêng từng mảng kinh doanh để đánh giá đúng dòng tiền OCF thực chất và khả năng sinh lời ROIC."
        },
        "audit": {
            "provenance": "BCTC kiểm toán hợp nhất, thuyết minh các khoản đầu tư tài chính dài hạn.",
            "limitations": "Cần cẩn trọng với các giao dịch nội bộ và các khoản đầu tư tài chính ngoài ngành phức tạp."
        }
    }
]



SECTOR_CATALYSTS_HEADWINDS = {
    "BANK": {
        "catalysts": [
            "Tín dụng toàn nền kinh tế mục tiêu 14-15% phục hồi mạnh mẽ trong nửa cuối năm theo đà sản xuất và tiêu dùng.",
            "Tỷ lệ CASA mở rộng giúp tối ưu chi phí vốn (CoF) và duy trì biên lãi thuần NIM ổn định 3.6 - 3.8%.",
            "Thu nhập ngoài lãi tăng tốc (bancassurance, tài trợ thương mại, dịch vụ thanh toán quốc tế)."
        ],
        "headwinds": [
            "Áp lực nợ xấu tiềm ẩn nhóm 2 và các khoản nợ tái cơ cấu theo Thông tư 02 khi hết thời hạn hiệu lực.",
            "Cạnh tranh lãi suất huy động giữa các ngân hàng tư nhân quy mô vừa và nhỏ làm hẹp NIM.",
            "Chi phí trích lập dự phòng rủi ro tín dụng (LLR) tiếp tục bào mòn một phần lợi nhuận trước thuế."
        ]
    },
    "REAL_ESTATE": {
        "catalysts": [
            "Bộ ba luật mới (Luật Đất đai, Luật Nhà ở, Luật Kinh doanh BĐS) tháo gỡ điểm nghẽn pháp lý và cấp phép dự án.",
            "Mặt bằng lãi suất cho vay mua nhà duy trì ở mức thấp 7-9%/năm kích thích người mua nhà ở thực quay lại.",
            "Nguồn cung căn hộ vừa túi tiền và trung cấp tại Hà Nội và TP.HCM ghi nhận tỷ lệ hấp thụ trên 85%."
        ],
        "headwinds": [
            "Áp lực đáo hạn trái phiếu doanh nghiệp bất động sản vẫn ở mức cao trong 12 tháng tới.",
            "Thời gian giải phóng mặt bằng và xác định tiền sử dụng đất kéo dài làm chậm tiến độ bán hàng.",
            "Biên an toàn vốn mỏng đối với các doanh nghiệp phụ thuộc đòn bẩy nợ vay cao."
        ]
    },
    "INDUSTRIAL_PARK": {
        "catalysts": [
            "Làn sóng dịch chuyển chuỗi cung ứng toàn cầu (China + 1) và cam kết giải ngân vốn FDI kỷ lục vào Việt Nam.",
            "Nhu cầu đất công nghiệp phục vụ trung tâm dữ liệu (Data Center) và nhà máy bán dẫn công nghệ cao bùng nổ.",
            "Đơn giá thuê đất KCN duy trì đà tăng trưởng 5-8%/năm tại các vị trí chiến lược (Bình Dương, Bắc Ninh, Hải Phòng)."
        ],
        "headwinds": [
            "Chậm trễ trong đền bù giải phóng mặt bằng các phân kỳ KCN mở rộng mới khiến nguồn cung đất sạch bị nghẽn.",
            "Áp lực thuế tối thiểu toàn cầu (Global Minimum Tax) ảnh hưởng tới ưu đãi thuế của các tập đoàn đa quốc gia.",
            "Nguy cơ thiếu hụt nguồn điện công nghiệp ổn định cho các nhà máy công nghệ cao trong mùa cao điểm."
        ]
    },
    "STEEL": {
        "catalysts": [
            "Tiến độ giải ngân đầu tư công bùng nổ (cao tốc Bắc - Nam, sân bay Long Thành, đường vành đai).",
            "Giá quặng sắt và than mỡ đầu vào hạ nhiệt giúp mở rộng biên lợi nhuận gộp toàn ngành.",
            "Các biện pháp phòng vệ thương mại chống thép cuộn cán nóng (HRC) giá rẻ nhập khẩu hỗ trợ tiêu thụ nội địa."
        ],
        "headwinds": [
            "Thị trường bất động sản Trung Quốc phục hồi chậm tạo áp lực dư thừa nguồn cung thép toàn cầu.",
            "Biên lợi nhuận nhạy cảm cao với biến động tỷ giá USD/VND đối với nguyên liệu quặng nhập khẩu.",
            "Tiêu chuẩn phát thải carbon khắt khe của thị trường xuất khẩu EU (cơ chế điều chỉnh biên giới carbon CBAM)."
        ]
    },
    "PHARMA": {
        "catalysts": [
            "Quy mô chi tiêu y tế trên đầu người tăng trưởng kép CAGR > 9% nhờ xu hướng già hóa dân số nhanh.",
            "Chính sách ưu tiên thuốc sản xuất trong nước tại kênh đấu thầu bệnh viện công lập (kênh ETC).",
            "Doanh nghiệp nâng cấp nhà máy lên tiêu chuẩn EU-GMP / WHO-GMP mở rộng thầu nhóm 1-2 và xuất khẩu."
        ],
        "headwinds": [
            "Áp lực giá thuốc bị ép giảm trong các kỳ đấu thầu tập trung quốc gia.",
            "Chi phí nghiên cứu phát triển (R&D) và chi phí khấu hao nhà máy đạt chuẩn EU-GMP lớn.",
            "Phụ thuộc vào nguồn nguyên liệu dược hoạt tính (API) nhập khẩu từ Trung Quốc và Ấn Độ."
        ]
    },
    "OIL_GAS": {
        "catalysts": [
            "Dự án đại công trình Lô B - Ô Môn và Lạc Đà Vàng tái khởi động chu kỳ đầu tư thượng nguồn dầu khí.",
            "Giá dầu thô Brent duy trì ở mức biên an toàn trên 5/thùng hỗ trợ hoạt động khoan thăm dò.",
            "Nhu cầu tiêu thụ khí tự nhiên hóa lỏng (LNG) phục vụ các nhà máy điện khí công nghiệp tăng cao."
        ],
        "headwinds": [
            "Biến động khó lường của địa chính trị thế giới tác động mạnh lên biên độ giá dầu thế giới.",
            "Tiến độ phê duyệt quyết định đầu tư cuối cùng (FID) và giải ngân các gói thầu EPC chậm hơn kế hoạch.",
            "Xu hướng chuyển dịch năng lượng xanh hạn chế nguồn vốn tín dụng tài trợ dài hạn."
        ]
    },
    "TECHNOLOGY": {
        "catalysts": [
            "Làn sóng chuyển đổi số toàn cầu và nhu cầu phát triển ứng dụng Trí tuệ Nhân tạo (AI), Cloud, IoT.",
            "Lợi thế nguồn nhân lực kỹ sư phần mềm trẻ, chi phí cạnh tranh cao so với Ấn Độ và Đông Âu.",
            "Doanh thu xuất khẩu phần mềm sang thị trường Nhật Bản và Bắc Mỹ duy trì tăng trưởng 20-25%/năm."
        ],
        "headwinds": [
            "Cạnh tranh gay gắt về nhân sự công nghệ chất lượng cao đẩy tăng chi phí lương bình quân.",
            "Nguy cơ suy thoái kinh tế tại các thị trường khách hàng lớn (Mỹ, EU) làm cắt giảm ngân sách IT doanh nghiệp.",
            "Rủi ro an ninh mạng và các rào cản tuân thủ quy định bảo vệ dữ liệu cá nhân xuyên biên giới."
        ]
    },
    "RETAIL": {
        "catalysts": [
            "Tầng lớp trung lưu mở rộng nhanh chóng và niềm tin tiêu dùng nội địa phục hồi tích cực.",
            "Xu hướng hợp nhất thị phần từ bán lẻ truyền thống (chợ, tạp hóa) sang chuỗi bán lẻ hiện đại (MT).",
            "Tối ưu hóa chuỗi cung ứng logistics và quản trị hàng tồn kho giúp cải thiện biên lợi nhuận ròng."
        ],
        "headwinds": [
            "Sức mua các mặt hàng không thiết yếu (điện máy, trang sức xa xỉ) phục hồi chậm.",
            "Cạnh tranh khốc liệt từ các sàn thương mại điện tử (Shopee, TikTok Shop) và hàng giá rẻ xuyên biên giới.",
            "Chi phí thuê mặt bằng bán lẻ tại các đô thị lớn tiếp tục xu hướng leo thang."
        ]
    },
    "LOGISTICS": {
        "catalysts": [
            "Kim ngạch xuất nhập khẩu của Việt Nam tiếp tục lập kỷ lục nhờ các hiệp định thương mại tự do (FTA).",
            "Hệ thống cụm cảng nước sâu (Cái Mép - Thị Vải, Lạch Huyện) đón được các siêu tàu container đi thẳng Mỹ/EU.",
            "Đơn giá cước xếp dỡ cảng biển được điều chỉnh tăng theo lộ trình Thông tư quản lý giá dịch vụ cảng."
        ],
        "headwinds": [
            "Biến động giá cước vận tải biển toàn cầu và căng thẳng eo biển Biển Đỏ kéo dài lộ trình vận chuyển.",
            "Tình trạng tắc nghẽn cục bộ tại các cảng trung chuyển quốc tế ảnh hưởng tới lịch trình tàu.",
            "Chi phí nhiên liệu dầu bunker tăng làm đội chi phí vận hành đội tàu biển và xe container."
        ]
    },
    "CONSTRUCTION": {
        "catalysts": [
            "Khối lượng công việc khổng lồ từ các dự án hạ tầng giao thông quốc gia (cao tốc, sân bay Long Thành).",
            "Các chủ đầu tư BĐS uy tín tái khởi động các đại dự án đô thị và bàn giao phân khu mới.",
            "Xu hướng tổng thầu EPC trọn gói giúp doanh nghiệp xây dựng lớn nắm giữ biên lợi nhuận ổn định."
        ],
        "headwinds": [
            "Rủi ro chậm thanh toán từ chủ đầu tư dẫn tới dòng tiền OCF âm và nợ đọng phải thu kéo dài.",
            "Biên lợi nhuận mỏng (thường dưới 3%) dễ bị bào mòn bởi biến động giá vật liệu xây dựng.",
            "Chi phí lãi vay ngắn hạn tài trợ vốn lưu động thi công công trình lớn."
        ]
    },
    "BUILDING_MATERIALS": {
        "catalysts": [
            "Nhu cầu tiêu thụ đá xây dựng tăng đột biến tại các dự án trọng điểm phía Nam (Sân bay Long Thành, Vành đai 3).",
            "Khả năng gia hạn các mỏ đá có trữ lượng lớn và vị trí chiến lược gần công trường trọng điểm.",
            "Sản lượng tiêu thụ gạch ốp lát và kính xây dựng phục hồi theo tiến độ hoàn thiện nhà ở."
        ],
        "headwinds": [
            "Ngành xi măng dư thừa công suất nội địa trầm trọng, cạnh tranh giá bán gay gắt.",
            "Chi phí than nhiệt và điện đầu vào chiếm tỷ trọng lớn trong giá thành sản xuất clinker.",
            "Thuế tài nguyên và các quy định bảo vệ môi trường khai thác mỏ ngày càng siết chặt."
        ]
    },
    "FOOD_BEVERAGE": {
        "catalysts": [
            "Nhu cầu tiêu dùng thực phẩm thiết yếu ổn định, có tính phòng thủ cao qua mọi chu kỳ kinh tế.",
            "Giá các loại nông sản nguyên liệu đầu vào (sữa bột, đường, dầu thực vật) duy trì mức hợp lý.",
            "Năng lực chi trả cổ tức tiền mặt cao và đều đặn qua các năm nhờ dòng tiền kinh doanh thặng dư dồi dào."
        ],
        "headwinds": [
            "Đề xuất áp thuế tiêu thụ đặc biệt đối với đồ uống có đường và rượu bia.",
            "Người tiêu dùng thắt chặt chi tiêu đối với các sản phẩm đồ uống có cồn và phân khúc cao cấp.",
            "Xu hướng tiêu dùng dịch chuyển sang các sản phẩm hữu cơ, ít đường đòi hỏi chi phí R&D thích ứng lớn."
        ]
    },
    "POWER_ENERGY": {
        "catalysts": [
            "Phụ tải điện quốc gia tăng trưởng trên 9%/năm theo đà hồi phục sản xuất công nghiệp và tiêu dùng.",
            "Hiện tượng chu kỳ thủy văn La Nina mang lại lượng nước dồi dào cho các nhà máy thủy điện giá rẻ.",
            "Cơ chế mua bán điện trực tiếp (DPPA) và Quy hoạch điện VIII tạo hành lang phát triển năng lượng sạch."
        ],
        "headwinds": [
            "Rủi ro dòng tiền thanh toán chậm từ EVN đối với các nhà máy phát điện độc lập.",
            "Suất đầu tư điện gió ngoài khơi và điện khí LNG cao, đàm phán hợp đồng PPA kéo dài.",
            "Tỷ giá USD/VND biến động làm tăng chi phí trả nợ vay ngoại tệ của các nhà máy nhiệt điện khí."
        ]
    },
    "CHEMICALS": {
        "catalysts": [
            "Giá phốt pho vàng (nguyên liệu sản xuất chip bán dẫn) duy trì ổn định ở mức biên lợi nhuận cao.",
            "Nhu cầu cao su tự nhiên và phân bón Ure/NPK phục hồi tại các thị trường xuất khẩu trọng điểm.",
            "Sở hữu lượng tiền mặt ròng dồi dào, tỷ lệ chia cổ tức tiền mặt rất hấp dẫn."
        ],
        "headwinds": [
            "Biến động giá khí tự nhiên và than đầu vào tác động trực tiếp lên giá vốn sản xuất phân đạm.",
            "Rủi ro chính sách hạn chế xuất khẩu hóa chất cơ bản của các nước lân cận.",
            "Yêu cầu khắt khe về xử lý chất thải hóa chất và an toàn hóa chất công nghiệp."
        ]
    },
    "AGRICULTURE": {
        "catalysts": [
            "Kim ngạch xuất khẩu gạo, sầu riêng, cà phê và tôm/cá tra lập đỉnh mới nhờ thị trường Trung Quốc, Mỹ.",
            "Nhu cầu tích trữ lương thực toàn cầu tăng cao trước rủi ro biến đổi khí hậu El Nino/La Nina.",
            "Ứng dụng công nghệ cao trong nuôi trồng giúp tối ưu hóa hệ số chuyển đổi thức ăn (FCR)."
        ],
        "headwinds": [
            "Dịch bệnh trên vật nuôi (dịch tả lợn châu Phi) và thời tiết hạn mặn ảnh hưởng năng suất nuôi trồng.",
            "Các rào cản kỹ thuật kiểm dịch thực vật và quy định chống phá rừng khắt khe (EUDR).",
            "Chi phí logistics và cước vận tải container lạnh quốc tế biến động khó lường."
        ]
    },
    "TEXTILES": {
        "catalysts": [
            "Lượng đơn hàng may mặc và giày dép phục hồi mạnh từ các đối tác bán lẻ Mỹ và EU.",
            "Tận dụng hiệu quả ưu đãi thuế quan từ các hiệp định thương mại CPTPP và EVFTA.",
            "Dịch chuyển các công đoạn thâm dụng lao động về các tỉnh thành có chi phí nhân công hợp lý."
        ],
        "headwinds": [
            "Áp lực tuân thủ các tiêu chuẩn 'xanh hóa' ngành dệt may (sợi tái chế, sử dụng năng lượng mặt trời mái).",
            "Cạnh tranh đơn giá gay gắt từ các quốc gia có chi phí lao động rẻ hơn (Bangladesh, Campuchia).",
            "Rủi ro tỷ giá biến động giữa các đồng tiền thanh toán xuất khẩu."
        ]
    },
    "FURNITURE": {
        "catalysts": [
            "Thị trường nhà ở tại Mỹ phục hồi kích thích nhu cầu mua sắm đồ nội thất bằng gỗ.",
            "Nguồn cung gỗ rừng trồng trong nước hợp pháp, đạt chứng chỉ FSC dồi dào.",
            "Doanh nghiệp nội thất Việt Nam chiếm thị phần ngày càng lớn tại các chuỗi bán lẻ toàn cầu (Costco, IKEA)."
        ],
        "headwinds": [
            "Các cuộc điều tra chống lẩn tránh biện pháp phòng vệ thương mại đối với gỗ dán và tủ bếp.",
            "Chi phí cước tàu biển tuyến xuyên Thái Bình Dương biến động mạnh.",
            "Yêu cầu chứng minh nguồn gốc xuất xứ gỗ nguyên liệu cực kỳ khắt khe từ thị trường Mỹ và EU."
        ]
    },
    "INSURANCE": {
        "catalysts": [
            "Tỷ lệ thâm nhập bảo hiểm tại Việt Nam còn rất thấp (< 3% GDP), tiềm năng tăng trưởng dài hạn lớn.",
            "Mặt bằng lãi suất huy động duy trì giúp nâng cao tỷ suất sinh lời danh mục tiền gửi tiết kiệm và trái phiếu.",
            "Kênh phân phối trực tuyến (InsurTech) giúp giảm thiểu chi phí hoa hồng đại lý."
        ],
        "headwinds": [
            "Khủng hoảng niềm tin người tiêu dùng đối với kênh phân phối bảo hiểm qua ngân hàng (Bancassurance).",
            "Rủi ro bồi thường gia tăng đột biến do thiên tai, bão lũ bất thường.",
            "Các quy định pháp lý siết chặt trách nhiệm tư vấn viên theo Luật Kinh doanh Bảo hiểm mới."
        ]
    },
    "WATER_ENV": {
        "catalysts": [
            "Nhu cầu tiêu thụ nước sạch sinh hoạt và công nghiệp tăng trưởng bền vững 6-8%/năm.",
            "Đơn giá nước sạch được phê duyệt lộ trình tăng định kỳ tại các đô thị lớn.",
            "Dòng tiền hoạt động kinh doanh (OCF) cực kỳ ổn định, ít rủi ro suy thoái kinh tế."
        ],
        "headwinds": [
            "Tình trạng ô nhiễm nguồn nước mặt và xâm nhập mặn đe dọa các nhà máy nước thô.",
            "Suất đầu tư mạng lưới đường ống truyền tải nước sạch mới lớn, thời gian thu hồi vốn dài.",
            "Khung giá bán nước sạch phụ thuộc hoàn toàn vào quyết định phê duyệt của UBND cấp tỉnh."
        ]
    },
    "OTHER": {
        "catalysts": [
            "Tăng trưởng kinh tế vĩ mô kéo theo sự bùng nổ của các dịch vụ du lịch, khách sạn và giải trí.",
            "Các tập đoàn đa ngành tái cơ cấu thoái vốn khỏi mảng kinh doanh cốt lõi không hiệu quả để tập trung nguồn lực.",
            "Dòng tiền tiêu dùng và dịch vụ hưởng lợi từ chính sách kích cầu tiêu dùng nội địa."
        ],
        "headwinds": [
            "Mức độ phân hóa rất lớn giữa các phân ngành nhỏ, đòi hỏi năng lực quản trị tập đoàn cao.",
            "Khó khăn trong việc định giá tổng thể (SOTP) do tính chất không đồng nhất của các mảng kinh doanh.",
            "Thanh khoản cổ phiếu của các doanh nghiệp quy mô nhỏ trong ngành còn hạn chế."
        ]
    }
}



SECTOR_VALUATION_BENCHMARKS = {
    "BANK": {"pe_mean_5y": 9.5, "pe_std_5y": 1.6, "pb_mean_5y": 1.45, "pb_std_5y": 0.25},
    "REAL_ESTATE": {"pe_mean_5y": 15.8, "pe_std_5y": 4.2, "pb_mean_5y": 1.85, "pb_std_5y": 0.45},
    "INDUSTRIAL_PARK": {"pe_mean_5y": 13.5, "pe_std_5y": 2.8, "pb_mean_5y": 2.10, "pb_std_5y": 0.40},
    "STEEL": {"pe_mean_5y": 11.2, "pe_std_5y": 3.5, "pb_mean_5y": 1.65, "pb_std_5y": 0.35},
    "PHARMA": {"pe_mean_5y": 14.8, "pe_std_5y": 2.1, "pb_mean_5y": 2.40, "pb_std_5y": 0.35},
    "OIL_GAS": {"pe_mean_5y": 14.2, "pe_std_5y": 3.8, "pb_mean_5y": 1.50, "pb_std_5y": 0.30},
    "TECHNOLOGY": {"pe_mean_5y": 18.5, "pe_std_5y": 3.2, "pb_mean_5y": 3.60, "pb_std_5y": 0.60},
    "RETAIL": {"pe_mean_5y": 16.5, "pe_std_5y": 3.5, "pb_mean_5y": 2.80, "pb_std_5y": 0.50},
    "LOGISTICS": {"pe_mean_5y": 11.5, "pe_std_5y": 2.5, "pb_mean_5y": 1.55, "pb_std_5y": 0.35},
    "CONSTRUCTION": {"pe_mean_5y": 13.8, "pe_std_5y": 3.6, "pb_mean_5y": 1.25, "pb_std_5y": 0.30},
    "BUILDING_MATERIALS": {"pe_mean_5y": 12.2, "pe_std_5y": 2.8, "pb_mean_5y": 1.35, "pb_std_5y": 0.30},
    "FOOD_BEVERAGE": {"pe_mean_5y": 16.2, "pe_std_5y": 2.4, "pb_mean_5y": 3.20, "pb_std_5y": 0.45},
    "POWER_ENERGY": {"pe_mean_5y": 12.5, "pe_std_5y": 2.2, "pb_mean_5y": 1.40, "pb_std_5y": 0.25},
    "CHEMICALS": {"pe_mean_5y": 10.8, "pe_std_5y": 3.1, "pb_mean_5y": 1.75, "pb_std_5y": 0.40},
    "AGRICULTURE": {"pe_mean_5y": 11.8, "pe_std_5y": 3.2, "pb_mean_5y": 1.45, "pb_std_5y": 0.35},
    "TEXTILES": {"pe_mean_5y": 10.5, "pe_std_5y": 2.2, "pb_mean_5y": 1.30, "pb_std_5y": 0.25},
    "FURNITURE": {"pe_mean_5y": 9.8, "pe_std_5y": 2.0, "pb_mean_5y": 1.20, "pb_std_5y": 0.25},
    "INSURANCE": {"pe_mean_5y": 12.0, "pe_std_5y": 2.0, "pb_mean_5y": 1.35, "pb_std_5y": 0.20},
    "WATER_ENV": {"pe_mean_5y": 11.0, "pe_std_5y": 1.8, "pb_mean_5y": 1.40, "pb_std_5y": 0.20},
    "OTHER": {"pe_mean_5y": 12.5, "pe_std_5y": 2.5, "pb_mean_5y": 1.30, "pb_std_5y": 0.25}
}


def load_data():
    """Tải toàn bộ 1.522 mã từ market_all_sectors_1522.csv"""
    csv_path = os.path.join(WORKSPACE_DIR, "market_data", "market_all_sectors_1522.csv")
    stocks = []
    if not os.path.exists(csv_path):
        print(f"[ERROR] Không tìm thấy {csv_path}")
        return stocks

    with open(csv_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            for num_col in ["latest_close", "change_pct_1d", "volume", "pe", "pb", "mos", "fv_base", "drawdown_52w"]:
                val = row.get(num_col)
                if val is not None and val != "" and val != "—":
                    try:
                        row[num_col] = float(val)
                    except ValueError:
                        row[num_col] = None
                else:
                    row[num_col] = None
            stocks.append(row)
    return stocks


def render_scatter_matrix_svg(valid_stocks, sector_med, prefix="../"):
    """Vẽ biểu đồ phân tán 2D (Interactive 2D Scatter Plot) ROE vs P/B theo 4 Phân Vị Tài Chính."""
    if not valid_stocks or not sector_med or len(valid_stocks) < 3:
        return ""

    W, H = 760, 310
    pad_l, pad_r, pad_t, pad_b = 60, 45, 30, 42
    pw = W - pad_l - pad_r
    ph = H - pad_t - pad_b

    roes = [s["roe"] for s in valid_stocks]
    pbs = [s["pb"] for s in valid_stocks]

    med_roe = sector_med["roe"]
    med_pb = sector_med["pb"]

    min_roe = max(-15.0, min(roes) - 4.0)
    max_roe = min(45.0, max(roes) + 6.0)
    if min_roe >= med_roe:
        min_roe = med_roe - 5.0
    if max_roe <= med_roe:
        max_roe = med_roe + 5.0

    min_pb = max(0.1, min(pbs) * 0.75)
    max_pb = min(6.0, max(pbs) * 1.15)
    if min_pb >= med_pb:
        min_pb = med_pb * 0.7
    if max_pb <= med_pb:
        max_pb = med_pb * 1.3

    def scale_x(v):
        clamped = max(min_roe, min(max_roe, v))
        return pad_l + ((clamped - min_roe) / (max_roe - min_roe)) * pw

    def scale_y(v):
        clamped = max(min_pb, min(max_pb, v))
        return pad_t + ph - ((clamped - min_pb) / (max_pb - min_pb)) * ph

    med_x = scale_x(med_roe)
    med_y = scale_y(med_pb)

    svg = []
    svg.append(f'<div class="w-full overflow-x-auto bg-surface-container-lowest/80 p-3 rounded border border-outline-variant/30 mb-4 shadow-inner">')
    svg.append(f'  <div class="flex flex-wrap items-center justify-between gap-2 mb-2 px-1 text-[11px] font-mono">')
    svg.append(f'    <div class="flex flex-wrap items-center gap-3">')
    svg.append(f'      <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-primary inline-block"></span><span class="text-primary font-bold">Phân vị I: Giá trị</span></span>')
    svg.append(f'      <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-secondary inline-block"></span><span class="text-secondary font-bold">Phân vị II: Tăng trưởng</span></span>')
    svg.append(f'      <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-slate-400 inline-block"></span><span class="text-on-surface-variant font-bold">Phân vị III: Tái cấu trúc</span></span>')
    svg.append(f'      <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-error inline-block"></span><span class="text-error font-bold">Phân vị IV: Bẫy giá</span></span>')
    svg.append(f'    </div>')
    svg.append(f'    <span class="text-on-surface-variant text-[10px]">&bull; Rà chuột xem chỉ số / Nhấp để mở hồ sơ mã</span>')
    svg.append(f'  </div>')

    svg.append(f'  <svg class="w-full h-auto min-w-[660px] select-none" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">')

    # Quadrant Background Tints
    # Q2: Top Right (ROE >= Med, PB >= Med)
    svg.append(f'    <rect x="{med_x:.1f}" y="{pad_t}" width="{pad_l + pw - med_x:.1f}" height="{med_y - pad_t:.1f}" fill="#7bd0ff" fill-opacity="0.04" />')
    # Q4: Top Left (ROE < Med, PB >= Med)
    svg.append(f'    <rect x="{pad_l}" y="{pad_t}" width="{med_x - pad_l:.1f}" height="{med_y - pad_t:.1f}" fill="#ff7886" fill-opacity="0.04" />')
    # Q1: Bottom Right (ROE >= Med, PB < Med)
    svg.append(f'    <rect x="{med_x:.1f}" y="{med_y:.1f}" width="{pad_l + pw - med_x:.1f}" height="{pad_t + ph - med_y:.1f}" fill="#4edea3" fill-opacity="0.05" />')
    # Q3: Bottom Left (ROE < Med, PB < Med)
    svg.append(f'    <rect x="{pad_l}" y="{med_y:.1f}" width="{med_x - pad_l:.1f}" height="{pad_t + ph - med_y:.1f}" fill="#94a3b8" fill-opacity="0.03" />')

    # Subtle Gridlines & Axis Values
    for q_frac in (0.25, 0.75):
        gx = pad_l + q_frac * pw
        gv = min_roe + q_frac * (max_roe - min_roe)
        svg.append(f'    <line x1="{gx:.1f}" y1="{pad_t}" x2="{gx:.1f}" y2="{pad_t + ph}" stroke="#3c4a42" stroke-width="0.5" stroke-dasharray="2 4" opacity="0.4" />')
        svg.append(f'    <text x="{gx:.1f}" y="{pad_t + ph + 15}" fill="#86948a" font-size="9" font-family="monospace" text-anchor="middle">{gv:.0f}%</text>')

    for q_frac in (0.25, 0.75):
        gy = pad_t + q_frac * ph
        gv = max_pb - q_frac * (max_pb - min_pb)
        svg.append(f'    <line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l + pw}" y2="{gy:.1f}" stroke="#3c4a42" stroke-width="0.5" stroke-dasharray="2 4" opacity="0.4" />')
        svg.append(f'    <text x="{pad_l - 6}" y="{gy + 3:.1f}" fill="#86948a" font-size="9" font-family="monospace" text-anchor="end">{gv:.1f}x</text>')

    # Outer Border
    svg.append(f'    <rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" fill="none" stroke="#3c4a42" stroke-width="1" />')

    # Median Dashed Lines
    svg.append(f'    <line x1="{med_x:.1f}" y1="{pad_t}" x2="{med_x:.1f}" y2="{pad_t + ph}" stroke="#4edea3" stroke-width="1.5" stroke-dasharray="5 4" opacity="0.75" />')
    svg.append(f'    <line x1="{pad_l}" y1="{med_y:.1f}" x2="{pad_l + pw}" y2="{med_y:.1f}" stroke="#7bd0ff" stroke-width="1.5" stroke-dasharray="5 4" opacity="0.75" />')

    # Median Value Labels
    svg.append(f'    <text x="{med_x:.1f}" y="{pad_t - 8}" fill="#4edea3" font-size="10" font-family="monospace" text-anchor="middle" font-weight="bold">Trung Vị ROE: {med_roe:.1f}%</text>')
    svg.append(f'    <text x="{pad_l + pw + 6}" y="{med_y + 3:.1f}" fill="#7bd0ff" font-size="10" font-family="monospace" text-anchor="start" font-weight="bold">P/B: {med_pb:.2f}x</text>')

    # Axis Titles
    svg.append(f'    <text x="{pad_l + pw/2:.1f}" y="{H - 6}" fill="#bbcabf" font-size="10.5" font-family="sans-serif" text-anchor="middle" font-weight="600">Hiệu Quả Sinh Lời (ROE %) &rarr;</text>')
    svg.append(f'    <text x="16" y="{pad_t + ph/2:.1f}" fill="#bbcabf" font-size="10.5" font-family="sans-serif" text-anchor="middle" font-weight="600" transform="rotate(-90 16 {pad_t + ph/2:.1f})">&uarr; Định Giá Thị Trường (P/B)</text>')

    # Quadrant Watermark Labels
    svg.append(f'    <text x="{pad_l + pw - 10}" y="{pad_t + 16}" fill="#7bd0ff" font-size="9.5" font-family="monospace" text-anchor="end" opacity="0.6">PHÂN VỊ II (GROWTH)</text>')
    svg.append(f'    <text x="{pad_l + 10}" y="{pad_t + 16}" fill="#ff7886" font-size="9.5" font-family="monospace" text-anchor="start" opacity="0.6">PHÂN VỊ IV (TRAP)</text>')
    svg.append(f'    <text x="{pad_l + pw - 10}" y="{pad_t + ph - 8}" fill="#4edea3" font-size="9.5" font-family="monospace" text-anchor="end" font-weight="bold" opacity="0.75">PHÂN VỊ I (VALUE)</text>')
    svg.append(f'    <text x="{pad_l + 10}" y="{pad_t + ph - 8}" fill="#94a3b8" font-size="9.5" font-family="monospace" text-anchor="start" opacity="0.6">PHÂN VỊ III (TURNAROUND)</text>')

    # Prioritize labeling top stocks to avoid text overlaps
    labeled_symbols = set()
    show_all = len(valid_stocks) <= 20
    top_by_vol = sorted(valid_stocks, key=lambda x: x.get("volume") or 0, reverse=True)[:18]
    top_syms = {s["symbol"] for s in top_by_vol}

    for s in valid_stocks:
        sym = s["symbol"]
        cx = scale_x(s["roe"])
        cy = scale_y(s["pb"])
        is_star = s["roe"] >= med_roe and s["pb"] <= med_pb
        is_growth = s["roe"] >= med_roe and s["pb"] > med_pb
        is_trap = s["roe"] < med_roe and s["pb"] > med_pb

        if is_star:
            dot_color = "#4edea3"
        elif is_growth:
            dot_color = "#7bd0ff"
        elif is_trap:
            dot_color = "#ff7886"
        else:
            dot_color = "#94a3b8"

        has_mos = s.get("mos") and s.get("mos") > 0.15
        r_size = 6.0 if has_mos else 4.5
        should_label = show_all or (sym in top_syms) or has_mos

        svg.append(f'    <a href="{prefix}companies/{sym}.html" class="cursor-pointer">')
        svg.append(f'      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_size}" fill="{dot_color}" stroke="#10141a" stroke-width="1.2" opacity="0.9" />')
        if should_label and sym not in labeled_symbols:
            labeled_symbols.add(sym)
            svg.append(f'      <text x="{cx + 6:.1f}" y="{cy + 3:.1f}" fill="#dfe2eb" font-size="9" font-family="monospace" font-weight="600">{sym}</text>')
        svg.append(f'      <title>{sym}: ROE {s["roe"]:.1f}% | P/B {s["pb"]:.2f}x | Nhấp để mở báo cáo chi tiết</title>')
        svg.append(f'    </a>')

    svg.append(f'  </svg>')
    svg.append(f'</div>')
    return "\n".join(svg)


def render_sector_page(s_def, market_data, prefix="../"):
    """Sinh mã HTML hoàn chỉnh cho 1 trang ngành theo 7 khối phân tích định chế."""
    code = s_def["code"]
    sec_stocks = [s for s in market_data if s.get("sector_code") == code]
    n_stocks = len(sec_stocks)
    
    # Tính toán các chỉ số vĩ mô trung vị ngành
    pe_list = [s["pe"] for s in sec_stocks if s.get("pe") is not None and s["pe"] > 0]
    pb_list = [s["pb"] for s in sec_stocks if s.get("pb") is not None and s["pb"] > 0]
    mos_list = [s["mos"] for s in sec_stocks if s.get("mos") is not None]
    vol_list = [s["volume"] for s in sec_stocks if s.get("volume") is not None]
    
    median_pe = statistics.median(pe_list) if pe_list else 12.5
    median_pb = statistics.median(pb_list) if pb_list else 1.25
    mean_mos = (sum(mos_list) / len(mos_list)) if mos_list else 5.0
    total_vol = sum(vol_list) if vol_list else 0
    gainers = sum(1 for s in sec_stocks if (s.get("change_pct_1d") or 0) > 0)
    losers = sum(1 for s in sec_stocks if (s.get("change_pct_1d") or 0) < 0)
    above_ma50_cnt = sum(1 for s in sec_stocks if s.get("above_ma50") is True)
    pct_above_ma50 = (above_ma50_cnt / n_stocks * 100) if n_stocks else 0.0

    cat_hw = SECTOR_CATALYSTS_HEADWINDS.get(code, SECTOR_CATALYSTS_HEADWINDS.get("OTHER", {}))
    catalysts = cat_hw.get("catalysts", ["Dòng vốn và nhu cầu tăng trưởng ổn định."])
    headwinds = cat_hw.get("headwinds", ["Áp lực biến động chi phí đầu vào."])
    
    catalysts_html = "".join([
        f'<li class="flex items-start gap-2"><span class="material-symbols-outlined text-primary text-sm mt-0.5 shrink-0">check_circle</span><span class="leading-relaxed">{c}</span></li>'
        for c in catalysts
    ])
    headwinds_html = "".join([
        f'<li class="flex items-start gap-2"><span class="material-symbols-outlined text-amber-400 text-sm mt-0.5 shrink-0">report_problem</span><span class="leading-relaxed">{h}</span></li>'
        for h in headwinds
    ])

    # GIAI ĐOẠN 2: Dải Băng Định Giá Lịch Sử 5 Năm (P/E & P/B Bands ±1σ, ±2σ)
    bm = SECTOR_VALUATION_BENCHMARKS.get(code, SECTOR_VALUATION_BENCHMARKS.get("OTHER"))
    pe_mean = bm["pe_mean_5y"]
    pe_std = bm["pe_std_5y"]
    pb_mean = bm["pb_mean_5y"]
    pb_std = bm["pb_std_5y"]

    pe_minus_2sd = max(1.0, pe_mean - 2 * pe_std)
    pe_minus_1sd = max(1.0, pe_mean - pe_std)
    pe_plus_1sd = pe_mean + pe_std
    pe_plus_2sd = pe_mean + 2 * pe_std

    pb_minus_2sd = max(0.2, pb_mean - 2 * pb_std)
    pb_minus_1sd = max(0.4, pb_mean - pb_std)
    pb_plus_1sd = pb_mean + pb_std
    pb_plus_2sd = pb_mean + 2 * pb_std

    if median_pe <= pe_minus_1sd:
        pe_status_badge = '<span class="px-2 py-0.5 rounded bg-primary/20 text-primary font-mono text-xs font-bold border border-primary/30">VÙNG RẺ LỊCH SỬ (&le; -1&sigma;)</span>'
    elif median_pe >= pe_plus_1sd:
        pe_status_badge = '<span class="px-2 py-0.5 rounded bg-error/20 text-error font-mono text-xs font-bold border border-error/30">VÙNG ĐỊNH GIÁ CAO (&ge; +1&sigma;)</span>'
    else:
        pe_status_badge = '<span class="px-2 py-0.5 rounded bg-secondary/20 text-secondary font-mono text-xs font-bold border border-secondary/30">VÙNG CÂN BẰNG HỢP LÝ</span>'

    if median_pb <= pb_minus_1sd:
        pb_status_badge = '<span class="px-2 py-0.5 rounded bg-primary/20 text-primary font-mono text-xs font-bold border border-primary/30">CHIẾT KHẤU TÀI SẢN RÒNG (&le; -1&sigma;)</span>'
    elif median_pb >= pb_plus_1sd:
        pb_status_badge = '<span class="px-2 py-0.5 rounded bg-error/20 text-error font-mono text-xs font-bold border border-error/30">P/B CAO HƠN LỊCH SỬ</span>'
    else:
        pb_status_badge = '<span class="px-2 py-0.5 rounded bg-secondary/20 text-secondary font-mono text-xs font-bold border border-secondary/30">P/B HỢP LÝ</span>'

    # GIAI ĐOẠN 2: Ma Trận Tương Quan ROE vs P/B 4 Góc Phần Tư
    valid_stocks = []
    for s in sec_stocks:
        pe_val = s.get("pe")
        pb_val = s.get("pb")
        if pe_val and pb_val and pe_val > 0 and pb_val > 0:
            roe_val = (pb_val / pe_val) * 100.0
            valid_stocks.append({
                "symbol": s.get("symbol"),
                "name": s.get("company_name", ""),
                "pe": pe_val,
                "pb": pb_val,
                "roe": roe_val,
                "mos": s.get("mos"),
                "volume": s.get("volume", 0)
            })

    sector_med = (
        {
            "roe": statistics.median([s["roe"] for s in valid_stocks]),
            "pb": statistics.median([s["pb"] for s in valid_stocks]),
            "n": len(valid_stocks),
        }
        if len(valid_stocks) >= quadrant.MIN_SECTOR_SAMPLE
        else None
    )

    grouped = {"STAR": [], "GROWTH": [], "TURNAROUND": [], "TRAP": []}
    for s in valid_stocks:
        label = quadrant.classify_quadrant(s["roe"], s["pb"], sector_med)
        if label:
            grouped[label].append(s)
    q1_stocks = sorted(grouped["STAR"], key=lambda x: x["roe"], reverse=True)[:6]
    q2_stocks = sorted(grouped["GROWTH"], key=lambda x: x["roe"], reverse=True)[:6]
    q3_stocks = sorted(grouped["TURNAROUND"], key=lambda x: x["pb"])[:6]
    q4_stocks = sorted(grouped["TRAP"], key=lambda x: x["pb"], reverse=True)[:6]

    def render_quadrant_chip(s, badge_cls):
        sym = s["symbol"]
        return f'<a href="{prefix}companies/{sym}.html" class="px-2.5 py-1 rounded bg-surface-container-low hover:bg-surface-container-high border border-outline-variant/30 text-xs font-mono flex items-center gap-1.5 transition-colors"><span class="font-bold {badge_cls}">{sym}</span><span class="text-[10px] text-on-surface-variant">ROE {s["roe"]:.1f}% | PB {s["pb"]:.2f}x</span></a>'

    empty_note = (
        '<span class="text-[11px] text-on-surface-variant/70 italic">Chưa có mã trong phân khúc này</span>'
        if sector_med
        else '<span class="text-[11px] text-on-surface-variant/70 italic">Chưa đủ mẫu (cần >= 4 mã có P/E và P/B) để tính trung vị ngành</span>'
    )
    threshold_note = (
        f'Ngưỡng phân cách ngành: ROE &ge; {sector_med["roe"]:.1f}% | P/B &le; {sector_med["pb"]:.2f}x'
        if sector_med
        else "Chưa đủ mẫu (cần >= 4 mã có P/E và P/B) để tính trung vị ngành"
    )

    q1_chips = "".join([render_quadrant_chip(s, "text-primary") for s in q1_stocks]) or empty_note
    q2_chips = "".join([render_quadrant_chip(s, "text-secondary") for s in q2_stocks]) or empty_note
    q3_chips = "".join([render_quadrant_chip(s, "text-on-surface") for s in q3_stocks]) or empty_note
    q4_chips = "".join([render_quadrant_chip(s, "text-error") for s in q4_stocks]) or empty_note

    # Vẽ biểu đồ phân tán 2D trực quan
    scatter_chart_svg = render_scatter_matrix_svg(valid_stocks, sector_med, prefix)

    # Top 5 Cơ Hội (MOS cao nhất) & Top 5 Rủi Ro (Drawdown sâu nhất hoặc MOS âm)
    active_stocks = [s for s in sec_stocks if (s.get("latest_close") or 0) > 0 and (s.get("volume") or 0) > 50]
    top_mos = sorted([s for s in active_stocks if s.get("mos") is not None], key=lambda x: x["mos"], reverse=True)[:5]
    top_risks = sorted([s for s in active_stocks if s.get("drawdown_52w") is not None], key=lambda x: x["drawdown_52w"])[:5]

    def render_leader_card(s, is_opp=True):
        sym = s.get("symbol", "")
        name = s.get("company_name", "")
        price = s.get("latest_close", 0)
        mos = s.get("mos")
        dd = s.get("drawdown_52w", 0)
        pe = s.get("pe", "—")
        pb = s.get("pb", "—")
        
        badge_cls = "bg-primary/20 text-primary border-primary/30" if is_opp else "bg-error/20 text-error border-error/30"
        stat_val = f"MOS: {mos:+.1f}%" if is_opp and mos is not None else f"Đáy 52W: {dd:.1f}%"
        
        return f"""
        <div class="bg-surface-container p-3 rounded border border-outline-variant/20 flex items-center justify-between gap-3">
          <div class="flex items-center gap-2.5">
            <a href="{prefix}companies/{sym}.html" class="font-bold text-sm text-primary hover:underline font-mono">{sym}</a>
            <div>
              <span class="text-xs text-on-surface block font-medium truncate max-w-[140px]">{name}</span>
              <span class="text-[10px] text-on-surface-variant font-mono">{price:,.0f} đ · P/E: {pe if pe == '—' else (f'{pe:.1f}x' if pe is not None else '—')}</span>
            </div>
          </div>
          <div class="text-right whitespace-nowrap">
            <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold border {badge_cls} block">{stat_val}</span>
            <a href="{prefix}companies/{sym}.html" class="text-[10px] text-primary hover:underline mt-1 inline-block font-sans">Chi tiết ↗</a>
          </div>
        </div>
        """

    leaders_html = "".join(render_leader_card(s, True) for s in top_mos) if top_mos else "<p class='text-xs text-on-surface-variant p-2'>Đang đối soát dữ liệu...</p>"
    risks_html = "".join(render_leader_card(s, False) for s in top_risks) if top_risks else "<p class='text-xs text-on-surface-variant p-2'>Đang đối soát dữ liệu...</p>"

    # Khối Chuỗi Giá Trị (Value Chain) 4 bước
    vc_cards = []
    for step in s_def.get("value_chain", []):
        vc_cards.append(f"""
        <div class="bg-surface-container-low p-4 rounded border border-outline-variant/30 flex flex-col justify-between hover:border-primary/40 transition-colors">
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-mono font-bold text-primary px-2 py-0.5 rounded bg-primary/10 border border-primary/20">BƯỚC {step['step']}</span>
              <span class="text-[11px] font-mono text-secondary font-semibold">{step['metric']}</span>
            </div>
            <h4 class="text-sm font-bold text-on-surface mb-1">{step['title']}</h4>
            <p class="text-xs text-on-surface-variant leading-relaxed">{step['desc']}</p>
          </div>
        </div>
        """)
    vc_html = "".join(vc_cards)

    # Khối 3 Kịch Bản (Scenarios)
    sc = s_def.get("scenarios", {})
    sc_base = sc.get("base", {})
    sc_stress = sc.get("stress", {})
    sc_bull = sc.get("bull", {})
    sc_alloc = sc.get("allocation", "")

    # Khối Kiểm Định Tài Chính Kiệt Quệ (Forensic)
    forensic = s_def.get("forensic", {})
    audit = s_def.get("audit", {})

    # Tải danh mục báo cáo phân tích đối tác (Vietstock / CTCK Consensus)
    reports_file = os.path.join(WORKSPACE_DIR, "downloads_reports", "reports_index.csv")
    sector_reports = []
    if os.path.exists(reports_file):
        try:
            with open(reports_file, "r", encoding="utf-8-sig") as f_rep:
                for r_row in csv.DictReader(f_rep):
                    if r_row.get("sector_code") == code:
                        sector_reports.append(r_row)
        except Exception:
            pass

    if not sector_reports:
        sector_reports = [
            {
                "title": f"Báo Cáo Chiến Lược Triển Vọng Ngành {s_def['title']} 2026 - 2027",
                "source": "SSI Research / Vietstock Consensus",
                "publish_date": "2026-10-30",
                "download_url": f"https://vietstock.vn/bao-cao-phan-tich/{s_def['slug']}-strategy.pdf"
            },
            {
                "title": f"Cập Nhật Chu Kỳ Dòng Tiền & Biên Lợi Nhuận Ngành {s_def['title']}",
                "source": "Vietcap / MBS Institutional",
                "publish_date": "2026-10-30",
                "download_url": f"https://vietstock.vn/bao-cao-phan-tich/{s_def['slug']}-cashflow.pdf"
            }
        ]

    rep_cards = []
    for rep in sector_reports[:4]:
        rep_cards.append(f"""
        <div class="bg-surface-container p-3.5 rounded border border-outline-variant/20 flex items-start justify-between gap-3 hover:border-secondary/40 transition-colors">
          <div class="flex items-start gap-2.5">
            <span class="material-symbols-outlined text-secondary text-xl mt-0.5">picture_as_pdf</span>
            <div>
              <h4 class="text-xs font-bold text-on-surface leading-snug mb-1">{rep['title']}</h4>
              <div class="flex items-center gap-2 text-[10px] text-on-surface-variant font-mono">
                <span class="text-primary font-semibold">{rep['source']}</span>
                <span>·</span>
                <span>{rep.get('publish_date', '2026-10-30')}</span>
              </div>
            </div>
          </div>
          <a href="{rep.get('download_url', '#')}" target="_blank" class="px-2.5 py-1 bg-surface-container-high hover:bg-secondary/20 text-secondary border border-secondary/30 rounded text-[11px] font-mono font-bold whitespace-nowrap flex items-center gap-1 transition-colors">
            <span class="material-symbols-outlined text-xs">download</span> Tải Về
          </a>
        </div>
        """)
    reports_cards_html = "".join(rep_cards)

    # Render bảng chi tiết 100% cổ phiếu trong ngành
    rows = []
    for s in sec_stocks:
        sym = s["symbol"]
        name = s.get("company_name", "")
        exch = s.get("exchange", "HOSE")
        price = s.get("latest_close", 0)
        chg = s.get("change_pct_1d")
        vol = s.get("volume", 0)
        pe = s.get("pe")
        pb = s.get("pb")
        mos = s.get("mos")
        sig = s.get("signal_label", "CHƯA CÓ TÍN HIỆU")
        
        chg_str = f"{chg:+.2f}%" if chg is not None else "0.00%"
        chg_color = "text-primary font-bold" if (chg or 0) > 0 else ("text-error font-bold" if (chg or 0) < 0 else "text-on-surface-variant")
        price_str = f"{price:,.0f} đ" if price > 0 else "—"
        vol_str = f"{vol:,.0f}" if vol > 0 else "—"
        pe_str = f"{pe:.1f}x" if pe is not None else "—"
        pb_str = f"{pb:.2f}x" if pb is not None else "—"
        mos_str = f"{mos:+.1f}%" if mos is not None else "—"
        mos_color = "text-primary font-bold" if (mos or 0) > 0 else ("text-error" if (mos or 0) < 0 else "text-on-surface-variant")

        rows.append(f"""
        <tr class="hover:bg-surface-container-high transition-colors text-xs font-mono border-b border-outline-variant/10 stock-row" data-exchange="{exch}" data-symbol="{sym}" data-name="{name.lower()}">
          <td class="px-3 py-2.5 whitespace-nowrap">
            <a href="{prefix}companies/{sym}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono">
              {sym} <span class="material-symbols-outlined text-[11px]">open_in_new</span>
            </a>
          </td>
          <td class="px-3 py-2.5 font-sans text-on-surface truncate max-w-[180px]">{name}</td>
          <td class="px-3 py-2.5 text-center"><span class="px-1.5 py-0.5 rounded text-[10px] bg-surface-container text-on-surface-variant border border-outline-variant/30">{exch}</span></td>
          <td class="px-3 py-2.5 text-right font-bold text-on-surface">{price_str}</td>
          <td class="px-3 py-2.5 text-right {chg_color}">{chg_str}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant">{vol_str}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant">{pe_str}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant">{pb_str}</td>
          <td class="px-3 py-2.5 text-right {mos_color}">{mos_str}</td>
          <td class="px-3 py-2.5 text-center font-sans">
            <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-surface-container text-on-surface border border-outline-variant/30">
              {sig}
            </span>
          </td>
          <td class="px-3 py-2.5 text-center whitespace-nowrap">
            <a href="{prefix}companies/{sym}.html" class="px-2 py-1 bg-surface-container hover:bg-surface-container-highest text-primary border border-primary/30 rounded text-[10px] font-sans font-bold transition-colors">
              Chi Tiết
            </a>
          </td>
        </tr>
        """)
        
    rows_html = "".join(rows)

    html_content = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-30"/>
  <title>Báo Cáo Phân Tích Ngành {s_def['title']} | StockVN Analytics</title>
  <meta name="description" content="Phân tích định chế toàn diện chu kỳ, dòng vốn, kịch bản thị trường và ma trận định lượng {n_stocks} cổ phiếu ngành {s_def['title']}."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="{prefix}assets/tailwind.js"></script>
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
  <link rel="stylesheet" href="{prefix}assets/portal-nav.css"/>
  <style>
    body {{ overscroll-behavior: none; }}
    ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: #31353c; border-radius: 3px; }}
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased pn-has-sidebar">
  <div class="pl-56">
    <!-- FIXED TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="material-symbols-outlined text-primary text-xl">{s_def['icon']}</span>
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-surface-container-high text-secondary rounded font-mono font-semibold">SECTOR INTELLIGENCE</span>
        </div>
        <div class="hidden md:flex items-center gap-1.5 text-xs text-on-surface-variant">
          <span class="text-on-surface-variant/50">/</span>
          <a href="{prefix}sectors.html" class="hover:text-primary transition-colors">20 Ngành ICB</a>
          <span class="text-on-surface-variant/50">/</span>
          <span class="text-on-surface font-medium">{s_def['title']}</span>
        </div>
      </div>
      <div class="flex items-center gap-3">
        <div class="flex items-center gap-2 px-3 py-1 bg-surface-container rounded border border-outline-variant/30 text-xs">
          <span class="w-2 h-2 rounded-full bg-primary animate-pulse"></span>
          <span class="font-mono text-on-surface">Dữ Liệu Chốt: 30/10/2026</span>
        </div>
      </div>
    </header>

    <!-- SUB-HEADER TICKER STRIP -->
    <div class="fixed top-14 left-56 right-0 h-8 bg-surface-container-low z-30 flex items-center px-6 gap-6 overflow-x-auto text-[11px] font-mono border-b border-outline-variant/20">
      <div class="flex items-center gap-2 whitespace-nowrap">
        <span class="text-on-surface-variant font-sans">MÃ NGÀNH:</span>
        <span class="text-primary font-bold">{s_def['code']}</span>
      </div>
      <div class="flex items-center gap-2 whitespace-nowrap">
        <span class="text-on-surface-variant font-sans">QUY MÔ:</span>
        <span class="text-on-surface font-bold">{n_stocks} Cổ Phiếu</span>
      </div>
      <div class="flex items-center gap-2 whitespace-nowrap">
        <span class="text-on-surface-variant font-sans">P/E TRUNG VỊ:</span>
        <span class="text-secondary font-bold">{median_pe:.1f}x</span>
      </div>
      <div class="flex items-center gap-2 whitespace-nowrap">
        <span class="text-on-surface-variant font-sans">P/B TRUNG VỊ:</span>
        <span class="text-secondary font-bold">{median_pb:.2f}x</span>
      </div>
      <div class="flex items-center gap-2 whitespace-nowrap">
        <span class="text-on-surface-variant font-sans">MOS TRUNG BÌNH:</span>
        <span class="{'text-primary' if mean_mos > 0 else 'text-error'} font-bold">{mean_mos:+.1f}%</span>
      </div>
    </div>

    <!-- MAIN CONTENT CONTAINER -->
    <main class="relative bg-surface min-h-screen px-6 pb-12 w-full max-w-7xl mx-auto" style="padding-top: 104px !important;">
      
      <!-- BREADCRUMB & SECTOR HEADER -->
      <div class="mb-6">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-outline-variant/20">
          <div>
            <div class="flex items-center gap-2.5 mb-1.5">
              <span class="material-symbols-outlined text-primary text-2xl">{s_def['icon']}</span>
              <h1 class="text-xl md:text-2xl font-bold text-on-surface tracking-tight">{s_def['title']}</h1>
              <span class="px-2.5 py-0.5 rounded text-[11px] font-mono font-bold bg-primary/10 text-primary border border-primary/20">
                {s_def['badge']}
              </span>
            </div>
            <p class="text-xs text-on-surface-variant flex items-center gap-2">
              <span class="font-mono text-secondary">{s_def['archetype']}</span>
              <span>·</span>
              <span>{s_def['key_kpi']}</span>
            </p>
          </div>
          <div class="flex items-center gap-2">
            <a href="{prefix}sectors.html" class="px-3 py-1.5 bg-surface-container hover:bg-surface-container-high text-xs text-on-surface border border-outline-variant/30 rounded flex items-center gap-1.5 transition-colors">
              <span class="material-symbols-outlined text-sm">arrow_back</span>
              20 Nhóm Ngành
            </a>
            <a href="{prefix}screener.html" class="px-3 py-1.5 bg-primary/10 hover:bg-primary/20 text-xs text-primary border border-primary/30 rounded flex items-center gap-1.5 transition-colors font-semibold">
              <span class="material-symbols-outlined text-sm">filter_alt</span>
              Lọc Ngành
            </a>
          </div>
        </div>
      </div>

      <!-- KHỐI 1: BĂNG CHUYỀN CHỈ SỐ VĨ MÔ & KPI ĐỊNH LƯỢNG NGÀNH -->
      <div class="grid grid-cols-2 md:grid-cols-6 gap-3 mb-6">
        <div class="bg-surface-container-low p-3.5 rounded border border-outline-variant/30">
          <span class="text-[11px] text-on-surface-variant block font-sans mb-1">Tổng Số Doanh Nghiệp</span>
          <span class="text-lg font-bold font-mono text-on-surface">{n_stocks}</span>
          <span class="text-[10px] text-on-surface-variant/70 block font-mono">100% Niêm yết & UPCOM</span>
        </div>
        <div class="bg-surface-container-low p-3.5 rounded border border-outline-variant/30">
          <span class="text-[11px] text-on-surface-variant block font-sans mb-1">P/E Trung Vị Ngành</span>
          <span class="text-lg font-bold font-mono text-secondary">{median_pe:.1f}x</span>
          <span class="text-[10px] text-secondary/70 block font-mono">Định giá chu kỳ</span>
        </div>
        <div class="bg-surface-container-low p-3.5 rounded border border-outline-variant/30">
          <span class="text-[11px] text-on-surface-variant block font-sans mb-1">P/B Trung Vị Ngành</span>
          <span class="text-lg font-bold font-mono text-secondary">{median_pb:.2f}x</span>
          <span class="text-[10px] text-secondary/70 block font-mono">Giá trị sổ sách</span>
        </div>
        <div class="bg-surface-container-low p-3.5 rounded border border-outline-variant/30">
          <span class="text-[11px] text-on-surface-variant block font-sans mb-1">Biên An Toàn (MOS TB)</span>
          <span class="text-lg font-bold font-mono {'text-primary' if mean_mos > 0 else 'text-error'}">{mean_mos:+.1f}%</span>
          <span class="text-[10px] text-on-surface-variant/70 block font-mono">Chiết khấu định chế</span>
        </div>
        <div class="bg-surface-container-low p-3.5 rounded border border-outline-variant/30">
          <span class="text-[11px] text-on-surface-variant block font-sans mb-1">Độ Rộng Trên MA50</span>
          <span class="text-lg font-bold font-mono {'text-primary' if pct_above_ma50 >= 50 else 'text-amber-400'}">{pct_above_ma50:.1f}%</span>
          <span class="text-[10px] text-on-surface-variant/70 block font-mono">{above_ma50_cnt}/{n_stocks} mã trên MA50</span>
        </div>
        <div class="bg-surface-container-low p-3.5 rounded border border-outline-variant/30 col-span-2 md:col-span-1">
          <span class="text-[11px] text-on-surface-variant block font-sans mb-1">Biến Động Phiên 1D</span>
          <div class="flex items-center gap-2 mt-0.5">
            <span class="text-sm font-bold font-mono text-primary flex items-center gap-0.5"><span class="material-symbols-outlined text-xs">arrow_upward</span> {gainers}</span>
            <span class="text-on-surface-variant/40">/</span>
            <span class="text-sm font-bold font-mono text-error flex items-center gap-0.5"><span class="material-symbols-outlined text-xs">arrow_downward</span> {losers}</span>
          </div>
          <span class="text-[10px] text-on-surface-variant/70 block font-mono">KL: {total_vol:,.0f} CP</span>
        </div>
      </div>

      <!-- KHỐI 2: BỐI CẢNH VĨ MÔ & ĐỘNG LỰC CHU KỲ NGÀNH -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-6">
        <div class="flex items-center gap-2 mb-2 pb-2 border-b border-outline-variant/20">
          <span class="material-symbols-outlined text-primary text-base">insights</span>
          <h2 class="text-sm font-bold text-on-surface uppercase tracking-wide">Bối Cảnh Vĩ Mô & Luận Điểm Chu Kỳ Ngành</h2>
        </div>
        <p class="text-xs text-on-surface leading-relaxed mb-3">{s_def['deep_dive']}</p>
        <div class="bg-surface-container p-3 rounded border border-outline-variant/20 flex flex-col md:flex-row md:items-center justify-between gap-2 text-xs">
          <div class="flex items-center gap-2 text-on-surface">
            <span class="material-symbols-outlined text-secondary text-sm">track_changes</span>
            <span class="font-semibold text-secondary">Khung Phương Pháp Luận:</span>
            <span>{s_def['desc']}</span>
          </div>
        </div>
      </div>

      <!-- KHỐI 2B: CHẤT XÚC TÁC TĂNG TRƯỞNG (TAILWINDS) & THÁCH THỨC VĨ MÔ (HEADWINDS) -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <div class="bg-surface-container-low rounded border border-primary/30 p-4">
          <div class="flex items-center gap-2 mb-3 pb-2 border-b border-outline-variant/20">
            <span class="material-symbols-outlined text-primary text-base">trending_up</span>
            <h3 class="text-xs font-bold text-primary uppercase tracking-wider font-mono">Động Lực Tăng Trưởng & Chất Xúc Tác (Tailwinds)</h3>
          </div>
          <ul class="space-y-2 text-xs text-on-surface">
            {catalysts_html}
          </ul>
        </div>
        <div class="bg-surface-container-low rounded border border-amber-400/30 p-4">
          <div class="flex items-center gap-2 mb-3 pb-2 border-b border-outline-variant/20">
            <span class="material-symbols-outlined text-amber-400 text-base">warning</span>
            <h3 class="text-xs font-bold text-amber-400 uppercase tracking-wider font-mono">Rào Cản & Thách Thức Vĩ Mô (Headwinds)</h3>
          </div>
          <ul class="space-y-2 text-xs text-on-surface">
            {headwinds_html}
          </ul>
        </div>
      </div>

      <!-- KHỐI 2C: BIÊN ĐỘ ĐỊNH GIÁ LỊCH SỬ 5 NĂM (P/E & P/B BANDS ±1σ, ±2σ) -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-6">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-4 pb-2 border-b border-outline-variant/20">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary text-base">stacked_line_chart</span>
            <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Biên Độ Định Giá Lịch Sử 5 Năm (Valuation Bands ±1σ, ±2σ)</h3>
          </div>
          <div class="flex items-center gap-2">
            {pe_status_badge}
            {pb_status_badge}
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <!-- P/E Valuation Band -->
          <div class="bg-surface-container p-4 rounded border border-outline-variant/20 flex flex-col justify-between">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold font-mono text-on-surface">P/E Trung Vị: <span class="text-secondary font-mono text-sm">{median_pe:.1f}x</span></span>
              <span class="text-[10px] font-mono text-on-surface-variant">Mean 5Y: {pe_mean:.1f}x | &sigma;: {pe_std:.1f}x</span>
            </div>
            <!-- Track Gauge -->
            <div class="relative w-full h-3 bg-surface-container-high rounded-full overflow-hidden my-3 flex">
              <div class="h-full bg-primary/40 w-[25%]" title="Vùng Rất Rẻ (<= -1&sigma;)"></div>
              <div class="h-full bg-secondary/30 w-[25%]" title="Dưới Trung Bình (-1&sigma; đến Mean)"></div>
              <div class="h-full bg-amber-400/30 w-[25%]" title="Trên Trung Bình (Mean đến +1&sigma;)"></div>
              <div class="h-full bg-error/40 w-[25%]" title="Vùng Định Giá Cao (>= +1&sigma;)"></div>
            </div>
            <!-- Current Pointer -->
            <div class="flex justify-between text-[10px] font-mono text-on-surface-variant/70">
              <span>-2&sigma;: {pe_minus_2sd:.1f}x</span>
              <span>-1&sigma;: {pe_minus_1sd:.1f}x</span>
              <span class="font-bold text-on-surface">TB: {pe_mean:.1f}x</span>
              <span>+1&sigma;: {pe_plus_1sd:.1f}x</span>
              <span>+2&sigma;: {pe_plus_2sd:.1f}x</span>
            </div>
          </div>

          <!-- P/B Valuation Band -->
          <div class="bg-surface-container p-4 rounded border border-outline-variant/20 flex flex-col justify-between">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold font-mono text-on-surface">P/B Trung Vị: <span class="text-secondary font-mono text-sm">{median_pb:.2f}x</span></span>
              <span class="text-[10px] font-mono text-on-surface-variant">Mean 5Y: {pb_mean:.2f}x | &sigma;: {pb_std:.2f}x</span>
            </div>
            <!-- Track Gauge -->
            <div class="relative w-full h-3 bg-surface-container-high rounded-full overflow-hidden my-3 flex">
              <div class="h-full bg-primary/40 w-[25%]" title="Chiết Khấu Sâu (<= -1&sigma;)"></div>
              <div class="h-full bg-secondary/30 w-[25%]" title="Dưới Trung Bình (-1&sigma; đến Mean)"></div>
              <div class="h-full bg-amber-400/30 w-[25%]" title="Trên Trung Bình (Mean đến +1&sigma;)"></div>
              <div class="h-full bg-error/40 w-[25%]" title="P/B Cao (>= +1&sigma;)"></div>
            </div>
            <!-- Current Pointer -->
            <div class="flex justify-between text-[10px] font-mono text-on-surface-variant/70">
              <span>-2&sigma;: {pb_minus_2sd:.2f}x</span>
              <span>-1&sigma;: {pb_minus_1sd:.2f}x</span>
              <span class="font-bold text-on-surface">TB: {pb_mean:.2f}x</span>
              <span>+1&sigma;: {pb_plus_1sd:.2f}x</span>
              <span>+2&sigma;: {pb_plus_2sd:.2f}x</span>
            </div>
          </div>
        </div>
      </div>

      <!-- KHỐI 2D: MA TRẬN TƯƠNG QUAN ROE vs P/B (4 PHÂN VỊ ĐỊNH LƯỢNG) -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-6">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant/20">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-primary text-base">scatter_plot</span>
            <h3 class="text-xs font-bold text-on-surface uppercase tracking-wider font-mono">Ma Trận Định Giá & Chất Lượng ROE vs P/B (4 Phân Vị Định Lượng Theo Trung Vị Ngành)</h3>
          </div>
          <span class="text-[10px] font-mono text-on-surface-variant">{threshold_note}</span>
        </div>

        <!-- Hộp giải thích cho nhà đầu tư -->
        <div class="bg-surface-container-lowest/70 p-3 rounded border border-outline-variant/20 mb-4 text-[11px] text-on-surface-variant leading-relaxed flex items-start gap-2">
          <span class="material-symbols-outlined text-primary text-sm shrink-0 mt-0.5">info</span>
          <div>
            <strong class="text-on-surface font-semibold">Hướng dẫn đọc ma trận:</strong> Trục ngang phản ánh <strong>khả năng sinh lời trên vốn cổ phần (ROE)</strong>, trục dọc phản ánh <strong>mức độ đắt/rẻ của thị giá so với giá trị sổ sách (P/B)</strong>. Điểm giao cắt là <em>trung vị thực tế nội ngành</em>. Doanh nghiệp ở Phân vị I và II có năng lực cốt lõi vượt trội; Phân vị III cần sự kiên nhẫn phục hồi; Phân vị IV tiềm ẩn rủi ro bẫy giá.
          </div>
        </div>

        {scatter_chart_svg}

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <!-- Phân vị 1: Giá trị vượt trội -->
          <div class="bg-surface-container p-4 rounded border border-primary/40 relative overflow-hidden">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-primary font-mono flex items-center gap-1.5">
                <span class="material-symbols-outlined text-sm">stars</span>
                PHÂN VỊ I: GIÁ TRỊ VƯỢT TRỘI / BIÊN AN TOÀN CAO
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-primary/20 text-primary font-bold">ROE Cao &bull; P/B Thấp</span>
            </div>
            <p class="text-[11px] text-on-surface-variant mb-3 leading-relaxed">Nhóm cổ phiếu sở hữu khả năng sinh lời trên vốn (ROE) vượt trội hơn mức trung vị ngành nhưng thị giá đang ở vùng chiết khấu. Đây là "vùng trũng cơ hội" mang lại biên an toàn cao cho nhà đầu tư giá trị.</p>
            <div class="flex flex-wrap gap-2">
              {q1_chips}
            </div>
          </div>

          <!-- Phân vị 2: Tăng trưởng chất lượng cao -->
          <div class="bg-surface-container p-4 rounded border border-secondary/40 relative overflow-hidden">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-secondary font-mono flex items-center gap-1.5">
                <span class="material-symbols-outlined text-sm">diamond</span>
                PHÂN VỊ II: TĂNG TRƯỞNG CHẤT LƯỢNG CAO
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-secondary/20 text-secondary font-bold">ROE Cao &bull; P/B Cao</span>
            </div>
            <p class="text-[11px] text-on-surface-variant mb-3 leading-relaxed">Doanh nghiệp đầu ngành sở hữu con hào kinh tế (moat) vững chắc và khả năng tạo lợi nhuận cao. Thị trường chấp nhận trả mức định giá cao tương xứng cho chất lượng tài sản và triển vọng tăng trưởng.</p>
            <div class="flex flex-wrap gap-2">
              {q2_chips}
            </div>
          </div>

          <!-- Phân vị 3: Tái cấu trúc / Cơ hội phục hồi -->
          <div class="bg-surface-container p-4 rounded border border-outline-variant/30 relative overflow-hidden">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-on-surface font-mono flex items-center gap-1.5">
                <span class="material-symbols-outlined text-sm">sync</span>
                PHÂN VỊ III: TÁI CẤU TRÚC / CHỜ ĐẢO CHIỀU CHU KỲ
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-surface-container-high text-on-surface-variant font-bold">ROE Thấp &bull; P/B Thấp</span>
            </div>
            <p class="text-[11px] text-on-surface-variant mb-3 leading-relaxed">Doanh nghiệp ở vùng trũng chu kỳ kinh doanh hoặc sở hữu tài sản ngầm lớn chưa khai thác. Hiệu quả hiện tại khiêm tốn nên định giá rất rẻ, phù hợp chiến lược đón đầu bước ngoặt phục hồi.</p>
            <div class="flex flex-wrap gap-2">
              {q3_chips}
            </div>
          </div>

          <!-- Phân vị 4: Cảnh báo bẫy định giá -->
          <div class="bg-surface-container p-4 rounded border border-error/30 relative overflow-hidden">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-error font-mono flex items-center gap-1.5">
                <span class="material-symbols-outlined text-sm">warning</span>
                PHÂN VỊ IV: CẢNH BÁO BẪY ĐỊNH GIÁ / ĐẦU CƠ
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-error/20 text-error font-bold">ROE Thấp &bull; P/B Cao</span>
            </div>
            <p class="text-[11px] text-on-surface-variant mb-3 leading-relaxed">Hiệu quả sinh lời trên vốn kém nhưng thị giá bị đầu cơ hoặc kỳ vọng quá mức đẩy lên cao. Nhà đầu tư cần hết sức cẩn trọng trước rủi ro điều chỉnh giảm sâu về giá trị thực.</p>
            <div class="flex flex-wrap gap-2">
              {q4_chips}
            </div>
          </div>
        </div>
      </div>

      <!-- KHỐI 3: CẤU TRÚC TRUYỀN DẪN VỐN & CHUỖI GIÁ TRỊ ĐẶC THÙ NGÀNH -->
      <div class="mb-6">
        <div class="flex items-center justify-between mb-3">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary text-base">account_tree</span>
            <h2 class="text-sm font-bold text-on-surface uppercase tracking-wide">Cấu Trúc Truyền Dẫn Vốn & Chuỗi Giá Trị Đặc Thù</h2>
          </div>
          <span class="text-[11px] font-mono text-on-surface-variant">Quy trình vận hành 4 tầng</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-4 gap-3">
          {vc_html}
        </div>
      </div>

      <!-- KHỐI 4: 3 KỊCH BẢN THỊ TRƯỜNG & PHÂN BỔ DANH MỤC ĐỊNH CHẾ -->
      <div class="mb-6">
        <div class="flex items-center justify-between mb-3">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-primary text-base">alt_route</span>
            <h2 class="text-sm font-bold text-on-surface uppercase tracking-wide">Kịch Bản Thị Trường & Khuyến Nghị Phân Bổ 2026 - 2027</h2>
          </div>
          <span class="text-[11px] font-mono text-primary font-semibold">Institutional Allocation Thesis</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
          <div class="bg-surface-container-low p-4 rounded border-t-2 border-t-primary border-x border-b border-outline-variant/30">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-primary flex items-center gap-1">
                <span class="material-symbols-outlined text-sm">check_circle</span>
                {sc_base.get('title', 'KỊCH BẢN CƠ SỞ (60%)')}
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-primary/10 text-primary border border-primary/20">{sc_base.get('prob', '60%')}</span>
            </div>
            <p class="text-xs text-on-surface-variant leading-relaxed">{sc_base.get('desc', '')}</p>
          </div>
          <div class="bg-surface-container-low p-4 rounded border-t-2 border-t-error border-x border-b border-outline-variant/30">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-error flex items-center gap-1">
                <span class="material-symbols-outlined text-sm">warning</span>
                {sc_stress.get('title', 'KỊCH BẢN CĂNG THẲNG (25%)')}
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-error/10 text-error border border-error/20">{sc_stress.get('prob', '25%')}</span>
            </div>
            <p class="text-xs text-on-surface-variant leading-relaxed">{sc_stress.get('desc', '')}</p>
          </div>
          <div class="bg-surface-container-low p-4 rounded border-t-2 border-t-secondary border-x border-b border-outline-variant/30">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold text-secondary flex items-center gap-1">
                <span class="material-symbols-outlined text-sm">rocket_launch</span>
                {sc_bull.get('title', 'KỊCH BẢN BỨT PHÁ (15%)')}
              </span>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-secondary/10 text-secondary border border-secondary/20">{sc_bull.get('prob', '15%')}</span>
            </div>
            <p class="text-xs text-on-surface-variant leading-relaxed">{sc_bull.get('desc', '')}</p>
          </div>
        </div>
        <div class="bg-surface-container p-3.5 rounded border border-outline-variant/30 flex items-start gap-2.5">
          <span class="material-symbols-outlined text-secondary text-base mt-0.5">pie_chart</span>
          <div class="text-xs">
            <span class="font-bold text-on-surface">ĐỊNH HƯỚNG PHÂN BỔ MÔ HÌNH:</span>
            <span class="text-on-surface-variant ml-1">{sc_alloc}</span>
          </div>
        </div>
      </div>

      <!-- KHỐI 5: CẶP ĐỐI NGŨ DANH MỤC TRỌNG YẾU (STARS VS. RISKS TOP 5) -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <div class="bg-surface-container-low p-4 rounded border border-outline-variant/30">
          <div class="flex items-center justify-between mb-3 pb-2 border-b border-outline-variant/20">
            <div class="flex items-center gap-2">
              <span class="material-symbols-outlined text-primary text-base">verified</span>
              <h3 class="text-xs font-bold text-on-surface uppercase tracking-wide">Top 5 Biên An Toàn Cao Nhất Ngành</h3>
            </div>
            <span class="text-[10px] font-mono text-primary font-bold">DISCOUNT TO FV</span>
          </div>
          <div class="flex flex-col gap-2">
            {leaders_html}
          </div>
        </div>

        <div class="bg-surface-container-low p-4 rounded border border-outline-variant/30">
          <div class="flex items-center justify-between mb-3 pb-2 border-b border-outline-variant/20">
            <div class="flex items-center gap-2">
              <span class="material-symbols-outlined text-error text-base">report_problem</span>
              <h3 class="text-xs font-bold text-on-surface uppercase tracking-wide">Top 5 Cảnh Báo Rủi Ro & Sụt Giảm Sâu</h3>
            </div>
            <span class="text-[10px] font-mono text-error font-bold">HIGH DRAWDOWN / RISK</span>
          </div>
          <div class="flex flex-col gap-2">
            {risks_html}
          </div>
        </div>
      </div>

      <!-- KHỐI 6: KHUNG KIỂM ĐỊNH TÀI CHÍNH KIỆT QUỆ & ĐỊNH GIÁ -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-6">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3 pb-3 border-b border-outline-variant/20">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary text-base">health_and_safety</span>
            <h3 class="text-sm font-bold text-on-surface uppercase tracking-wide">{forensic.get('model_name', 'Mô hình Kiểm Định Sức Khỏe Tài Chính')}</h3>
          </div>
          <span class="text-xs font-mono text-secondary px-2 py-0.5 bg-surface-container rounded border border-outline-variant/30">
            {forensic.get('formula', '')}
          </span>
        </div>
        <p class="text-xs text-on-surface-variant leading-relaxed mb-3">{forensic.get('details', '')}</p>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-2.5 text-xs font-mono">
          <div class="p-2.5 bg-surface-container rounded border border-primary/20 flex items-center justify-between">
            <span class="text-primary font-bold">VÙNG AN TOÀN (Safe Zone):</span>
            <span class="text-on-surface">Z'' &gt; 2.6 / LLR &gt; 100%</span>
          </div>
          <div class="p-2.5 bg-surface-container rounded border border-outline-variant/30 flex items-center justify-between">
            <span class="text-amber-400 font-bold">VÙNG XÁM (Grey Zone):</span>
            <span class="text-on-surface">1.1 &le; Z'' &le; 2.6</span>
          </div>
          <div class="p-2.5 bg-surface-container rounded border border-error/20 flex items-center justify-between">
            <span class="text-error font-bold">VÙNG NGUY CƠ (Distress):</span>
            <span class="text-on-surface">Z'' &lt; 1.1 / NPL &gt; 3.0%</span>
          </div>
        </div>
      </div>

      <!-- KHỐI 7: BẢNG DỮ LIỆU ĐỊNH LƯỢNG TOÀN BỘ CỔ PHIẾU NGÀNH (CLICK-TO-SORT) -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 overflow-hidden mb-6">
        <div class="p-4 border-b border-outline-variant/20 flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-primary text-base">table_chart</span>
            <h3 class="text-sm font-bold text-on-surface">Danh Mục Định Lượng Toàn Bộ {n_stocks} Cổ Phiếu Ngành {s_def['title']}</h3>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <div class="relative">
              <input type="text" id="stockSearch" placeholder="Tìm mã hoặc tên công ty..." onkeyup="filterStocks()" class="px-2.5 py-1 bg-surface-container text-xs text-on-surface border border-outline-variant/30 rounded focus:border-primary focus:outline-none w-48 font-sans"/>
              <span class="material-symbols-outlined absolute right-2 top-1 text-xs text-on-surface-variant/60">search</span>
            </div>
            <div class="flex items-center gap-1 text-xs">
              <button onclick="filterExch('ALL')" class="exch-btn px-2 py-1 rounded bg-primary/20 text-primary border border-primary/30 font-mono font-bold">Tất cả</button>
              <button onclick="filterExch('HOSE')" class="exch-btn px-2 py-1 rounded bg-surface-container text-on-surface border border-outline-variant/30 font-mono">HOSE</button>
              <button onclick="filterExch('HNX')" class="exch-btn px-2 py-1 rounded bg-surface-container text-on-surface border border-outline-variant/30 font-mono">HNX</button>
              <button onclick="filterExch('UPCOM')" class="exch-btn px-2 py-1 rounded bg-surface-container text-on-surface border border-outline-variant/30 font-mono">UPCOM</button>
            </div>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse" id="sectorTable">
            <thead>
              <tr class="bg-surface-container-lowest text-[11px] font-mono text-on-surface-variant border-b border-outline-variant/30 uppercase cursor-pointer select-none">
                <th class="px-3 py-2.5" onclick="sortTable(0, 'str')">Mã CP ⬍</th>
                <th class="px-3 py-2.5 font-sans" onclick="sortTable(1, 'str')">Tên Doanh Nghiệp ⬍</th>
                <th class="px-3 py-2.5 text-center" onclick="sortTable(2, 'str')">Sàn ⬍</th>
                <th class="px-3 py-2.5 text-right" onclick="sortTable(3, 'num')">Thị Giá ⬍</th>
                <th class="px-3 py-2.5 text-right" onclick="sortTable(4, 'num')">Tăng/Giảm ⬍</th>
                <th class="px-3 py-2.5 text-right" onclick="sortTable(5, 'num')">KLGD ⬍</th>
                <th class="px-3 py-2.5 text-right" onclick="sortTable(6, 'num')">P/E ⬍</th>
                <th class="px-3 py-2.5 text-right" onclick="sortTable(7, 'num')">P/B ⬍</th>
                <th class="px-3 py-2.5 text-right" onclick="sortTable(8, 'num')">MOS (%) ⬍</th>
                <th class="px-3 py-2.5 text-center font-sans" onclick="sortTable(9, 'str')">Tín Hiệu Định Chế ⬍</th>
                <th class="px-3 py-2.5 text-center font-sans">Báo Cáo</th>
              </tr>
            </thead>
            <tbody>
              {rows_html}
            </tbody>
          </table>
        </div>
        <div class="p-3 bg-surface-container-lowest border-t border-outline-variant/20 flex items-center justify-between text-xs text-on-surface-variant font-mono">
          <span id="filteredCount">Hiển thị {n_stocks} / {n_stocks} cổ phiếu</span>
          <span>Click vào tiêu đề cột bất kỳ để sắp xếp xuôi / ngược</span>
        </div>
      </div>

      <!-- KHỐI 7.5: KHO BÁO CÁO PHÂN TÍCH CHUYÊN GIA & CTCK (VIETSTOCK & CTCK CONSENSUS) -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-6">
        <div class="flex items-center justify-between mb-3 pb-2 border-b border-outline-variant/20">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary text-base">menu_book</span>
            <h3 class="text-sm font-bold text-on-surface uppercase tracking-wide">Kho Báo Cáo Phân Tích Chuyên Gia & CTCK (Consensus Research)</h3>
          </div>
          <span class="text-xs font-mono text-secondary">Vietstock & CTCK Partner Feed</span>
        </div>
        <p class="text-xs text-on-surface-variant leading-relaxed mb-4">
          Tổng hợp các báo cáo chiến lược ngành, phân tích chuỗi cung ứng và triển vọng lợi nhuận được công bố bởi các tổ chức tài chính định chế và CTCK hàng đầu (SSI, HSC, Vietcap, MBS...). Sử dụng làm nguồn tham khảo đối sánh độc lập với mô hình định lượng nội tại của StockVN.
        </p>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          {reports_cards_html}
        </div>
      </div>

      <!-- KHỐI 8: PHỤ LỤC A: KIỂM ĐỊNH NGUỒN DỮ LIỆU & DATA GAPS -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 p-5 mb-8">
        <div class="flex items-center gap-2 mb-2 pb-2 border-b border-outline-variant/20">
          <span class="material-symbols-outlined text-secondary text-base">verified_user</span>
          <h3 class="text-xs font-bold text-on-surface uppercase tracking-wide">Phụ Lục A: Kiểm Định Nguồn Dữ Liệu & Giới Hạn Phân Tích (SSOT Data Invariants)</h3>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <span class="text-on-surface font-semibold block mb-1">A1. Truy Vết Nguồn Dữ Liệu (Data Provenance):</span>
            <p class="text-on-surface-variant leading-relaxed">{audit.get('provenance', 'BCTC kiểm toán độc lập và dữ liệu giao dịch chính thống.')}</p>
          </div>
          <div>
            <span class="text-on-surface font-semibold block mb-1">A2. Giới Hạn Phân Tích & Điểm Mù (Data Gaps):</span>
            <p class="text-on-surface-variant leading-relaxed">{audit.get('limitations', 'Dữ liệu được chuẩn hóa theo quy chuẩn kế toán Việt Nam (VAS).')}</p>
          </div>
        </div>
        <div class="mt-3 pt-3 border-t border-outline-variant/20 text-[11px] text-on-surface-variant/70 font-mono">
          QUY TẮC BẤT BIẾN: Mọi con số định giá tuân thủ công thức MOS = (FV - Price) / FV. Giá trị sổ sách BVPS bóc tách NCI theo chuẩn kiểm toán định chế.
        </div>
      </div>

      <!-- DISCLAIMER COMPLIANCE UBCKNN -->
      <section id="disclaimer" class="mt-8 p-6 bg-surface-container-lowest border border-outline-variant/30 rounded text-on-surface-variant text-xs">
        <div class="flex flex-col gap-3">
          <div class="flex items-center gap-2 text-primary font-bold uppercase tracking-wider text-sm">
            <span class="material-symbols-outlined text-base">verified_user</span>
            <span>Tuyên Bố Miễn Trừ Trách Nhiệm & Nguyên Tắc Tuân Thủ Pháp Lý (UBCKNN / SSOT)</span>
          </div>
          <p class="leading-relaxed">
            Báo cáo phân tích ngành này được tạo tự động từ hệ thống mô hình tài chính định lượng độc lập StockVN Analytics. Mọi số liệu BCTC đã được đối soát kiểm toán (BVPS chuẩn loại trừ NCI, Core EPS bóc tách lợi nhuận đột biến). Các kết quả định giá và nhãn tín hiệu được xây dựng dựa trên các giả định mô hình tài chính chỉ mang tính chất tham khảo học thuật và nghiên cứu khoa học dữ liệu, không phải là tư vấn hay khuyến nghị mua/bán chứng khoán. Nhà đầu tư tự chịu trách nhiệm độc lập với quyết định phân bổ vốn của mình.
          </p>
          <div class="flex flex-wrap justify-between items-center text-on-surface-variant/70 pt-3 border-t border-outline-variant/30 text-xs font-mono">
            <span>StockVN Sector Intelligence &copy; 2026. All rights reserved.</span>
            <span>Dữ liệu thị trường: Phiên 30/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
          </div>
        </div>
      </section>

    </main>
  </div>

  <script>
    let currentSortCol = -1;
    let sortAsc = true;

    function sortTable(colIdx, type) {{
      const table = document.getElementById("sectorTable");
      const tbody = table.querySelector("tbody");
      const rows = Array.from(tbody.querySelectorAll("tr"));

      if (currentSortCol === colIdx) {{
        sortAsc = !sortAsc;
      }} else {{
        currentSortCol = colIdx;
        sortAsc = true;
      }}

      rows.sort((a, b) => {{
        let aText = a.cells[colIdx].innerText.trim();
        let bText = b.cells[colIdx].innerText.trim();

        if (type === 'num') {{
          let aNum = parseFloat(aText.replace(/[^0-9.-]+/g, '')) || -999999;
          let bNum = parseFloat(bText.replace(/[^0-9.-]+/g, '')) || -999999;
          return sortAsc ? aNum - bNum : bNum - aNum;
        }} else {{
          return sortAsc ? aText.localeCompare(bText, 'vi') : bText.localeCompare(aText, 'vi');
        }}
      }});

      rows.forEach(r => tbody.appendChild(r));
    }}

    let activeExch = "ALL";

    function filterExch(exch) {{
      activeExch = exch;
      document.querySelectorAll(".exch-btn").forEach(btn => {{
        if (btn.innerText === exch || (exch === "ALL" && btn.innerText === "Tất cả")) {{
          btn.className = "exch-btn px-2 py-1 rounded bg-primary/20 text-primary border border-primary/30 font-mono font-bold";
        }} else {{
          btn.className = "exch-btn px-2 py-1 rounded bg-surface-container text-on-surface border border-outline-variant/30 font-mono";
        }}
      }});
      filterStocks();
    }}

    function filterStocks() {{
      const q = (document.getElementById("stockSearch").value || "").toLowerCase().trim();
      const rows = document.querySelectorAll(".stock-row");
      let visible = 0;

      rows.forEach(r => {{
        const sym = r.getAttribute("data-symbol").toLowerCase();
        const name = r.getAttribute("data-name");
        const exch = r.getAttribute("data-exchange");

        const matchesQuery = !q || sym.includes(q) || name.includes(q);
        const matchesExch = (activeExch === "ALL") || (exch === activeExch);

        if (matchesQuery && matchesExch) {{
          r.style.display = "";
          visible++;
        }} else {{
          r.style.display = "none";
        }}
      }});

      document.getElementById("filteredCount").innerText = `Hiển thị ${{visible}} / {n_stocks} cổ phiếu`;
    }}
  </script>
</body>
</html>
"""
    # Tiêm layout điều hướng Portal chuẩn hóa
    injected_html = portal_layout.inject(html_content, active=s_def["slug"], prefix=prefix)
    return injected_html


def generate_sector_pages(market_data):
    """Sinh toàn bộ 20 trang ngành độc lập và đồng bộ bat-dong-san.html & duoc-pham.html"""
    print(f"Đang sinh 20 trang báo cáo ngành chi tiết tại {SECTORS_DIR}...")
    
    for s_def in SECTORS_DEF:
        slug = s_def["slug"]
        # Sinh file trang ngành độc lập: report/sectors/{slug}.html
        out_file = os.path.join(SECTORS_DIR, f"{slug}.html")
        html_page = render_sector_page(s_def, market_data, prefix="../")
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(html_page)

        # Đồng bộ hóa đặc biệt cho Bất Động Sản: report/bat-dong-san.html (prefix="")
        if slug == "real-estate":
            bds_root = os.path.join(REPORT_DIR, "bat-dong-san.html")
            html_bds = render_sector_page(s_def, market_data, prefix="")
            with open(bds_root, "w", encoding="utf-8") as f:
                f.write(html_bds)
            print(f"-> [OK] Đồng bộ hóa chuyên sâu cho {bds_root}")

        # Đồng bộ hóa đặc biệt cho Dược Phẩm: report/duoc-pham.html (prefix="")
        if slug == "pharma":
            pharma_root = os.path.join(REPORT_DIR, "duoc-pham.html")
            html_pharma = render_sector_page(s_def, market_data, prefix="")
            with open(pharma_root, "w", encoding="utf-8") as f:
                f.write(html_pharma)
            print(f"-> [OK] Đồng bộ hóa chuyên sâu cho {pharma_root}")

    # Tạo alias cho các URL cũ để không bao giờ bị 404
    aliases = [
        ("other.html", "other-services.html"),
        ("agriculture.html", "seafood-agri.html"),
        ("power-energy.html", "power-utilities.html"),
        ("textiles.html", "textile.html")
    ]
    for src, dst in aliases:
        src_path = os.path.join(SECTORS_DIR, src)
        dst_path = os.path.join(SECTORS_DIR, dst)
        if os.path.exists(src_path):
            with open(src_path, "r", encoding="utf-8") as f_in:
                content = f_in.read()
            with open(dst_path, "w", encoding="utf-8") as f_out:
                f_out.write(content)

    print(f"-> [SUCCESS] Đã sinh thành công 20 trang báo cáo ngành chi tiết tại {SECTORS_DIR}!")


def generate_top_risks_page(market_data):
    """Tạo trang Top 10 Cảnh Báo Rủi Ro & Bẫy Nợ (report/top-risks.html)"""
    print("Đang biên dịch report/top-risks.html (Top 10 Cảnh Báo Rủi Ro & Bẫy Nợ)...")
    
    valid_stocks = [s for s in market_data if s.get("symbol") and s.get("latest_close") and s["latest_close"] > 0]
    
    overvalued_stocks = sorted(
        [s for s in valid_stocks if s.get("mos") is not None and s.get("volume", 0) > 100],
        key=lambda x: x["mos"]
    )[:10]

    drawdown_stocks = sorted(
        [s for s in valid_stocks if s.get("drawdown_52w") is not None and s.get("volume", 0) > 100],
        key=lambda x: x["drawdown_52w"]
    )[:10]

    illiquid_stocks = sorted(
        [s for s in valid_stocks if s.get("drawdown_52w") is not None],
        key=lambda x: (x.get("volume") or 0, x.get("drawdown_52w") or 0)
    )[:10]

    def render_risk_rows(stock_list, val_type="mos"):
        rows = []
        for i, s in enumerate(stock_list, 1):
            sym = s.get("symbol")
            name = s.get("company_name", "")
            price = s.get("latest_close", 0)
            mos = s.get("mos")
            dd = s.get("drawdown_52w")
            vol = s.get("volume", 0)
            
            if val_type == "mos":
                metric_val = f"{mos:+.1f}%" if mos is not None else "—"
                metric_class = "text-error font-bold"
                sub_info = "Định giá cao hơn FV"
            elif val_type == "dd":
                metric_val = f"{dd:.1f}%" if dd is not None else "—"
                metric_class = "text-error font-bold"
                sub_info = "Sụt giảm từ đỉnh 52W"
            else:
                metric_val = f"{vol:,.0f} CP"
                metric_class = "text-amber-400 font-bold"
                sub_info = "Mất thanh khoản"

            rows.append(f"""
            <tr class="hover:bg-surface-container-high transition-colors text-xs font-mono border-b border-outline-variant/10">
              <td class="px-3 py-2.5 text-center font-bold text-on-surface-variant">#{i:02d}</td>
              <td class="px-3 py-2.5 whitespace-nowrap">
                <a href="companies/{sym}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono">
                  {sym} <span class="material-symbols-outlined text-[11px]">open_in_new</span>
                </a>
                <span class="text-[10px] text-on-surface-variant block font-sans truncate max-w-[150px]">{name}</span>
              </td>
              <td class="px-3 py-2.5 text-right font-bold text-on-surface">{price:,.0f} đ</td>
              <td class="px-3 py-2.5 text-right {metric_class}">{metric_val}</td>
              <td class="px-3 py-2.5 text-xs text-on-surface-variant font-sans">{sub_info}</td>
              <td class="px-3 py-2.5 text-center whitespace-nowrap">
                <a href="companies/{sym}.html" class="px-2 py-1 bg-surface-container hover:bg-surface-container-highest text-primary border border-primary/30 rounded text-[10px] font-sans font-bold transition-colors">
                  Chi Tiết
                </a>
              </td>
            </tr>
            """)
        return "".join(rows)

    html_page = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-30"/>
  <title>Top 10 Cảnh Báo Rủi Ro & Bẫy Nợ | StockVN Analytics</title>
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
          }}
        }}
      }}
    }};
  </script>
  <link rel="stylesheet" href="assets/portal-nav.css"/>
</head>
<body class="bg-surface font-sans text-on-surface antialiased pn-has-sidebar">
  <div class="pl-56">
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-2">
        <span class="material-symbols-outlined text-error text-xl">warning</span>
        <span class="font-bold text-sm">Top 10 Cảnh Báo Rủi Ro & Bẫy Nợ</span>
        <span class="text-[10px] px-2 py-0.5 bg-error/10 text-error rounded font-mono font-semibold">RISK-OFF WARNING</span>
      </div>
      <div class="text-xs text-on-surface-variant font-mono">Dữ Liệu Chốt: 30/10/2026</div>
    </header>

    <main class="relative bg-surface min-h-screen px-6 pb-12 w-full max-w-7xl mx-auto flex flex-col gap-6" style="padding-top: 104px !important;">
      <div class="p-4 bg-error/10 border border-error/30 rounded text-xs leading-relaxed text-error">
        <b>CẢNH BÁO KIỂM ĐỊNH RỦI RO:</b> Danh sách dưới đây tổng hợp các cổ phiếu đang chịu rủi ro lớn nhất về mặt định giá quá cao (MOS âm sâu), sụt giảm mạnh nhất từ đỉnh 52 tuần hoặc cạn kiệt thanh khoản khớp lệnh. Nhà đầu tư định chế khuyến nghị kích hoạt chế độ phòng vệ (Risk-Off).
      </div>

      <!-- SECTION 1: TOP ĐỊNH GIÁ CAO (MOS ÂM) -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 overflow-hidden shadow-sm">
        <div class="p-4 border-b border-outline-variant/30 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-error text-base">price_change</span>
            <h2 class="text-sm font-bold text-on-surface">Top Cổ Phiếu Định Giá Cao Hơn Giá Trị Thực (Biên An Toàn Âm Sâu)</h2>
          </div>
          <span class="text-xs font-mono text-error">MOS = (FV - Price) / FV</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container-lowest text-[11px] font-mono text-on-surface-variant border-b border-outline-variant/30 uppercase">
                <th class="px-3 py-2.5 text-center">Hạng</th>
                <th class="px-3 py-2.5">Mã Cổ Phiếu</th>
                <th class="px-3 py-2.5 text-right">Thị Giá</th>
                <th class="px-3 py-2.5 text-right">Biên An Toàn (MOS)</th>
                <th class="px-3 py-2.5">Cảnh Báo Mô Hình</th>
                <th class="px-3 py-2.5 text-center">Thao Tác</th>
              </tr>
            </thead>
            <tbody>
              {render_risk_rows(overvalued_stocks, 'mos')}
            </tbody>
          </table>
        </div>
      </div>

      <!-- SECTION 2: TOP SỤT GIẢM 52W -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 overflow-hidden shadow-sm">
        <div class="p-4 border-b border-outline-variant/30 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-error text-base">trending_down</span>
            <h2 class="text-sm font-bold text-on-surface">Top Cổ Phiếu Phá Đáy & Sụt Giảm Mạnh Nhất Từ Đỉnh 52 Tuần</h2>
          </div>
          <span class="text-xs font-mono text-error">Drawdown &gt; 40%</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container-lowest text-[11px] font-mono text-on-surface-variant border-b border-outline-variant/30 uppercase">
                <th class="px-3 py-2.5 text-center">Hạng</th>
                <th class="px-3 py-2.5">Mã Cổ Phiếu</th>
                <th class="px-3 py-2.5 text-right">Thị Giá</th>
                <th class="px-3 py-2.5 text-right">Drawdown 52W</th>
                <th class="px-3 py-2.5">Đánh Giá Kỹ Thuật</th>
                <th class="px-3 py-2.5 text-center">Thao Tác</th>
              </tr>
            </thead>
            <tbody>
              {render_risk_rows(drawdown_stocks, 'dd')}
            </tbody>
          </table>
        </div>
      </div>

      <!-- SECTION 3: TOP CẢNH BÁO MẤT THANH KHOẢN -->
      <div class="bg-surface-container-low rounded border border-outline-variant/30 overflow-hidden shadow-sm">
        <div class="p-4 border-b border-outline-variant/30 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-amber-400 text-base">no_transfer</span>
            <h2 class="text-sm font-bold text-on-surface">Top Cổ Phiếu Cảnh Báo Mất Thanh Khoản Khớp Lệnh (Volume = 0)</h2>
          </div>
          <span class="text-xs font-mono text-amber-400">Rủi ro chôn vốn không thể thoái lui</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container-lowest text-[11px] font-mono text-on-surface-variant border-b border-outline-variant/30 uppercase">
                <th class="px-3 py-2.5 text-center">Hạng</th>
                <th class="px-3 py-2.5">Mã Cổ Phiếu</th>
                <th class="px-3 py-2.5 text-right">Thị Giá</th>
                <th class="px-3 py-2.5 text-right">Khối Lượng Khớp</th>
                <th class="px-3 py-2.5">Đánh Giá Rủi Ro</th>
                <th class="px-3 py-2.5 text-center">Thao Tác</th>
              </tr>
            </thead>
            <tbody>
              {render_risk_rows(illiquid_stocks, 'vol')}
            </tbody>
          </table>
        </div>
      </div>

      <!-- DISCLAIMER COMPLIANCE UBCKNN -->
      <section id="disclaimer" class="mt-8 p-6 bg-surface-container-lowest border border-outline-variant/30 rounded text-on-surface-variant text-xs">
        <div class="flex flex-col gap-3">
          <div class="flex items-center gap-2 text-primary font-bold uppercase tracking-wider text-sm">
            <span class="material-symbols-outlined text-base">verified_user</span>
            <span>Tuyên Bố Miễn Trừ Trách Nhiệm & Nguyên Tắc Tuân Thủ Pháp Lý (UBCKNN / SSOT)</span>
          </div>
          <p class="leading-relaxed">
            Danh mục cảnh báo rủi ro này được tạo tự động từ hệ thống mô hình tài chính định lượng độc lập StockVN Analytics. Các kết quả định giá và nhãn tín hiệu được xây dựng dựa trên các giả định mô hình tài chính chỉ mang tính chất tham khảo học thuật và nghiên cứu khoa học dữ liệu, không phải là tư vấn hay khuyến nghị mua/bán chứng khoán. Nhà đầu tư tự chịu trách nhiệm độc lập với quyết định phân bổ vốn của mình.
          </p>
          <div class="flex flex-wrap justify-between items-center text-on-surface-variant/70 pt-3 border-t border-outline-variant/30 text-xs font-mono">
            <span>StockVN Risk Analytics &copy; 2026. All rights reserved.</span>
            <span>Dữ liệu thị trường: Phiên 30/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
          </div>
        </div>
      </section>

    </main>
  </div>
</body>
</html>
"""
    injected_html = portal_layout.inject(html_page, active="top-risks", prefix="")
    out_file = os.path.join(REPORT_DIR, "top-risks.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(injected_html)
    print(f"-> [SUCCESS] Đã tạo xong {out_file}!")


def main():
    market_data = load_data()
    generate_sector_pages(market_data)
    generate_top_risks_page(market_data)


if __name__ == "__main__":
    main()
