"""
make_verification_table.py — Gộp VirusTotal + Capa thành BẢNG KIỂM CHỨNG mỗi mẫu.
Chạy trên HOST. Ghép 3 nguồn:
  * behavior_hashlist.csv   (sha256, family)                       -> nhãn HỌ
  * behavior_family_map.csv (family -> vai trò)                    -> family_roles
  * vt_behavior.csv         (sha256 -> verdict, detection_ratio)   -> VT xác nhận malware (nếu có)
  * capa_results.csv        (sha256 -> namespaces, attack_ids)     -> Capa xác thực vai trò (nếu có)

Xuất: data/interim/verification_table.csv + tóm tắt tỉ lệ khớp theo vai trò.

Trạng thái mỗi mẫu (khop / nghi_ngo / capa_trong):
  * khop       : Capa thấy ÍT NHẤT một vai trò trùng nhãn họ.
  * nghi_ngo   : Capa có năng lực nhưng KHÔNG khớp vai trò họ nào.
  * capa_trong : Capa không ra năng lực (n_caps=0) -> thường do PACKED, KHÔNG kết luận sai.
LƯU Ý: "Capa không thấy" != "mẫu không có hành vi đó" (packing + nhãn thiếu).
"""
from __future__ import annotations
import argparse, csv
from collections import Counter, defaultdict
from pathlib import Path

# Tín hiệu Capa -> vai trò (heuristic, chỉnh được). Khớp nếu: namespace CHỨA chuỗi ns,
# HOẶC attack_id BẮT ĐẦU bằng tiền tố att, HOẶC namespace chứa từ khoá kw.
# Chỉnh theo namespace THẬT capa 9.4 trả về. Cố ý chọn tín hiệu ĐẶC TRƯNG,
# tránh cái quá chung (load-code/dotnet, communication/http xuất hiện ở mọi loại).
ROLE_SIGNALS = {
    "backdoor":   {"ns": ["communication/c2", "communication/named-pipe",
                          "communication/tcp", "communication/dns",
                          "host-interaction/network/connectivity", "communication/http/server"],
                   "att": ["T1071", "T1095", "T1571", "T1219", "T1090", "T1102"],
                   "kw": ["c2", "backdoor", "reverse-shell", "bind-shell"]},
    "stealer":    {"ns": ["collection/keylog", "collection/screenshot", "collection/browser",
                          "collection/database", "collection/credit-card", "credential",
                          "host-interaction/clipboard"],
                   "att": ["T1555", "T1552", "T1056", "T1113", "T1115", "T1005", "T1114", "T1539"],
                   "kw": ["keylog", "credential", "password", "clipboard", "screenshot",
                          "browser", "wallet", "steal", "cookie"]},
    "loader":     {"ns": ["load-code/shellcode", "host-interaction/process/inject",
                          "host-interaction/bootloader"],
                   "att": ["T1055", "T1620"],
                   "kw": ["inject", "reflective", "process-hollow", "download-and-execute"]},
    "ransomware": {"ns": ["impact/inhibit-system-recovery", "impact"],
                   "att": ["T1486", "T1490", "T1489", "T1491"],
                   "kw": ["ransom", "shadow-copy", "inhibit-system-recovery", "wipe"]},
    "banking":    {"ns": ["host-interaction/hook", "host-interaction/gui/hook"],
                   "att": ["T1185", "T1056.004"],
                   "kw": ["webinject", "web-inject", "man-in-the-browser", "browser-hook"]},
    "worm":       {"ns": ["lateral-movement", "communication/smb",
                          "host-interaction/file-system/copy"],
                   "att": ["T1091", "T1021", "T1570", "T1080"],
                   "kw": ["removable", "usb", "self-replicate", "self-copy", "spread", "worm"]},
}
ROLES = list(ROLE_SIGNALS)


def load_csv(p: Path):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []


