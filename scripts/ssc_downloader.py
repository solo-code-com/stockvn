#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chương trình tự động tải Bản cáo bạch & Báo cáo tài chính (PDF) từ cổng thông tin UBCKNN (SSC)
Website: https://congbothongtin.ssc.gov.vn/
Tác giả: Antigravity AI
"""

import os
import sys
import io
import re
import csv
import time
import argparse
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# Cấu hình UTF-8 cho stdout trên Windows / Linux với flush tức thì
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)


def sanitize_filename(name: str) -> str:
    """Loại bỏ ký tự cấm trong tên tệp trên Windows/Linux"""
    # Thay thế các ký tự không hợp lệ bằng dấu gạch dưới
    clean = re.sub(r'[\\/*?:"<>|]', '_', name)
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean


class SSCDownloader:
    BASE_URL = "https://congbothongtin.ssc.gov.vn/faces/NewsSearch"

    CATEGORY_MAP = {
        "chao_ban": {
            "name": "Chào bán, phát hành chứng khoán (Bản cáo bạch)",
            "button_text": "Chào bán, phát hành chứng khoán",
        },
        "bctc": {
            "name": "Báo cáo tài chính",
            "button_text": "Báo cáo tài chính",
        },
    }

    def __init__(
        self,
        output_dir: str = "./downloads_ssc",
        category: str = "chao_ban",
        symbol: str = "",
        keyword: str = "",
        from_date: str = "",
        to_date: str = "",
        exchange: str = "",
        max_pages: int = 0,
        start_page: int = 1,
        max_downloads: int = 0,
        headless: bool = True,
        delay: float = 1.0,
        resume: bool = True,
    ):
        self.output_dir = os.path.abspath(output_dir)
        self.category = category
        self.symbol = symbol.strip().upper() if symbol else ""
        self.keyword = keyword.strip().lower() if keyword else ""
        self.from_date = from_date.strip()
        self.to_date = to_date.strip()
        self.exchange = exchange.strip()
        self.max_pages = max_pages
        self.start_page = start_page
        self.max_downloads = max_downloads
        self.headless = headless
        self.delay = delay
        self.resume = resume

        os.makedirs(self.output_dir, exist_ok=True)
        self.metadata_path = os.path.join(self.output_dir, "metadata.csv")
        self._init_metadata_file()

        self.downloaded_count = 0
        self.seen_filenames = set()
        self._load_existing_downloads()

    def _init_metadata_file(self):
        """Khởi tạo file CSV ghi nhật ký metadata nếu chưa có"""
        if not os.path.exists(self.metadata_path):
            with open(self.metadata_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "STT",
                    "Mã CK",
                    "Sàn",
                    "Tên báo cáo",
                    "Tên đơn vị",
                    "Trích yếu",
                    "Ngày gửi",
                    "Tên file gốc",
                    "Đường dẫn lưu file",
                    "Kích thước (bytes)",
                    "Thời gian tải"
                ])

    def _load_existing_downloads(self):
        """Đọc danh sách các file đã tải trước đó để hỗ trợ resume"""
        if os.path.exists(self.metadata_path):
            try:
                with open(self.metadata_path, "r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        fname = row.get("Tên file gốc")
                        if fname:
                            self.seen_filenames.add(fname)
            except Exception as e:
                print(f"[!] Cảnh báo: Không thể nạp metadata cũ ({e})")

    def _log_metadata(self, row_data: dict, orig_filename: str, saved_path: str, file_size: int):
        """Ghi nhận thông tin file vừa tải vào CSV"""
        self.downloaded_count += 1
        with open(self.metadata_path, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([
                self.downloaded_count,
                row_data.get("symbol", ""),
                row_data.get("exchange", ""),
                row_data.get("title", ""),
                row_data.get("company", ""),
                row_data.get("summary", ""),
                row_data.get("send_date", ""),
                orig_filename,
                saved_path,
                file_size,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ])

    def run(self):
        """Bắt đầu tiến trình tải"""
        print("=" * 70)
        print(" CHƯƠNG TRÌNH TỰ ĐỘNG TẢI CÁO BẠCH / BCTC TỪ CỔNG THÔNG TIN UBCKNN (SSC)")
        print("=" * 70)
        print(f"[*] Thư mục lưu tệp : {self.output_dir}")
        print(f"[*] Phân hệ          : {self.category}")
        print(f"[*] Mã chứng khoán   : {self.symbol if self.symbol else 'TẤT CẢ'}")
        print(f"[*] Từ khóa lọc      : {self.keyword if self.keyword else 'KHÔNG LỌC'}")
        print(f"[*] Thời gian        : {self.from_date or '...'} đến {self.to_date or '...'}")
        print(f"[*] Sàn niêm yết     : {self.exchange or 'TẤT CẢ'}")
        print(f"[*] Chế độ Headless  : {self.headless}")
        print(f"[*] Đã tải trước đó  : {len(self.seen_filenames)} tệp")
        print("=" * 70)

        categories_to_run = []
        if self.category == "all":
            categories_to_run = ["chao_ban", "bctc"]
        else:
            categories_to_run = [self.category]

        with sync_playwright() as p:
            # Ưu tiên khởi chạy bằng Chrome hệ thống đã cài sẵn
            try:
                browser = p.chromium.launch(channel="chrome", headless=self.headless)
            except Exception:
                browser = p.chromium.launch(headless=self.headless)

            context = browser.new_context(
                accept_downloads=True,
                viewport={"width": 1366, "height": 768},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = context.new_page()

            for cat in categories_to_run:
                self._scrape_category(page, cat)

            browser.close()

        print("\n" + "=" * 70)
        print(f"[✓] HOÀN TẤT TIẾN TRÌNH! Tổng số tệp đã tải mới: {self.downloaded_count}")
        print(f"[✓] File nhật ký metadata: {self.metadata_path}")
        print("=" * 70)

    def _get_total_pages(self, page) -> int:
        """Đọc tổng số trang từ thanh phân trang ADF"""
        try:
            cnt_elem = page.locator("[id*='t1::nb_cnt']").first
            if cnt_elem.count() > 0:
                txt = cnt_elem.inner_text()
                match = re.search(r"of\s+(\d+)", txt)
                if match:
                    return int(match.group(1))
        except Exception:
            pass
        return 0

    def _jump_to_page(self, page, target_page: int) -> bool:
        """Nhảy trực tiếp đến số trang chỉ định"""
        if target_page <= 1:
            return True
        print(f"    Nhảy trực tiếp đến Trang {target_page}...")
        pg_inp = page.locator("input[id*='t1::nb_in_pg']").first
        if pg_inp.count() == 0:
            return False
        first_link = page.locator("a[id*='t1:'][id*=':cl1']").first
        p1_title = first_link.inner_text().strip() if first_link.count() > 0 else ""
        pg_inp.fill(str(target_page))
        pg_inp.press("Enter")
        for _ in range(15):
            page.wait_for_timeout(1000)
            try:
                curr_t = page.locator("a[id*='t1:'][id*=':cl1']").first.inner_text().strip()
                curr_pg = pg_inp.input_value().strip()
                if curr_pg == str(target_page) and (curr_t != p1_title or curr_pg != "1"):
                    return True
            except Exception:
                pass
        page.wait_for_timeout(2000)
        return True

    def _scrape_category(self, page, cat_key: str):
        cat_info = self.CATEGORY_MAP.get(cat_key, {})
        cat_name = cat_info.get("name", cat_key)
        btn_text = cat_info.get("button_text", "")

        def init_page():
            print(f"    Đang nạp lại trang {self.BASE_URL} ...")
            page.goto(self.BASE_URL, timeout=60000)
            page.wait_for_timeout(4000)
            if btn_text:
                tab_locator = page.locator(f"button:has-text('{btn_text}'), a:has-text('{btn_text}')").first
                if tab_locator.count() > 0:
                    is_selected = tab_locator.evaluate("el => el.classList.contains('p_AFSelected')")
                    if not is_selected:
                        print(f"    Chuyển sang phân hệ '{btn_text}'...")
                        tab_locator.click()
                        page.wait_for_timeout(4000)
            self._apply_filters(page)

        print(f"\n[+] Bắt đầu quét phân hệ: {cat_name}")
        init_page()

        total_pages = self._get_total_pages(page)
        if total_pages:
            print(f"[*] Phát hiện tổng số trang: {total_pages}")
        if self.max_pages and (not total_pages or self.max_pages < total_pages):
            total_pages = self.max_pages

        # Duyệt từng trang
        current_page_idx = self.start_page
        if current_page_idx > 1:
            self._jump_to_page(page, current_page_idx)

        consecutive_failures = 0

        while True:
            print(f"\n--- Đang xử lý Trang {current_page_idx} / {total_pages or '?'} ---")
            if self.max_pages and current_page_idx > self.max_pages:
                print(f"[*] Đã đạt giới hạn số trang cấu hình ({self.max_pages}).")
                break

            # Lấy thông tin các hàng trong bảng hiện tại
            rows_data = self._parse_current_table_rows(page)
            if not rows_data:
                consecutive_failures += 1
                if total_pages and current_page_idx < total_pages and consecutive_failures <= 3:
                    print(f"[*] Không đọc được bảng trang {current_page_idx}, đang tự động tải lại phiên làm việc...")
                    init_page()
                    self._jump_to_page(page, current_page_idx)
                    continue
                else:
                    print("[*] Không tìm thấy dữ liệu trên trang này.")
                    break

            consecutive_failures = 0
            print(f"[*] Tìm thấy {len(rows_data)} tin công bố trên trang {current_page_idx}")

            for i, row in enumerate(rows_data):
                if self.max_downloads and self.downloaded_count >= self.max_downloads:
                    print(f"[*] Đã đạt giới hạn số file cần tải ({self.max_downloads}).")
                    return

                title = row.get("title", "")
                summary = row.get("summary", "")
                symbol = row.get("symbol", "")
                full_text = (title + " " + summary).lower()

                # Kiểm tra lọc theo từ khóa nếu có
                if self.keyword and self.keyword not in full_text:
                    continue

                print(f"\n  ({i+1}/{len(rows_data)}) [{symbol or 'OTC'}] {title}")
                print(f"      Ngày gửi: {row.get('send_date')} | Đơn vị: {row.get('company')}")

                # Nhấp vào tiêu đề để mở trang chi tiết hoặc tải trực tiếp
                success = self._download_announcement_attachments(page, i, row)
                time.sleep(self.delay)

            # Kiểm tra xem đã đạt trang cuối chưa
            if total_pages and current_page_idx >= total_pages:
                print(f"\n[*] Đã hoàn tất toàn bộ {total_pages} trang.")
                break

            # Chuyển sang trang tiếp theo
            has_next = self._go_next_page(page)
            if not has_next:
                if total_pages and current_page_idx < total_pages:
                    print(f"\n[!] Không thể nhấn nút Next ở trang {current_page_idx}. Thử nhảy trực tiếp đến trang {current_page_idx + 1}...")
                    jumped = self._jump_to_page(page, current_page_idx + 1)
                    if not jumped:
                        print("[!] Nhảy trực tiếp thất bại. Nạp lại toàn bộ trang và thử lại...")
                        init_page()
                        self._jump_to_page(page, current_page_idx + 1)
                else:
                    print("\n[*] Đã đến trang cuối cùng.")
                    break

            current_page_idx += 1

    def _apply_filters(self, page):
        """Điền các trường lọc (Mã CK, Ngày tháng, Sàn) và ấn Tìm kiếm"""
        changed = False

        # 1. Mã chứng khoán
        if self.symbol:
            sym_input = page.locator("input[id*='it8112']")
            if sym_input.count() > 0:
                print(f"    Điền Mã chứng khoán: {self.symbol}")
                sym_input.fill(self.symbol)
                changed = True

        # 2. Từ ngày
        if self.from_date:
            from_input = page.locator("input[id*='id1::content'], input[name*='id1']")
            if from_input.count() > 0:
                print(f"    Điền Từ ngày: {self.from_date}")
                from_input.fill(self.from_date)
                changed = True

        # 3. Đến ngày
        if self.to_date:
            to_input = page.locator("input[id*='id2::content'], input[name*='id2']")
            if to_input.count() > 0:
                print(f"    Điền Đến ngày: {self.to_date}")
                to_input.fill(self.to_date)
                changed = True

        # 4. Sàn niêm yết
        if self.exchange:
            ex_select = page.locator("select[id*='soc3']")
            if ex_select.count() > 0:
                print(f"    Chọn Sàn niêm yết: {self.exchange}")
                ex_select.select_option(label=self.exchange)
                changed = True

        # Nhấn nút Tìm kiếm
        if changed:
            search_btn = page.locator("a:has-text('Tìm kiếm'), button:has-text('Tìm kiếm'), div[id*='b1'] a").first
            if search_btn.count() > 0:
                print("    Đang bấm nút 'Tìm kiếm'...")
                search_btn.click()
                page.wait_for_timeout(4000)

    def _parse_current_table_rows(self, page) -> list:
        """Đọc danh sách các mục báo cáo trên bảng hiện tại"""
        return page.evaluate("""() => {
            const table = document.querySelector("table[id*='t1']") || document.querySelector("div[id*='t1']");
            if (!table) return [];
            
            // Tìm các dòng chứa link tiêu đề (a có id chứa :cl1)
            const titleLinks = Array.from(document.querySelectorAll("a[id*='t1:'][id*=':cl1']"));
            
            return titleLinks.map((link, idx) => {
                const tr = link.closest('tr');
                const tds = tr ? Array.from(tr.querySelectorAll('td')) : [];
                
                // Cấu trúc cột thường:
                // 0: STT, 1: Sàn, 2: MCK, 3: Tên báo cáo (link), 4: Đơn vị, 5: Trích yếu, 6: Thời gian gửi, 7: Tải về
                let exchange = '';
                let symbol = '';
                let company = '';
                let summary = '';
                let send_date = '';
                
                if (tds.length >= 7) {
                    exchange = (tds[1].innerText || '').trim();
                    symbol = (tds[2].innerText || '').trim();
                    company = (tds[4].innerText || '').trim();
                    summary = (tds[5].innerText || '').trim();
                    send_date = (tds[6].innerText || '').trim();
                }
                
                return {
                    index: idx,
                    linkId: link.id,
                    title: (link.innerText || '').trim(),
                    exchange: exchange,
                    symbol: symbol,
                    company: company,
                    summary: summary,
                    send_date: send_date
                };
            });
        }""")

    def _download_announcement_attachments(self, page, row_index: int, row_data: dict) -> bool:
        """Tải tệp đính kèm trực tiếp từ bảng (hoặc trang chi tiết nếu cần)"""
        try:
            # 1. Thử tải trực tiếp qua nút download ngay trên bảng (cil4z)
            link_id = row_data.get("linkId", "")
            cil_id = link_id.replace(":cl1", ":cil4z") if link_id else ""
            direct_btn = None
            if cil_id:
                direct_btn = page.locator(f"a[id='{cil_id}']").first
            if not direct_btn or direct_btn.count() == 0:
                direct_btn = page.locator(f"a[id$=':{row_index}:cil4z'], a[id*='t1:{row_index}:cil4z']").first

            if direct_btn and direct_btn.count() > 0:
                try:
                    with page.expect_download(timeout=15000) as dl_info:
                        direct_btn.click()
                    download = dl_info.value
                    orig_filename = download.suggested_filename

                    if self.resume and orig_filename in self.seen_filenames:
                        print(f"      [~] Đã có sẵn: {orig_filename} (bỏ qua)")
                        return True

                    sym = row_data.get("symbol") or "OTHER"
                    date_str = (row_data.get("send_date") or "").replace("/", "")
                    clean_orig = sanitize_filename(orig_filename)
                    final_filename = f"{sym}_{date_str}_{clean_orig}"
                    final_path = os.path.join(self.output_dir, final_filename)

                    download.save_as(final_path)
                    file_size = os.path.getsize(final_path)
                    self.seen_filenames.add(orig_filename)

                    print(f"      [✓] Tải thành công: {final_filename} ({file_size:,} bytes)")
                    self._log_metadata(row_data, orig_filename, final_path, file_size)
                    return True
                except Exception as e:
                    print(f"      [-] Không có tệp tải hoặc timeout tải ({e})")
                    try:
                        alert_btn = page.locator("div[id*='msgDlg'] button, div.af_dialog button, button:has-text('OK'), a:has-text('OK')").first
                        if alert_btn.count() > 0 and alert_btn.is_visible():
                            alert_btn.click()
                    except Exception:
                        pass
                    return False

            # 2. Mở trang chi tiết tin công bố nếu không có nút tải trực tiếp
            link_locator = page.locator(f"a[id$=':{row_index}:cl1'], a[id*='t1:{row_index}:cl1']").first
            if link_locator.count() == 0:
                link_locator = page.locator("a[id*='t1:'][id*=':cl1']").nth(row_index)
            if link_locator.count() == 0:
                print(f"      [!] Không tìm thấy liên kết cho dòng {row_index}")
                return False

            link_locator.click()
            page.wait_for_timeout(3500)

            # Kiểm tra xem đã mở trang chi tiết chưa (NewsSearch12 hoặc bảng pt2:tt1)
            attach_tree = page.locator("#pt2\\:tt1")
            if attach_tree.count() == 0:
                print("      [!] Trang chi tiết không hiển thị cây tài liệu đính kèm.")
                self._click_back(page)
                return False

            # Lấy danh sách các nút tải xuống trên trang chi tiết
            dl_buttons = page.locator("a:has-text('Tải_xuống'), a:has-text('Tải xuống')").all()
            if not dl_buttons:
                print("      [-] Không có tài liệu đính kèm để tải.")
                self._click_back(page)
                return True

            print(f"      [i] Phát hiện {len(dl_buttons)} tệp đính kèm")

            for btn_idx, dl_btn in enumerate(dl_buttons):
                try:
                    with page.expect_download(timeout=30000) as dl_info:
                        dl_btn.click()
                    download = dl_info.value
                    orig_filename = download.suggested_filename

                    # Bỏ qua nếu đã tải trước đó (nếu chế độ resume bật)
                    if self.resume and orig_filename in self.seen_filenames:
                        print(f"      [~] Đã có sẵn: {orig_filename} (bỏ qua)")
                        continue

                    # Tạo tên file chuẩn hóa
                    sym = row_data.get("symbol") or "OTHER"
                    date_str = (row_data.get("send_date") or "").replace("/", "")
                    clean_title = sanitize_filename(row_data.get("title", ""))[:40]
                    clean_orig = sanitize_filename(orig_filename)

                    final_filename = f"{sym}_{date_str}_{clean_orig}"
                    final_path = os.path.join(self.output_dir, final_filename)

                    # Lưu tệp
                    download.save_as(final_path)
                    file_size = os.path.getsize(final_path)
                    self.seen_filenames.add(orig_filename)

                    print(f"      [✓] Tải thành công: {final_filename} ({file_size:,} bytes)")
                    self._log_metadata(row_data, orig_filename, final_path, file_size)

                except PlaywrightTimeoutError:
                    print(f"      [!] Timeout khi chờ tải tệp thứ {btn_idx + 1}")
                except Exception as e:
                    print(f"      [!] Lỗi khi tải tệp thứ {btn_idx + 1}: {e}")

            # Quay lại trang danh sách
            self._click_back(page)
            return True

        except Exception as e:
            print(f"      [!] Lỗi xử lý tin công bố: {e}")
            self._click_back(page)
            return False

    def _click_back(self, page):
        """Bấm nút Quay lại để trở về bảng danh sách"""
        try:
            back_btn = page.locator("a:has(img[src*='back.png']), button:has(img[src*='back.png'])").first
            if back_btn.count() > 0:
                back_btn.click()
                page.wait_for_timeout(3000)
            else:
                try:
                    page.go_back()
                    page.wait_for_timeout(3000)
                except Exception:
                    pass
        except Exception as e:
            print(f"      [!] Lỗi khi bấm nút Quay lại: {e}")


    def _go_next_page(self, page) -> bool:
        """Chuyển sang trang tiếp theo bằng nút Next Page (#pt9:t1::nb_nx)"""
        try:
            next_btn = page.locator("a[id*='t1::nb_nx'], a[title='Next Page'], a[aria-label='Next Page']").first
            if next_btn.count() == 0:
                return False

            # Kiểm tra nút có bị disabled không
            is_disabled = next_btn.evaluate("""el => {
                return el.classList.contains('p_AFDisabled') || 
                       el.getAttribute('aria-disabled') === 'true' ||
                       el.style.display === 'none';
            }""")
            if is_disabled:
                return False

            pg_inp = page.locator("input[id*='t1::nb_in_pg']").first
            curr_pg = pg_inp.input_value().strip() if pg_inp.count() > 0 else ""
            first_link = page.locator("a[id*='t1:'][id*=':cl1']").first
            first_id_before = first_link.evaluate("el => el.id") if first_link.count() > 0 else ""
            first_title_before = first_link.inner_text().strip() if first_link.count() > 0 else ""

            next_btn.click()
            
            # Đợi bảng cập nhật nội dung trang mới (tối đa 15 giây)
            for _ in range(15):
                page.wait_for_timeout(1000)
                try:
                    # 1. Kiểm tra số trang trên ô input thay đổi
                    if pg_inp.count() > 0:
                        new_pg = pg_inp.input_value().strip()
                        if new_pg and new_pg != curr_pg:
                            return True
                    
                    # 2. Hoặc ID/Tiêu đề dòng đầu tiên thay đổi
                    new_first = page.locator("a[id*='t1:'][id*=':cl1']").first
                    if new_first.count() > 0:
                        new_id = new_first.evaluate("el => el.id")
                        new_title = new_first.inner_text().strip()
                        if (new_id and new_id != first_id_before) or (new_title and new_title != first_title_before):
                            return True
                except Exception:
                    pass

            return False

        except Exception as e:
            print(f"[!] Không thể chuyển trang tiếp: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description="Chương trình tự động download Bản cáo bạch và Báo cáo tài chính từ https://congbothongtin.ssc.gov.vn/",
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument(
        "--category", "-c",
        choices=["chao_ban", "bctc", "all"],
        default="chao_ban",
        help=(
            "Danh mục cần tải:\n"
            "  chao_ban : Chào bán, phát hành chứng khoán (chứa Bản cáo bạch)\n"
            "  bctc     : Báo cáo tài chính (Quý, Bán niên, Cả năm)\n"
            "  all      : Tải cả hai danh mục\n"
            "(Mặc định: chao_ban)"
        )
    )

    parser.add_argument(
        "--symbol", "-s",
        type=str,
        default="",
        help="Mã chứng khoán cụ thể (VD: NVL, HPG, VNM, VIC...). Bỏ trống để tải tất cả các công ty."
    )

    parser.add_argument(
        "--keyword", "-k",
        type=str,
        default="",
        help="Lọc tiêu đề/trích yếu theo từ khóa (VD: 'cáo bạch', 'bản cáo bạch', 'trái phiếu'). Bỏ trống để tải tất cả."
    )

    parser.add_argument(
        "--from-date",
        type=str,
        default="",
        help="Thời gian gửi từ ngày (định dạng dd/mm/yyyy, VD: 01/01/2023)."
    )

    parser.add_argument(
        "--to-date",
        type=str,
        default="",
        help="Thời gian gửi đến ngày (định dạng dd/mm/yyyy, VD: 17/10/2026)."
    )

    parser.add_argument(
        "--exchange", "-e",
        type=str,
        default="",
        choices=["", "HNX", "HOSE", "UPCOM", "Chưa niêm yết và chưa Upcom", "Tổ chức phát hành trái phiếu"],
        help="Lọc theo sàn niêm yết (HOSE, HNX, UPCOM, ...)"
    )

    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default="./downloads_ssc",
        help="Thư mục lưu trữ các tệp PDF tải về (Mặc định: ./downloads_ssc)."
    )

    parser.add_argument(
        "--max-pages", "-p",
        type=int,
        default=0,
        help="Giới hạn số trang tối đa cần quét (Mặc định: 0 - quét hết các trang)."
    )

    parser.add_argument(
        "--max-downloads", "-m",
        type=int,
        default=0,
        help="Giới hạn số lượng tệp tối đa cần tải (Mặc định: 0 - không giới hạn)."
    )

    parser.add_argument(
        "--start-page",
        type=int,
        default=1,
        help="Trang bắt đầu tải (Mặc định: 1 - bắt đầu từ trang đầu)."
    )

    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Hiển thị cửa sổ trình duyệt khi chạy (mặc định chạy ẩn danh headless)."
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Thời gian dừng nghỉ (giây) giữa các lần tải để tránh quá tải server (Mặc định: 1.0s)."
    )

    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Tải lại tất cả các tệp ngay cả khi đã tồn tại trong thư mục."
    )

    args = parser.parse_args()

    downloader = SSCDownloader(
        output_dir=args.output_dir,
        category=args.category,
        symbol=args.symbol,
        keyword=args.keyword,
        from_date=args.from_date,
        to_date=args.to_date,
        exchange=args.exchange,
        max_pages=args.max_pages,
        start_page=args.start_page,
        max_downloads=args.max_downloads,
        headless=not args.no_headless,
        delay=args.delay,
        resume=not args.no_resume,
    )

    downloader.run()


if __name__ == "__main__":
    main()
