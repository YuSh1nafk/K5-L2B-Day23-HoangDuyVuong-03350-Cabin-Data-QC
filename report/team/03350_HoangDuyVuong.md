# Báo cáo cá nhân · Day 23

- MSSV: 03350
- Họ và tên: Hoàng Duy Vương
- Tên nhóm: Hoàng Duy Vương (làm cá nhân), lớp K5 · L2B

## Phần việc và bằng chứng

| Phần | Việc đã làm | Bằng chứng |
|---|---|---|
| TODO-1 · phiếu đồng ý | Chỉ xét clip thật. Tách 4 mã: `thieu_phieu`, `phieu_khong_ton_tai`, `phieu_sai_nguoi`, `phieu_khong_hop_le` (thiếu tick, `nguoi_tick` khác người tham gia, `da_rut`). Bỏ checker thiếu phiếu cơ bản. | `todo1_hoso_phieu`. Lô luyện không còn 21 cờ nhầm synthetic. Lô chấm có I-026…I-030 |
| TODO-2 · chia tập, ma trận | Kiểm synthetic trong test, `ro_ri_nguoi` theo person_id và ma trận (phụ kiện × ánh sáng) đếm clip thật | Lô luyện 3/3 ô thiếu. Lô chấm có I-031…I-033 |
| TODO-3 · sự kiện ↔ frame | Đối chiếu hai chiều. Giá trị trống hoặc ngoài tập cho phép là `gia_tri_khong_hop_le`. Có `chong_lan`. Không cờ lặp sự kiện đã bị cờ ngắn, đảo hoặc chồng | I-011…I-014, I-017, I-018 |
| TODO-4 · EAR | Ngưỡng 45% trung vị lúc mở **theo từng clip**, xét từng mắt, gộp thành một đoạn từ 5 frame trở lên | I-015, I-016 · `ket-qua/prompt_ai.md` |
| TODO-5 · Bài 3 | Kiểm trùng ID, thiếu skeleton, Occluded và Outside cùng lúc, trái/phải theo ảnh. Gộp frame liền nhau | I-019…I-022 |
| TODO-6 · mặt nạ dây | Kiểm thiếu dây chéo, cổ tay Visible trong polygon và mặt nạ trùng trên 30% (raster bằng PIL + numpy) | I-004…I-006 |
| TODO-7 · pose | Kiểm thiếu pose, Occluded và Outside cùng lúc, dưới 6 điểm Visible mà thiếu `UNCERTAIN_SCOPE`, vai/hông đảo L/R (không xét cổ tay) | I-007…I-010 |
| Tuỳ chọn (+) | Danh tính nâng cao (tên chữ thường, toạ độ không có chữ GPS, biển số; bỏ qua "GPS tắt"), MAR/kịch bản, OMS nâng cao, vị trí Bài 3 | I-024, I-034…I-038. Điểm cộng lô luyện 5/5, không cờ nhầm |
| Kiểm thử | Lô luyện có precision và recall bắt buộc **100% / 100%** (bản gốc 26,7% / 30,8%). `tests/` có 11 test pass | `python src/cham_report.py r_luyen.csv luyen/dap_an_CAB-L01.csv` |

## Điều rút ra

**Cờ đúng nhưng sửa khác chỗ: cab_1003, frame 154-171 (I-015).** Quy tắc EAR cờ đoạn này vì nhãn `eye=open`
nhưng EAR thấp. Biểu đồ `xem_cab_1003_ear.png` cho thấy chỉ mắt trái (theo ảnh) rơi xuống 0,04, còn mắt phải giữ khoảng 0,22.
Frame 160 có một đốm lóa trắng trên mắt kính trái. Người lái không nhắm mắt. Người gán nhãn đã đặt sai điểm mattrai 14–21
vì không nhìn rõ mí mắt qua chỗ lóa. Vì vậy tôi **giữ nhãn `open`** và chỉ yêu cầu đặt lại 8 điểm mắt trái. Nếu sửa nhãn theo cờ,
nhãn đang đúng sẽ thành sai, và sẽ thêm một lần "nhắm mắt" mà người lái không có.

Ca này cũng là lý do script tính ngưỡng EAR theo từng clip và xét riêng từng mắt. cab_1003 là người đeo kính với EAR lúc mở khoảng 0,21.
Nếu dùng ngưỡng chung 0,2, cả clip sẽ bị cờ. Mắt hở mà chỉ một bên EAR thấp thường là lỗi điểm. Cả hai bên EAR thấp, như cab_1004 92-109,
mới là lỗi nhãn.

**Lỗi có thể bỏ lọt:** script không so box và mặt nạ với pixel ảnh. Box lỏng, hoặc mặt nạ dây lệch nhưng không chạm cổ tay,
sẽ không bị cờ. Tôi xử lý bằng cách mở thêm 4 ảnh OMS không bị cờ (6, 20, 30, 40). Không thấy lỗi, nhưng mẫu nhỏ, nên Ô 4 ghi
đây là rủi ro còn lại. Ở lần QC tiếp theo nên lấy mẫu khoảng 20% số ảnh không bị cờ.
