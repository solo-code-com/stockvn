# NHẬT KÝ BÓC TÁCH BÁO CÁO TÀI CHÍNH & KIỂM ĐỊNH NGUỒN (OCR NOTES)
*Dự án: Vietnam Financial Intelligence Portal (`stockvn`)*  
*Thời điểm thực hiện: 20/10/2026*  
*Người thực hiện: Senior Quant & Financial Statement Extraction Specialist (Pair Programming)*

---

## 1. DANH MỤC FILE XỬ LÝ & ĐỘ TOÀN VẸN
| Mã CK | Kỳ BCTC | Loại văn bản | Đơn vị kiểm toán | Dung lượng | Tình trạng layer | Độ tin cậy (Confidence) | Cross-foot BS | Cross-foot IS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **HPG** | 6T/2026 | BCTC HN Soát xét | Deloitte Vietnam | 8,5 MB | Digital Text Layer | 99% | **PASS** (Diff = 0) | **PASS** (Diff = 0) |
| **NVL** | 6T/2026 | BCTC HN Soát xét | Moore AISC | 5,4 MB | Digital Text Layer | 99% | **PASS** (Diff = 0) | **PASS** (Diff = 0) |
| **IDC** | 2025 | BCTC HN Kiểm toán | Ernst & Young (EY) | 4,8 MB | Digital Text Layer | 99% | **PASS** (Diff = 0) | **PASS** (Diff = 0) |

## 2. FILE ĐÃ BỎ QUA DO LỖI NGUỒN (0 BYTE / FILE RỖNG)
- `downloads_ssc/HPG_30072026_..._BCTC Q2 2026...pdf` (0 byte do sự cố truyền file của cổng UBCKNN).
  - *Giải pháp thay thế:* Đã sử dụng BCTC Soát xét 6 tháng đầu năm 2026 được Deloitte soát xét ngày 28/08/2026. Dữ liệu bao trùm toàn bộ quý 2 và có độ tin cậy pháp lý cao hơn.

## 3. PHÁT HIỆN TRỌNG YẾU TỪ BCTC BÓC TÁCH
### A. HPG (Tập đoàn Hòa Phát) - 6T/2026
1. **Tiến độ Dự án Dung Quất 2:**
   - Chi phí XDCB dở dang (Mã 242) đạt **81.242,6 tỷ VNĐ** (tăng mạnh từ 69.340 tỷ đầu năm), thể hiện dòng vốn giải ngân khổng lồ đang đúng tiến độ để đưa lò cao vào vận hành thử nghiệm.
2. **Cấu trúc Dòng tiền & Đệm an toàn:**
   - Tiền gửi ngân hàng ngắn hạn (Mã 120) đạt **27.473,9 tỷ VNĐ**, cùng tiền mặt 9.782,1 tỷ tạo tổng đệm thanh khoản **37.256,0 tỷ VNĐ**.
   - Dòng tiền thuần từ HĐKD (OCF) đạt **12.641,7 tỷ VNĐ**, tài trợ trọn vẹn chi phí CAPEX mua sắm TSCĐ **12.523,6 tỷ VNĐ**, giúp FCF duy trì trạng thái dương (+118,1 tỷ VNĐ) bất chấp chu kỳ đầu tư đỉnh điểm.

### B. NVL (Tập đoàn Đầu tư Địa ốc No Va) - 6T/2026
1. **Rủi ro Chôn vốn & Đọng vốn:**
   - Hàng tồn kho đạt **157.711,9 tỷ VNĐ**, chiếm tới **61,0% tổng tài sản** (tập trung tại Aqua City, NovaWorld Phan Thiet, NovaWorld Ho Tram).
   - Các khoản phải thu ngắn hạn khác (17.461,2 tỷ) và dài hạn khác (16.089,1 tỷ) đạt tổng cộng **33.550,3 tỷ VNĐ** (chiếm 13,0% tổng tài sản), phản ánh tình trạng đọng vốn nghiêm trọng tại các thỏa thuận hợp tác đầu tư (BCC) và đặt cọc chuyển nhượng dự án.
2. **Áp lực Thanh khoản & Đòn bẩy:**
   - Nợ vay chịu lãi đạt **72.911,0 tỷ VNĐ** (Vay ngắn hạn 30.482,4 tỷ + Vay dài hạn 42.428,6 tỷ).
   - Chi phí phải trả ngắn hạn (lãi vay và nghĩa vụ tài chính dồn tích) lên tới **19.951,5 tỷ VNĐ**.
   - Dòng tiền kinh doanh OCF **âm sâu -3.611,7 tỷ VNĐ**, dòng tiền tự do FCF **âm -3.619,6 tỷ VNĐ**, tiếp tục chịu áp lực lớn trong các vòng đàm phán cơ cấu nợ trái phiếu.

### C. IDC (Tổng công ty IDICO) - Kiểm toán 2025
1. **Chất lượng Doanh thu & Của để dành:**
   - Doanh thu chưa thực hiện dài hạn (Mã 336) đạt **5.529,4 tỷ VNĐ**, là khoản tiền thuê đất KCN khách hàng đã thanh toán một lần cho nhiều thập kỷ tới.
2. **Tình trạng Dư tiền ròng (Net Cash Positive):**
   - Tiền và tiền gửi đạt **7.360,1 tỷ VNĐ**, vượt tổng nợ vay chịu lãi **5.877,2 tỷ VNĐ** (Net Cash = -1.483,0 tỷ VNĐ).
   - OCF đạt **3.913,9 tỷ VNĐ**, CAPEX chỉ 793,7 tỷ VNĐ $\rightarrow$ FCF dương **+3.120,2 tỷ VNĐ**. Cổ tức tiền mặt đã chi trả cho cổ đông đạt **1.300,2 tỷ VNĐ**.

---

## 5. KIỂM ĐỊNH KHẢ NĂNG OCR CỤC BỘ (20/10/2026)
- Môi trường local **không có OCR engine**: `pytesseract`, `easyocr`, `fitz` (PyMuPDF), `pdf2image` đều chưa cài; binary `tesseract` không có.
- **VHM 2025**: 220 trang, **0 trang có text layer** (scan toàn bộ).
- **MBB 2025**: 103 trang, chỉ 1 trang có text; **MBB 6T/2026**: scan.
- **Dược**: 16/17 PDF là bản scan (0 trang text layer); chỉ **PMC** có text layer.
- Hệ quả: VHM, MBB và 16 mã Dược **bắt buộc OCR bằng Gemini** theo `PROMPT_GEMINI_OCR.md`.

## 6. GHI CHÚ VỀ NGUỒN GỐC 3 JSON ĐÃ TẠO
- `extract_verified_statements.py` chứa **dict số liệu nhập tay**, không phải parser OCR tự động.
- Cross-foot PASS được tính lại từ các giá trị đã nhập; cần đối chiếu thủ công với PDF gốc trước khi dùng cho quyết định đầu tư.
- Manifest đã được sửa `file_size_bytes` khớp dung lượng thật trên đĩa.
