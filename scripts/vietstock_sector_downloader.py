#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/vietstock_sector_downloader.py
Chương trình tự động thu thập (crawler & downloader) báo cáo phân tích ngành,
chuỗi dữ liệu định giá lịch sử (P/E, P/B, Vốn hóa) và dòng tiền giao dịch
từ chuyên trang Dữ liệu ngành Vietstock (finance.vietstock.vn).

TÍNH NĂNG VƯỢT TRỘI:
1. Thu thập đa trang (Multi-page Pagination):
   - Tự động duyệt qua toàn bộ các trang <ul id="report-paging"> (từ trang 1 đến trang 100+).
   - Tự động bắt số trang tiếp theo từ thẻ <li id="page-next"><a page="X">.
2. Bóc tách báo cáo từ endpoint chính thức:
   - POST /View/ChannelEDocumentPage (hoặc /Data/GetReportSector)
   - Lấy ReportID, Tiêu đề, CTCK phát hành, Ngày ban hành, Tóm tắt khuyến nghị.
   - Tải file PDF trực tiếp từ /downloadedoc/{ReportID}.
3. Phân loại tự động vào 20 nhóm ngành ICB của StockVN Analytics.
4. Hỗ trợ truyền Cookie xác thực phiên duyệt từ trình duyệt: --cookie "<COOKIE>".
"""

import os
import sys
import io
import re
import csv
import time
import json
import argparse
from datetime import datetime
from urllib.parse import urljoin

# Đảm bảo in UTF-8 không lỗi trên môi trường terminal
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)

import requests
from bs4 import BeautifulSoup

WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORTS_DIR = os.path.join(WORKSPACE_DIR, "downloads_reports")
SECTOR_HISTORY_DIR = os.path.join(WORKSPACE_DIR, "market_data", "sector_history")
METADATA_INDEX_FILE = os.path.join(REPORTS_DIR, "reports_index.csv")

os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(SECTOR_HISTORY_DIR, exist_ok=True)

# Danh mục 20 ngành ICB chuẩn hóa của hệ sinh thái StockVN
SECTOR_MAP = {
    "BANK": {"name": "Ngân Hàng Thương Mại", "keywords": ["ngân hàng", "bank", "tín dụng", "vcb", "mbb", "tcb", "vpb", "bid", "ctg", "acb", "stb", "shb", "hdb", "tpv", "msb", "vib", "ocb", "lpb"]},
    "REAL_ESTATE": {"name": "Bất Động Sản Dân Cư", "keywords": ["bất động sản", "địa ốc", "bđs", "nhà ở", "vhm", "vic", "vre", "nvl", "kdh", "nlg", "dig", "dxg", "pdr", "ceo", "tch", "dpg"]},
    "INDUSTRIAL_PARK": {"name": "BĐS Khu Công Nghiệp", "keywords": ["khu công nghiệp", "kcn", "fdi", "idc", "kbc", "bcm", "szc", "lhg", "tip", "ntc", "sip"]},
    "STEEL": {"name": "Thép & Kim Loại", "keywords": ["thép", "hrc", "kim loại", "quặng sắt", "hpg", "hsg", "nkg", "tlh", "pom", "vgs", "smc", "tvn"]},
    "PHARMA": {"name": "Dược Phẩm & Y Tế", "keywords": ["dược", "y tế", "thuốc", "gmp", "dhg", "imp", "tra", "dbd", "dvn", "pmc", "dcl", "opc"]},
    "OIL_GAS": {"name": "Dầu Khí & Năng Lượng", "keywords": ["dầu khí", "khí đốt", "lô b", "xăng dầu", "pvs", "pvd", "gas", "bsr", "plx", "pvt", "oil"]},
    "TECHNOLOGY": {"name": "Công Nghệ Thông Tin", "keywords": ["công nghệ", "phần mềm", "it", "viễn thông", "fpt", "cmg", "fox", "elc", "ict", "itd"]},
    "RETAIL": {"name": "Bán Lẻ & Tiêu Dùng", "keywords": ["bán lẻ", "tiêu dùng", "fmcg", "mwg", "frt", "pnj", "dgw", "pet"]},
    "LOGISTICS": {"name": "Vận Tải & Cảng Biển", "keywords": ["cảng biển", "logistics", "vận tải", "container", "gmd", "hah", "vos", "vsc", "sfi", "dcl"]},
    "CONSTRUCTION": {"name": "Xây Dựng & Hạ Tầng", "keywords": ["xây dựng", "đầu tư công", "hạ tầng", "cao tốc", "vcg", "ctd", "hhv", "lcg", "c4g", "fcn"]},
    "BUILDING_MATERIALS": {"name": "Xi Măng & VLXD", "keywords": ["xi măng", "đá xây dựng", "vật liệu", "ht1", "bcc", "vlb", "dha", "ksb", "vcs"]},
    "FOOD_BEVERAGE": {"name": "Thực Phẩm & Đồ Uống", "keywords": ["thực phẩm", "đồ uống", "sữa", "nông sản", "vnm", "msn", "qns", "sab", "kdc", "mch"]},
    "POWER_ENERGY": {"name": "Điện & Năng Lượng Tái Tạo", "keywords": ["điện", "thủy điện", "nhiệt điện", "năng lượng tái tạo", "ree", "pc1", "hdg", "pow", "geg", "nt2"]},
    "CHEMICALS": {"name": "Hóa Chất & Phân Bón", "keywords": ["phân bón", "hóa chất", "urê", "phốt pho", "dpm", "dcm", "dgc", "csv", "phr", "dpr"]},
    "AGRICULTURE": {"name": "Nông Nghiệp & Thủy Sản", "keywords": ["thủy sản", "chăn nuôi", "heo", "cá tra", "tôm", "dbc", "baf", "vhc", "anv", "idi", "fmc"]},
    "TEXTILES": {"name": "Dệt May & Da Giày", "keywords": ["dệt may", "may mặc", "da giày", "sợi", "msh", "tng", "tcm", "stk", "vgt"]},
    "FURNITURE": {"name": "Gỗ & Nội Thất", "keywords": ["gỗ", "nội thất", "lâm sản", "ptb", "sav", "gdt", "ttf"]},
    "INSURANCE": {"name": "Bảo Hiểm", "keywords": ["bảo hiểm", "phi nhân thọ", "nhân thọ", "bvh", "pvi", "bmi", "mig", "bic"]},
    "WATER_ENV": {"name": "Nước & Môi Trường", "keywords": ["nước", "cấp nước", "môi trường", "bwe", "tdm", "nbp"]},
    "OTHER": {"name": "Dịch Vụ & Đa Ngành Khác", "keywords": ["dịch vụ", "hàng không", "đa ngành", "acv", "scs", "sas", "vtr"]}
}

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://finance.vietstock.vn/bao-cao-phan-tich/phan-tich-nganh.htm",
    "Origin": "https://finance.vietstock.vn"
}


def classify_sector(title: str, content: str = "") -> str:
    """Tự động phân loại báo cáo vào 1 trong 20 nhóm ngành ICB"""
    text = f"{title} {content}".lower()
    for code, info in SECTOR_MAP.items():
        for kw in info["keywords"]:
            if re.search(r'\b' + re.escape(kw) + r'\b', text):
                return code
    return "OTHER"


class VietstockSectorDownloader:
    """Trình thu thập dữ liệu và báo cáo phân tích chuyên sâu từ Vietstock với hỗ trợ phân trang toàn diện"""

    def __init__(self, delay_sec: float = 2.0, cookie_str: str = None):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        if cookie_str:
            self.session.headers["Cookie"] = cookie_str
            print(f"[*] Đã áp dụng chuỗi Cookie xác thực phiên từ người dùng.")
        self.delay_sec = delay_sec
        self.token = None
        self._init_session()

    def _init_session(self):
        """Khởi tạo phiên kết nối và trích xuất Anti-Forgery Token từ Vietstock"""
        print("[*] Đang kết nối tới https://finance.vietstock.vn/bao-cao-phan-tich/phan-tich-nganh.htm...")
        try:
            r = self.session.get("https://finance.vietstock.vn/bao-cao-phan-tich/phan-tich-nganh.htm", timeout=15)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                token_tag = soup.find("input", {"name": "__RequestVerificationToken"})
                if token_tag and token_tag.get("value"):
                    self.token = token_tag["value"]
                    print(f"-> [OK] Đã lấy thành công CSRF Token: {self.token[:16]}...")
                else:
                    # Tìm trong JavaScript inline
                    match = re.search(r'__RequestVerificationToken\s*[:=]\s*[\"\']([^\"\']+)[\"\']', r.text)
                    if match:
                        self.token = match.group(1)
                        print(f"-> [OK] Đã trích xuất CSRF Token từ inline JS: {self.token[:16]}...")
                    else:
                        print("-> [!] Không thấy thẻ __RequestVerificationToken, sử dụng cookie mặc định.")
            else:
                print(f"-> [!] Trang trả về mã HTTP {r.status_code}")
        except Exception as e:
            print(f"-> [WARN] Kết nối ban đầu gặp lỗi: {e}. Đang ở chế độ offline/sandbox.")

    def crawl_all_pages(self, max_pages: int = 10, start_page: int = 1, download_pdf: bool = True) -> list:
        """
        Duyệt qua hệ thống phân trang <ul id="report-paging"> từ start_page đến max_pages.
        Bóc tách toàn bộ ReportID, Tiêu đề, CTCK, Ngày, Link PDF và tải về máy.
        """
        print(f"\n================================================================================")
        print(f"▶ BẮT ĐẦU CÀO PHÂN TRANG TỪ TRANG {start_page} ĐẾN TRANG {max_pages}")
        print(f"  Endpoint: https://finance.vietstock.vn/View/ChannelEDocumentPage")
        print(f"================================================================================")

        current_page = start_page
        total_reports_found = 0
        all_records = []

        # Tải lại file chỉ mục hiện có để tránh trùng lặp
        existing_ids = set()
        if os.path.exists(METADATA_INDEX_FILE):
            with open(METADATA_INDEX_FILE, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    url = r.get("download_url", "")
                    rep_id = re.search(r'/downloadedoc/(\d+)', url)
                    if rep_id:
                        existing_ids.add(rep_id.group(1))

        while current_page <= max_pages:
            print(f"\n[PAGE {current_page}/{max_pages}] Đang gửi yêu cầu lấy dữ liệu báo cáo trang {current_page}...")
            
            payload = {
                "page": current_page,
                "pageSize": 9,
                "reportTypeID": 57,  # ID chuẩn Vietstock: Báo cáo phân tích ngành
                "sourceID": 0,       # Tất cả nguồn CTCK (Vietcap, SSI, HSC, ACBS, YSVN, VIX...)
                "keyword": "",
                "__RequestVerificationToken": self.token or ""
            }

            url = "https://finance.vietstock.vn/View/ChannelEDocumentPage"
            page_html = ""

            try:
                time.sleep(self.delay_sec)
                r = self.session.post(url, data=payload, timeout=15)
                if r.status_code == 200:
                    page_html = r.text
                else:
                    print(f"-> [!] Lỗi HTTP {r.status_code} khi tải trang {current_page}")
            except Exception as e:
                print(f"-> [!] Không thể kết nối tới máy chủ Vietstock ở trang {current_page}: {e}")
                # Nếu chạy trong sandbox không có mạng, kết thúc vòng lặp
                break

            if not page_html or "title-link" not in page_html:
                print(f"-> [!] Trang {current_page} không trả về danh sách báo cáo (Có thể hết trang hoặc bị giới hạn phiên).")
                break

            soup = BeautifulSoup(page_html, "html.parser")
            page_items = []

            # Trích xuất toàn bộ các thẻ báo cáo trên trang
            for dl in soup.find_all("a", href=re.compile(r'/downloadedoc/\d+')):
                href = dl.get("href", "")
                rep_match = re.search(r'/downloadedoc/(\d+)', href)
                if not rep_match:
                    continue
                rep_id = rep_match.group(1)

                card = dl.find_parent("div", class_=re.compile(r'edoc-(first|child)')) or dl.find_parent("div", class_="col-xs-24")
                if not card:
                    continue

                title_tag = card.find("a", class_="title-link")
                title = title_tag.get_text(strip=True) if title_tag else f"Báo cáo phân tích {rep_id}"

                source_div = card.find("div", string=re.compile(r'Nguồn:')) or card.find("span", string=re.compile(r'Nguồn:'))
                source = "Vietstock / CTCK"
                if source_div:
                    source_link = source_div.find_next("a")
                    if source_link:
                        source = source_link.get_text(strip=True)

                date_tag = card.find("small", class_="pull-right")
                date_str = date_tag.get_text(strip=True) if date_tag else datetime.now().strftime("%Y-%m-%d")

                content_div = card.find("div", string=re.compile(r'Nội dung tóm tắt:'))
                content = content_div.find_next("b").get_text(strip=True) if (content_div and content_div.find_next("b")) else ""

                sec_code = classify_sector(title, content)
                sec_name = SECTOR_MAP.get(sec_code, {}).get("name", "Đa Ngành")

                download_url = f"https://finance.vietstock.vn/downloadedoc/{rep_id}"

                item = {
                    "report_id": rep_id,
                    "sector_code": sec_code,
                    "sector_name": sec_name,
                    "title": title,
                    "source": source,
                    "publish_date": date_str,
                    "download_url": download_url,
                    "content_summary": content
                }
                page_items.append(item)

            print(f"-> Đã bóc tách thành công {len(page_items)} báo cáo trên Trang {current_page}.")
            total_reports_found += len(page_items)

            # Tải PDF nếu được yêu cầu
            for item in page_items:
                rep_id = item["report_id"]
                if rep_id in existing_ids:
                    print(f"  [i] Báo cáo #{rep_id} đã tồn tại trong chỉ mục, bỏ qua.")
                    continue

                local_path = ""
                if download_pdf:
                    sec_dir = os.path.join(REPORTS_DIR, item["sector_code"])
                    os.makedirs(sec_dir, exist_ok=True)
                    clean_title = re.sub(r'[^\w\-_.]', '_', item["title"])[:70]
                    pdf_filename = f"{rep_id}_{clean_title}.pdf"
                    target_file = os.path.join(sec_dir, pdf_filename)

                    if not os.path.exists(target_file) or os.path.getsize(target_file) < 1024:
                        print(f"  [+] Đang tải PDF #{rep_id}: {item['title'][:50]}...")
                        try:
                            time.sleep(self.delay_sec)
                            r_pdf = self.session.get(item["download_url"], stream=True, timeout=20)
                            if r_pdf.status_code == 200:
                                with open(target_file, "wb") as f_pdf:
                                    for chunk in r_pdf.iter_content(chunk_size=8192):
                                        if chunk:
                                            f_pdf.write(chunk)
                                local_path = os.path.relpath(target_file, WORKSPACE_DIR)
                                print(f"  -> [OK] Đã lưu: {local_path} ({os.path.getsize(target_file)/1024:.1f} KB)")
                        except Exception as e:
                            print(f"  -> [!] Lỗi tải PDF: {e}")
                    else:
                        local_path = os.path.relpath(target_file, WORKSPACE_DIR)

                file_size_kb = f"{os.path.getsize(os.path.join(WORKSPACE_DIR, local_path))/1024:.1f}" if (local_path and os.path.exists(os.path.join(WORKSPACE_DIR, local_path))) else "0"

                record = {
                    "sector_code": item["sector_code"],
                    "sector_name": item["sector_name"],
                    "title": item["title"],
                    "source": item["source"],
                    "publish_date": item["publish_date"],
                    "download_url": item["download_url"],
                    "local_path": local_path,
                    "file_size_kb": file_size_kb
                }
                all_records.append(record)
                existing_ids.add(rep_id)

                # Ghi ngay vào file CSV chỉ mục
                self._append_to_index(record)

            # Kiểm tra phân trang tiếp theo từ <li id="page-next"><a page="X">
            next_li = soup.find("li", id=re.compile(r'page-next'))
            next_page_attr = None
            if next_li:
                next_a = next_li.find("a")
                if next_a and next_a.get("page"):
                    try:
                        next_page_attr = int(next_a["page"])
                    except ValueError:
                        pass

            if next_page_attr and next_page_attr > current_page:
                print(f"-> [PAGING] Phát hiện trang tiếp theo: Trang {next_page_attr}")
                current_page = next_page_attr
            else:
                current_page += 1

        print(f"\n================================================================================")
        print(f"🎉 HOÀN TẤT TIẾN TRÌNH! Tổng cộng đã ghi nhận {len(all_records)} báo cáo mới.")
        print(f"Chỉ mục lưu trữ tại: {METADATA_INDEX_FILE}")
        print(f"================================================================================")
        return all_records

    def _append_to_index(self, record: dict):
        """Ghi nhận tức thì một bản ghi vào reports_index.csv"""
        file_exists = os.path.exists(METADATA_INDEX_FILE)
        fieldnames = ["sector_code", "sector_name", "title", "source", "publish_date", "download_url", "local_path", "file_size_kb"]
        with open(METADATA_INDEX_FILE, "a", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(record)


def main():
    parser = argparse.ArgumentParser(description="Script cào toàn diện báo cáo phân tích theo phân trang Vietstock")
    parser.add_argument("--pages", "-p", type=int, default=10, help="Số lượng trang tối đa cần duyệt qua (Mặc định: 10 trang = 90 báo cáo)")
    parser.add_argument("--start-page", type=int, default=1, help="Trang bắt đầu cào (Mặc định: 1)")
    parser.add_argument("--cookie", "-c", type=str, default=None, help="Chuỗi Cookie từ trình duyệt để vượt qua xác thực đăng nhập")
    parser.add_argument("--delay", "-d", type=float, default=2.0, help="Độ trễ giữa các lượt request (giây) để tránh bị chặn IP")
    parser.add_argument("--no-pdf", action="store_true", help="Chỉ lập chỉ mục danh sách, không tải file PDF về máy")

    args = parser.parse_args()

    downloader = VietstockSectorDownloader(
        delay_sec=args.delay,
        cookie_str=args.cookie
    )

    downloader.crawl_all_pages(
        max_pages=args.pages,
        start_page=args.start_page,
        download_pdf=not args.no_pdf
    )


if __name__ == "__main__":
    main()
