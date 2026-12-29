#!/usr/bin/env python3
"""Single-Source-of-Truth Data Compiler for Code-to-Video Academic Homepage v3.

Reads canonical raw evaluation JSONs from `code2video-residual-rlvr/results/` and
per-sample scan `track_d/full_pool_scan.json`, plus optional drop-in updates from
`overnight_20261229/new_results/` (PIVOT, ManimAgent, PrismaCoder-9B fixed, blind_audit_100).

Outputs:
  - data/master_results.json
  - data/csv/table01_main_raw.csv ... table10_paired_wtl.csv
Zero internal server paths, hostnames, tickets, or credentials are written.
"""
import csv
import json
import math
import os
import random
from pathlib import Path

SHOWCASE_DIR = Path(__file__).resolve().parent
SCRATCH_ROOT = SHOWCASE_DIR.parent
RLVR_RESULTS = Path(os.environ.get("RLVR_RESULTS_DIR", str(SCRATCH_ROOT / "code2video-residual-rlvr/results")))
TRACK_D_DIR  = Path(os.environ.get("TRACK_D_DIR", str(SCRATCH_ROOT / "code2video-rd/overnight_20261229/track_d")))
NEW_RESULTS  = Path(os.environ.get("NEW_RESULTS_DIR", str(SCRATCH_ROOT / "code2video-rd/overnight_20261229/new_results")))

DATA_DIR = SHOWCASE_DIR / "data"
CSV_DIR  = DATA_DIR / "csv"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CSV_DIR.mkdir(parents=True, exist_ok=True)

# Exact measured Round-0 SenseNova-27B tokenizer stats on N=400 (from Track B audit)
EXACT_R0_TOKENS = {
    "base_prompt": 240.9,
    "base_completion": 1037.6,
    "base_total": 1278.5,
    "ours_r2b1_prompt": 240.9,
    "ours_r2b1_completion": 977.2,
    "ours_r2b1_total": 1218.1,
    "ours_r2b2_prompt": 240.9,
    "ours_r2b2_completion": 931.5,
    "ours_r2b2_total": 1172.4,
}


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def maybe_load_new(filename: str):
    p = NEW_RESULTS / filename
    return load_json(p) if p.is_file() else None


