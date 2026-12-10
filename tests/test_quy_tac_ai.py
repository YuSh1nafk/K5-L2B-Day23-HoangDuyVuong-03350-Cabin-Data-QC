"""Thử quy tắc EAR (TODO-4, ear_vs_nhan) trên 5 ca SAI cố ý và 5 ca ĐÚNG — kèm ket-qua/prompt_ai.md.

Chạy: python -m unittest tests.test_quy_tac_ai -v
Dữ liệu là toạ độ tổng hợp (không có ảnh mặt): mỗi mắt 8 điểm, độ mở mắt điều khiển EAR.
"""
import sys
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import kiem_cabin as qc

N = 60  # số frame mỗi clip giả


def diem_mat(cx, ear, base_id):
    """8 điểm của một mắt (khoé base, base+4) có EAR ~ ear (rộng 40 px)."""
    w = 40.0
    h = ear * w  # EAR = (d1 + d2) / (2 * ngang) = 2h / (2w) = h / w
    xs = [cx - w / 2, cx - w / 4, cx, cx + w / 4, cx + w / 2, cx + w / 4, cx, cx - w / 4]
    ys = [100, 100 - h / 2, 100 - h / 2, 100 - h / 2, 100, 100 + h / 2, 100 + h / 2, 100 + h / 2]
    return [(base_id + i, xs[i], ys[i]) for i in range(8)]


def clip_gia(ten, nhan, ear_trai, ear_phai):
    """nhan, ear_trai, ear_phai: list độ dài N."""
    frames, diem = [], defaultdict(list)
    for f in range(N):
        frames.append({"clip": ten, "frame": str(f), "eye": nhan[f]})
        for pid, x, y in diem_mat(300, ear_trai[f], 14) + diem_mat(400, ear_phai[f], 22):
            diem[(ten, f)].append({"point_id": str(pid), "x": f"{x:.2f}", "y": f"{y:.2f}", "outside": "0"})
    return frames, diem


def chay(*clips):
    L = {"frames": {}, "diem": defaultdict(list)}
    for ten, nhan, et, ep in clips:
        fr, d = clip_gia(ten, nhan, et, ep)
        L["frames"][ten] = fr
        L["diem"].update(d)
    with patch.object(qc, "FLAGS", []):
        qc.todo4_dms_ear(L)
        return list(qc.FLAGS)


def doan(gia_tri_nen, a, b, gia_tri):
    v = [gia_tri_nen] * N
    for i in range(a, b + 1):
        v[i] = gia_tri
    return v


MO = ["open"] * N


class CaSai(unittest.TestCase):
    """5 ca SAI cố ý: mỗi ca phải ra đúng 1 cờ ear_vs_nhan ở đúng đoạn."""
    ca = [
        ("sai1_ca_hai_mat", MO, doan(0.30, 20, 29, 0.05), doan(0.30, 20, 29, 0.05), "20-29"),
        ("sai2_loa_mot_mat", MO, doan(0.30, 30, 37, 0.04), [0.30] * N, "30-37"),
        ("sai3_dau_clip", MO, doan(0.30, 0, 5, 0.06), doan(0.30, 0, 5, 0.06), "0-5"),
        ("sai4_cuoi_clip", MO, doan(0.30, 52, 59, 0.05), doan(0.30, 52, 59, 0.05), "52-59"),
        ("sai5_deo_kinh_nham", MO, doan(0.21, 10, 25, 0.04), doan(0.21, 10, 25, 0.04), "10-25"),
    ]

    def test_moi_ca_sai_ra_mot_co(self):
        tong = 0
        for ten, nhan, et, ep, vi_tri in self.ca:
            co = chay((ten, nhan, et, ep))
            tong += len(co)
            self.assertEqual([(c["doi_tuong"], c["vi_tri"], c["quy_tac"]) for c in co],
                             [(ten, vi_tri, "ear_vs_nhan")], ten)
        self.assertEqual(tong, 5)


class CaDung(unittest.TestCase):
    """5 ca ĐÚNG: không được ra cờ nào."""

    def test_khong_co_co(self):
        nhan_nham = ["open"] * 20 + ["closed"] * 20 + ["open"] * 20
        nhan_half = ["open"] * 20 + ["half"] * 10 + ["open"] * 30
        co = chay(
            ("dung1_chop_4_frame", MO, doan(0.30, 10, 13, 0.05), doan(0.30, 10, 13, 0.05)),
            ("dung2_nham_dung_nhan", nhan_nham, doan(0.30, 20, 39, 0.05), doan(0.30, 20, 39, 0.05)),
            ("dung3_deo_kinh_ear_thap", MO, [0.21] * N, [0.20] * N),
            ("dung4_nhan_half", nhan_half, doan(0.30, 20, 29, 0.10), doan(0.30, 20, 29, 0.10)),
            ("dung5_binh_thuong", MO, [0.30] * N, [0.31] * N),
        )
        self.assertEqual(co, [])

    def test_nguong_chung_02_se_co_nham_nguoi_deo_kinh(self):
        """Đối chứng: ngưỡng cố định 0,2 coi frame EAR 0,19–0,21 là nhắm -> cờ nhầm cả clip đeo kính."""
        ear = [0.19 if i % 2 else 0.21 for i in range(N)]
        self.assertGreater(sum(e < 0.2 for e in ear), 5)
        self.assertEqual(chay(("dung3b_deo_kinh", MO, ear, ear)), [])


if __name__ == "__main__":
    unittest.main()
