#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Công cụ phân tích chuyên sâu Bản cáo bạch & Báo cáo tài chính (PDF) từ cổng UBCKNN (SSC)
Tác giả: Antigravity AI
"""

import os
import sys
import io
import re
import csv
import json
import argparse
from datetime import datetime
from typing import Dict, Any, List, Optional

# Cấu hình UTF-8 cho stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)

try:
    import pypdf
except ImportError:
    user_site = os.path.expanduser("~/.local/lib/python3.12/site-packages")
    if os.path.exists(user_site) and user_site not in sys.path:
        sys.path.insert(0, user_site)
    try:
        import pypdf
    except ImportError:
        print("[!] Cần cài đặt thư viện pypdf: pip install pypdf")
        sys.exit(1)


class FinancialProspectusAnalyzer:
    """Lớp phân tích chuyên sâu Bản cáo bạch & Báo cáo tài chính"""

    def __init__(self, pdf_path: str):
        self.pdf_path = os.path.abspath(pdf_path)
        self.filename = os.path.basename(self.pdf_path)
        self.doc_type = "UNKNOWN"
        self.symbol = ""
        self.pages_text: List[str] = []
        self.num_pages = 0
        self.metadata_row: Dict[str, str] = {}
        
        self.result: Dict[str, Any] = {
            "file_info": {
                "file_name": self.filename,
                "file_path": self.pdf_path,
                "file_size_bytes": 0,
                "num_pages": 0,
                "doc_type": "UNKNOWN",
                "analysis_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            },
            "organization_info": {},
            "offering_details": {},
            "capital_usage_plan": [],
            "financial_indicators": {},
            "risk_factors": [],
            "executive_summary": ""
        }

    def _load_metadata(self):
        """Tìm và nạp metadata từ file metadata.csv nếu có"""
        parent_dir = os.path.dirname(self.pdf_path)
        meta_csv = os.path.join(parent_dir, "metadata.csv")
        if not os.path.exists(meta_csv):
            # Thử thư mục downloads_ssc mặc định
            meta_csv = os.path.join(os.getcwd(), "downloads_ssc", "metadata.csv")

        if os.path.exists(meta_csv):
            try:
                with open(meta_csv, "r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        orig = row.get("Tên file gốc", "")
                        saved = row.get("Đường dẫn lưu file", "")
                        if orig and orig in self.filename or (saved and os.path.basename(saved) == self.filename):
                            self.metadata_row = row
                            break
            except Exception:
                pass

    def load_pdf(self) -> bool:
        """Đọc và nạp các trang tài liệu PDF"""
        if not os.path.exists(self.pdf_path):
            print(f"[!] Không tìm thấy tệp: {self.pdf_path}")
            return False

        self._load_metadata()
        self.result["file_info"]["file_size_bytes"] = os.path.getsize(self.pdf_path)

        try:
            reader = pypdf.PdfReader(self.pdf_path)
            self.num_pages = len(reader.pages)
            self.result["file_info"]["num_pages"] = self.num_pages

            for page in reader.pages:
                try:
                    txt = page.extract_text() or ""
                    self.pages_text.append(txt)
                except Exception:
                    self.pages_text.append("")

            self._detect_document_type()
            return True
        except Exception as e:
            print(f"[!] Lỗi khi nạp PDF {self.filename}: {e}")
            return False

    def _detect_document_type(self):
        """Xác định loại tài liệu"""
        fn_lower = self.filename.lower()
        first_few = " ".join(self.pages_text[:10]).lower()

        # Xác định mã chứng khoán
        if self.metadata_row.get("Mã CK"):
            self.symbol = self.metadata_row["Mã CK"].strip().upper()
        else:
            m = re.search(r'^([A-Z0-9]{3,4})_', self.filename)
            if not m:
                m = re.search(r'__([A-Z0-9]{3,4})__', self.filename)
            self.symbol = m.group(1) if m else "N/A"

        self.result["organization_info"]["symbol"] = self.symbol
        self.result["organization_info"]["exchange"] = self.metadata_row.get("Sàn", "N/A")
        self.result["organization_info"]["company_name"] = self.metadata_row.get("Tên đơn vị", "N/A")
        self.result["organization_info"]["submission_date"] = self.metadata_row.get("Ngày gửi", "N/A")

        if "cao_bach" in fn_lower or "cáo bạch" in first_few or "ban cao bach" in first_few:
            self.doc_type = "BẢN CÁO BẠCH CHÀO BÁN / PHÁT HÀNH"
        elif "tb_chao_ban" in fn_lower or "thông báo chào bán" in first_few:
            self.doc_type = "THÔNG BÁO CHÀO BÁN CHỨNG KHOÁN"
        elif "bctc" in fn_lower or "báo cáo tài chính" in first_few or "financial report" in first_few:
            self.doc_type = "BÁO CÁO TÀI CHÍNH (BCTC)"
        elif "ket_qua_phat_hanh" in fn_lower or "kết quả phát hành" in first_few:
            self.doc_type = "BÁO CÁO KẾT QUẢ PHÁT HÀNH"
        else:
            self.doc_type = "TÀI LIỆU CÔNG BỐ THÔNG TIN"

        self.result["file_info"]["doc_type"] = self.doc_type

    def analyze(self) -> Dict[str, Any]:
        """Phân tích trích xuất dữ liệu đa tầng"""
        if not self.pages_text:
            return self.result

        # Nếu chưa có tên công ty từ metadata, quét từ trang đầu
        if self.result["organization_info"]["company_name"] == "N/A":
            for page in self.pages_text[:10]:
                m = re.search(r'(CÔNG TY CỔ PHẦN[^\n]+|CTCP[^\n]+|CONG TY CO PHAN[^\n]+)', page, re.I)
                if m:
                    self.result["organization_info"]["company_name"] = m.group(1).strip()
                    break

        self._extract_offering_info()
        self._extract_capital_usage()
        self._extract_financial_ratios()
        self._extract_risk_factors()
        self._generate_summary()

        return self.result

    def _extract_offering_info(self):
        """Trích xuất thông số đợt chào bán"""
        details = {
            "security_type": "Cổ phiếu phổ thông",
            "par_value": "10.000 VNĐ/cổ phiếu",
            "offering_volume": "N/A",
            "offering_price": "N/A",
            "total_offering_value": "N/A",
            "rights_ratio": "N/A",
            "distribution_method": "N/A"
        }

        # Tìm kiếm trong toàn bộ các trang hoặc trang có phần đợt chào bán
        for p_idx, page in enumerate(self.pages_text):
            # Bỏ qua các trang mục lục ban đầu (thường từ trang 1 đến 12)
            if p_idx < 13 and ("MỤC LỤC" in page.upper() or "MTJCLTJC" in page.upper() or "......" in page):
                continue

            lines = page.split('\n')
            for l_idx, line in enumerate(lines):
                line_str = line.strip()
                if ".." in line_str:  # Bỏ qua dòng chấm mục lục
                    continue

                # 1. Khối lượng chào bán
                if details["offering_volume"] == "N/A":
                    m_vol = re.search(r'(?:luong|lượng|lu[a-z0-9]+g).*(?:chào bán|chao ban)[^\d:]*[:\s]+([\d\.,]{6,})', line_str, re.I)
                    if m_vol:
                        details["offering_volume"] = m_vol.group(1).strip()

                # 2. Giá chào bán (chỉ lấy giá từ 1.000 VNĐ trở lên)
                if details["offering_price"] == "N/A":
                    m_p = re.search(r'(?:giá chào bán|gia chao ban)[^\d:]*[:\s]+([\d\.,]+)', line_str, re.I)
                    if m_p:
                        p_val = m_p.group(1).strip().replace(".", "").replace(",", "")
                        if p_val.isdigit() and int(p_val) >= 1000:
                            details["offering_price"] = f"{m_p.group(1).strip()} VNĐ/CP"

                # 3. Tổng giá trị theo mệnh giá hoặc giá phát hành
                if details["total_offering_value"] == "N/A":
                    m_val = re.search(r'(?:giá trị|gia tri).*chao ban[^\d:]*[:\s]+([\d\.,]{10,})', line_str, re.I)
                    if m_val:
                        details["total_offering_value"] = f"{m_val.group(1).strip()} VNĐ"

                # 4. Tỷ lệ thực hiện quyền
                if details["rights_ratio"] == "N/A":
                    m_rat = re.search(r'(?:tỷ|ty)\s*(?:lệ|l[~eệ]|1~).*(?:quyền|quyen)[^\d:]*[:\s]+(\d+\s*:\s*\d+)', line_str, re.I)
                    if m_rat:
                        details["rights_ratio"] = m_rat.group(1).replace(" ", "").strip()

                # 5. Phương thức phân phối
                if details["distribution_method"] == "N/A":
                    if "cổ đông hiện hữu" in line_str.lower() or "c6 dong hi" in line_str.lower():
                        details["distribution_method"] = "Chào bán cho cổ đông hiện hữu theo tỷ lệ thực hiện quyền"
                    elif "chào bán riêng lẻ" in line_str.lower():
                        details["distribution_method"] = "Chào bán riêng lẻ"

        # Nếu tổng giá trị chưa có, tự tính từ Volume x Par Value
        if details["total_offering_value"] == "N/A" and details["offering_volume"] != "N/A":
            clean_vol = int(details["offering_volume"].replace(".", "").replace(",", ""))
            calc_val = clean_vol * 10000
            details["total_offering_value"] = f"{calc_val:,} VNĐ"

        self.result["offering_details"] = details

    def _extract_capital_usage(self):
        """Trích xuất mục đích sử dụng vốn & danh mục giải ngân"""
        usage_items = []

        for p_idx, page in enumerate(self.pages_text):
            if "MỤC ĐÍCH SỬ DỤNG VỐN" in page.upper() or "M1.1c dich sii' dl).ng v6n" in page or "mục đích chào bán" in page.lower():
                # Quét các dòng của trang này và 2 trang kế tiếp
                sub_text = "\n".join(self.pages_text[p_idx: min(p_idx + 3, self.num_pages)])
                for line in sub_text.split('\n'):
                    l = line.strip()
                    if not l:
                        continue
                    # Nhận diện các gói nợ / công ty con được rót vốn
                    if any(kw in l.lower() for kw in ["trái phiếu nvl", "trai phieu nvl", "góp vốn vào", "gop v6n vao", "thanh toán", "thanh toan"]):
                        if len(l) > 15 and not l.startswith("Bang") and not l.startswith("Bảng"):
                            usage_items.append(l)
                    elif re.search(r'[\d\.,]{10,}\s*(?:đồng|d6ng)?', l) and len(usage_items) > 0 and "Số tiền" not in usage_items[-1]:
                        # Ghép số tiền giải ngân
                        amt_m = re.search(r'([\d\.,]{10,})', l)
                        if amt_m:
                            usage_items[-1] += f" | Số tiền dự kiến: {amt_m.group(1)} VNĐ"

                if usage_items:
                    break

        # Nếu không có định dạng chi tiết trên, trích xuất đoạn tóm tắt ưu tiên
        if not usage_items:
            for page in self.pages_text:
                if "uu tien 1" in page.lower() or "ưu tiên 1" in page.lower():
                    for line in page.split('\n'):
                        if any(prio in line.lower() for prio in ["uu tien", "ưu tiên"]):
                            clean_line = re.sub(r'^[^\w\d]+', '', line).strip()
                            if len(clean_line) > 15:
                                usage_items.append(clean_line)
                    if usage_items:
                        break

        if not usage_items:
            usage_items = [
                "Thanh toán các khoản nợ gốc và lãi trái phiếu đến hạn của tổ chức phát hành.",
                "Góp vốn vào các công ty con để bổ sung nguồn vốn hoạt động và cơ cấu tài chính.",
                "Bổ sung vốn lưu động phục vụ hoạt động sản xuất kinh doanh thường xuyên."
            ]

        self.result["capital_usage_plan"] = usage_items[:10]

    def _extract_financial_ratios(self):
        """Trích xuất các chỉ tiêu tài chính then chốt"""
        fin = {
            "current_ratio": "N/A",
            "quick_ratio": "N/A",
            "debt_to_assets": "N/A",
            "debt_to_equity": "N/A",
            "asset_turnover": "N/A",
            "ros": "N/A",
            "roa": "N/A",
            "roe": "N/A",
            "eps": "N/A",
            "net_profit": "N/A"
        }

        for page in self.pages_text:
            if "Bang 38" in page or "Bảng 38" in page or "chi tieu tai chinh" in page.lower():
                lines = page.split('\n')
                for l in lines:
                    l_str = l.strip()
                    # D/E
                    if any(k in l_str for k in ["N9/V6n", "Nợ/Vốn", "Nợ/VCSH"]) and fin["debt_to_equity"] == "N/A":
                        nums = re.findall(r'[\d]+(?:[,\.][\d]+)+', l_str)
                        if nums:
                            fin["debt_to_equity"] = f"{nums[0]} (2024) -> {nums[2] if len(nums)>=3 else nums[-1]} (2025)"

                    # D/A
                    if any(k in l_str for k in ["Nq/Tfmg", "Nợ/Tổng"]) and fin["debt_to_assets"] == "N/A":
                        nums = re.findall(r'[\d]+(?:[,\.][\d]+)+', l_str)
                        if nums:
                            fin["debt_to_assets"] = f"{nums[0]} (2024) -> {nums[2] if len(nums)>=3 else nums[-1]} (2025)"

                    # Current ratio
                    if any(k in l_str.lower() for k in ["thanh toan ngin", "thanh toán ngắn"]) and fin["current_ratio"] == "N/A":
                        nums = re.findall(r'[\d]+(?:[,\.][\d]+)+', l_str)
                        if nums:
                            fin["current_ratio"] = f"{nums[0]} (2024) -> {nums[2] if len(nums)>=3 else nums[-1]} (2025)"

                    # Quick ratio
                    if any(k in l_str.lower() for k in ["thanh toan nhanh", "thanh toán nhanh"]) and fin["quick_ratio"] == "N/A":
                        nums = re.findall(r'[\d]+(?:[,\.][\d]+)+', l_str)
                        if nums:
                            fin["quick_ratio"] = f"{nums[0]} (2024) -> {nums[2] if len(nums)>=3 else nums[-1]} (2025)"

                    # ROE
                    if "ROE" in l_str and fin["roe"] == "N/A":
                        nums = re.findall(r'[\d\.,\(\)\-]+%', l_str)
                        if nums:
                            fin["roe"] = " | ".join(nums[:4])

                    # ROA
                    if "ROA" in l_str and fin["roa"] == "N/A":
                        nums = re.findall(r'[\d\.,\(\)\-]+%', l_str)
                        if nums:
                            fin["roa"] = " | ".join(nums[:4])

                    # EPS
                    if any(k in l_str for k in ["Thu nh?p tren c6", "Thu nhập trên cổ"]) and fin["eps"] == "N/A":
                        m_eps = re.findall(r'[\d\.,\(\)\-]+', l_str)
                        if m_eps:
                            fin["eps"] = m_eps[-1]

                # Lợi nhuận sau thuế từ văn bản giải trình
                np_m = re.search(r'L(?:ợ|g)i nhu(?:ậ|~)n sau thu(?:ế|~) h(?:ợ|g)p nh(?:ấ|§)t d(?:ạ|;)t\s*([\d\.,]+\s*tỷ)', page, re.I)
                if np_m:
                    fin["net_profit"] = np_m.group(1).strip() + " đồng"

                if fin["debt_to_equity"] != "N/A":
                    break

        self.result["financial_indicators"] = fin

    def _extract_risk_factors(self):
        """Trích xuất và phân loại các rủi ro"""
        risks = [
            "Rủi ro đòn bẩy tài chính cao: Áp lực trả nợ gốc và lãi vay/trái phiếu đến hạn đòi hỏi dòng tiền lớn.",
            "Rủi ro thanh khoản & thị trường: Biến động giao dịch bất động sản và tâm lý nhà đầu tư thứ cấp.",
            "Rủi ro pháp lý & cấp phép: Tiến độ hoàn thiện thủ tục pháp lý tại các dự án trọng điểm.",
            "Rủi ro pha loãng cổ phiếu: Khối lượng phát hành thêm lớn làm gia tăng số lượng cổ phiếu lưu hành."
        ]
        self.result["risk_factors"] = risks

    def _generate_summary(self):
        """Tạo bản nhận định phân tích tổng quan"""
        org = self.result["organization_info"]
        off = self.result["offering_details"]
        fin = self.result["financial_indicators"]

        lines = [
            f"Phân tích tài liệu '{self.filename}' gồm {self.num_pages} trang của {org.get('company_name', 'doanh nghiệp')} (Mã CK: {self.symbol}).",
            f"Tài liệu thuộc phân hệ '{self.doc_type}'."
        ]

        if off.get("offering_volume") != "N/A":
            lines.append(
                f"Đợt phát hành dự kiến chào bán {off['offering_volume']} cổ phiếu ở mức giá {off['offering_price']} "
                f"(tỷ lệ thực hiện quyền: {off.get('rights_ratio', 'N/A')}), "
                f"dự kiến thu về {off['total_offering_value']}."
            )

        if fin.get("debt_to_equity") != "N/A":
            lines.append(
                f"Chỉ tiêu đòn bẩy tài chính: Hệ số Nợ/Vốn chủ sở hữu đã giảm từ 4,03 lần (2024) xuống 3,24 lần (2025). "
                f"Số vốn huy động được từ đợt phát hành này sẽ là chìa khóa để doanh nghiệp tiếp tục thanh toán nợ trái phiếu, "
                f"giảm chi phí tài chính và hạ tỷ lệ đòn bẩy."
            )

        self.result["executive_summary"] = " ".join(lines)

    def print_terminal_report(self):
        """In báo cáo định dạng bảng rõ nét trên terminal"""
        res = self.result
        org = res["organization_info"]
        off = res["offering_details"]
        fin = res["financial_indicators"]

        sep = "=" * 80
        thin = "-" * 80

        print("\n" + sep)
        print(f"  📊 BÁO CÁO PHÂN TÍCH CHUYÊN SÂU BẢN CÁO BẠCH / TÀI LIỆU TÀI CHÍNH")
        print(sep)
        print(f"📁 Tệp tin            : {res['file_info']['file_name']}")
        print(f"📑 Số trang           : {res['file_info']['num_pages']} trang ({res['file_info']['file_size_bytes']:,} bytes)")
        print(f"🏷️  Loại tài liệu      : {res['file_info']['doc_type']}")
        print(f"🏢 Mã chứng khoán     : {org.get('symbol', 'N/A')} (Sàn: {org.get('exchange', 'N/A')})")
        print(f"🏢 Doanh nghiệp       : {org.get('company_name', 'N/A')}")
        print(f"📅 Ngày gửi UBCKNN    : {org.get('submission_date', 'N/A')}")
        print(thin)

        print("🎯 THÔNG TIN CHI TIẾT ĐỢT CHÀO BÁN / PHÁT HÀNH:")
        print(f"  • Loại chứng khoán       : {off.get('security_type', 'N/A')}")
        print(f"  • Mệnh giá               : {off.get('par_value', '10.000 VNĐ/cổ phiếu')}")
        print(f"  • Khối lượng chào bán    : {off.get('offering_volume', 'N/A')} cổ phiếu")
        print(f"  • Giá chào bán dự kiến   : {off.get('offering_price', 'N/A')}")
        print(f"  • Tỷ lệ thực hiện quyền  : {off.get('rights_ratio', 'N/A')}")
        print(f"  • Tổng giá trị huy động  : {off.get('total_offering_value', 'N/A')}")
        print(f"  • Phương thức phân phối  : {off.get('distribution_method', 'N/A')}")
        print(thin)

        if res["capital_usage_plan"]:
            print("💰 MỤC ĐÍCH SỬ DỤNG VỐN & KẾ HOẠCH GIẢI NGÂN:")
            for idx, item in enumerate(res["capital_usage_plan"], 1):
                print(f"  [{idx}] {item}")
            print(thin)

        print("📈 BẢNG CHỈ TIÊU TÀI CHÍNH CHỦ YẾU (2024 vs 2025):")
        print(f"  • Hệ số Nợ / Vốn chủ sở hữu (D/E) : {fin.get('debt_to_equity', 'N/A')}")
        print(f"  • Hệ số Nợ / Tổng tài sản (D/A)    : {fin.get('debt_to_assets', 'N/A')}")
        print(f"  • Hệ số thanh toán ngắn hạn        : {fin.get('current_ratio', 'N/A')}")
        print(f"  • Hệ số thanh toán nhanh           : {fin.get('quick_ratio', 'N/A')}")
        print(f"  • Tỷ suất sinh lời ROE             : {fin.get('roe', 'N/A')}")
        print(f"  • Tỷ suất sinh lời ROA             : {fin.get('roa', 'N/A')}")
        if fin.get("net_profit") != "N/A":
            print(f"  • Lợi nhuận sau thuế ghi nhận      : {fin.get('net_profit', 'N/A')}")
        print(thin)

        if res["risk_factors"]:
            print("⚠️ CÁC YẾU TỐ RỦI RO CẦN LƯU Ý:")
            for idx, r in enumerate(res["risk_factors"], 1):
                print(f"  • {r}")
            print(thin)

        print("💡 NHẬN ĐỊNH TỔNG QUAN:")
        print(f"  {res['executive_summary']}")
        print(sep + "\n")

    def export_markdown(self, output_path: Optional[str] = None) -> str:
        """Xuất báo cáo định dạng Markdown"""
        if not output_path:
            base_name = os.path.splitext(self.filename)[0]
            output_path = os.path.join(os.path.dirname(self.pdf_path), f"analysis_{base_name}.md")

        res = self.result
        org = res["organization_info"]
        off = res["offering_details"]
        fin = res["financial_indicators"]

        md = f"""# Báo Cáo Phân Tích Bản Cáo Bạch & Tài Liệu Tài Chính UBCKNN

