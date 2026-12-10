# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Hoàng Duy Vương (03350), làm cá nhân   Ngày: 10/12/2026   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

Report máy: `ket-qua/report_CAB-B01.csv`, tạo bằng `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv`.
Tổng cộng có **60 cờ**, gồm 49 cờ mức cao, 10 cờ mức trung bình và 1 cờ mức thấp. Danh sách issue: `ket-qua/issue_list.csv`, gồm 40 dòng
(38 lỗi thật và 2 mẫu hợp lệ đối chứng). Ảnh bằng chứng nằm trong `ket-qua/issue/`.

## 1. Máy quét gì

| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest (300 thật, 54 synthetic) · 56 phiếu · 354 dòng chia tập · 110 người · ma trận 3×5 ô | 29 | 26 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame · 11 sự kiện · 143.695 dòng điểm Bài 3 | 17 | 13 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn (97 person, 150 mặt nạ dây, 10 ghế trẻ em, 7 item) · 1.632 điểm pose | 14 | 10 |

Các quy tắc đang chạy:

- **Hồ sơ.** Có 5 nhóm quy tắc:
  - Danh tính: tên `Ho_Ten`, tên chữ thường `tran.thi.binh`, toạ độ có hoặc không có chữ GPS, biển số. Chữ "GPS" không kèm toạ độ thì không cờ.
  - Phiếu đồng ý: chỉ xét clip thật. Kiểm thiếu phiếu, mã không tồn tại, sai người, thiếu tick, người khác tick và phiếu đã rút.
  - Synthetic nằm trong test.
  - Một người có clip ở cả train và test.
  - Ô ma trận có ít hơn 10 clip thật.
- **DMS.** Có 4 nhóm quy tắc:
  - Bảng sự kiện: end < start, sự kiện quá ngắn và sự kiện cùng loại chồng nhau.
  - Đối chiếu hai chiều sự kiện với nhãn frame: kiểm giá trị nhãn ngoài tập cho phép.
  - EAR với ngưỡng 45% trung vị lúc mở của **từng clip**.
  - Cấu trúc Bài 3: trùng ID, thiếu skeleton, Occluded và Outside cùng lúc, đảo trái/phải theo ảnh.
  - Ngoài ra có các quy tắc tuỳ chọn: MAR, lệch kịch bản, điểm ngoài hộp và nhảy điểm.
- **OMS.** Có 4 nhóm quy tắc:
  - Bài 1: trùng ghế (trừ một người lớn và một trẻ), trẻ ở ghế lái, thiếu thuộc tính.
  - Bài 2: thiếu mặt nạ dây chéo, mặt nạ phủ tay, mặt nạ trùng trên 30%.
  - Bài 4: thiếu pose, Occluded và Outside cùng lúc, thiếu scope, đảo vai/hông L/R.
  - Ngoài ra có các quy tắc tuỳ chọn: seat theo hông, belt thiếu căn cứ, ghế trẻ em lệch hoặc có trẻ chưa gán nhãn.

Script được kiểm trên lô luyện CAB-L01 với `cham_report.py`:

| Phiên bản | Số cờ | Precision bắt buộc | Recall bắt buộc | Điểm cộng (P / R) |
|---|---|---|---|---|
| Bản gốc (4 checker có sẵn) | 30 | 26,7% | 30,8% (8/26) | 0% / 0% |
| Bản nộp (TODO-1…7 và tuỳ chọn) | 41 | **100%** | **100% (26/26)** | 100% / 100% (5/5) |

Lô luyện có 10 cờ trùng: nhiều clip cùng trỏ một phiếu, hoặc cùng một lỗi bị hai quy tắc hỏi. Các cờ này không bị tính là cờ nhầm.
Bản nộp không cờ nhầm ca bẫy nào: synthetic không phiếu, "GPS tắt", người đeo kính, khẩu trang Outside, bế trẻ,
trẻ trong ghế trẻ em, khoanh tay và ghế trẻ em trống.

## 2. Người xem gì

- **Đã kiểm 58/60 cờ.**
  - OMS: mở ảnh cả 14 cờ, gồm toàn bộ 10 cờ mức cao.
  - DMS: mở frame hoặc biểu đồ EAR/MAR cho 15/17 cờ.
  - Hồ sơ: đối chiếu đủ 29 cờ với bảng và cột tương ứng.
  - Cách chọn: xem hết cờ OMS mức cao, hết cờ hồ sơ vì kiểm nhanh bằng bảng, và mỗi quy tắc DMS ít nhất một cờ.
    Với cờ theo đoạn, mở một frame nằm giữa đoạn.
- **Kết quả.** Cả 58 cờ đã kiểm đều là lỗi thật, không có cờ nào là trường hợp hợp lệ. Precision ước lượng khoảng **100%**.
  - Có 2 cặp cờ cùng trỏ một lỗi: cab_1001 (I-013) và cab_1004 (I-016). Vì vậy số lỗi riêng biệt ít hơn số cờ.
  - Có một ca "cờ đúng nhưng sửa khác chỗ": cab_1003 154-171, issue I-015. EAR mắt trái thấp do lóa kính, nên cần sửa điểm Bài 3, không sửa nhãn `eye`.
