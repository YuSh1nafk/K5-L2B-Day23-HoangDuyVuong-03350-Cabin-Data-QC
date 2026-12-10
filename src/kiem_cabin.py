"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics, sys
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, SKELETON_CUA_DIEM, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco, kc)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {"lo": lo}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

HO_PHO_BIEN = ("nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do|ho|ngo|duong|ly|dinh|mai|trinh|truong")
BT_TEN = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+")                                        # Ho_Ten (starter)
BT_TEN_NC = re.compile(rf"\b(?:{HO_PHO_BIEN})[._-][a-z]+(?:[._-][a-z]+)+", re.I)        # tran.thi.binh
BT_TOA_DO = re.compile(r"-?\d{1,3}\.\d{3,}\s*,\s*-?\d{1,3}\.\d{3,}")                    # 21.0131, 105.7768
BT_BIEN_SO = re.compile(r"\b\d{2}[A-Z]{1,2}\d?-\d{3}\.?\d{2}\b")                          # 30A-512.34

def hoso_danh_tinh(L):
    """Thay hoso_danh_tinh_co_ban: tách tên / toạ độ / biển số và báo đúng cột.
    - chữ 'GPS' không kèm toạ độ (vd 'GPS tắt') KHÔNG lộ vị trí -> không cờ;
    - toạ độ không có chữ GPS vẫn lộ vị trí -> danh_tinh_gps_nang_cao;
    - tên chữ thường kiểu 'tran.thi.binh' -> danh_tinh_ten_nang_cao; biển số -> danh_tinh_bien_so."""
    for r in L["manifest"]:
        for cot in ("file", "ghi_chu"):
            v = r[cot]
            if BT_TEN.search(v):
                flag("hoso", r["file"], cot, "danh_tinh_ten", "cao", "Ô 2", f"tên thật trong {cot}: {BT_TEN.search(v)[0]}")
            elif BT_TEN_NC.search(v):
                flag("hoso", r["file"], cot, "danh_tinh_ten_nang_cao", "cao", "Ô 2",
                     f"tên thật (chữ thường) trong {cot}: {BT_TEN_NC.search(v)[0]}")
            if BT_TOA_DO.search(v):
                ma = "danh_tinh_gps" if re.search(r"gps", v, re.I) else "danh_tinh_gps_nang_cao"
                flag("hoso", r["file"], cot, ma, "cao", "Ô 2", f"toạ độ trong {cot}: {BT_TOA_DO.search(v)[0]}")
            if BT_BIEN_SO.search(v):
                flag("hoso", r["file"], cot, "danh_tinh_bien_so", "cao", "Ô 2", f"biển số trong {cot}: {BT_BIEN_SO.search(v)[0]}")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
MUC_TICK = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")

def la_that(r):
    """Dòng manifest có người thật? (synthetic không cần phiếu)."""
    return r.get("source", "").strip().lower() != "synth"