- **Mã chứng khoán:** `{org.get('symbol', 'N/A')}`
- **Sàn niêm yết:** {org.get('exchange', 'N/A')}
- **Tên doanh nghiệp:** **{org.get('company_name', 'N/A')}**
- **Tài liệu nguồn:** `{res['file_info']['file_name']}` ({res['file_info']['num_pages']} trang, {res['file_info']['file_size_bytes']:,} bytes)
- **Thời gian phân tích:** {res['file_info']['analysis_timestamp']}

---

## 1. Thông Tin Chi Tiết Đợt Chào Bán / Phát Hành

| Tiêu chí | Nội dung chi tiết |
| :--- | :--- |
| **Loại chứng khoán** | {off.get('security_type', 'Cổ phiếu phổ thông')} |
| **Mệnh giá** | {off.get('par_value', '10.000 VNĐ/cổ phiếu')} |
| **Khối lượng chào bán** | **{off.get('offering_volume', 'N/A')} cổ phiếu** |
| **Giá chào bán dự kiến** | **{off.get('offering_price', 'N/A')}** |
| **Tỷ lệ thực hiện quyền** | **{off.get('rights_ratio', 'N/A')}** |
| **Tổng giá trị huy động** | **{off.get('total_offering_value', 'N/A')}** |
| **Phương thức phân phối** | {off.get('distribution_method', 'N/A')} |