- **Mẫu kiểm tay ngoài cờ:**
  - 4 ảnh OMS không bị cờ: 6, 20, 30, 40.
  - 2 tình huống hồ sơ không bị cờ: cab_2019 "GPS tắt khi thu", 54 dòng synthetic không có consent_id.
  - Thêm cab_1005: 210 frame `talk` có MAR ≤ 0,29, không phải ngáp.
  - Không thấy lỗi ở phần mẫu này, nên ước lượng lỗi lọt thấp. Tuy vậy, mẫu nhỏ: 4 trên 26 ảnh OMS không bị cờ.

## 3. Rủi ro đã biết (nói thật phần còn lọt)

- **Loại lỗi script không thấy được:**
  - Box lỏng hoặc lệch: script không so box với pixel.
  - Person bị thiếu hẳn khi không có ghế trẻ em đi kèm.
  - Item gán sai lớp hoặc sai ghế.
  - Mặt nạ dây lệch khỏi dây thật nhưng không phủ cổ tay.
  - Điểm Bài 3 lệch ít, dưới 10% bề rộng mặt.
  - Nhãn `head`/`gaze` sai nhưng không tạo đoạn sự kiện, ví dụ liếc gương bị ghi `road`.
  - Phiếu giả mạo nhưng đủ ô tick.
- **Quy tắc có thể báo nhầm:**
  - `thieu_skeleton` sẽ cờ cả khi mặt quay hẳn và mất một bên lông mày. Mức đặt là `tb`, cần mở video.
  - `seat_theo_hong` không áp cho trẻ trong ghế trẻ em hoặc người đã bị cờ trùng ghế, nên có thể bỏ lọt.
  - `ghe_tre_khong_tre` dùng độ lệch sáng lòng ghế (> 28) để phân biệt ghế trống với ghế có trẻ. Ngưỡng này chỉ hiệu chỉnh trên ảnh mô phỏng
    và cần đo lại với camera thật.
  - Ngưỡng MAR 0,5 và ngưỡng EAR 45% chỉ đo trên 12 clip của hai lô.
- **Chưa mở:** 2 cờ tuỳ chọn Bài 3 là `nhay_diem` cab_1001 f180 và `diem_ngoai_hop` cab_1007 f90.
- **Ma trận phủ:** chỉ đếm theo số dòng. Script chưa kiểm clip thật nhưng phiếu không hợp lệ. Nếu loại các clip của P021, P026, P045,
  một số ô sẽ thiếu thêm và cần đếm lại sau khi xử lý issue đồng ý.

## 4. Quyết định lô: Release / Hold / Rework

- **Quyết định: HOLD.** Lô bị giữ lại, chưa gửi khách. Phần nhãn sẽ trả về Rework sau khi xử lý xong hồ sơ.
- **Lý do (dẫn mã issue):**
  1. **Đồng ý, đây là điểm chặn pháp lý.**
     - P021 đã rút đồng ý nhưng còn 5 clip (I-027).
     - Phiếu C045 do nhân viên tick (I-028).
     - Phiếu C026 thiếu tick `rut_lai` (I-029).
     - cab_2094 dùng phiếu của người khác (I-030).
     - 2 clip thật không có phiếu (I-026).
  2. **Lộ danh tính:** tên thật trong tên file (I-023, I-024), toạ độ trong ghi chú (I-025, kèm cab_2078) và biển số (cab_2276).
  3. **Chia tập sai:** 3 ảnh synthetic nằm trong test (I-031) và P002 có clip ở cả train lẫn test (I-032). Nếu gửi lô như hiện tại,
     số đo trên tập test sẽ sai.
  4. **Nhãn cần Rework:**
     - OMS có 10/40 ảnh lỗi mức cao (I-001…I-010).
     - DMS có 7/8 clip có lỗi sự kiện hoặc Bài 3 (I-011…I-022).
  5. **Ma trận phủ:** thiếu 3 ô khẩu trang (I-033). Đây không phải lỗi của lô, nhưng cần ghi vào kế hoạch thu tiếp.
- **Việc phải xong trước khi gửi khách:**
  1. Xoá clip và nhãn của P021, ghi log và báo team model.
  2. Tạm giữ clip của P045, P026, P035, P039 đến khi có phiếu hợp lệ. Sửa consent_id của cab_2094.
  3. Đổi tên 2 file chứa tên thật. Xoá toạ độ và biển số trong `ghi_chu`.
  4. Chuyển synthetic về train. Đưa toàn bộ clip của P002 về một tập.
  5. Annotator sửa các issue OMS, DMS và Bài 3 theo cột `viec_can_lam`. QA chạy lại script, cần 0 cờ mức cao, rồi xem lại mẫu.
  6. Đếm lại ma trận phủ sau khi loại clip, rồi lên kế hoạch thu ô `khau_trang` × `nang_gat` / `dem_ir` / `ham`.