def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Kiểm phiếu đồng ý cho từng file THẬT của manifest.
    - consent_id trống                        -> thieu_phieu
    - consent_id không có trong phieu_dong_y   -> phieu_khong_ton_tai
    - phiếu thuộc person_id khác               -> phieu_sai_nguoi
    - thiếu tick / người khác tick / đã rút    -> phieu_khong_hop_le
    Synthetic (source=synth) bỏ qua: không có người thật nên không cần phiếu.
    """
    for r in L["manifest"]:
        if not la_that(r):
            continue
        f, cid, pid = r["file"], r["consent_id"].strip(), r["person_id"].strip()
        if not cid:
            ghi = f" (ghi_chu: '{r['ghi_chu']}' không thay được phiếu)" if r["ghi_chu"] else ""
            flag("hoso", f, "consent_id", "thieu_phieu", "cao", "Ô 2", f"clip thật {pid} không có consent_id{ghi}")
            continue
        p = L["phieu"].get(cid)
        if p is None:
            flag("hoso", f, "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2", f"{cid} không có trong phieu_dong_y.csv")
            continue
        if p["person_id"].strip() != pid:
            flag("hoso", f, "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"{cid} thuộc {p['person_id']} nhưng clip là {pid}")
            continue
        ly_do = []
        thieu = [m for m in MUC_TICK if p.get(m, "").strip() != "1"]
        if thieu:
            ly_do.append("thiếu tick " + ",".join(thieu))
        if p.get("nguoi_tick", "").strip() != "nguoi_tham_gia":
            ly_do.append(f"nguoi_tick={p.get('nguoi_tick')} (không tự nguyện)")
        if p.get("trang_thai", "").strip() == "da_rut":
            ly_do.append(f"đã rút ngày {p.get('ngay_rut')}")
        if ly_do:
            flag("hoso", f, "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"{cid}: " + "; ".join(ly_do))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3): synthetic trong test, rò rỉ người giữa train/test, ô ma trận thiếu."""
    nguon = {r["file"]: r for r in L["manifest"]}
    # a) chia tập
    tap_cua_nguoi = defaultdict(lambda: defaultdict(list))
    for f, split in L["chia_tap"].items():
        r = nguon.get(f)
        synth = (r is not None and not la_that(r)) or (r is None and f.startswith("syn_"))
        if synth and split == "test":
            flag("hoso", f, "split", "synth_trong_test", "cao", "Ô 3", "ảnh synthetic nằm trong tập test")
        if r is not None and not synth and split in ("train", "test"):
            tap_cua_nguoi[r["person_id"]][split].append(f)
    for pid, t in sorted(tap_cua_nguoi.items()):
        if t["train"] and t["test"]:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 f"{pid}: {len(t['train'])} clip train, {len(t['test'])} clip test (vd test: {t['test'][0]})")
    # b) ma trận phủ: đếm clip THẬT theo (phu_kien, light)
    mt = L["muc_tieu"]
    dem = Counter()
    for r in L["manifest"]:
        if not la_that(r):
            continue
        nguoi = L["nguoi"].get(r["person_id"])
        if nguoi is None:
            continue
        dem[(nguoi["phu_kien"], r["light"])] += 1
    for pk in mt["hang"]:
        for light in mt["cot"]:
            n = dem[(pk, light)]
            if n < mt["muc_tieu_moi_o"]:
                flag("hoso", "ma_tran", f"{pk}|{light}", "o_thieu", "tb", "Ô 1",
                     f"ô {pk} × {light}: {n} clip thật < mục tiêu {mt['muc_tieu_moi_o']}")

DIEU_KIEN_SU_KIEN = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}