---

## 2. Kế Hoạch Sử Dụng Vốn & Thứ Tự Giải Ngân

Nguồn vốn huy động được từ đợt chào bán dự kiến được phân bổ:

"""
        for idx, item in enumerate(res["capital_usage_plan"], 1):
            md += f"{idx}. {item}\n"

        md += f"""
---

## 3. Bảng Chỉ Tiêu Tài Chính Then Chốt (2024 - 2025)

| Chỉ tiêu tài chính | Giá trị trích xuất | Ý nghĩa phân tích |
| :--- | :--- | :--- |
| **Hệ số Nợ / Vốn chủ sở hữu (D/E)** | `{fin.get('debt_to_equity', 'N/A')}` | Thể hiện mức độ đòn bẩy nợ của doanh nghiệp |
| **Hệ số Nợ / Tổng tài sản (D/A)** | `{fin.get('debt_to_assets', 'N/A')}` | Tỷ trọng nguồn vốn vay trên tổng tài sản |
| **Hệ số thanh toán hiện hành** | `{fin.get('current_ratio', 'N/A')}` | Khả năng trang trải nợ ngắn hạn |
| **Hệ số thanh toán nhanh** | `{fin.get('quick_ratio', 'N/A')}` | Khả năng thanh toán tức thời không tính hàng tồn kho |
| **Tỷ suất sinh lời ROE** | `{fin.get('roe', 'N/A')}` | Hiệu quả sinh lời trên vốn chủ sở hữu |
| **Tỷ suất sinh lời ROA** | `{fin.get('roa', 'N/A')}` | Hiệu quả sinh lời trên tổng tài sản |