def mcnemar_exact_p(b: int, c: int) -> float:
    """Two-sided exact binomial McNemar p-value (zero scipy dependency)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # Sum binomial probabilities P(X <= k) * 2
    s = 0.0
    for i in range(k + 1):
        s += math.comb(n, i) * (0.5 ** n)
    return min(1.0, 2.0 * s)


def bootstrap_diff_ci_pp(diffs: list[int], n_boot: int = 10000, seed: int = 42):
    """10,000-bootstrap 95% CI in percentage points for paired binary differences."""
    n = len(diffs)
    if n == 0:
        return None
    rng = random.Random(seed)
    boots = [sum(diffs[rng.randrange(n)] for _ in range(n)) / n * 100.0 for _ in range(n_boot)]
    boots.sort()
    return [round(boots[int(0.025 * n_boot)], 2), round(boots[int(0.975 * n_boot)], 2)]


def normalize_new_baseline(obj):
    """Normalize optional drop-in JSON for PIVOT / ManimAgent (supports Track B canonical schema, N=100/200 partial or N=400 full)."""
    if not obj:
        return None
    metrics = obj.get("metrics") or obj.get("modes") or {}
    raw = obj.get("raw") or metrics.get("raw")
    det = obj.get("det_full") or metrics.get("det_full")
    if not raw and not det:
        return None
    # Normalize render_rate alias cleanly
    for d in (raw, det):
        if isinstance(d, dict) and d.get("render_rate") is None and d.get("real_render_rate") is not None:
            d["render_rate"] = d["real_render_rate"]
    n = int(obj.get("n_evaluated") or obj.get("n") or (raw or det).get("n") or 0)
    is_partial = 0 < n < 400
    cost_src = obj.get("cost_ledger") or obj.get("cost") or {}
    cost = None
    tot_tok = cost_src.get("mean_total_tokens") or cost_src.get("total_tok") or cost_src.get("total_tokens_per_sample")
    if cost_src and tot_tok:
        pt = float(cost_src.get("mean_prompt_tokens") or cost_src.get("prompt_tok") or cost_src.get("prompt_tokens_per_sample") or 0.0)
        ct = float(cost_src.get("mean_completion_tokens") or cost_src.get("comp_tok") or cost_src.get("completion_tokens_per_sample") or 0.0)
        tt = float(tot_tok or (pt + ct))
        cost = {
            "llm_calls": round(float(cost_src.get("mean_llm_calls") or cost_src.get("llm_calls") or cost_src.get("llm_calls_per_sample") or 0.0), 2),
            "vlm_calls": round(float(cost_src.get("mean_vlm_calls") or cost_src.get("vlm_calls") or cost_src.get("vlm_calls_per_sample") or 0.0), 2),
            "renders": round(float(cost_src.get("mean_render_attempts") or cost_src.get("renders") or cost_src.get("manim_renders_per_sample") or 0.0), 2),
            "prompt_tok": round(pt, 1),
            "comp_tok": round(ct, 1),
            "total_tok": round(tt, 1),
            "gpu_sec": round(float(cost_src.get("est_amortized_gpu_sec_per_topic") or cost_src.get("gpu_sec") or cost_src.get("gpu_sec_per_sample") or 0.0), 1),
        }

    # Pre-convert Track B paired_significance into exact matched-cohort paired_vs_ours
    paired_vs_ours = dict(obj.get("paired_vs_ours") or obj.get("paired_comparisons") or {})
    method_slug = (obj.get("method") or "").lower()
    psig = obj.get("paired_significance") or {}
    ours_m = (obj.get("ours_matched") or {}).get("Ours_SN27B_R2B2_det") or {}
    if psig and ours_m and n > 0:
        ours_j_n = int(ours_m.get("joint_count") if ours_m.get("joint_count") is not None else round(ours_m.get("joint_rate", 0) * n))
        ours_s_n = int(round(ours_m.get("spatial_pass_rate", 0) * n))
        for mode in ("raw", "det_full"):
            pk = f"Ours_SN27B_R2B2_det_vs_{method_slug}_{mode}"
            if pk in psig and "joint" in psig[pk] and "sp" in psig[pk]:
                def unpack(entry, ours_pos_n):
                    mc = entry["mcnemar"]
                    bd = entry["boot_diff"]
                    win = int(mc["n10"])
                    loss = int(mc["n01"])
                    tie_pass = ours_pos_n - win
                    tie_fail = n - win - loss - tie_pass
                    assert tie_pass >= 0 and tie_fail >= 0, f"Invalid contingency in {pk}: {win}/{tie_pass}/{tie_fail}/{loss}"
                    return {
                        "n": n, "win": win, "tie_pass": tie_pass, "tie_fail": tie_fail, "loss": loss,
                        "delta_pp": round(float(bd["diff"]) * 100.0, 2),
                        "ci95_pp": [round(float(bd["ci95_lo"]) * 100.0, 2), round(float(bd["ci95_hi"]) * 100.0, 2)],
                        "mcnemar_p": float(mc["p_value"]),
                    }
                paired_vs_ours[mode] = {
                    "joint": unpack(psig[pk]["joint"], ours_j_n),
                    "sp": unpack(psig[pk]["sp"], ours_s_n),
                }

    live_cnt = obj.get("live_completed_count_all_shards")
    cohort_tag = f"N={n} 分层评测，余量续跑中" if is_partial else f"N={n}"
    note_extra = f"同批分层 N={n} 严格配对（全盘已完 {live_cnt}/400 题，余量续跑中）" if (is_partial and live_cnt) else (f"同批分层 N={n} 严格配对" if is_partial else "")
    return {
        "n": n,
        "is_partial": is_partial,
        "cohort_tag": cohort_tag,
        "raw": raw,
        "det_full": det,
        "cost": cost,
        "per_sample": obj.get("per_sample") or {},
        "paired_vs_ours": paired_vs_ours,
        "note": obj.get("note") or note_extra,
    }


def fmt_pct(x):
    return None if x is None else round(float(x) * 100.0, 2)


def fmt_f(x, nd=4):
    return None if x is None else round(float(x), nd)


def fmt_p(p):
    if p is None:
        return "—"
    if p < 1e-4:
        return f"{p:.1e}"
    return f"{p:.4f}"


def write_csv(filename: str, headers: list, rows: list):
    p = CSV_DIR / filename
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for r in rows:
            w.writerow([("" if v is None else v) for v in r])


def main():
    all_final = load_json(RLVR_RESULTS / "main_fresh400/fresh400_all_final_stats.json")
    all12     = load_json(RLVR_RESULTS / "main_fresh400/fresh400_all12_summary_and_ablation_stats.json")
    headline  = load_json(RLVR_RESULTS / "main_fresh400/fresh400_headline_paired_stats.json")
    dombase   = load_json(RLVR_RESULTS / "main_fresh400/fresh400_dombase_final_stats.json")
    cost_raw  = load_json(RLVR_RESULTS / "main_fresh400/fresh400_cost_ledger.json")
    blind24   = load_json(RLVR_RESULTS / "blind_audit/blind_dombase_4arm_unblinded.json")
    mmmc_json = load_json(RLVR_RESULTS / "cross_benchmarks/mmmc117_final_stats.json")
    teb_json  = load_json(RLVR_RESULTS / "cross_benchmarks/teb240_final_stats.json")
    pool_scan = load_json(TRACK_D_DIR / "full_pool_scan.json")
    f400_top  = load_json(TRACK_D_DIR / "fresh400_topics.json")

    # Optional drop-in overrides when overnight jobs complete
    new_pc9b  = maybe_load_new("prismacoder9b_fixed.json")
    new_pivot = normalize_new_baseline(maybe_load_new("pivot_fresh400.json"))
    new_ma    = normalize_new_baseline(maybe_load_new("manimagent_fresh400.json"))
    new_blind = maybe_load_new("blind_audit_100.json")

    f400_probs = pool_scan["fresh400"]["problems"]
    f400_arms  = all_final["arms"]
    s12        = all12["summaries"]

    # Index comparisons from all_final & dombase
    comp_idx = {}
    for src in (all_final.get("comparisons", []), dombase.get("comparisons", [])):
        for c in src:
            comp_idx[(c["arm_b"], c["arm_a"], c["metric"])] = c

    # Helper to compute exact joint_count & rates from per-problem scan when needed
    def scan_stats(sk):
        rows = [p["arms"][sk] for p in f400_probs.values() if p["arms"].get(sk)]
        n = len(rows)
        ren = sum(1 for r in rows if r["ren"] == 1)
        sp  = sum(1 for r in rows if r["sp"] == 1)
        jnt = sum(1 for r in rows if r["ren"] == 1 and r["sp"] == 1)
        ren_fail_sp = sum(1 for r in rows if r["ren"] == 1 and r["sp"] == 0)
        unren = n - ren
        ov = sum(1 for r in rows if r["ov"] > 0)
        oob = sum(1 for r in rows if r["oob"] > 0)
        lk = sum(1 for r in rows if r["lk"] > 0)
        mk = sum(1 for r in rows if r["markup"] > 0)
        return {
            "n": n, "ren_n": ren, "sp_n": sp, "joint_n": jnt,
            "ren_fail_sp_n": ren_fail_sp, "unren_n": unren,
            "ov_n": ov, "oob_n": oob, "lk_n": lk, "markup_n": mk,
            "ren_pct": round(ren / n * 100, 2),
            "sp_pct": round(sp / n * 100, 2),
            "joint_pct": round(jnt / n * 100, 2),
        }

    def arm_row(label, venue, rounds, arm_dict, scan_key=None, status="done", is_ours=False, note="", cohort_n=400, is_partial=False):
        if status != "done" or arm_dict is None:
            return {
                "label": label, "venue": venue, "rounds": rounds, "status": status,
                "is_ours": is_ours, "note": note, "cohort_n": cohort_n, "is_partial": is_partial,
                "exec": None, "ren": None, "sp": None, "joint": None,
                "ov": None, "oob": None, "utd": None, "upadvc": None, "sgeom": None,
                "joint_n": None, "ren_n": None, "sp_n": None,
            }
        jnt = arm_dict.get("joint_rate")
        jnt_n = arm_dict.get("joint_count")
        if jnt is None and scan_key:
            ss = scan_stats(scan_key)
            jnt = ss["joint_n"] / ss["n"]
            jnt_n = ss["joint_n"]
        cn = int(arm_dict.get("n") or cohort_n)
        return {
            "label": label, "venue": venue, "rounds": rounds, "status": "done",
            "is_ours": is_ours, "note": note, "cohort_n": cn, "is_partial": is_partial or (cn < 400),
            "exec": fmt_pct(arm_dict.get("exec_rate")),
            "ren": fmt_pct(arm_dict.get("render_rate")),
            "sp": fmt_pct(arm_dict.get("spatial_pass_rate")),
            "joint": fmt_pct(jnt),
            "ov": fmt_pct(arm_dict.get("overlap_rate")),
            "oob": fmt_pct(arm_dict.get("oob_rate")),
            "utd": fmt_f(arm_dict.get("u_td_all"), 4),
            "upadvc": fmt_f(arm_dict.get("u_padvc_all"), 4),
            "sgeom": fmt_f(arm_dict.get("mean_substantive_geom"), 2),
            "joint_n": int(jnt_n) if jnt_n is not None else None,
            "ren_n": int(arm_dict.get("n_rendered")) if arm_dict.get("n_rendered") is not None else None,
            "sp_n": int(round(arm_dict["spatial_pass_rate"] * cn)) if arm_dict.get("spatial_pass_rate") is not None else None,
        }

    def matched_pair_vs_ours(norm_obj, mode):
        """Compute exact matched-cohort paired Win/Tie/Loss & McNemar p vs Ours_R2B2_det on exact same IDs."""
        if not norm_obj:
            return None
        # 1. Check precomputed paired stats if present
        pv = norm_obj["paired_vs_ours"]
        for k in (f"Ours_27B_R2B2_det_vs_{mode}", mode, f"vs_{mode}"):
            if k in pv and "joint" in pv[k] and "sp" in pv[k]:
                return pv[k]
        # 2. Compute directly from per_sample IDs
        ps = (norm_obj["per_sample"] or {}).get(mode)
        if not isinstance(ps, dict) or not ps:
            return None
        common_ids = sorted(pid for pid in ps.keys() if pid in f400_probs)
        if not common_ids:
            return None
        n = len(common_ids)
        jw = jl = jb1 = jb0 = 0
        sw = sl = sb1 = sb0 = 0
        j_diffs, s_diffs = [], []
        for pid in common_ids:
            o = f400_probs[pid]["arms"]["ours_r2_b2_det"]
            a = ps[pid]
            oj = int(o["ren"] == 1 and o["sp"] == 1)
            os_ = int(o["sp"] == 1)
            aren = int(bool(a.get("ren", a.get("real_ren_strict", 0))))
            asp = int(bool(a.get("sp", a.get("sp_strict", 0))))
            aj = int(a["joint"]) if "joint" in a else int(aren == 1 and asp == 1)
            if oj == 1 and aj == 0: jw += 1
            elif oj == 0 and aj == 1: jl += 1
            elif oj == 1 and aj == 1: jb1 += 1
            else: jb0 += 1
            if os_ == 1 and asp == 0: sw += 1
            elif os_ == 0 and asp == 1: sl += 1
            elif os_ == 1 and asp == 1: sb1 += 1
            else: sb0 += 1
            j_diffs.append(oj - aj)
            s_diffs.append(os_ - asp)
        return {
            "joint": {
                "n": n, "win": jw, "tie_pass": jb1, "tie_fail": jb0, "loss": jl,
                "delta_pp": round((jw - jl) / n * 100.0, 2),
                "ci95_pp": bootstrap_diff_ci_pp(j_diffs),
                "mcnemar_p": mcnemar_exact_p(jw, jl),
            },
            "sp": {
                "n": n, "win": sw, "tie_pass": sb1, "tie_fail": sb0, "loss": sl,
                "delta_pp": round((sw - sl) / n * 100.0, 2),
                "ci95_pp": bootstrap_diff_ci_pp(s_diffs),
                "mcnemar_p": mcnemar_exact_p(sw, sl),
            },
        }

    # =========================================================================
    # TABLE 1: Main Raw Comparison (SenseNova-27B Backbone, PRISM-Fresh400, N=400)
    # =========================================================================
    pv_lbl_t1 = f"PIVOT ({new_pivot['cohort_tag']})" if (new_pivot and new_pivot["is_partial"]) else "PIVOT"
    ma_lbl_t1 = f"ManimAgent ({new_ma['cohort_tag']})" if (new_ma and new_ma["is_partial"]) else "ManimAgent"
    t1 = [
        arm_row("SenseNova-27B 原始基座", "行业开源底座 (2026)", "1× 单次生成", s12["27B_A_raw"], "sn27b_base_raw"),
        arm_row("TEA (TheoremExplainAgent)", "ACL 2025 Main (Oral)", "2 轮报错修补 + 试渲染", f400_arms["TEA_R2_raw"], "tea_raw"),
        arm_row("Code2Video (第 1 轮)", "ICML 2026 Main", "1 轮 6×6 网格 VLM 反馈", f400_arms["C2V_R1_raw"]),
        arm_row("Code2Video (第 2 轮)", "ICML 2026 Main", "2 轮 6×6 网格 VLM 反馈", f400_arms["C2V_R2_raw"], "c2v_raw"),
        arm_row("SGA (论文复现)", "EMNLP 2026 Findings*", "2 轮干跑几何审计修补", f400_arms["SGA_R2_raw"], "sga_raw", note="无官方开源代码，依论文方法严格复现"),
        arm_row(pv_lbl_t1, "EMNLP 2026 Main", "多镜头故事板 + 试渲染修补",
                new_pivot["raw"] if new_pivot else None, status="done" if (new_pivot and new_pivot["raw"]) else "running",
                cohort_n=new_pivot["n"] if new_pivot else 0, is_partial=bool(new_pivot and new_pivot["is_partial"]),
                note=(new_pivot["note"] or (f"分层评测 {new_pivot['cohort_tag']}，严格同批配对见表 10" if new_pivot["is_partial"] else "")) if new_pivot else "运行中（今晚补跑）"),
        arm_row(ma_lbl_t1, "EMNLP 2026 Main", "多智能体 + VLM + 冻结记忆库",
                new_ma["raw"] if new_ma else None, status="done" if (new_ma and new_ma["raw"]) else "running",
                cohort_n=new_ma["n"] if new_ma else 0, is_partial=bool(new_ma and new_ma["is_partial"]),
                note=(new_ma["note"] or (f"分层评测 {new_ma['cohort_tag']}，严格同批配对见表 10" if new_ma["is_partial"] else "")) if new_ma else "运行中（今晚补跑）"),
        arm_row("Ours · 仅加排版（零训练）", "本文（仅确定性排版）", "1× 单次生成", f400_arms["RouteA_det"], "sn27b_base_det"),
        arm_row("Ours · 无视觉奖励对照", "本文（零 VLM 对照）", "1× 单次生成", f400_arms["Ours_R2B1_det"], "ours_r2_b1_det"),
        arm_row("Ours · 一次生成", "本文完整方法（双信号 RLVR）", "1× 单次生成", f400_arms["Ours_R2B2_det"], "ours_r2_b2_det", is_ours=True),
    ]
    write_csv(
        "table01_main_raw.csv",
        ["Method", "Venue", "Inference", "Status", "Cohort_N", "RealRen_pct", "SpatialPass_pct", "Joint_pct", "Overlap_pct", "OOB_pct", "uTD", "uPADVC", "SubstantiveGeom"],
        [[r["label"], r["venue"], r["rounds"], r["status"], r["cohort_n"], r["ren"], r["sp"], r["joint"], r["ov"], r["oob"], r["utd"], r["upadvc"], r["sgeom"]] for r in t1],
    )

    # =========================================================================
    # TABLE 2: Same Layout Module Comparison (+Layout, PRISM-Fresh400, N=400)
    # =========================================================================
    def add_t2_fields(row, raw_joint, arm_key_det, matched_pair=None):
        row["raw_joint"] = raw_joint
        row["uplift_pp"] = round(row["joint"] - raw_joint, 2) if (row["joint"] is not None and raw_joint is not None) else None
        if matched_pair:
            row["p_sp_vs_ours"] = fmt_p(matched_pair["sp"]["mcnemar_p"])
            row["delta_sp_vs_ours"] = matched_pair["sp"]["delta_pp"]
            row["p_joint_vs_ours"] = fmt_p(matched_pair["joint"]["mcnemar_p"])
            row["delta_joint_vs_ours"] = matched_pair["joint"]["delta_pp"]
        elif arm_key_det and arm_key_det != "Ours_R2B2_det":
            c_sp = comp_idx.get(("Ours_R2B2_det", arm_key_det, "sp"))
            c_jn = comp_idx.get(("Ours_R2B2_det", arm_key_det, "joint"))
            if c_sp:
                row["p_sp_vs_ours"] = fmt_p(c_sp.get("mcnemar_p"))
                row["delta_sp_vs_ours"] = round(c_sp["delta"] * 100, 2)
            if c_jn:
                row["p_joint_vs_ours"] = fmt_p(c_jn.get("mcnemar_p"))
                row["delta_joint_vs_ours"] = round(c_jn["delta"] * 100, 2)
        return row

    pv_pair_det = matched_pair_vs_ours(new_pivot, "det_full")
    ma_pair_det = matched_pair_vs_ours(new_ma, "det_full")
    pv_lbl_t2 = f"PIVOT + 排版模块 ({new_pivot['cohort_tag']})" if (new_pivot and new_pivot["is_partial"]) else "PIVOT + 排版模块"
    ma_lbl_t2 = f"ManimAgent + 排版模块 ({new_ma['cohort_tag']})" if (new_ma and new_ma["is_partial"]) else "ManimAgent + 排版模块"

    base_raw_jnt = scan_stats("sn27b_base_raw")["joint_pct"]
    t2 = [
        add_t2_fields(arm_row("SenseNova-27B + 排版模块", "底座 + 确定性排版", "1×", f400_arms["RouteA_det"], "sn27b_base_det"), base_raw_jnt, "RouteA_det"),
        add_t2_fields(arm_row("TEA R2 + 排版模块", "ACL 2025 Oral + 排版", "2 轮修补", f400_arms["TEA_R2_det"], "tea_det"), fmt_pct(f400_arms["TEA_R2_raw"]["joint_rate"]), "TEA_R2_det"),
        add_t2_fields(arm_row("SGA R2 + 排版模块", "EMNLP 2026 Findings* + 排版", "2 轮修补", f400_arms["SGA_R2_det"], "sga_det"), fmt_pct(f400_arms["SGA_R2_raw"]["joint_rate"]), "SGA_R2_det"),
        add_t2_fields(arm_row("Code2Video R1 + 排版模块", "ICML 2026 Main + 排版", "1 轮 VLM", f400_arms["C2V_R1_det"]), fmt_pct(f400_arms["C2V_R1_raw"]["joint_rate"]), "C2V_R1_det"),
        add_t2_fields(arm_row("Code2Video R2 + 排版模块", "ICML 2026 Main + 排版", "2 轮 VLM", f400_arms["C2V_R2_det"], "c2v_det"), fmt_pct(f400_arms["C2V_R2_raw"]["joint_rate"]), "C2V_R2_det"),
        add_t2_fields(arm_row(pv_lbl_t2, "EMNLP 2026 Main + 排版", "多镜头修补",
                              new_pivot["det_full"] if new_pivot else None, status="done" if (new_pivot and new_pivot["det_full"]) else "running",
                              cohort_n=new_pivot["n"] if new_pivot else 0, is_partial=bool(new_pivot and new_pivot["is_partial"]),
                              note=(f"同批 {new_pivot['cohort_tag']} 严格配对" if (new_pivot and new_pivot["is_partial"]) else ("运行中（今晚补跑）" if not new_pivot else ""))),
                      fmt_pct(new_pivot["raw"]["joint_rate"]) if (new_pivot and new_pivot["raw"]) else None, None, matched_pair=pv_pair_det),
        add_t2_fields(arm_row(ma_lbl_t2, "EMNLP 2026 Main + 排版", "多智能体+VLM",
                              new_ma["det_full"] if new_ma else None, status="done" if (new_ma and new_ma["det_full"]) else "running",
                              cohort_n=new_ma["n"] if new_ma else 0, is_partial=bool(new_ma and new_ma["is_partial"]),
                              note=(f"同批 {new_ma['cohort_tag']} 严格配对" if (new_ma and new_ma["is_partial"]) else ("运行中（今晚补跑）" if not new_ma else ""))),
                      fmt_pct(new_ma["raw"]["joint_rate"]) if (new_ma and new_ma["raw"]) else None, None, matched_pair=ma_pair_det),
        add_t2_fields(arm_row("Ours · 无视觉奖励对照", "本文（零 VLM）", "1×", f400_arms["Ours_R2B1_det"], "ours_r2_b1_det"), None, "Ours_R2B1_det"),
        add_t2_fields(arm_row("Ours · 一次生成", "本文完整方法", "1×", f400_arms["Ours_R2B2_det"], "ours_r2_b2_det", is_ours=True),
                      scan_stats("ours_r2_b2_raw")["joint_pct"], "Ours_R2B2_det"),
    ]
    # Add exact headline p-values for RouteA_det vs Ours_R2B2_det
    h27 = headline["27B: Route B R2-B2 det vs Route A det"]
    t2[0]["p_sp_vs_ours"] = fmt_p(h27["SpatialPass"]["mcnemar_p"])
    t2[0]["p_joint_vs_ours"] = fmt_p(h27["Joint(Ren&SP)"]["mcnemar_p"])
    write_csv(
        "table02_same_layout.csv",
        ["Method", "Venue", "Status", "Cohort_N", "RawJoint_pct", "LayoutJoint_pct", "Uplift_pp", "RealRen_pct", "SpatialPass_pct", "Overlap_pct", "uTD", "uPADVC", "p_SP_vs_Ours", "p_Joint_vs_Ours"],
        [[r["label"], r["venue"], r["status"], r["cohort_n"], r.get("raw_joint"), r["joint"], r.get("uplift_pp"), r["ren"], r["sp"], r["ov"], r["utd"], r["upadvc"], r.get("p_sp_vs_ours", "—"), r.get("p_joint_vs_ours", "—")] for r in t2],
    )

    # =========================================================================
    # TABLE 3: Four-Stage Ablation on Both Backbones (27B & 14B, N=400)
    # =========================================================================
    def make_abl_row(backbone, stage, s_key, scan_key, is_ours=False):
        r = arm_row(stage, backbone, "1×", s12[s_key], scan_key, is_ours=is_ours)
        r["backbone"] = backbone
        return r

    # Note: 14B B0 & R2B1 joint from headline/ablation stats
    t3 = [
        make_abl_row("SenseNova-27B", "① 原始底座（无排版、无强化学习）", "27B_A_raw", "sn27b_base_raw"),
        make_abl_row("SenseNova-27B", "② 仅加确定性排版模块（零训练）", "27B_A_det", "sn27b_base_det"),
        make_abl_row("SenseNova-27B", "③ + 第一轮符号反馈强化学习 (R1)", "27B_B0_det", "ours_r1_det"),
        make_abl_row("SenseNova-27B", "④ + 第二轮无视觉奖励对照 (R2-B1)", "27B_R2B1_det", "ours_r2_b1_det"),
        make_abl_row("SenseNova-27B", "⑤ 完整方法去掉推理期排版 (R2-B2 Raw)", "27B_R2B2_raw", "ours_r2_b2_raw"),
        make_abl_row("SenseNova-27B", "⑥ Ours · 一次生成（完整双信号方法）", "27B_R2B2_det", "ours_r2_b2_det", is_ours=True),
        make_abl_row("PRISM-SFT-14B", "① 原始底座（无排版、无强化学习）", "14B_A_raw", "sft14b_base_raw"),
        make_abl_row("PRISM-SFT-14B", "② 仅加确定性排版模块（零训练）", "14B_A_det", "sft14b_base_det"),
        make_abl_row("PRISM-SFT-14B", "③ + 第一轮符号反馈强化学习 (R1)", "14B_B0_det", None),
        make_abl_row("PRISM-SFT-14B", "④ + 第二轮无视觉奖励对照 (R2-B1)", "14B_R2B1_det", None),
        make_abl_row("PRISM-SFT-14B", "⑤ 完整方法去掉推理期排版 (R2-B2 Raw)", "14B_R2B2_raw", None),
        make_abl_row("PRISM-SFT-14B", "⑥ Ours · 一次生成（完整双信号方法）", "14B_R2B2_det", "sft14b_ours_det", is_ours=True),
    ]
    # Fill exact joint_pct for 14B intermediate stages from canonical ablation_stats
    ab14 = all12["ablation_stats"]
    t3[8]["joint"] = fmt_pct(ab14["14B: R2-B2(Dual) det vs R1-B0(Sym) det"]["Joint(Ren&SP)"]["A"])
    t3[9]["joint"] = fmt_pct(ab14["14B: R2-B1(0-VLM) det vs Route A det"]["Joint(Ren&SP)"]["B"])
    # 14B_R2B2_raw joint: not in scan, compute cleanly from official summary if present else leave None
    write_csv(
        "table03_ablation_27b_14b.csv",
        ["Backbone", "Stage", "Exec_pct", "RealRen_pct", "SpatialPass_pct", "Joint_pct", "Overlap_pct", "OOB_pct", "uTD", "uPADVC", "SubstantiveGeom"],
        [[r["backbone"], r["label"], r["exec"], r["ren"], r["sp"], r["joint"], r["ov"], r["oob"], r["utd"], r["upadvc"], r["sgeom"]] for r in t3],
    )

    # =========================================================================
    # TABLE 4: Cross-Benchmark Zero-Shot Transfer (MMMC-117 & TEB-240)
    # =========================================================================
    def xfer_rows(bench_name, n_total, xj):
        arms = xj["arms"]
        c_idx = {(c["arm_b"], c["arm_a"], c["metric"]): c for c in xj.get("comparisons", [])}
        specs = [
            ("SenseNova-27B", "原始基座 (Raw)", "SN27B_Base_raw", False, None),
            ("SenseNova-27B", "仅加排版模块 (+Layout)", "SN27B_Base_det", False, None),
            ("SenseNova-27B", "Ours · 无视觉奖励对照 (R2-B1)", "SN27B_R2B1_det", False, "SN27B_Base_det"),
            ("SenseNova-27B", "Ours · 一次生成 (R2-B2)", "SN27B_R2B2_det", True, "SN27B_Base_det"),
            ("PRISM-SFT-14B", "原始基座 (Raw)", "SFT14B_Base_raw", False, None),
            ("PRISM-SFT-14B", "仅加排版模块 (+Layout)", "SFT14B_Base_det", False, None),
            ("PRISM-SFT-14B", "Ours · 无视觉奖励对照 (R2-B1)", "SFT14B_R2B1_det", False, "SFT14B_Base_det"),
            ("PRISM-SFT-14B", "Ours · 一次生成 (R2-B2)", "SFT14B_R2B2_det", True, "SFT14B_Base_det"),
        ]
        out = []
        for bb, lbl, ak, is_o, ref_ak in specs:
            a = arms[ak]
            row = arm_row(lbl, bb, "1×", a, is_ours=is_o)
            row["benchmark"] = bench_name
            row["n"] = n_total
            row["backbone"] = bb
            if ref_ak and (ak, ref_ak, "joint") in c_idx:
                cj = c_idx[(ak, ref_ak, "joint")]
                row["delta_vs_base_det_pp"] = round(cj["delta"] * 100, 2)
                row["p_vs_base_det"] = fmt_p(cj.get("mcnemar_p"))
            else:
                row["delta_vs_base_det_pp"] = None
                row["p_vs_base_det"] = "—"
            # Special note for 27B R2B2 vs R2B1 on MMMC-117
            if ak == "SN27B_R2B2_det" and ("SN27B_R2B2_det", "SN27B_R2B1_det", "joint") in c_idx:
                row["p_vs_0vlm"] = fmt_p(c_idx[("SN27B_R2B2_det", "SN27B_R2B1_det", "joint")].get("mcnemar_p"))
            out.append(row)
        return out

    t4 = xfer_rows("MMMC-117", 117, mmmc_json) + xfer_rows("TEB-240", 240, teb_json)
    write_csv(
        "table04_cross_benchmark.csv",
        ["Benchmark", "N", "Backbone", "Method", "RealRen_pct", "SpatialPass_pct", "Joint_pct", "Overlap_pct", "uTD", "uPADVC", "DeltaJoint_vs_BaseLayout_pp", "McNemar_p"],
        [[r["benchmark"], r["n"], r["backbone"], r["label"], r["ren"], r["sp"], r["joint"], r["ov"], r["utd"], r["upadvc"], r["delta_vs_base_det_pp"], r["p_vs_base_det"]] for r in t4],
    )

    # =========================================================================
    # TABLE 5: Cost & Efficiency Pareto (Exact Measured Round-0 Tokens on N=400)
    # =========================================================================
    def recompute_exact_cost(ledger_key, r0_exact_prompt, r0_exact_comp):
        entry = cost_raw[ledger_key]
        r0_old_p = 0.0
        r0_old_c = 0.0
        for st in entry.get("stages", []):
            if st.get("estimated"):
                r0_old_p = st["prompt_tokens"] / entry["n"]
                r0_old_c = st["completion_tokens"] / entry["n"]
        exact_p = round(entry["prompt_tokens_per_sample"] - r0_old_p + r0_exact_prompt, 1)
        exact_c = round(entry["completion_tokens_per_sample"] - r0_old_c + r0_exact_comp, 1)
        exact_tot = round(exact_p + exact_c, 1)
        return {
            "llm_calls": round(entry["llm_calls_per_sample"], 2),
            "vlm_calls": round(entry["vlm_calls_per_sample"], 2),
            "renders": round(entry["manim_renders_per_sample"], 2),
            "prompt_tok": exact_p,
            "comp_tok": exact_c,
            "total_tok": exact_tot,
            "gpu_sec": round(entry["gpu_sec_per_sample"], 1),
        }

    c_ours = recompute_exact_cost("Ours_1x_R2B2", EXACT_R0_TOKENS["ours_r2b2_prompt"], EXACT_R0_TOKENS["ours_r2b2_completion"])
    c_tea  = recompute_exact_cost("TEA_ExecDebug_R2", EXACT_R0_TOKENS["base_prompt"], EXACT_R0_TOKENS["base_completion"])
    c_sga  = recompute_exact_cost("SGA_SymRepair_R2", EXACT_R0_TOKENS["base_prompt"], EXACT_R0_TOKENS["base_completion"])
    c_c2v  = recompute_exact_cost("Code2Video_R2", EXACT_R0_TOKENS["base_prompt"], EXACT_R0_TOKENS["base_completion"])

    def cost_row(label, venue, cobj, raw_jnt, det_jnt, det_sp, status="done", is_ours=False, note="", cohort_n=400, is_partial=False):
        if status != "done" or cobj is None:
            return {
                "label": label, "venue": venue, "status": status, "is_ours": is_ours, "note": note,
                "cohort_n": cohort_n, "is_partial": is_partial,
                "llm_calls": None, "vlm_calls": None, "renders": None,
                "prompt_tok": None, "comp_tok": None, "total_tok": None, "tok_ratio": None,
                "gpu_sec": None, "gpu_ratio": None, "raw_joint": None, "det_joint": None, "det_sp": None,
            }
        return {
            "label": label, "venue": venue, "status": "done", "is_ours": is_ours, "note": note,
            "cohort_n": cohort_n, "is_partial": is_partial,
            **cobj,
            "tok_ratio": round(cobj["total_tok"] / c_ours["total_tok"], 2) if cobj.get("total_tok") else None,
            "gpu_ratio": round(cobj["gpu_sec"] / c_ours["gpu_sec"], 2) if cobj.get("gpu_sec") else None,
            "raw_joint": raw_jnt, "det_joint": det_jnt, "det_sp": det_sp,
        }

    t5 = [
        cost_row("Ours · 一次生成", "本文完整方法", c_ours,
                 scan_stats("ours_r2_b2_raw")["joint_pct"], fmt_pct(f400_arms["Ours_R2B2_det"]["joint_rate"]), fmt_pct(f400_arms["Ours_R2B2_det"]["spatial_pass_rate"]),
                 is_ours=True, note="无需中间试渲染与 VLM 评审"),
        cost_row("TEA (R2)", "ACL 2025 Oral", c_tea,
                 fmt_pct(f400_arms["TEA_R2_raw"]["joint_rate"]), fmt_pct(f400_arms["TEA_R2_det"]["joint_rate"]), fmt_pct(f400_arms["TEA_R2_det"]["spatial_pass_rate"])),
        cost_row("SGA (R2 论文复现)", "EMNLP 2026 Findings*", c_sga,
                 fmt_pct(f400_arms["SGA_R2_raw"]["joint_rate"]), fmt_pct(f400_arms["SGA_R2_det"]["joint_rate"]), fmt_pct(f400_arms["SGA_R2_det"]["spatial_pass_rate"]),
                 note="另含 1.56 次/题 Manim 干跑审计"),
        cost_row("Code2Video (R2)", "ICML 2026 Main", c_c2v,
                 fmt_pct(f400_arms["C2V_R2_raw"]["joint_rate"]), fmt_pct(f400_arms["C2V_R2_det"]["joint_rate"]), fmt_pct(f400_arms["C2V_R2_det"]["spatial_pass_rate"])),
        cost_row(pv_lbl_t1, "EMNLP 2026 Main", new_pivot["cost"] if new_pivot else None,
                 fmt_pct(new_pivot["raw"]["joint_rate"]) if (new_pivot and new_pivot["raw"]) else None,
                 fmt_pct(new_pivot["det_full"]["joint_rate"]) if (new_pivot and new_pivot["det_full"]) else None,
                 fmt_pct(new_pivot["det_full"]["spatial_pass_rate"]) if (new_pivot and new_pivot["det_full"]) else None,
                 status="done" if (new_pivot and new_pivot["cost"]) else "running",
                 cohort_n=new_pivot["n"] if new_pivot else 0, is_partial=bool(new_pivot and new_pivot["is_partial"]),
                 note=(new_pivot["cohort_tag"] if new_pivot["is_partial"] else "") if new_pivot else "运行中（今晚补跑）"),
        cost_row(ma_lbl_t1, "EMNLP 2026 Main", new_ma["cost"] if new_ma else None,
                 fmt_pct(new_ma["raw"]["joint_rate"]) if (new_ma and new_ma["raw"]) else None,
                 fmt_pct(new_ma["det_full"]["joint_rate"]) if (new_ma and new_ma["det_full"]) else None,
                 fmt_pct(new_ma["det_full"]["spatial_pass_rate"]) if (new_ma and new_ma["det_full"]) else None,
                 status="done" if (new_ma and new_ma["cost"]) else "running",
                 cohort_n=new_ma["n"] if new_ma else 0, is_partial=bool(new_ma and new_ma["is_partial"]),
                 note=(new_ma["cohort_tag"] if new_ma["is_partial"] else "") if new_ma else "运行中（今晚补跑）"),
    ]
    write_csv(
        "table05_cost_pareto.csv",
        ["Method", "Venue", "Status", "Cohort_N", "LLM_Calls", "VLM_Calls", "Intermediate_Renders", "Prompt_Tokens", "Completion_Tokens", "Total_Tokens_Exact", "Token_Ratio_vs_Ours", "GPU_Sec_EstR0", "GPU_Ratio_vs_Ours", "Raw_Joint_pct", "Layout_Joint_pct", "Layout_SP_pct"],
        [[r["label"], r["venue"], r["status"], r["cohort_n"], r["llm_calls"], r["vlm_calls"], r["renders"], r["prompt_tok"], r["comp_tok"], r["total_tok"], r["tok_ratio"], r["gpu_sec"], r["gpu_ratio"], r["raw_joint"], r["det_joint"], r["det_sp"]] for r in t5],
    )

    # =========================================================================
    # TABLE 6: 400-Question Outcome Breakdown (Qualified / Rendered-Fail / Unrendered)
    # =========================================================================
    t6_specs = [
        ("SenseNova-27B 原始基座 (Raw)", "sn27b_base_raw", False),
        ("TEA R2 (Raw)", "tea_raw", False),
        ("Code2Video R2 (Raw)", "c2v_raw", False),
        ("SGA R2 (Raw)", "sga_raw", False),
        ("SenseNova-27B + 排版模块", "sn27b_base_det", False),
        ("TEA R2 + 排版模块", "tea_det", False),
        ("SGA R2 + 排版模块", "sga_det", False),
        ("Code2Video R2 + 排版模块", "c2v_det", False),
        ("Ours · 无视觉奖励对照", "ours_r2_b1_det", False),
        ("Ours · 一次生成", "ours_r2_b2_det", True),
        ("Ours-14B · 一次生成 (PRISM-SFT-14B)", "sft14b_ours_det", False),
    ]
    t6 = []
    for lbl, sk, is_o in t6_specs:
        ss = scan_stats(sk)
        assert ss["joint_n"] + ss["ren_fail_sp_n"] + ss["unren_n"] == 400
        t6.append({
            "label": lbl, "is_ours": is_o, "n": 400,
            "qualified_n": ss["joint_n"], "qualified_pct": ss["joint_pct"],
            "ren_fail_n": ss["ren_fail_sp_n"], "ren_fail_pct": round(ss["ren_fail_sp_n"] / 4.0, 2),
            "unren_n": ss["unren_n"], "unren_pct": round(ss["unren_n"] / 4.0, 2),
            "ov_n": ss["ov_n"], "oob_n": ss["oob_n"], "lk_n": ss["lk_n"], "markup_n": ss["markup_n"],
        })
    write_csv(
        "table06_400_breakdown.csv",
        ["Method", "N", "Qualified_n", "Qualified_pct", "Rendered_LayoutFail_n", "Rendered_LayoutFail_pct", "Unrendered_n", "Unrendered_pct", "Overlap_n", "OOB_n", "Leak_n", "RawMarkup_n"],
        [[r["label"], r["n"], r["qualified_n"], r["qualified_pct"], r["ren_fail_n"], r["ren_fail_pct"], r["unren_n"], r["unren_pct"], r["ov_n"], r["oob_n"], r["lk_n"], r["markup_n"]] for r in t6],
    )

    # =========================================================================
    # TABLE 7: Independent Blind Visual Audit (Primary N=100 Stratified + N=24 Archive)
    # =========================================================================
    arm_labels_t7 = {
        "TEA_R2_det": ("TEA R2 + 排版模块", False),
        "SGA_R2_det": ("SGA R2 + 排版模块", False),
        "C2V_R2_det": ("Code2Video R2 + 排版模块", False),
        "Ours_R2B2_det": ("Ours · 一次生成", True),
    }

    def compile_blind_rows(src_obj):
        n_b = len(src_obj["items"])
        rows_out = []
        for ak, (lbl, is_o) in arm_labels_t7.items():
            vals = [it["arms"][ak] for it in src_obj["items"] if ak in it["arms"]]
            rvals = [v for v in vals if v.get("rendered")]
            rn = len(rvals)
            win_items = [it for it in src_obj["items"] if it.get("best_real") == ak]
            win_ppt = sum(1 for it in win_items if it["arms"][ak].get("ppt_text_only"))
            win_diag = len(win_items) - win_ppt
            def m_ren(k): return round(sum(v[k] for v in rvals) / rn, 2) if rn else None
            def m_all(k): return round(sum(v[k] for v in rvals) / n_b, 2) if n_b else None
            rows_out.append({
                "arm_key": ak, "label": lbl, "is_ours": is_o, "n": n_b, "rendered_n": rn,
                "solo_wins": int(src_obj["solo_wins"].get(ak, 0)),
                "solo_wins_diagram": win_diag,
                "solo_wins_ppt": win_ppt,
                "overall_ren": m_ren("overall"), "overall_all": m_all("overall"),
                "correct_ren": m_ren("correct"), "complete_ren": m_ren("complete"),
                "readab_ren": m_ren("readab"), "graph_rel_ren": m_ren("graph_rel"),
                "aesthet_ren": m_ren("aesthet"), "dynamics_ren": m_ren("dynamics"),
                "pedagogy_ren": m_ren("pedagogy"),
                "severe_overlap_n": sum(1 for v in vals if v.get("severe_overlap")),
                "bogus_geom_n": sum(1 for v in vals if v.get("bogus_or_wrong_geom")),
                "raw_markup_n": sum(1 for v in vals if v.get("raw_markup")),
                "ppt_text_only_n": sum(1 for v in vals if v.get("ppt_text_only")),
            })
        return rows_out

    ba_src = new_blind if new_blind else blind24
    n_blind = len(ba_src["items"])
    t7 = compile_blind_rows(ba_src)
    t7_archive24 = compile_blind_rows(blind24) if new_blind else None
    t7_meta = {
        "n": n_blind,
        "seed": ba_src.get("seed"),
        "tie_n": sum(1 for it in ba_src["items"] if it.get("best_real") not in arm_labels_t7),
        "paired_stats": ba_src.get("paired_stats"),
        "stratified": ba_src.get("stratified"),
        "has_archive24": t7_archive24 is not None,
    }
    write_csv(
        "table07_blind_audit.csv",
        ["Method", "N", "Rendered_n", "SoloWins", "SoloWins_Diagram", "SoloWins_PPT", "Overall_RenderedMean", "Overall_AllMean_Unren0",
         "Correctness", "Completeness", "Readability", "GraphRelevance", "Aesthetics", "Dynamics", "Pedagogy",
         "SevereOverlap_n", "BogusGeom_n", "RawMarkup_n", "TextOnlyPPT_n"],
        [[r["label"], r["n"], r["rendered_n"], r["solo_wins"], r["solo_wins_diagram"], r["solo_wins_ppt"], r["overall_ren"], r["overall_all"],
          r["correct_ren"], r["complete_ren"], r["readab_ren"], r["graph_rel_ren"], r["aesthet_ren"], r["dynamics_ren"], r["pedagogy_ren"],
          r["severe_overlap_n"], r["bogus_geom_n"], r["raw_markup_n"], r["ppt_text_only_n"]] for r in t7],
    )

    # =========================================================================
    # TABLE 8: Open-Source Code/Visual Models (Raw & +Layout, PRISM-Fresh400)
    # =========================================================================
    def oss_row(label, venue, params, raw_d, det_d, raw_sk=None, det_sk=None, is_ours=False, status="done", note=""):
        r_raw = arm_row(label, venue, "1×", raw_d, raw_sk, status=status) if raw_d else None
        r_det = arm_row(label, venue, "1×", det_d, det_sk, status=status) if det_d else None
        return {
            "label": label, "venue": venue, "params": params, "status": status, "is_ours": is_ours, "note": note,
            "raw_ren": r_raw["ren"] if r_raw else None,
            "raw_sp": r_raw["sp"] if r_raw else None,
            "raw_joint": r_raw["joint"] if r_raw else None,
            "det_ren": r_det["ren"] if r_det else None,
            "det_sp": r_det["sp"] if r_det else None,
            "det_joint": r_det["joint"] if r_det else None,
            "det_ov": r_det["ov"] if r_det else None,
            "det_utd": r_det["utd"] if r_det else None,
            "det_upadvc": r_det["upadvc"] if r_det else None,
            "det_sgeom": r_det["sgeom"] if r_det else None,
        }

    if new_pc9b:
        pc9b_row = oss_row(
            "PrismaCoder-9B (AST 修复重测)", "arXiv 2026", "9B",
            new_pc9b["raw"], new_pc9b["det_full"],
            note="初始 2.75% 为 PRISM 默认正则误选空基类 TeachingScene 所致，已改用 AST 具体场景类选择完成全量 400 题重测。",
        )
    else:
        pc9b_row = {
            "label": "PrismaCoder-9B", "venue": "arXiv 2026", "params": "9B", "status": "reeval", "is_ours": False,
            "note": "修复重测中（旧评测脚本正则误命中空基类 TeachingScene，真出片待重测；原脚本审计 Exec=93.25%, 排版 SP raw=20.75% / +Layout=53.25%）",
            "raw_ren": None, "raw_sp": 20.75, "raw_joint": None,
            "det_ren": None, "det_sp": 53.25, "det_joint": None,
            "det_ov": 15.25, "det_utd": None, "det_upadvc": None, "det_sgeom": None,
        }

    t8 = [
        oss_row("Qwen3-Coder-30B-A3B", "开源代码大模型 (2025)", "30B (MoE)", f400_arms["Qwen3_30B_raw"], f400_arms["Qwen3_30B_det"], "qwen3_30b_raw", "qwen3_30b_det"),
        oss_row("JanusCoder-14B", "ICLR 2026 Poster", "14B", f400_arms["JC14B_raw"], f400_arms["JC14B_det"], "jc14b_raw", "jc14b_det", note="图形少 (sgeom=1.32, uPADVC=0.0495)，偏文字幻灯片"),
        pc9b_row,
        oss_row("SenseNova-27B 原始基座", "商汤开源 (2026)", "27B", s12["27B_A_raw"], f400_arms["RouteA_det"], "sn27b_base_raw", "sn27b_base_det"),
        oss_row("PRISM-SFT-14B 原始基座", "监督微调基座 (2026)", "14B", s12["14B_A_raw"], s12["14B_A_det"], "sft14b_base_raw", "sft14b_base_det"),
        oss_row("Ours-27B · 一次生成", "本文完整方法 (27B 底座)", "27B", s12["27B_R2B2_raw"], f400_arms["Ours_R2B2_det"], "ours_r2_b2_raw", "ours_r2_b2_det", is_ours=True),
        oss_row("Ours-14B · 一次生成", "本文完整方法 (14B 底座)", "14B", s12["14B_R2B2_raw"], s12["14B_R2B2_det"], None, "sft14b_ours_det", is_ours=True),
    ]
    write_csv(
        "table08_oss_models.csv",
        ["Model", "Venue", "Params", "Status", "Raw_RealRen_pct", "Raw_SP_pct", "Raw_Joint_pct", "Layout_RealRen_pct", "Layout_SP_pct", "Layout_Joint_pct", "Layout_Overlap_pct", "Layout_uTD", "Layout_uPADVC", "Layout_SubstantiveGeom", "Note"],
        [[r["label"], r["venue"], r["params"], r["status"], r["raw_ren"], r["raw_sp"], r["raw_joint"], r["det_ren"], r["det_sp"], r["det_joint"], r["det_ov"], r["det_utd"], r["det_upadvc"], r["det_sgeom"], r["note"]] for r in t8],
    )

    # =========================================================================
    # TABLE 9: Language (ZH / EN) & Complexity Quartile (Q1-Q4) Breakdown (N=400)
    # =========================================================================
    t9_buckets = [
        ("中文讲义 (ZH)", lambda pid, t: t.get("lang") == "zh"),
        ("英文讲义 (EN)", lambda pid, t: t.get("lang") == "en"),
        ("复杂度 Q1（基础）", lambda pid, t: str(t.get("quartile")) == "1"),
        ("复杂度 Q2（中低）", lambda pid, t: str(t.get("quartile")) == "2"),
        ("复杂度 Q3（中高）", lambda pid, t: str(t.get("quartile")) == "3"),
        ("复杂度 Q4（高难）", lambda pid, t: str(t.get("quartile")) == "4"),
    ]
    t9_arms = [
        ("base_raw", "sn27b_base_raw"),
        ("base_det", "sn27b_base_det"),
        ("tea_det",  "tea_det"),
        ("sga_det",  "sga_det"),
        ("c2v_det",  "c2v_det"),
        ("ours_det", "ours_r2_b2_det"),
    ]
    t9 = []
    for b_lbl, pred in t9_buckets:
        pids = [pid for pid, t in f400_top.items() if pred(pid, t)]
        row = {"bucket": b_lbl, "n": len(pids)}
        for k, sk in t9_arms:
            sp_c = sum(1 for pid in pids if f400_probs[pid]["arms"][sk]["sp"] == 1)
            jn_c = sum(1 for pid in pids if f400_probs[pid]["arms"][sk]["ren"] == 1 and f400_probs[pid]["arms"][sk]["sp"] == 1)
            row[f"{k}_sp"] = round(sp_c / len(pids) * 100, 2)
            row[f"{k}_joint"] = round(jn_c / len(pids) * 100, 2)
        t9.append(row)
    write_csv(
        "table09_lang_complexity.csv",
        ["Subset", "N", "BaseRaw_Joint", "BaseLayout_Joint", "TEA_Layout_Joint", "SGA_Layout_Joint", "C2V_Layout_Joint", "Ours_Joint",
         "BaseRaw_SP", "BaseLayout_SP", "TEA_Layout_SP", "SGA_Layout_SP", "C2V_Layout_SP", "Ours_SP"],
        [[r["bucket"], r["n"], r["base_raw_joint"], r["base_det_joint"], r["tea_det_joint"], r["sga_det_joint"], r["c2v_det_joint"], r["ours_det_joint"],
          r["base_raw_sp"], r["base_det_sp"], r["tea_det_sp"], r["sga_det_sp"], r["c2v_det_sp"], r["ours_det_sp"]] for r in t9],
    )

    # =========================================================================
    # TABLE 10: Per-Question Paired Win / Tie / Loss + McNemar Significance (N=400)
    # =========================================================================
    t10_opponents = [
        ("SenseNova-27B 原始基座 (Raw)", "sn27b_base_raw", None, "27B: Route B R2-B2 det vs Base raw"),
        ("SenseNova-27B + 排版模块", "sn27b_base_det", "RouteA_det", "27B: Route B R2-B2 det vs Route A det"),
        ("TEA R2 (Raw)", "tea_raw", "TEA_R2_raw", None),
        ("TEA R2 + 排版模块", "tea_det", "TEA_R2_det", None),
        ("SGA R2 (Raw)", "sga_raw", "SGA_R2_raw", None),
        ("SGA R2 + 排版模块", "sga_det", "SGA_R2_det", None),
        ("Code2Video R2 (Raw)", "c2v_raw", "C2V_R2_raw", None),
        ("Code2Video R2 + 排版模块", "c2v_det", "C2V_R2_det", None),
        ("JanusCoder-14B + 排版模块", "jc14b_det", "JC14B_det", None),
        ("Qwen3-Coder-30B + 排版模块", "qwen3_30b_det", "Qwen3_30B_det", None),
    ]
    t10 = []
    for opp_lbl, opp_sk, canon_ak, hl_key in t10_opponents:
        # Compute exact per-question paired counts directly from 400 samples
        j_win = j_loss = j_both1 = j_both0 = 0
        s_win = s_loss = s_both1 = s_both0 = 0
        for pid, p in f400_probs.items():
            o = p["arms"]["ours_r2_b2_det"]
            a = p["arms"][opp_sk]
            oj = int(o["ren"] == 1 and o["sp"] == 1)
            aj = int(a["ren"] == 1 and a["sp"] == 1)
            os_ = int(o["sp"] == 1)
            as_ = int(a["sp"] == 1)
            if oj == 1 and aj == 0: j_win += 1
            elif oj == 0 and aj == 1: j_loss += 1
            elif oj == 1 and aj == 1: j_both1 += 1
            else: j_both0 += 1
            if os_ == 1 and as_ == 0: s_win += 1
            elif os_ == 0 and as_ == 1: s_loss += 1
            elif os_ == 1 and as_ == 1: s_both1 += 1
            else: s_both0 += 1

        j_p = mcnemar_exact_p(j_win, j_loss)
        s_p = mcnemar_exact_p(s_win, s_loss)
        j_ci = None
        s_ci = None
        if hl_key and hl_key in headline:
            j_ci = [round(x * 100, 2) for x in headline[hl_key]["Joint(Ren&SP)"]["ci95"]]
            s_ci = [round(x * 100, 2) for x in headline[hl_key]["SpatialPass"]["ci95"]]
        elif canon_ak:
            if ("Ours_R2B2_det", canon_ak, "joint") in comp_idx:
                j_ci = [round(x * 100, 2) for x in comp_idx[("Ours_R2B2_det", canon_ak, "joint")]["ci95"]]
            if ("Ours_R2B2_det", canon_ak, "sp") in comp_idx:
                s_ci = [round(x * 100, 2) for x in comp_idx[("Ours_R2B2_det", canon_ak, "sp")]["ci95"]]

        t10.append({
            "opponent": opp_lbl, "n": 400,
            "joint_win": j_win, "joint_tie_pass": j_both1, "joint_tie_fail": j_both0, "joint_loss": j_loss,
            "joint_delta_pp": round((j_win - j_loss) / 4.0, 2), "joint_ci95": j_ci,
            "joint_p": j_p, "joint_p_str": fmt_p(j_p), "joint_sig": j_p < 0.05,
            "sp_win": s_win, "sp_tie_pass": s_both1, "sp_tie_fail": s_both0, "sp_loss": s_loss,
            "sp_delta_pp": round((s_win - s_loss) / 4.0, 2), "sp_ci95": s_ci,
            "sp_p": s_p, "sp_p_str": fmt_p(s_p), "sp_sig": s_p < 0.05,
        })
    if new_pc9b and "paired_comparisons" in new_pc9b:
        pc_comp = new_pc9b["paired_comparisons"]
        for mode, opp_lbl in [("raw", "PrismaCoder-9B (Raw)"), ("det_full", "PrismaCoder-9B + 排版模块")]:
            ck = f"Ours_27B_R2B2_det_vs_PrismaCoder9B_{mode}"
            if ck in pc_comp:
                cj = pc_comp[ck]["joint"]
                cs = pc_comp[ck]["sp"]
                t10.append({
                    "opponent": opp_lbl, "n": cj["n"],
                    "joint_win": cj["win"], "joint_tie_pass": cj["tie_pass"], "joint_tie_fail": cj["tie_fail"], "joint_loss": cj["loss"],
                    "joint_delta_pp": cj["delta_pp"], "joint_ci95": cj["ci95_pp"],
                    "joint_p": cj["mcnemar_p"], "joint_p_str": fmt_p(cj["mcnemar_p"]), "joint_sig": cj["mcnemar_p"] < 0.05,
                    "sp_win": cs["win"], "sp_tie_pass": cs["tie_pass"], "sp_tie_fail": cs["tie_fail"], "sp_loss": cs["loss"],
                    "sp_delta_pp": cs["delta_pp"], "sp_ci95": cs["ci95_pp"],
                    "sp_p": cs["mcnemar_p"], "sp_p_str": fmt_p(cs["mcnemar_p"]), "sp_sig": cs["mcnemar_p"] < 0.05,
                })
    for norm_obj, base_lbl in [(new_pivot, "PIVOT"), (new_ma, "ManimAgent")]:
        if not norm_obj:
            continue
        suf = f" (N={norm_obj['n']})" if norm_obj["is_partial"] else ""
        for mode, m_lbl in [("raw", f"{base_lbl} (Raw){suf}"), ("det_full", f"{base_lbl} + 排版模块{suf}")]:
            mp = matched_pair_vs_ours(norm_obj, mode)
            if mp:
                cj, cs = mp["joint"], mp["sp"]
                t10.append({
                    "opponent": m_lbl, "n": cj["n"], "is_partial": norm_obj["is_partial"],
                    "joint_win": cj["win"], "joint_tie_pass": cj["tie_pass"], "joint_tie_fail": cj["tie_fail"], "joint_loss": cj["loss"],
                    "joint_delta_pp": cj["delta_pp"], "joint_ci95": cj["ci95_pp"],
                    "joint_p": cj["mcnemar_p"], "joint_p_str": fmt_p(cj["mcnemar_p"]), "joint_sig": cj["mcnemar_p"] < 0.05,
                    "sp_win": cs["win"], "sp_tie_pass": cs["tie_pass"], "sp_tie_fail": cs["tie_fail"], "sp_loss": cs["loss"],
                    "sp_delta_pp": cs["delta_pp"], "sp_ci95": cs["ci95_pp"],
                    "sp_p": cs["mcnemar_p"], "sp_p_str": fmt_p(cs["mcnemar_p"]), "sp_sig": cs["mcnemar_p"] < 0.05,
                })
    write_csv(
        "table10_paired_wtl.csv",
        ["Opponent", "N", "Joint_OursWin", "Joint_TieBothPass", "Joint_TieBothFail", "Joint_OppWin", "Joint_Delta_pp", "Joint_McNemar_p", "Joint_Sig05",
         "SP_OursWin", "SP_TieBothPass", "SP_TieBothFail", "SP_OppWin", "SP_Delta_pp", "SP_McNemar_p", "SP_Sig05"],
        [[r["opponent"], r["n"], r["joint_win"], r["joint_tie_pass"], r["joint_tie_fail"], r["joint_loss"], r["joint_delta_pp"], r["joint_p_str"], r["joint_sig"],
          r["sp_win"], r["sp_tie_pass"], r["sp_tie_fail"], r["sp_loss"], r["sp_delta_pp"], r["sp_p_str"], r["sp_sig"]] for r in t10],
    )

    # =========================================================================
    # AUTO-COMPUTED HERO KPIs (Strictly honest separation of counts!)
    # =========================================================================
    ours_jnt = fmt_pct(f400_arms["Ours_R2B2_det"]["joint_rate"])
    ours_sp  = fmt_pct(f400_arms["Ours_R2B2_det"]["spatial_pass_rate"])
    base_raw_j = scan_stats("sn27b_base_raw")["joint_pct"]
    best_raw_rival_j = max(fmt_pct(f400_arms["TEA_R2_raw"]["joint_rate"]),
                           fmt_pct(f400_arms["SGA_R2_raw"]["joint_rate"]),
                           fmt_pct(f400_arms["C2V_R2_raw"]["joint_rate"]))
    best_det_rival_j = max(fmt_pct(f400_arms["TEA_R2_det"]["joint_rate"]),
                           fmt_pct(f400_arms["SGA_R2_det"]["joint_rate"]),
                           fmt_pct(f400_arms["C2V_R2_det"]["joint_rate"]))
    # Count distinct completed vs partial top-venue papers (never double-counting rounds!)
    completed_papers = ["TEA (ACL 2025)", "Code2Video (ICML 2026)", "SGA (EMNLP 2026 Findings*)"]
    partial_papers = []
    for pname, pobj in [("PIVOT (EMNLP 2026)", new_pivot), ("ManimAgent (EMNLP 2026)", new_ma)]:
        if pobj and not pobj["is_partial"]:
            completed_papers.append(pname)
        elif pobj and pobj["is_partial"]:
            partial_papers.append(f"{pname} N={pobj['n']}")
    # Check how many completed top-venue papers Ours beats on SP (sig) & Joint (numerical / sig)
    sp_sig_det_rivals = sum(1 for r in t10 if r["opponent"] in ("TEA R2 + 排版模块", "SGA R2 + 排版模块", "Code2Video R2 + 排版模块") and r["sp_sig"] and r["sp_delta_pp"] > 0)
    jnt_sig_raw_rivals = sum(1 for r in t10 if r["opponent"] in ("TEA R2 (Raw)", "SGA R2 (Raw)", "Code2Video R2 (Raw)") and r["joint_sig"] and r["joint_delta_pp"] > 0)

    ours_t7 = next(r for r in t7 if r["is_ours"])
    rivals_t7_wins = sum(r["solo_wins"] for r in t7 if not r["is_ours"])
    kpis = {
        "ours_joint_pct": ours_jnt,
        "ours_joint_n": f400_arms["Ours_R2B2_det"]["joint_count"],
        "ours_sp_pct": ours_sp,
        "ours_14b_joint_pct": fmt_pct(all12["ablation_stats"]["14B: R2-B2(Dual) det vs R2-B1(0-VLM) det"]["Joint(Ren&SP)"]["B"]),
        "ours_14b_sp_pct": fmt_pct(s12["14B_R2B2_det"]["spatial_pass_rate"]),
        "gain_vs_base_raw_pp": round(ours_jnt - base_raw_j, 2),
        "gain_vs_best_raw_rival_pp": round(ours_jnt - best_raw_rival_j, 2),
        "gain_vs_best_det_rival_pp": round(ours_jnt - best_det_rival_j, 2),
        "ours_exact_tokens": c_ours["total_tok"],
        "token_ratio_vs_c2v": round(c_c2v["total_tok"] / c_ours["total_tok"], 2),
        "token_ratio_vs_sga": round(c_sga["total_tok"] / c_ours["total_tok"], 2),
        "token_ratio_vs_tea": round(c_tea["total_tok"] / c_ours["total_tok"], 2),
        "gpu_ratio_vs_c2v": round(c_c2v["gpu_sec"] / c_ours["gpu_sec"], 2),
        "completed_top_venue_papers": len(completed_papers),
        "partial_top_venue_papers": len(partial_papers),
        "running_top_venue_papers": (0 if new_pivot else 1) + (0 if new_ma else 1),
        "completed_oss_models": 4 if not new_pc9b else 5,
        "pc9b_done": bool(new_pc9b),
        "running_items": [x for x, ok in [("PIVOT", bool(new_pivot)), ("ManimAgent", bool(new_ma)), ("PrismaCoder-9B", bool(new_pc9b))] if not ok],
        "partial_items": partial_papers,
        "sp_sig_wins_same_layout": sp_sig_det_rivals,
        "joint_sig_wins_raw": jnt_sig_raw_rivals,
        "blind_n": n_blind,
        "blind_ours_solo_wins": ours_t7["solo_wins"],
        "blind_ours_diagram_wins": ours_t7["solo_wins_diagram"],
        "blind_rivals_solo_wins": rivals_t7_wins,
        "blind_c2v_solo_wins": int(ba_src["solo_wins"].get("C2V_R2_det", 0)),
    }

    # Complete Related Work & 2025-2026 Literature Coverage Table (from Track A audit)
    related_work = [
        {"name": "TheoremExplainAgent (TEA)", "venue": "ACL 2025 Main (Oral)", "year": "2025",
         "paper": "https://aclanthology.org/2025.acl-long.332/", "github": "https://github.com/TIGER-AI-Lab/TheoremExplainAgent",
         "oss": "官方开源", "comparable": "同底座全量可比", "status": "已完测 (400题 Raw & +排版)",
         "diff": "推理期执行报错多轮修补（1.58× LLM + 1.58 次试渲染），无空间排版约束或强化学习训练。"},
        {"name": "Code2Video", "venue": "ICML 2026 Main (PMLR 306)", "year": "2026",
         "paper": "https://arxiv.org/abs/2510.01174", "github": "https://github.com/showlab/Code2Video",
         "oss": "官方开源", "comparable": "同底座全量可比", "status": "已完测 (400题 R1/R2 Raw & +排版)",
         "diff": "推理期 6×6 网格视觉锚点 + 多轮 VLM 审片修改（11.45× Token + 3.22 次试渲染），单题推理开销高。"},
        {"name": "SGA (Geometric Verification)", "venue": "EMNLP 2026 Findings", "year": "2026",
         "paper": "https://aclanthology.org/2026.findings-emnlp.454/", "github": "",
         "oss": "无官方代码", "comparable": "依论文方法复现可比", "status": "已完测 (400题论文复现 Raw & +排版)",
         "diff": "推理期干跑几何审计 + 多轮修补（5.44× Token）；官方未公开仓库，本文按论文算法忠实复现。"},
        {"name": "PIVOT", "venue": "EMNLP 2026 Main", "year": "2026",
         "paper": "https://aclanthology.org/2026.emnlp-main.1096/", "github": "https://github.com/Chloe-mxxxxc/Pedagogy-Guided-Generative-Video-Tutors-for-STEM-Learning",
         "oss": "官方开源", "comparable": "同底座全量可比",
         "status": (f"分层评测已出数 ({new_pivot['cohort_tag']})" if new_pivot["is_partial"] else f"已完测 (N={new_pivot['n']})") if new_pivot else "运行中（10 题同屏对比已就绪，余量评测中）",
         "diff": "教学法引导多镜头故事板 + 逐镜头代码生成/重叠检查/报错修补（约 14–20 次 LLM 调用 + 6–10 次试渲染）。"},
        {"name": "ManimAgent (Paper2Manim)", "venue": "EMNLP 2026 Main", "year": "2026",
         "paper": "https://aclanthology.org/2026.emnlp-main.2542/", "github": "https://github.com/jwj1342/Paper2Manim",
         "oss": "官方开源", "comparable": "同底座全量可比（冻结记忆库）",
         "status": (f"分层评测已出数 ({new_ma['cohort_tag']})" if new_ma["is_partial"] else f"已完测 (N={new_ma['n']})") if new_ma else "运行中（10 题同屏对比已就绪，余量评测中）",
         "diff": "LangGraph 多智能体 + VLM 视觉修订 + 双通道情景记忆库（非测试集构建后只读冻结，严防数据泄露）。"},
        {"name": "PRISM-Bench", "venue": "NeurIPS 2026 D&B", "year": "2026",
         "paper": "https://arxiv.org/abs/2605.17450", "github": "https://github.com/PRISM-Bench/PRISM",
         "oss": "官方开源", "comparable": "评测基准与审计器", "status": "本文主评测基准（Fresh400 独立测试集）",
         "diff": "提供双语教学动画基准及空间审计器/uTD/uPADVC 指标；非独立生成方法。"},
        {"name": "JanusCoder-14B", "venue": "ICLR 2026 Poster", "year": "2026",
         "paper": "https://arxiv.org/abs/2510.23538", "github": "https://github.com/InternLM/JanusCoder",
         "oss": "官方开源权重", "comparable": "开源代码模型对比", "status": "已完测 (表 8, Raw & +排版)",
         "diff": "通用视觉代码模型；在 PRISM 上倾向输出极少图形的文字页（sgeom=1.32, uPADVC=0.0495）。"},
        {"name": "PrismaCoder-9B", "venue": "arXiv 2026 Preprint", "year": "2026",
         "paper": "https://arxiv.org/abs/2610.20538", "github": "",
         "oss": "开源权重", "comparable": "开源代码模型对比", "status": "已完测 (表 8/10, AST 修复重测)" if new_pc9b else "修复重测中（表 8）",
         "diff": "专训动画代码模型；采用 TeachingScene 继承结构，AST 修复重测后真实出片率 87.50%，但无强化学习约束时内部元素重叠高（Raw 68.25% / +Layout 36.25%，合格率 49.00%）。" if new_pc9b else "专训动画代码模型；脚本采用 TeachingScene 继承结构，正以 AST 场景选择重测真实出片率。"},
        {"name": "ALGOGEN", "venue": "ACL 2026 Findings", "year": "2026",
         "paper": "https://aclanthology.org/2026.findings-acl.156/", "github": "https://github.com/MAC-AutoML/ALGOGEN-lab",
         "oss": "官方开源", "comparable": "仅限算法题子集（<3%）", "status": "域不匹配说明（仅覆盖 5 类数据结构轨迹）",
         "diff": "依赖可执行 tracker.py 生成固定 5 类数据结构 JSON 轨迹 + 模板渲染，无法覆盖广义理工科讲义。"},
        {"name": "MoReGen", "venue": "CVPR 2026 Main", "year": "2026",
         "paper": "https://arxiv.org/abs/2603.11284", "github": "https://github.com/ostadabbas/MoReGen-Multi-Agent-Motion-Reasoning-Engine",
         "oss": "部分开源", "comparable": "域不匹配（牛顿力学仿真）", "status": "域不匹配说明（禁文字公式，仅覆盖 1–2/400 题）",
         "diff": "面向二维物理仿真且提示词明确禁止文字与数学公式，不适用于 STEM 教学讲解。"},
        {"name": "VisualEDU", "venue": "EMNLP 2025 Findings", "year": "2025",
         "paper": "https://aclanthology.org/2025.findings-emnlp.889/", "github": "https://github.com/UchihaIchigo/VisualEDU",
         "oss": "官方开源（未清理）", "comparable": "仅数学解题子集", "status": "范围说明",
         "diff": "面向数学解题步骤演示，代码含平台硬编码路径，非通用跨学科代码生成动画框架。"},
        {"name": "TeachMaster", "venue": "ACL 2026 Industry", "year": "2026",
         "paper": "https://aclanthology.org/2026.acl-industry.7/", "github": "https://github.com/AgenticOrgLab/TeachMaster",
         "oss": "仅 README 与配图", "comparable": "无生成代码可复现", "status": "已核查（无代码）",
         "diff": "仓库未公开生成与渲染实现代码。"},
        {"name": "LASEV", "venue": "KDD 2026 ADS", "year": "2026",
         "paper": "https://doi.org/10.1145/3770855.3818323", "github": "https://github.com/RobitsG/LASEV",
         "oss": "仅静态展示页", "comparable": "无生成代码可复现", "status": "已核查（无代码）",
         "diff": "仓库仅包含项目主页静态文件，未公开生成代码。"},
        {"name": "MINARD / SketchDynamics", "venue": "EMNLP 2026 / CHI 2026", "year": "2026",
         "paper": "https://aclanthology.org/2026.emnlp-main.131/", "github": "",
         "oss": "未开源", "comparable": "交互/静态图导览，非单次代码生成", "status": "文献对照",
         "diff": "MINARD 面向静态图片解说，SketchDynamics 为人机交互手绘系统，任务设定不同。"},
        {"name": "ManimTrainer / OmniManim / ManimCode / EcoVid", "venue": "arXiv 2026 预印本", "year": "2026",
         "paper": "https://arxiv.org/abs/2604.18364", "github": "",
         "oss": "部分开源（未正式录用）", "comparable": "同期预印本", "status": "文献对照",
         "diff": "ManimTrainer 采用 SFT+GRPO 但奖励不含重叠/出界空间约束；本文首创出界与重叠解耦的确定性排版 + 双信号真实渲染 RLVR。"},
    ]

    master = {
        "schema_version": "3.2",
        "exact_r0_tokens": EXACT_R0_TOKENS,
        "kpis": kpis,
        "tables": {
            "table01_main_raw": t1,
            "table02_same_layout": t2,
            "table03_ablation_27b_14b": t3,
            "table04_cross_benchmark": t4,
            "table05_cost_pareto": t5,
            "table06_400_breakdown": t6,
            "table07_blind_audit": t7,
            "table07_blind_meta": t7_meta,
            "table07_blind24_archive": t7_archive24,
            "table08_oss_models": t8,
            "table09_lang_complexity": t9,
            "table10_paired_wtl": t10,
        },
        "related_work": related_work,
        "notes": {
            "cost_footnote": "Token 为 400 题实测均值（SenseNova-27B 分词器逐样本统计：输入 240.9 + 基座输出 1,037.6 = 1,278.5；Ours 输出 931.5 -> 总计 1,172.4），首轮 GPU 秒为按实测吞吐估算。",
            "blind_footnote": (
                f"已完成 N={n_blind}（50 英文 + 50 中文，Q1–Q4 各 25 题，固定 seed=20261230）独立 AI 视觉盲审（禁用训练期 Qwen3.8-27B，每题随机匿名置换 Arm A–D）；需如实说明：当前尚未开展人工双盲评测，下文同时保留原始 N=24 盲审归档以供对照。"
                if new_blind else
                f"当前 N={n_blind} 为 AI 独立视觉盲审（禁用训练期使用的 Qwen3.8-27B，匿名打乱四组视频顺序；尚未开展人工评测）。"
            ),
            "sga_footnote": "SGA (EMNLP 2026 Findings) 官方尚未发布开源仓库，本文严格按论文干跑几何审计与两轮修补流程在同底座复现。",
            "prismacoder_footnote": (
                "初始评测中 PrismaCoder-9B 录得 2.75% 出片率，经核查系 PRISM 默认正则误选空基类 TeachingScene 所致；现已改用 AST 具体场景类选择完成全量 400 题重测（真实出片率 87.50%，Raw 合格率 17.25%，+Layout 合格率 49.00%）。"
                if new_pc9b else
                "PrismaCoder-9B 生成脚本普遍采用 class TeachingScene(Scene) 空基类 + 具体子类继承结构，原评测脚本正则仅匹配首个直接子类导致 371/400 误判未出片；现已改用 AST 具体场景选择重测中。"
            ),
        },
    }

    out_path = DATA_DIR / "master_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(master, f, ensure_ascii=False, indent=2)

    print(f"Wrote {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    print("CSVs written:", sorted(p.name for p in CSV_DIR.glob("*.csv")))
    print("KPIs:", json.dumps(kpis, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
