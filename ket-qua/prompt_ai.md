# Quy tắc nhờ AI viết — EAR đối chiếu nhãn mắt (TODO-4, `ear_vs_nhan`)

Người thực hiện: Hoàng Duy Vương (03350). Quy tắc nằm ở `todo4_dms_ear()` trong `src/kiem_cabin.py`.
Bộ thử nằm ở `tests/test_quy_tac_ai.py`.

## 1. Prompt (đủ 4 phần)

> **Dữ liệu vào.** `dms/frames.csv` có các cột `clip, frame, face_x1..y2, eye, mouth, head, gaze, can_review`, 30 fps, mỗi clip 360 frame.
> `dms/face_points.csv` có các cột `clip, frame, group, skeleton, point_id, x, y, occluded, outside` (Facial Landmark 50, toạ độ pixel,
> trái/phải tính theo ảnh). Trong code đã có sẵn `L["frames"][clip]`, đây là list dòng đã sắp theo frame, và `diem_dung_duoc(L, clip, frame)`,
> hàm này trả `{point_id: (x, y)}` cho các điểm có toạ độ và không Outside. Có sẵn `ear_mat(diem, "mattrai"|"matphai")` và `runs(list_bool)`.
>
> **Quy tắc (theo guideline Day 21 · Bài 3, không đoán thêm).** Mắt trái theo ảnh `mattrai` dùng điểm 14–21, có khoé 14 và 18, cặp đứng 15–21 và 17–19.
> Mắt phải theo ảnh `matphai` dùng điểm 22–29, có khoé 22 và 26, cặp đứng 23–29 và 25–27. Mức mắt mở của **từng clip** là trung vị EAR
> ở các frame `eye=open` của chính clip đó. Xét riêng từng mắt. Một frame là đáng ngờ khi `eye=open` và EAR của ít nhất một mắt
> nhỏ hơn 45% mức mở của mắt đó. Chỉ cờ đoạn liên tục từ 5 frame trở lên. Không dùng ngưỡng chung 0,2, vì người đeo kính có EAR khi mở khoảng 0,21.
>
> **Kết quả ra.** Mỗi đoạn tạo một dòng `flag("dms", clip, "a-b", "ear_vs_nhan", "cao", "DMS × Bài 3", chi_tiet)`.
> `a-b` là frame đầu và cuối, tính cả hai đầu. `chi_tiet` ghi EAR trung bình và ngưỡng của từng mắt, để người kiểm biết
> cần sửa nhãn hay sửa điểm.
>
> **Ràng buộc.** Chỉ dùng thư viện chuẩn (`statistics`) và hàm có sẵn trong `cabin_chuan`. Không đọc ảnh hoặc video.
> Bỏ qua mắt có dưới 10 frame mở hợp lệ. Hàm ngắn, có docstring.

Chỉ đưa tên cột và toạ độ tổng hợp. Không đưa ảnh mặt, video hoặc dữ liệu ngoài bộ lab.

## 2. Bộ thử: 5 ca sai cố ý và 5 ca đúng

Dữ liệu thử là toạ độ tổng hợp. Mỗi clip có 60 frame, mỗi mắt có 8 điểm, độ mở được chọn để ra đúng EAR cần thử.

| # | Ca SAI cố ý (phải ra 1 cờ) | Đoạn kỳ vọng | Kết quả |
|---|---|---|---|
| 1 | Cả hai mắt EAR 0,05 trong khi nhãn `open` | 20-29 | 1 cờ `20-29` ✔ |
| 2 | Chỉ mắt trái EAR 0,04 (lóa kính), mắt phải bình thường | 30-37 | 1 cờ `30-37` ✔ |
| 3 | Đoạn thấp ở đầu clip | 0-5 | 1 cờ `0-5` ✔ |
| 4 | Đoạn thấp ở cuối clip | 52-59 | 1 cờ `52-59` ✔ |
| 5 | Người đeo kính (mở 0,21) nhắm thật 0,04 nhưng nhãn `open` | 10-25 | 1 cờ `10-25` ✔ |

| # | Ca ĐÚNG (phải ra 0 cờ) | Kết quả |
|---|---|---|
| 1 | Chớp mắt 4 frame (dưới 5 frame) | 0 cờ ✔ |
| 2 | Nhắm 20 frame, nhãn `closed` đúng | 0 cờ ✔ |
| 3 | Người đeo kính, EAR khi mở 0,20–0,21 cả clip | 0 cờ ✔ |
| 4 | Mắt lim dim EAR 0,10, nhãn `half` | 0 cờ ✔ |
| 5 | Clip bình thường EAR 0,30 | 0 cờ ✔ |

Lệnh chạy và kết quả:

```
python -m unittest tests.test_quy_tac_ai -v
test_khong_co_co ... ok
test_nguong_chung_02_se_co_nham_nguoi_deo_kinh ... ok
test_moi_ca_sai_ra_mot_co ... ok
Ran 3 tests  OK
```

Bộ sai cho **5/5 cờ** đúng đoạn. Bộ đúng cho **0 cờ**. Ca đối chứng có EAR dao động 0,19–0,21 xác nhận ngưỡng chung 0,2 sẽ
cờ nhầm hơn 5 frame của người đeo kính, còn quy tắc theo từng clip cho 0 cờ.

## 3. Chỗ phải sửa trong code AI viết

1. **Cờ trùng vì báo riêng từng mắt.** Bản đầu tạo một cờ cho mỗi mắt. Ở cab_9004 lô luyện, cùng đoạn 142-159 ra 2 cờ, grader tính một cờ là trùng.
   Bản sửa vẫn tính ngưỡng riêng từng mắt, nhưng gộp frame của hai mắt thành một đoạn và ghi cả hai EAR trong `chi_tiet`.
2. **Thiếu điểm.** Khi điểm mắt bị Outside, `ear_mat()` trả `None`. Bản sửa bỏ frame đó khỏi trung vị và không coi `None` là EAR thấp.
3. **Mắt có quá ít frame mở.** Nếu clip gần như nhắm cả clip, trung vị không đáng tin. Bản sửa yêu cầu ít nhất 10 frame mở hợp lệ.

## 4. Kết quả trên dữ liệu thật

- Lô luyện CAB-L01 có 1 cờ `cab_9004 142-159`, khớp lỗi `nhan_mat_sai` CAB-L01-009. Clip đeo kính cab_9002 không bị cờ,
  nên đã tránh bẫy CAB-L01-005.
- Lô chấm CAB-B01 có 2 cờ:
  - `cab_1004 92-109`: cả hai mắt EAR khoảng 0,05, nên **sửa nhãn** `eye=closed` (issue I-016).
  - `cab_1003 154-171`: chỉ mắt trái EAR 0,04, mắt phải 0,22, ảnh có đốm lóa trên kính trái. Đây là **sửa điểm** Bài 3,
    giữ nguyên nhãn `open` (issue I-015). Cờ này đúng, nhưng chỗ cần sửa khác với nhãn mà cờ hỏi.