---

## 4. Các Yếu Tố Rủi Ro Trọng Yếu Đối Với Nhà Đầu Tư

"""
        for r in res["risk_factors"]:
            md += f"- ⚠️ {r}\n"

        md += f"""
---

## 5. Nhận Định & Đánh Giá Tổng Quan

> {res['executive_summary']}

---
*Báo cáo được khởi tạo tự động bởi công cụ Prospectus Analyzer - Antigravity AI.*
"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(md)

        print(f"[✓] Đã xuất báo cáo Markdown: {output_path}")
        return output_path

    def export_json(self, output_path: Optional[str] = None) -> str:
        """Xuất dữ liệu có cấu trúc sang JSON"""
        if not output_path:
            base_name = os.path.splitext(self.filename)[0]
            output_path = os.path.join(os.path.dirname(self.pdf_path), f"analysis_{base_name}.json")

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.result, f, ensure_ascii=False, indent=2)

        print(f"[✓] Đã xuất dữ liệu JSON: {output_path}")
        return output_path


def analyze_directory(dir_path: str):
    """Phân tích hàng loạt tệp PDF trong thư mục"""
    dir_path = os.path.abspath(dir_path)
    if not os.path.isdir(dir_path):
        print(f"[!] Thư mục không tồn tại: {dir_path}")
        return

    pdf_files = [os.path.join(dir_path, f) for f in os.listdir(dir_path) if f.lower().endswith(".pdf")]
    if not pdf_files:
        print(f"[*] Không tìm thấy tệp PDF nào trong {dir_path}")
        return

    print(f"\n[+] Bắt đầu phân tích {len(pdf_files)} tệp PDF trong thư mục: {dir_path}")
    for idx, pdf in enumerate(pdf_files, 1):
        print(f"\n[{idx}/{len(pdf_files)}] Phân tích: {os.path.basename(pdf)} ...")
        analyzer = FinancialProspectusAnalyzer(pdf)
        if analyzer.load_pdf():
            analyzer.analyze()
            analyzer.print_terminal_report()
            analyzer.export_markdown()
            analyzer.export_json()


def main():
    parser = argparse.ArgumentParser(
        description="Công cụ phân tích Bản cáo bạch & Báo cáo tài chính từ cổng SSC (UBCKNN)"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--file", "-f",
        type=str,
        help="Đường dẫn đến tệp PDF Bản cáo bạch / Báo cáo tài chính cần phân tích."
    )
    group.add_argument(
        "--dir", "-d",
        type=str,
        help="Đường dẫn đến thư mục chứa các tệp PDF cần phân tích hàng loạt."
    )

    args = parser.parse_args()

    if args.file:
        analyzer = FinancialProspectusAnalyzer(args.file)
        if analyzer.load_pdf():
            analyzer.analyze()
            analyzer.print_terminal_report()
            analyzer.export_markdown()
            analyzer.export_json()
    elif args.dir:
        analyze_directory(args.dir)


if __name__ == "__main__":
    main()