def su_kien_hop_le(L, clip, ca_dao=False):
    """Các sự kiện dạng (ten, s, t, row). Mặc định bỏ dòng end < start (đã có cờ end_nho_hon_start);
    ca_dao=True thì đổi lại start/end để tính độ phủ (tránh cờ trùng 'thiếu sự kiện' cho cùng lỗi gõ đảo)."""
    out = []
    for e in L["events"].get(clip, []):
        s, t = int(e["start"]), int(e["end"])
        if t >= s:
            out.append((e["event"], s, t, e["row"]))
        elif ca_dao:
            out.append((e["event"], t, s, e["row"]))
    return out

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều events.csv <-> nhãn từng frame; giá trị ngoài tập; sự kiện chồng."""
    for clip, fr in L["frames"].items():
        so_frame = {int(r["frame"]): r for r in fr}
        evs = su_kien_hop_le(L, clip)
        evs_phu = su_kien_hop_le(L, clip, ca_dao=True)
        # a) sự kiện -> frame (sự kiện quá ngắn đã có cờ su_kien_qua_ngan, không cờ lặp)
        # sự kiện chồng với sự kiện cùng loại -> lỗi là dòng lặp (chong_lan), không hỏi thêm su_kien_vs_frame
        chong = {r for x in evs for y in evs if x is not y and x[0] == y[0] and x[1] <= y[2] and y[1] <= x[2] for r in (x[3],)}
        for ten, s, t, row in evs:
            if ten not in DIEU_KIEN_SU_KIEN or t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1) or row in chong:
                continue
            ds = [so_frame[i] for i in range(s, t + 1) if i in so_frame]
            if not ds:
                continue
            if ten == "eyes_closed":
                mo = [int(r["frame"]) for r in ds if r["eye"] == "open"]
                if mo:
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {row}: eyes_closed nhưng {len(mo)} frame eye=open ({mo[0]}-{mo[-1]})")
            else:
                cot, gt = DIEU_KIEN_SU_KIEN[ten]
                n = sum(r[cot] == gt for r in ds)
                if n * 2 < len(ds):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {row}: {ten} chỉ {n}/{len(ds)} frame {cot}={gt}")
        # b) frame -> sự kiện
        for ten, (cot, gt) in DIEU_KIEN_SU_KIEN.items():
            for a, b in runs([r[cot] == gt for r in fr]):
                a_f, b_f = int(fr[a]["frame"]), int(fr[b]["frame"])
                dai = b_f - a_f + 1
                if dai < SO_FRAME_TOI_THIEU[ten]:
                    continue
                phu = max((min(t, b_f) - max(s, a_f) + 1 for e, s, t, _ in evs_phu if e == ten), default=0)
                if phu * 2 < dai:
                    flag("dms", clip, f"{a_f}-{b_f}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{cot}={gt} liên tục {dai} frame nhưng không có sự kiện {ten}")
        # c) giá trị nhãn ngoài tập (kể cả để trống)
        for cot, tap in GIA_TRI.items():
            sai = [int(r["frame"]) for r in fr if r[cot] not in tap]
            for a, b in gop_frame(sai):
                vd = so_frame[a][cot]
                flag("dms", clip, f"{a}-{b}", "gia_tri_khong_hop_le", "cao", "DMS",
                     f"{cot}='{vd}' không thuộc {tap}")
        # d) hai sự kiện cùng loại chồng nhau
        theo_loai = defaultdict(list)
        for ten, s, t, row in evs:
            theo_loai[ten].append((s, t, row))
        for ten, ds in theo_loai.items():
            ds.sort()
            for i in range(len(ds)):
                for j in range(i + 1, len(ds)):
                    (s1, t1, r1), (s2, t2, r2) = ds[i], ds[j]
                    if s2 <= t1:
                        flag("dms", clip, f"{max(s1, s2)}-{min(t1, t2)}", "chong_lan", "cao", "DMS",
                             f"dòng {r1} ({s1}-{t1}) và dòng {r2} ({s2}-{t2}) cùng {ten} chồng nhau")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye, ngưỡng = 45% trung vị EAR lúc mở CỦA TỪNG CLIP.
    Mỗi mắt xét riêng (lóa kính có thể chỉ làm hỏng một mắt); frame bị cờ nếu ít nhất một mắt dưới ngưỡng,
    rồi gộp thành đoạn >= 5 frame để mỗi đoạn chỉ là một câu hỏi."""
    for clip, fr in L["frames"].items():
        ear = {}
        for r in fr:
            f = int(r["frame"])
            d = diem_dung_duoc(L, clip, f)
            ear[f] = {m: ear_mat(d, m) for m in EAR_DIEM}
        nguong = {}
        for mat in EAR_DIEM:
            mo = [ear[int(r["frame"])][mat] for r in fr if r["eye"] == "open" and ear[int(r["frame"])][mat] is not None]
            if len(mo) >= 10:
                nguong[mat] = 0.45 * statistics.median(mo)
        if not nguong:
            continue
        def thap(r):
            e = ear[int(r["frame"])]
            return [m for m in nguong if e[m] is not None and e[m] < nguong[m]]
        day = [r["eye"] == "open" and bool(thap(r)) for r in fr]
        for a, b in runs(day):
            if b - a + 1 < 5:
                continue
            a_f, b_f = int(fr[a]["frame"]), int(fr[b]["frame"])
            ct = []
            for m in nguong:
                v = [ear[int(fr[i]["frame"])][m] for i in range(a, b + 1) if ear[int(fr[i]["frame"])][m] is not None]
                if v:
                    ct.append(f"{m} EAR TB {statistics.mean(v):.3f} (ngưỡng {nguong[m]:.3f} = 45% mức mở)")
            flag("dms", clip, f"{a_f}-{b_f}", "ear_vs_nhan", "cao", "DMS × Bài 3",
                 "eye=open nhưng EAR thấp: " + "; ".join(ct) + " — nhãn sai hay điểm Bài 3 sai (lóa kính)?")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50): trùng ID, thiếu skeleton, Occluded+Outside, đảo trái/phải theo ảnh."""
    loi = defaultdict(list)          # (clip, quy_tac, chi_tiet_khoa) -> [frame]
    for (clip, f), ds in L["diem"].items():
        theo_group = defaultdict(list)
        for p in ds:
            theo_group[p["group"]].append(p)
        for g, ps in theo_group.items():
            dem = Counter(int(p["point_id"]) for p in ps)
            for pid, n in dem.items():
                if n > 1:
                    loi[(clip, "trung_point_id", f"group {g}: point_id {pid} lặp")].append(f)
            co_skel = {SKELETON_CUA_DIEM.get(int(p["point_id"])) for p in ps}
            for sk in SKELETON:
                if sk not in co_skel:
                    loi[(clip, "thieu_skeleton", f"group {g}: thiếu hẳn skeleton {sk}")].append(f)
            for p in ps:
                if p["occluded"] == "1" and p["outside"] == "1":
                    loi[(clip, "occ_va_out", f"group {g}: điểm {p['point_id']} vừa occluded vừa outside")].append(f)
            # trái/phải theo ảnh
            xs = defaultdict(list)
            for p in ps:
                if p["x"] != "" and p["outside"] == "0":
                    xs[SKELETON_CUA_DIEM.get(int(p["point_id"]))].append(float(p["x"]))
            for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
                if xs[trai] and xs[phai] and statistics.mean(xs[trai]) >= statistics.mean(xs[phai]):
                    loi[(clip, "dao_trai_phai", f"group {g}: x({trai}) >= x({phai}) — trái/phải phải theo ảnh")].append(f)
    gop = defaultdict(list)          # gộp các chi tiết khác nhau của cùng (clip, quy_tac) theo đoạn frame
    for (clip, qt, ct), fs in loi.items():
        for a, b in gop_frame(fs):
            gop[(clip, qt, a, b)].append(ct)
    # các đoạn chồng nhau cùng clip/quy tắc -> gộp tiếp để không báo trùng
    theo = defaultdict(list)
    for (clip, qt, a, b), cts in gop.items():
        theo[(clip, qt)].append([a, b, cts])
    for (clip, qt), ds in sorted(theo.items()):
        ds.sort()
        hop = []
        for a, b, cts in ds:
            if hop and a <= hop[-1][1] + 1:
                hop[-1][1] = max(hop[-1][1], b); hop[-1][2] = hop[-1][2] + cts
            else:
                hop.append([a, b, list(cts)])
        for a, b, cts in hop:
            ct = "; ".join(sorted(set(cts)))
            flag("dms", clip, f"{a}-{b}", qt, "cao" if qt != "thieu_skeleton" else "tb", "Bài 3", ct)

def _poly_cua(a):
    return [[(poly[i], poly[i + 1]) for i in range(0, len(poly) - 1, 2)] for poly in a.get("segmentation") or []]

def trong_polygon(x, y, poly):
    """Ray casting: điểm (x, y) có nằm trong polygon không."""
    vao = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xc:
                vao = not vao
    return vao

def _mat_na(a, size):
    from PIL import Image, ImageDraw
    import numpy as np
    im = Image.new("1", size, 0)
    dr = ImageDraw.Draw(im)
    for poly in _poly_cua(a):
        if len(poly) >= 3:
            dr.polygon(poly, fill=1)
    return np.array(im, dtype=bool)

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn): thiếu mặt nạ dây chéo, mặt nạ phủ tay, mặt nạ trùng."""
    ten = L["ten_lop"]
    kich_thuoc = {im["id"]: (im["width"], im["height"]) for im in L["coco"]["images"]}
    for img, anns in L["anh"].items():
        nguoi = [a for a in anns if ten[a["category_id"]] == "person"]
        day = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        cheo = defaultdict(list)
        for d in day:
            if d.get("attributes", {}).get("part") == "diagonal":
                cheo[d.get("attributes", {}).get("seat")].append(d)
        for p in nguoi:
            at = p.get("attributes", {})
            if at.get("belt") != "fastened" or cheo.get(at.get("seat")):
                continue
            x, y, w, h = p["bbox"]
            lech = [d for ds in cheo.values() for d in ds
                    if x <= d["bbox"][0] + d["bbox"][2] / 2 <= x + w and y <= d["bbox"][1] + d["bbox"][3] / 2 <= y + h]
            if lech:
                continue            # có dây chéo trong box nhưng khác seat -> nghi sai seat (xem seat_theo_hong)
            pose = L["pose"].get(p["id"], {})
            if not (_visible(pose.get(6)) or _visible(pose.get(7))):
                continue            # vai bị che: belt=fastened thiếu căn cứ -> belt_khong_can_cu (tuỳ chọn)
            flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                 f"{at.get('seat')} belt=fastened, vai Visible nhưng không có mặt nạ part=diagonal")
        # cổ tay Visible nằm trong mặt nạ dây chéo
        for p in nguoi:
            seat = p.get("attributes", {}).get("seat")
            pose = L["pose"].get(p["id"], {})
            for d in cheo.get(seat, []):
                for k in (10, 11):
                    r = pose.get(k)
                    if not r or r["x"] == "" or r["occluded"] == "1" or r["outside"] == "1":
                        continue
                    x, y = float(r["x"]), float(r["y"])
                    if any(trong_polygon(x, y, poly) for poly in _poly_cua(d)):
                        flag("oms", img, f"ann={d['id']};{p['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                             f"cổ tay {k} Visible ({x:.0f},{y:.0f}) nằm trong mặt nạ dây chéo {seat}")
                        break
        # mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn
        if len(day) > 1:
            size = kich_thuoc.get(img, (1280, 800))
            mn = {d["id"]: _mat_na(d, size) for d in day}
            for i in range(len(day)):
                for j in range(i + 1, len(day)):
                    a, b = mn[day[i]["id"]], mn[day[j]["id"]]
                    nho = min(a.sum(), b.sum())
                    if nho == 0:
                        continue
                    giao = (a & b).sum()
                    if giao > 0.3 * nho:
                        flag("oms", img, f"ann={day[i]['id']};{day[j]['id']}", "mat_na_trung", "cao", "Bài 2",
                             f"hai mặt nạ trùng {giao / nho:.0%} diện tích mặt nạ nhỏ hơn")

def _visible(r):
    return r is not None and r["x"] != "" and r["occluded"] == "0" and r["outside"] == "0"

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        for p in anns:
            if ten[p["category_id"]] != "person":
                continue
            pose = L["pose"].get(p["id"])
            seat = p.get("attributes", {}).get("seat")
            if not pose:
                flag("oms", img, f"ann={p['id']}", "thieu_pose", "cao", "Bài 4", f"person {seat} không có skeleton pose")
                continue
            hai = [k for k, r in sorted(pose.items()) if r["occluded"] == "1" and r["outside"] == "1"]
            if hai:
                flag("oms", img, f"ann={p['id']}", "pose_occ_out", "cao", "Bài 4",
                     f"điểm {hai} vừa occluded vừa outside")
            vis = [k for k, r in pose.items() if _visible(r)]
            scope = next((r["scope"] for r in pose.values() if r.get("scope")), "")
            if len(vis) < NGUONG_POSE_VISIBLE and scope != "UNCERTAIN_SCOPE" and any(k in vis for k in MOC_DAU):
                flag("oms", img, f"ann={p['id']}", "pose_thieu_scope", "cao", "Bài 4",
                     f"{seat}: chỉ {len(vis)}/17 điểm Visible mà scope='{scope}' (phải UNCERTAIN_SCOPE)")
            dao = []
            for r_id, l_id in ((6, 7), (12, 13)):
                r, l = pose.get(r_id), pose.get(l_id)
                if r and l and r["x"] != "" and l["x"] != "" and float(l["x"]) >= float(r["x"]):
                    dao.append(f"x({l_id})={float(l['x']):.0f} >= x({r_id})={float(r['x']):.0f}")
            if dao:
                flag("oms", img, f"ann={p['id']}", "pose_dao_lr", "cao", "Bài 4",
                     f"{seat}: L phải ở bên trái ảnh — " + "; ".join(dao))

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Đã gộp vào hoso_danh_tinh(): tên chữ thường, toạ độ không có chữ GPS, biển số; bỏ qua 'GPS tắt'."""
    pass

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR cao >= 10 frame mà mouth không phải yawn/occluded -> mar_vs_nhan.
    Số sự kiện theo kich_ban.csv khác số sự kiện đã gán -> lech_kich_ban (cấp clip, vi_tri trống)."""
    NGUONG_MAR = 0.5           # ngáp thật: MAR ~0,6–1,1; nói chuyện ~0,03–0,3 (đo trên lô luyện + lô chấm)
    for clip, fr in L["frames"].items():
        m = [mar(diem_dung_duoc(L, clip, int(r["frame"]))) for r in fr]
        day = [v is not None and v > NGUONG_MAR and r["mouth"] not in ("yawn", "occluded") for v, r in zip(m, fr)]
        for a, b in runs(day):
            if b - a + 1 >= 10:
                nhan = Counter(fr[i]["mouth"] for i in range(a, b + 1)).most_common(1)[0][0]
                tb = statistics.mean(m[i] for i in range(a, b + 1))
                flag("dms", clip, f"{fr[a]['frame']}-{fr[b]['frame']}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     f"MAR TB {tb:.2f} > {NGUONG_MAR} trong {b - a + 1} frame nhưng mouth={nhan} — ngáp bị bỏ sót?")
    kb = {r["file"].rsplit(".", 1)[0]: r["scenario"] for r in L["manifest"]}
    for clip in L["frames"]:
        sc = kb.get(clip)
        if not sc or sc not in L["kich_ban"]:
            continue
        ky_vong = Counter()
        for muc in L["kich_ban"][sc]["su_kien_ky_vong"].split(";"):
            if "=" in muc:
                k, n = muc.split("="); ky_vong[k.strip()] = int(n)
        # chỉ đếm sự kiện hợp lệ (start <= end, đủ độ dài); lỗi bảng sự kiện đã có cờ riêng
        da_gan = Counter(t for t, a, b, _ in su_kien_hop_le(L, clip) if b - a + 1 >= SO_FRAME_TOI_THIEU.get(t, 1))
        fr = L["frames"][clip]
        theo_frame = Counter({t: sum(1 for a, b in runs([r[c] == g for r in fr]) if b - a + 1 >= SO_FRAME_TOI_THIEU[t])
                              for t, (c, g) in DIEU_KIEN_SU_KIEN.items()})
        # lệch khi CẢ bảng sự kiện lẫn nhãn frame đều khác kịch bản (không phải chỉ lỗi bảng sự kiện)
        lech = [f"{k}: kỳ vọng {ky_vong[k]}, đã gán {da_gan[k]}, theo frame {theo_frame[k]}"
                for k in sorted(set(ky_vong) | set(da_gan)) if ky_vong[k] != da_gan[k] and ky_vong[k] != theo_frame[k]]
        if lech:
            flag("dms", clip, "", "lech_kich_ban", "tb", "DMS", f"{sc}: " + "; ".join(lech))

def _trong_vung(x, y, v):
    return v[0] <= x <= v[2] and v[1] <= y <= v[3]

def _tam(b):
    return b[0] + b[2] / 2, b[1] + b[3] / 2

def _do_lech_ghe_tre(L, img, g, ten_anh):
    """Độ lệch chuẩn độ sáng nửa trên, giữa box ghế trẻ em. Ghế trống ~15–22; có trẻ (đầu sáng) ~30+."""
    try:
        from PIL import Image
        import numpy as np
        duong = os.path.join(L["lo"], "oms", "anh", ten_anh[img])
        im = np.array(Image.open(duong).convert("L"), dtype=float)
    except Exception:
        return None
    x, y, w, h = (int(v) for v in g["bbox"])
    c = im[y:y + h // 2, x + w // 4:x + 3 * w // 4]
    return round(float(c.std()), 1) if c.size else None

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông; belt=fastened thiếu căn cứ; ghế trẻ em lệch seat / không có trẻ."""
    ten = L["ten_lop"]
    # người đã nằm trong cờ trung_ghe: lỗi seat đã được hỏi, không cờ lặp bằng seat_theo_hong
    da_trung = {int(i) for f in FLAGS if f["quy_tac"] == "trung_ghe" for i in f["vi_tri"][4:].split(";")}
    kich_thuoc = {im["id"]: im["file_name"] for im in L["coco"]["images"]}
    for img, anns in L["anh"].items():
        nguoi = [a for a in anns if ten[a["category_id"]] == "person"]
        ghe_tre = [a for a in anns if ten[a["category_id"]] == "child_seat"]
        cheo = {a.get("attributes", {}).get("seat") for a in anns
                if ten[a["category_id"]] == "seatbelt" and a.get("attributes", {}).get("part") == "diagonal"}
        for p in nguoi:
            at = p.get("attributes", {}); pose = L["pose"].get(p["id"], {})
            # seat theo hông: trung điểm 12–13
            h = [pose.get(k) for k in (12, 13)]
            if all(r is not None and r["x"] != "" and r["outside"] == "0" for r in h):
                x = (float(h[0]["x"]) + float(h[1]["x"])) / 2; y = (float(h[0]["y"]) + float(h[1]["y"])) / 2
                vung = [s for s, v in L["vung_ghe"].items() if _trong_vung(x, y, v)]
                trong_ghe_tre = at.get("age") == "child" and any(
                    g["bbox"][0] <= _tam(p["bbox"])[0] <= g["bbox"][0] + g["bbox"][2]
                    and g["bbox"][1] <= _tam(p["bbox"])[1] <= g["bbox"][1] + g["bbox"][3] for g in ghe_tre)
                # trẻ trong ghế trẻ em: seat theo ghế trẻ em (ghe_tre_lech), không theo hông
                if len(vung) == 1 and at.get("seat") and vung[0] != at.get("seat")                         and p["id"] not in da_trung and not trong_ghe_tre:
                    flag("oms", img, f"ann={p['id']}", "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                         f"seat={at.get('seat')} nhưng trung điểm hông ({x:.0f},{y:.0f}) nằm trong vùng {vung[0]}")
            # belt=fastened mà vai bị che và không có mặt nạ dây chéo
            if at.get("belt") == "fastened" and at.get("seat") not in cheo \
                    and not (_visible(pose.get(6)) or _visible(pose.get(7))):
                x0, y0, w, hh = p["bbox"]
                if not any(x0 <= _tam(d["bbox"])[0] <= x0 + w and y0 <= _tam(d["bbox"])[1] <= y0 + hh
                           for d in anns if ten[d["category_id"]] == "seatbelt"):
                    flag("oms", img, f"ann={p['id']}", "belt_khong_can_cu", "tb", "Bài 1",
                         f"{at.get('seat')} belt=fastened nhưng hai vai không Visible và không có mặt nạ dây — nên là unknown?")
        for g in ghe_tre:
            gs = g.get("attributes", {}).get("seat"); x0, y0, w, h = g["bbox"]
            tre = [p for p in nguoi if p.get("attributes", {}).get("age") == "child"]
            trong = [p for p in tre if x0 <= _tam(p["bbox"])[0] <= x0 + w and y0 <= _tam(p["bbox"])[1] <= y0 + h]
            for p in trong:
                if p.get("attributes", {}).get("seat") != gs:
                    flag("oms", img, f"ann={p['id']};{g['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"trẻ seat={p['attributes'].get('seat')} nằm trong ghế trẻ em seat={gs}")
            if not trong and not any(p.get("attributes", {}).get("seat") == gs for p in tre):
                do_lech = _do_lech_ghe_tre(L, img, g, kich_thuoc)
                if do_lech is None or do_lech > 28:   # lòng ghế có vật (đầu trẻ sáng) -> nghi thiếu nhãn trẻ
                    flag("oms", img, f"ann={g['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                         f"ghế trẻ em {gs} không có person child, lòng ghế có vật (độ lệch sáng {do_lech}) — thiếu nhãn trẻ? Mở ảnh")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt trong 1 frame rồi quay lại;
    thứ tự dọc mắt < mũi < miệng (mức thấp, bỏ qua frame head=up vì ngửa đầu là hợp lệ)."""
    for clip, fr in L["frames"].items():
        ngoai, nhay, doc = defaultdict(set), [], []
        tam = []
        for r in fr:
            f = int(r["frame"])
            x1, y1, x2, y2 = (float(r[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            w = x2 - x1; bien = 0.02 * w
            d = diem_dung_duoc(L, clip, f)
            for pid, (x, y) in d.items():
                if not (x1 - bien <= x <= x2 + bien and y1 - bien <= y <= y2 + bien):
                    ngoai[pid].add(f)
            sk = {}
            for ten_sk, ps in SKELETON.items():
                q = [d[p] for p in ps if p in d]
                if q:
                    sk[ten_sk] = (statistics.mean(a for a, _ in q), statistics.mean(b for _, b in q),
                                  {p: d[p] for p in ps if p in d})
            tam.append((f, w, sk))
            if r["head"] != "up" and all(k in sk for k in ("mattrai", "matphai", "songmui", "moingoai")):
                y_mat = (sk["mattrai"][1] + sk["matphai"][1]) / 2
                if not (y_mat < sk["songmui"][1] < sk["moingoai"][1]):
                    doc.append(f)
        for i in range(1, len(tam) - 1):
            (f0, _, a), (f1, w, b), (f2, _, c) = tam[i - 1], tam[i], tam[i + 1]
            for ten_sk in b:
                if ten_sk in a and ten_sk in c:
                    vao, ra, ve = kc(a[ten_sk][:2], b[ten_sk][:2]), kc(b[ten_sk][:2], c[ten_sk][:2]), kc(a[ten_sk][:2], c[ten_sk][:2])
                    # cả skeleton phải dịch (đa số điểm), không phải một điểm lạc (điểm lạc -> diem_ngoai_hop)
                    chung = set(a[ten_sk][2]) & set(b[ten_sk][2])
                    da_so = sum(kc(a[ten_sk][2][q], b[ten_sk][2][q]) > 0.1 * w for q in chung) * 2 > len(chung)
                    if vao > 0.1 * w and ra > 0.1 * w and ve < 0.05 * w and da_so:
                        nhay.append((f1, ten_sk, vao / w))
        for pid, fs in sorted(ngoai.items()):
            for a, b in gop_frame(fs):
                flag("dms", clip, f"{a}-{b}", "diem_ngoai_hop", "tb", "Bài 3", f"điểm {pid} nằm ngoài hộp mặt")
        for f, ten_sk, tl in nhay:
            flag("dms", clip, f"{f}-{f}", "nhay_diem", "tb", "Bài 3", f"{ten_sk} nhảy {tl:.0%} bề rộng mặt rồi quay lại")
        for a, b in gop_frame(doc):
            flag("dms", clip, f"{a}-{b}", "thu_tu_doc", "thap", "Bài 3", "thứ tự dọc mắt < mũi < miệng bị đảo (head khác up)")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    try:                                   # console Windows (cp1258) không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    L = nap_lo(a.lo)
    for fn in (hoso_danh_tinh, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