def capa_roles(namespaces: str, attack_ids: str) -> set:
    ns = namespaces.lower()
    att = [a.strip() for a in attack_ids.split("|") if a.strip()]
    out = set()
    for role, sig in ROLE_SIGNALS.items():
        if any(s in ns for s in sig["ns"]) or any(k in ns for k in sig["kw"]) \
           or any(a.startswith(tuple(sig["att"])) for a in att):
            out.add(role)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashlist", type=Path, default=Path("data/interim/behavior_hashlist.csv"))
    ap.add_argument("--fammap", type=Path, default=Path("data/external/behavior_family_map.csv"))
    ap.add_argument("--vt", type=Path, default=Path("data/interim/vt_behavior.csv"))
    ap.add_argument("--capa", type=Path, default=Path("data/interim/capa_results.csv"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/verification_table.csv"))
    args = ap.parse_args()

    # family -> vai trò
    fam2roles = {}
    for r in load_csv(args.fammap):
        fam2roles[r["bazaar_signature"].lower()] = [b.strip() for b in r["behaviors"].split("|")]
    # VT theo sha
    vt = {r["sha256"].lower(): r for r in load_csv(args.vt)}
    # Capa theo sha
    capa = {r["sha256"].lower(): r for r in load_csv(args.capa)}

    rows = load_csv(args.hashlist)
    if not rows:
        raise SystemExit(f"Không có {args.hashlist} — tạo bằng make_behavior_hashlist.py trước.")

    out_rows = []
    per_role = defaultdict(lambda: Counter())    # role -> {khop, capa_trong, nghi_ngo}
    for r in rows:
        sha = r["sha256"].lower(); fam = r["family"]
        froles = fam2roles.get(fam.lower(), [])
        v = vt.get(sha, {})
        c = capa.get(sha)
        if c is None:
            status, croles, ncaps = "capa_chua_chay", set(), ""
        else:
            croles = capa_roles(c.get("namespaces", ""), c.get("attack_ids", ""))
            ncaps = c.get("n_caps", "0")
            if str(ncaps) == "0":
                status = "capa_trong"          # thường packed
            elif set(froles) & croles:
                status = "khop"
            else:
                status = "nghi_ngo"
        # thống kê theo từng vai trò của nhãn họ
        for role in froles:
            if c is not None:
                if str(ncaps) == "0":
                    per_role[role]["capa_trong"] += 1
                elif role in croles:
                    per_role[role]["khop"] += 1
                else:
                    per_role[role]["khong_thay"] += 1
        out_rows.append({
            "sha256": sha, "family": fam, "family_roles": "|".join(froles),
            "vt_verdict": v.get("verdict", ""), "vt_detection": v.get("detection_ratio", ""),
            "capa_roles": "|".join(sorted(croles)),
            "roles_confirmed": "|".join(sorted(set(froles) & croles)),
            "roles_extra_capa": "|".join(sorted(croles - set(froles))),
            "status": status,
        })

    cols = ["sha256", "family", "family_roles", "vt_verdict", "vt_detection",
            "capa_roles", "roles_confirmed", "roles_extra_capa", "status"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out_rows)

    # Tóm tắt
    st = Counter(r["status"] for r in out_rows)
    print("=" * 64)
    print(f"BẢNG KIỂM CHỨNG: {len(out_rows)} mẫu → {args.out}")
    print(f"  khớp={st['khop']}  nghi_ngờ={st['nghi_ngo']}  capa_trống(packed)={st['capa_trong']}"
          f"  capa_chưa_chạy={st['capa_chua_chay']}")
    print("-" * 64)
    print("Tỉ lệ Capa XÁC THỰC theo vai trò (trên mẫu có nhãn họ vai trò đó, Capa đã chạy):")
    for role in ROLES:
        c = per_role[role]
        seen = c["khop"] + c["khong_thay"]        # loại capa_trống ra khi tính tỉ lệ khớp
        pct = (c["khop"] / seen * 100) if seen else 0
        print(f"  {role:11s} khớp={c['khop']:5d}  không_thấy={c['khong_thay']:5d}  "
              f"packed={c['capa_trong']:5d}  → xác thực {pct:.0f}% (khi Capa đọc được)")
    print("=" * 64)


if __name__ == "__main__":
    main()
