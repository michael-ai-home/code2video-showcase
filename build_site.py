#!/usr/bin/env python3
"""Academic Paper Project Homepage v3 Generator (`index.html`).

Reads ONLY `data/master_results.json` and `data/video_manifest.json`.
Re-running `python3 build_master_data.py && python3 package_videos_v3.py && python3 build_site.py`
automatically refreshes all 10 tables, 5 SVG charts, Hero KPIs, and 6 video comparison sections.
"""
import html
import json
from pathlib import Path

SHOWCASE_DIR = Path(__file__).resolve().parent
MASTER = json.load(open(SHOWCASE_DIR / "data/master_results.json", encoding="utf-8"))
VMAT   = json.load(open(SHOWCASE_DIR / "data/video_manifest.json", encoding="utf-8"))


def esc(s):
    return html.escape("" if s is None else str(s))


def fmt_num(v, kind="pct", signed=False):
    if v is None:
        return "—"
    if kind == "pct":
        return f"{v:+.2f}%" if signed else f"{v:.2f}%"
    if kind == "pp":
        return f"{v:+.2f} pp"
    if kind == "f4":
        return f"{v:.4f}"
    if kind == "f2":
        return f"{v:.2f}"
    if kind == "f1":
        return f"{v:.1f}"
    if kind == "int":
        return f"{int(v):,}"
    if kind == "tok":
        return f"{v:,.1f}"
    if kind == "ratio":
        return f"{v:.2f}×"
    return str(v)


def rank_marks(values, higher_better=True):
    """Return {idx: 'best'|'second'} strictly from real numeric values (no artificial Ours bolding)."""
    valid = [(i, v) for i, v in enumerate(values) if isinstance(v, (int, float))]
    if not valid:
        return {}
    uniq = sorted({v for _, v in valid}, reverse=higher_better)
    best_v = uniq[0]
    sec_v = uniq[1] if len(uniq) > 1 else None
    marks = {}
    for i, v in valid:
        if v == best_v:
            marks[i] = "best"
        elif sec_v is not None and v == sec_v:
            marks[i] = "second"
    return marks


def cell_html(val, kind, mark=None, signed=False):
    txt = fmt_num(val, kind, signed=signed)
    if mark == "best":
        return f"<strong>{txt}</strong>"
    if mark == "second":
        return f"<u>{txt}</u>"
    return txt


# =============================================================================
# PURE-SVG CHARTS (Programmatically Generated from master_results.json)
# =============================================================================
def svg_chart1_main_bar():
    rows = [r for r in MASTER["tables"]["table01_main_raw"] if r["status"] == "done" and r["joint"] is not None]
    rows = sorted(rows, key=lambda r: r["joint"])
    w, pad_l, pad_r, pad_t, row_h = 840, 250, 88, 28, 32
    h = pad_t + len(rows) * row_h + 36
    plot_w = w - pad_l - pad_r
    max_v = 80.0
    parts = [f'<svg class="pub-svg" viewBox="0 0 {w} {h}" role="img" aria-label="表 1 主实验综合合格率柱状图">']
    parts.append(f'<text x="{pad_l}" y="16" class="svg-title">PRISM-Fresh400 综合合格率 (Joint = 出片 ∧ 排版通过, 同 27B 底座)</text>')
    for tick in (0, 20, 40, 60, 80):
        x = pad_l + plot_w * tick / max_v
        parts.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{h-26}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{h-10}" text-anchor="middle" class="svg-tick">{tick}%</text>')
    for idx, r in enumerate(rows):
        y = pad_t + idx * row_h + 6
        bw = plot_w * r["joint"] / max_v
        fill = "#047857" if r["is_ours"] else ("#1d4ed8" if "Ours" in r["label"] else ("#0e7490" if r.get("is_partial") else "#64748b"))
        lbl_cls = "svg-lbl-bold" if r["is_ours"] else "svg-lbl"
        short_lbl = r["label"].replace("分层评测，余量续跑中", "分层").replace(" + 排版模块", " +排版")
        parts.append(f'<text x="{pad_l-10}" y="{y+15}" text-anchor="end" class="{lbl_cls}">{esc(short_lbl)}</text>')
        parts.append(f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="20" rx="3" fill="{fill}"/>')
        parts.append(f'<text x="{pad_l + bw + 6:.1f}" y="{y+15}" class="{lbl_cls}">{r["joint"]:.2f}%</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_chart2_layout_uplift():
    rows = [r for r in MASTER["tables"]["table02_same_layout"] if r["status"] == "done" and r.get("raw_joint") is not None]
    w, pad_l, pad_r, pad_t, row_h = 840, 240, 105, 34, 38
    h = pad_t + len(rows) * row_h + 36
    plot_w = w - pad_l - pad_r
    max_v = 80.0
    parts = [f'<svg class="pub-svg" viewBox="0 0 {w} {h}" role="img" aria-label="表 2 原生输出与加装排版模块对比图">']
    parts.append(f'<text x="{pad_l}" y="16" class="svg-title">相同排版模块 (+Layout) 前后综合合格率变化（空心点：原生输出 → 实心点：+Layout）</text>')
    for tick in (0, 20, 40, 60, 80):
        x = pad_l + plot_w * tick / max_v
        parts.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{h-26}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{h-10}" text-anchor="middle" class="svg-tick">{tick}%</text>')
    for idx, r in enumerate(rows):
        y = pad_t + idx * row_h + 18
        x0 = pad_l + plot_w * r["raw_joint"] / max_v
        x1 = pad_l + plot_w * r["joint"] / max_v
        col = "#047857" if r["is_ours"] else ("#0e7490" if r.get("is_partial") else "#1d4ed8")
        lbl_cls = "svg-lbl-bold" if r["is_ours"] else "svg-lbl"
        short_lbl = r["label"].replace("分层评测，余量续跑中", "分层").replace(" + 排版模块", " +排版")
        parts.append(f'<text x="{pad_l-10}" y="{y+4}" text-anchor="end" class="{lbl_cls}">{esc(short_lbl)}</text>')
        parts.append(f'<line x1="{x0:.1f}" y1="{y}" x2="{x1:.1f}" y2="{y}" stroke="{col}" stroke-width="3" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{x0:.1f}" cy="{y}" r="5" fill="#ffffff" stroke="{col}" stroke-width="2"/>')
        parts.append(f'<circle cx="{x1:.1f}" cy="{y}" r="5.5" fill="{col}"/>')
        parts.append(f'<text x="{x0:.1f}" y="{y-9}" text-anchor="middle" class="svg-small">{r["raw_joint"]:.1f}%</text>')
        sign_u = "+" if (r["uplift_pp"] or 0) >= 0 else ""
        parts.append(f'<text x="{max(x0, x1)+10:.1f}" y="{y+4}" class="{lbl_cls}">{r["joint"]:.2f}% ({sign_u}{r["uplift_pp"]:.1f}pp)</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_chart3_pareto():
    """Pareto Scatter: Exact Total Tokens (log x) vs Joint % (both Raw and +Layout points)."""
    rows = [r for r in MASTER["tables"]["table05_cost_pareto"] if r["status"] == "done" and r.get("total_tok")]
    import math
    w, h = 860, 365
    pl, pr, pt, pb = 68, 42, 42, 48
    pw, ph = w - pl - pr, h - pt - pb
    max_tok = max(r["total_tok"] for r in rows)
    x_upper = max(22000, max_tok * 1.65)
    x_min, x_max = math.log10(800), math.log10(x_upper)
    min_y_val = min(
        [r["raw_joint"] for r in rows if r.get("raw_joint") is not None] +
        [r["det_joint"] for r in rows if r.get("det_joint") is not None] + [30.0]
    )
    y_min = max(0.0, math.floor((min_y_val - 6.0) / 10.0) * 10.0)
    y_max = 82.0

    def sx(tok): return pl + pw * (math.log10(tok) - x_min) / (x_max - x_min)
    def sy(val): return pt + ph * (1.0 - (val - y_min) / (y_max - y_min))

    parts = [f'<svg class="pub-svg" viewBox="0 0 {w} {h}" role="img" aria-label="表 5 推理 Token 开销与综合合格率帕累托前沿">']
    parts.append(f'<text x="{pl}" y="20" class="svg-title">单题实测总 Token（对数坐标）vs 综合合格率（圆点：+Layout；菱形：原生输出）</text>')
    # Grid
    yt_start = int(math.ceil(y_min / 10.0) * 10)
    for yt in range(yt_start, 81, 10):
        y = sy(yt)
        parts.append(f'<line x1="{pl}" y1="{y:.1f}" x2="{w-pr}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{pl-10}" y="{y+4:.1f}" text-anchor="end" class="svg-tick">{yt}%</text>')
    xt_cands = [1000, 2000, 4000, 8000, 15000, 30000, 60000, 120000]
    for xt in [t for t in xt_cands if t <= x_upper * 0.96]:
        x = sx(xt)
        parts.append(f'<line x1="{x:.1f}" y1="{pt}" x2="{x:.1f}" y2="{h-pb}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{h-pb+18}" text-anchor="middle" class="svg-tick">{xt:,}</text>')
    parts.append(f'<text x="{pl + pw/2:.1f}" y="{h-8}" text-anchor="middle" class="svg-axis">单题平均总 Token 数（实测均值，对数刻度，越靠左越省）</text>')
    parts.append(f'<text x="16" y="{pt + ph/2:.1f}" text-anchor="middle" transform="rotate(-90 16 {pt + ph/2:.1f})" class="svg-axis">综合合格率 Joint (%)</text>')

    # Highlight Pareto-dominant top-left zone lightly
    ox, oy = sx(rows[0]["total_tok"]), sy(rows[0]["det_joint"])
    parts.append(f'<rect x="{pl}" y="{pt}" width="{ox - pl + 20:.1f}" height="{oy - pt + 14:.1f}" fill="#ecfdf5" opacity="0.55"/>')

    def pick_color(lbl):
        if "Ours" in lbl: return "#047857"
        if "TEA" in lbl: return "#b45309"
        if "SGA" in lbl: return "#7c3aed"
        if "Code2Video" in lbl: return "#1d4ed8"
        if "PIVOT" in lbl: return "#0e7490"
        if "ManimAgent" in lbl: return "#be185d"
        return "#475569"

    def pick_short(lbl):
        for k in ("TEA", "SGA", "Code2Video", "PIVOT", "ManimAgent"):
            if k in lbl:
                return k
        return lbl

    def pick_offset(lbl):
        if "Ours" in lbl: return (12, -20, "start")
        if "TEA" in lbl: return (-12, 12, "end")
        if "SGA" in lbl: return (-8, -26, "middle")
        if "Code2Video" in lbl: return (14, -14, "start")
        if "ManimAgent" in lbl: return (0, -26, "middle")
        if "PIVOT" in lbl: return (-12, -24, "end")
        return (-10, -18, "end")

    # First draw all connectors and markers underneath text labels
    for r in rows:
        col = pick_color(r["label"])
        x = sx(r["total_tok"])
        yd = sy(r["det_joint"]) if r.get("det_joint") is not None else None
        yr = sy(r["raw_joint"]) if r.get("raw_joint") is not None else None
        if not r["is_ours"] and yr is not None and yd is not None:
            parts.append(f'<line x1="{x:.1f}" y1="{yr:.1f}" x2="{x:.1f}" y2="{yd:.1f}" stroke="{col}" stroke-dasharray="4 3" stroke-width="1.5" opacity="0.7"/>')
            parts.append(f'<polygon points="{x:.1f},{yr-6:.1f} {x+6:.1f},{yr:.1f} {x:.1f},{yr+6:.1f} {x-6:.1f},{yr:.1f}" fill="#ffffff" stroke="{col}" stroke-width="2"/>')
        if yd is not None:
            rad = 8 if r["is_ours"] else 6.5
            parts.append(f'<circle cx="{x:.1f}" cy="{yd:.1f}" r="{rad}" fill="{col}" stroke="#ffffff" stroke-width="2"/>')
    # Then draw all labels with crisp white text halos on top
    for r in rows:
        col = pick_color(r["label"])
        x = sx(r["total_tok"])
        yd = sy(r["det_joint"]) if r.get("det_joint") is not None else None
        yr = sy(r["raw_joint"]) if r.get("raw_joint") is not None else None
        short_lbl = pick_short(r["label"])
        if not r["is_ours"] and yr is not None:
            parts.append(f'<text x="{x-10:.1f}" y="{yr+4:.1f}" text-anchor="end" class="svg-small svg-halo" style="fill:{col}">{esc(short_lbl)} 原生 {r["raw_joint"]:.1f}%</text>')
        if yd is not None:
            dx, dy, anc = pick_offset(r["label"])
            cls = "svg-lbl-bold svg-halo" if r["is_ours"] else "svg-lbl svg-halo"
            disp_lbl = r["label"].replace("分层评测，余量续跑中", "分层")
            sub = f'{r["det_joint"]:.2f}% · {r["total_tok"]:,.0f} tok ({r["tok_ratio"]:.2f}×)'
            parts.append(f'<text x="{x+dx:.1f}" y="{yd+dy:.1f}" text-anchor="{anc}" class="{cls}" style="fill:{col}">{esc(disp_lbl)}{"" if r["is_ours"] else " +排版"}</text>')
            parts.append(f'<text x="{x+dx:.1f}" y="{yd+dy+14:.1f}" text-anchor="{anc}" class="svg-small svg-halo">{sub}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_chart4_400_stacked():
    rows = MASTER["tables"]["table06_400_breakdown"]
    w, pl, pr, pt, row_h = 820, 235, 30, 42, 30
    h = pt + len(rows) * row_h + 24
    pw = w - pl - pr
    parts = [f'<svg class="pub-svg" viewBox="0 0 {w} {h}" role="img" aria-label="表 6 400 题结果构成堆叠柱状图">']
    parts.append(f'<text x="{pl}" y="16" class="svg-title">PRISM-Fresh400（N=400 题）绝对题数构成拆解</text>')
    # Legend
    leg = [("#047857", "合格出片 (出片 ∧ 排版通过)"), ("#d97706", "出片但排版失败"), ("#94a3b8", "未出片")]
    lx = pl
    for col, txt in leg:
        parts.append(f'<rect x="{lx}" y="24" width="12" height="10" rx="2" fill="{col}"/>')
        parts.append(f'<text x="{lx+16}" y="33" class="svg-small">{txt}</text>')
        lx += len(txt) * 11 + 38
    for idx, r in enumerate(rows):
        y = pt + idx * row_h + 4
        w1 = pw * r["qualified_n"] / 400.0
        w2 = pw * r["ren_fail_n"] / 400.0
        w3 = pw * r["unren_n"] / 400.0
        cls = "svg-lbl-bold" if r["is_ours"] else "svg-lbl"
        parts.append(f'<text x="{pl-10}" y="{y+14}" text-anchor="end" class="{cls}">{esc(r["label"])}</text>')
        parts.append(f'<rect x="{pl:.1f}" y="{y}" width="{w1:.1f}" height="20" fill="#047857"/>')
        parts.append(f'<rect x="{pl+w1:.1f}" y="{y}" width="{w2:.1f}" height="20" fill="#d97706"/>')
        parts.append(f'<rect x="{pl+w1+w2:.1f}" y="{y}" width="{w3:.1f}" height="20" fill="#cbd5e1"/>')
        if w1 > 34:
            parts.append(f'<text x="{pl+w1/2:.1f}" y="{y+14}" text-anchor="middle" class="svg-inbar">{r["qualified_n"]}</text>')
        if w2 > 28:
            parts.append(f'<text x="{pl+w1+w2/2:.1f}" y="{y+14}" text-anchor="middle" class="svg-inbar">{r["ren_fail_n"]}</text>')
        if w3 > 28:
            parts.append(f'<text x="{pl+w1+w2+w3/2:.1f}" y="{y+14}" text-anchor="middle" class="svg-inbar-dk">{r["unren_n"]}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_chart5_wtl(metric="joint"):
    rows = MASTER["tables"]["table10_paired_wtl"]
    w, pl, pr, pt, row_h = 880, 230, 160, 42, 30
    h = pt + len(rows) * row_h + 22
    pw = w - pl - pr
    title = "逐题配对胜/平/负（综合合格率 Joint，Ours · 一次生成 vs 对手，同批配对）" if metric == "joint" else "逐题配对胜/平/负（空间排版通过率 SpatialPass，Ours vs 对手，同批配对）"
    parts = [f'<svg class="pub-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">']
    parts.append(f'<text x="{pl}" y="16" class="svg-title">{esc(title)}</text>')
    lx = pl
    for col, txt in [("#047857", "仅本文通过 (Ours 胜)"), ("#cbd5e1", "双方平局 (同过或同挂)"), ("#dc2626", "仅对手通过 (对手胜)")]:
        parts.append(f'<rect x="{lx}" y="24" width="12" height="10" rx="2" fill="{col}"/>')
        parts.append(f'<text x="{lx+16}" y="33" class="svg-small">{txt}</text>')
        lx += 165
    for idx, r in enumerate(rows):
        y = pt + idx * row_h + 4
        denom = float(r.get("n") or 400)
        win = r[f"{metric}_win"]
        tie = r[f"{metric}_tie_pass"] + r[f"{metric}_tie_fail"]
        los = r[f"{metric}_loss"]
        dpp = r[f"{metric}_delta_pp"]
        pstr = r[f"{metric}_p_str"]
        sig = "*" if r[f"{metric}_sig"] else ""
        w1, w2, w3 = pw * win / denom, pw * tie / denom, pw * los / denom
        parts.append(f'<text x="{pl-10}" y="{y+14}" text-anchor="end" class="svg-lbl">vs {esc(r["opponent"])}</text>')
        parts.append(f'<rect x="{pl:.1f}" y="{y}" width="{w1:.1f}" height="20" fill="#047857"/>')
        parts.append(f'<rect x="{pl+w1:.1f}" y="{y}" width="{w2:.1f}" height="20" fill="#e2e8f0"/>')
        parts.append(f'<rect x="{pl+w1+w2:.1f}" y="{y}" width="{w3:.1f}" height="20" fill="#dc2626"/>')
        if w1 > 24:
            parts.append(f'<text x="{pl+w1/2:.1f}" y="{y+14}" text-anchor="middle" class="svg-inbar">{win}</text>')
        if w2 > 28:
            parts.append(f'<text x="{pl+w1+w2/2:.1f}" y="{y+14}" text-anchor="middle" class="svg-inbar-dk">{tie}</text>')
        if w3 > 24:
            parts.append(f'<text x="{pl+w1+w2+w3/2:.1f}" y="{y+14}" text-anchor="middle" class="svg-inbar">{los}</text>')
        p_col = "#047857" if (r[f"{metric}_sig"] and dpp > 0) else "#475569"
        parts.append(f'<text x="{pl+pw+8:.1f}" y="{y+14}" class="svg-small" style="fill:{p_col}">{dpp:+.1f}pp (p={pstr}){sig}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_method_flowchart():
    return """
<svg class="pub-svg" viewBox="0 0 920 340" role="img" aria-label="方法原理流程图：确定性排版模块与两轮双信号真实渲染强化学习">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
    <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#047857"/>
    </marker>
  </defs>
  <!-- Offline Training Band -->
  <rect x="12" y="12" width="896" height="196" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>
  <text x="26" y="34" class="svg-title" style="fill:#1d4ed8">离线训练期：两轮部署一致的真实渲染强化学习（Residual RLVR · Clipped-GRPO，离线 VLM 仅用于同档排序）</text>

  <rect x="28" y="54" width="132" height="58" rx="6" fill="#ffffff" stroke="#94a3b8"/>
  <text x="94" y="78" text-anchor="middle" class="svg-lbl-bold">讲义题库 (非测试集)</text>
  <text x="94" y="96" text-anchor="middle" class="svg-small">每题并行采样 K 份代码</text>

  <line x1="160" y1="83" x2="192" y2="83" stroke="#475569" stroke-width="1.5" marker-end="url(#arr)"/>

  <rect x="196" y="48" width="174" height="72" rx="6" fill="#eff6ff" stroke="#1d4ed8"/>
  <text x="283" y="70" text-anchor="middle" class="svg-lbl-bold" style="fill:#1d4ed8">① 确定性排版封装 (det_full)</text>
  <text x="283" y="88" text-anchor="middle" class="svg-small">双语自动折行 + 容器内边距</text>
  <text x="283" y="104" text-anchor="middle" class="svg-small">位似等比视口拟合 s* + AST 检查</text>

  <line x1="370" y1="83" x2="402" y2="83" stroke="#475569" stroke-width="1.5" marker-end="url(#arr)"/>

  <rect x="406" y="48" width="194" height="72" rx="6" fill="#ffffff" stroke="#475569"/>
  <text x="503" y="70" text-anchor="middle" class="svg-lbl-bold">② 真实渲染与双信号校验</text>
  <text x="503" y="88" text-anchor="middle" class="svg-small">Manim 真实出片 + 无豁免场景图审计</text>
  <text x="503" y="104" text-anchor="middle" class="svg-small">抽 4 帧拼图 → 离线 VLM 教学打分 r_vlm</text>

  <line x1="600" y1="83" x2="632" y2="83" stroke="#475569" stroke-width="1.5" marker-end="url(#arr)"/>

  <rect x="636" y="48" width="252" height="72" rx="6" fill="#ecfdf5" stroke="#047857"/>
  <text x="762" y="70" text-anchor="middle" class="svg-lbl-bold" style="fill:#047857">③ 词典序分层奖励 + Clipped-GRPO</text>
  <text x="762" y="88" text-anchor="middle" class="svg-small">硬门槛：出片 ∧ 零裸标记 ∧ det_full 通过</text>
  <text x="762" y="104" text-anchor="middle" class="svg-small">R = 0.50 + 0.50·r_vlm·s_min (未通过≤0.20)</text>

  <!-- Feedback loop arrow -->
  <path d="M 762 120 L 762 166 L 94 166 L 94 114" fill="none" stroke="#1d4ed8" stroke-width="1.5" stroke-dasharray="5 3" marker-end="url(#arr)"/>
  <rect x="290" y="150" width="335" height="28" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="457" y="168" text-anchor="middle" class="svg-small" style="fill:#1d4ed8">组内归一化优势更新 LoRA + KL 正则 → R1 迭代至 R2 最终策略</text>

  <!-- Online Inference Band -->
  <rect x="12" y="226" width="896" height="102" rx="8" fill="#ecfdf5" stroke="#047857" stroke-width="1.5"/>
  <text x="26" y="248" class="svg-title" style="fill:#047857">在线推理期（Ours · 一次生成）：1× 单次前向生成，零 VLM 评审，无需中间试渲染（均值 1,172.4 Token）</text>

  <rect x="28" y="262" width="145" height="50" rx="6" fill="#ffffff" stroke="#047857"/>
  <text x="100" y="284" text-anchor="middle" class="svg-lbl-bold">Markdown 讲义输入</text>
  <text x="100" y="300" text-anchor="middle" class="svg-small">任意 STEM 中英文主题</text>

  <line x1="173" y1="287" x2="215" y2="287" stroke="#047857" stroke-width="1.8" marker-end="url(#arr-g)"/>

  <rect x="219" y="262" width="215" height="50" rx="6" fill="#ffffff" stroke="#047857"/>
  <text x="326" y="284" text-anchor="middle" class="svg-lbl-bold" style="fill:#047857">RLVR 策略模型 (1× 单次生成)</text>
  <text x="326" y="300" text-anchor="middle" class="svg-small">已内化清屏、防碰撞与结构化构图</text>

  <line x1="434" y1="287" x2="476" y2="287" stroke="#047857" stroke-width="1.8" marker-end="url(#arr-g)"/>

  <rect x="480" y="262" width="215" height="50" rx="6" fill="#ffffff" stroke="#047857"/>
  <text x="587" y="284" text-anchor="middle" class="svg-lbl-bold">确定性排版模块 (零额外模型)</text>
  <text x="587" y="300" text-anchor="middle" class="svg-small">自动折行 + 位似缩放 s*（OOB → 0%）</text>

  <line x1="695" y1="287" x2="737" y2="287" stroke="#047857" stroke-width="1.8" marker-end="url(#arr-g)"/>

  <rect x="741" y="262" width="147" height="50" rx="6" fill="#047857"/>
  <text x="814" y="284" text-anchor="middle" class="svg-lbl-white" style="fill:#ffffff">单次渲染出片 MP4</text>
  <text x="814" y="300" text-anchor="middle" class="svg-small-white" style="fill:#ecfdf5">无重绘循环 · 确定可复现</text>
</svg>
"""


def svg_inference_compare():
    return """
<svg class="pub-svg" viewBox="0 0 920 215" role="img" aria-label="多轮推理修补方法与本文单次生成架构对比">
  <rect x="12" y="10" width="896" height="92" rx="7" fill="#fef2f2" stroke="#fecaca"/>
  <text x="26" y="30" class="svg-lbl-bold" style="fill:#991b1b">现有主流多轮推理修补范式（TEA / SGA / Code2Video / PIVOT / ManimAgent）</text>
  <text x="26" y="50" class="svg-small" style="fill:#7f1d1d">首轮写代码 → 中间试渲染 / 干跑审计 → 抽帧交 VLM / 报错日志 → 第 1 轮重写 → 再试渲染 → 第 2 轮重写 → 最终出片</text>
  <rect x="26" y="60" width="110" height="28" rx="4" fill="#ffffff" stroke="#fca5a5"/><text x="81" y="78" text-anchor="middle" class="svg-small">LLM 生成 (R0)</text>
  <text x="148" y="78" class="svg-small">→</text>
  <rect x="164" y="60" width="122" height="28" rx="4" fill="#ffffff" stroke="#fca5a5"/><text x="225" y="78" text-anchor="middle" class="svg-small">中间试渲染 / 审计</text>
  <text x="298" y="78" class="svg-small">→</text>
  <rect x="314" y="60" width="128" height="28" rx="4" fill="#ffffff" stroke="#fca5a5"/><text x="378" y="78" text-anchor="middle" class="svg-small">VLM 审片 / 报错反馈</text>
  <text x="454" y="78" class="svg-small">→</text>
  <rect x="470" y="60" width="120" height="28" rx="4" fill="#ffffff" stroke="#fca5a5"/><text x="530" y="78" text-anchor="middle" class="svg-small">多轮重写 (R1..Rn)</text>
  <text x="602" y="78" class="svg-small">→</text>
  <rect x="618" y="60" width="274" height="28" rx="4" fill="#fee2e2" stroke="#f87171"/><text x="755" y="78" text-anchor="middle" class="svg-small" style="fill:#991b1b">开销放大：2.77× – 11.46× Token + 多次渲染等待</text>

  <rect x="12" y="114" width="896" height="90" rx="7" fill="#ecfdf5" stroke="#a7f3d0"/>
  <text x="26" y="134" class="svg-lbl-bold" style="fill:#047857">本文范式（Ours · 一次生成）：将多轮探索与视觉把关前移至离线训练，推理期单次出片</text>
  <text x="26" y="154" class="svg-small" style="fill:#065f46">1× 模型生成 → 确定性排版封装（毫秒级 CPU）→ 单次直接渲染出片（无需中间试渲染，零推理期 VLM 调用）</text>
  <rect x="26" y="164" width="150" height="28" rx="4" fill="#ffffff" stroke="#047857"/><text x="101" y="182" text-anchor="middle" class="svg-small" style="fill:#047857">RLVR 策略 (1× 生成)</text>
  <text x="188" y="182" class="svg-small" style="fill:#047857">→</text>
  <rect x="204" y="164" width="170" height="28" rx="4" fill="#ffffff" stroke="#047857"/><text x="289" y="182" text-anchor="middle" class="svg-small">确定性排版封装 (ms)</text>
  <text x="386" y="182" class="svg-small" style="fill:#047857">→</text>
  <rect x="402" y="164" width="145" height="28" rx="4" fill="#047857"/><text x="474" y="182" text-anchor="middle" class="svg-lbl-white" style="fill:#ffffff">单次渲染出片</text>
  <rect x="570" y="164" width="322" height="28" rx="4" fill="#d1fae5" stroke="#34d399"/><text x="731" y="182" text-anchor="middle" class="svg-small" style="fill:#065f46">仅 1,172.4 Token/题 · 综合合格率 70.75% (27B) / 85.25% (14B)</text>
</svg>
"""


# =============================================================================
# ALL 10 BOOKTABS TABLES RENDERING (Strict Auto-Bold Best / Auto-Underline 2nd)
# =============================================================================
def build_tables_html():
    T = MASTER["tables"]
    notes = MASTER["notes"]
    blocks = []

    def wrap_table(tid, num, title, csv_name, headers, body_html, takeaway, extra_top="", extra_bottom=""):
        return f"""
<div class="table-block" id="{tid}">
  <div class="table-head">
    <h3>表 {num}：{esc(title)}</h3>
    <a class="csv-btn" href="data/csv/{csv_name}" download>下载 CSV</a>
  </div>
  {extra_top}
  <div class="table-wrap">
    <table class="booktabs">
      <thead><tr>{''.join(f'<th>{h}</th>' for h in headers)}</tr></thead>
      <tbody>{body_html}</tbody>
    </table>
  </div>
  <p class="table-takeaway"><strong>核心结论：</strong>{takeaway}</p>
  {extra_bottom}
</div>"""

    # --- Table 1 ---
    t1 = T["table01_main_raw"]
    # Rank strictly among full N=400 arms so partial-cohort rows (N<400) never distort N=400 best/2nd bolding
    def full_vals(rows, k): return [None if r.get("is_partial") else r[k] for r in rows]
    m1_ren = rank_marks(full_vals(t1, "ren"), True)
    m1_sp  = rank_marks(full_vals(t1, "sp"), True)
    m1_jnt = rank_marks(full_vals(t1, "joint"), True)
    m1_ov  = rank_marks(full_vals(t1, "ov"), False)
    m1_oob = rank_marks(full_vals(t1, "oob"), False)
    m1_td  = rank_marks(full_vals(t1, "utd"), True)
    m1_pv  = rank_marks(full_vals(t1, "upadvc"), True)
    b1 = []
    for i, r in enumerate(t1):
        tr_cls = ' class="row-ours"' if r["is_ours"] else (' class="row-running"' if r["status"] != "done" else "")
        if r["status"] != "done":
            b1.append(f'<tr{tr_cls}><td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td><td>{esc(r["rounds"])}</td><td colspan="8" class="td-running">{esc(r["note"] or "运行中（今晚补跑）")}</td></tr>')
        else:
            b1.append(f"""<tr{tr_cls}>
              <td>{esc(r["label"])}{f' <span class="fn-mark" title="{esc(r["note"])}">*</span>' if r["note"] else ''}</td>
              <td>{esc(r["venue"])}</td><td>{esc(r["rounds"])}</td>
              <td class="num">{cell_html(r["ren"], "pct", m1_ren.get(i))}</td>
              <td class="num">{cell_html(r["sp"], "pct", m1_sp.get(i))}</td>
              <td class="num">{cell_html(r["joint"], "pct", m1_jnt.get(i))}</td>
              <td class="num">{cell_html(r["ov"], "pct", m1_ov.get(i))}</td>
              <td class="num">{cell_html(r["oob"], "pct", m1_oob.get(i))}</td>
              <td class="num">{cell_html(r["utd"], "f4", m1_td.get(i))}</td>
              <td class="num">{cell_html(r["upadvc"], "f4", m1_pv.get(i))}</td>
              <td class="num">{fmt_num(r["sgeom"], "f2")}</td>
            </tr>""")
    blocks.append(wrap_table(
        "table-1", 1, "主实验：原生输出对比（SenseNova-27B 同底座，PRISM-Fresh400，N=400）", "table01_main_raw.csv",
        ["方法", "出处", "推理方式", "真实出片率 ↑", "空间通过率 ↑", "综合合格率 ↑", "重叠率 ↓", "出界率 ↓", "uTD ↑", "uPADVC ↑", "实质图形数"],
        "".join(b1),
        f"在统一 27B 底座上，Ours · 一次生成以 70.75% 综合合格率（283/400）与 84.00% 空间通过率大幅领先原生多轮基线（较基座 +47.50 pp，较最强原生基线 SGA +23.75 pp，p &lt; 10⁻¹⁰），且无需任何推理期试渲染。*注：{esc(notes['sga_footnote'])}",
        extra_bottom=f'<div class="chart-card">{svg_chart1_main_bar()}</div>',
    ))

    # --- Table 2 ---
    t2 = T["table02_same_layout"]
    m2_jnt = rank_marks(full_vals(t2, "joint"), True)
    m2_ren = rank_marks(full_vals(t2, "ren"), True)
    m2_sp  = rank_marks(full_vals(t2, "sp"), True)
    m2_ov  = rank_marks(full_vals(t2, "ov"), False)
    m2_td  = rank_marks(full_vals(t2, "utd"), True)
    m2_pv  = rank_marks(full_vals(t2, "upadvc"), True)
    b2 = []
    for i, r in enumerate(t2):
        tr_cls = ' class="row-ours"' if r["is_ours"] else (' class="row-running"' if r["status"] != "done" else "")
        if r["status"] != "done":
            b2.append(f'<tr{tr_cls}><td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td><td colspan="10" class="td-running">{esc(r["note"] or "运行中（今晚补跑）")}</td></tr>')
        else:
            b2.append(f"""<tr{tr_cls}>
              <td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td>
              <td class="num">{fmt_num(r.get("raw_joint"), "pct")}</td>
              <td class="num">{cell_html(r["joint"], "pct", m2_jnt.get(i))}</td>
              <td class="num">{fmt_num(r.get("uplift_pp"), "pp")}</td>
              <td class="num">{cell_html(r["ren"], "pct", m2_ren.get(i))}</td>
              <td class="num">{cell_html(r["sp"], "pct", m2_sp.get(i))}</td>
              <td class="num">{cell_html(r["ov"], "pct", m2_ov.get(i))}</td>
              <td class="num">{cell_html(r["utd"], "f4", m2_td.get(i))}</td>
              <td class="num">{cell_html(r["upadvc"], "f4", m2_pv.get(i))}</td>
              <td class="num">{esc(r.get("p_sp_vs_ours", "—"))}</td>
              <td class="num">{esc(r.get("p_joint_vs_ours", "—"))}</td>
            </tr>""")
    blocks.append(wrap_table(
        "table-2", 2, "相同排版模块下的对比（所有方法均加装相同确定性排版模块 +Layout，N=400）", "table02_same_layout.csv",
        ["方法", "出处", "原生合格率", "+Layout 合格率 ↑", "排版提升", "真实出片率 ↑", "空间通过率 ↑", "重叠率 ↓", "uTD ↑", "uPADVC ↑", "p(SP)", "p(Joint)"],
        "".join(b2),
        "即便将本文确定性排版模块作为通用组件加装到全部对手，所有多轮方法均获得 +18.5 至 +34.0 pp 提升（验证该模块通用价值）；在完全公平的 +Layout 条件下，Ours · 一次生成仍在空间通过率上显著领先全部 3 篇已完测顶会方法（84.00% vs 75.00%–77.75%，均 p &lt; 0.025），重叠率压至最低（13.75%），且综合合格率（70.75%）与 uTD（0.5176）均居首位（注：与 Code2Video R2 +Layout 的 +2.50 pp Joint 差距在 N=400 上未达显著性 p=0.4713，但推理总 Token 节省 11.46×）。",
        extra_bottom=f'<div class="chart-card">{svg_chart2_layout_uplift()}</div>',
    ))

    # --- Table 3 ---
    t3 = T["table03_ablation_27b_14b"]
    b3 = []
    for bb in ("SenseNova-27B", "PRISM-SFT-14B"):
        sub = [r for r in t3 if r["backbone"] == bb]
        m_ren = rank_marks([r["ren"] for r in sub], True)
        m_sp  = rank_marks([r["sp"] for r in sub], True)
        m_jnt = rank_marks([r["joint"] for r in sub], True)
        m_ov  = rank_marks([r["ov"] for r in sub], False)
        m_td  = rank_marks([r["utd"] for r in sub], True)
        m_pv  = rank_marks([r["upadvc"] for r in sub], True)
        for i, r in enumerate(sub):
            tr_cls = ' class="row-ours"' if r["is_ours"] else (' class="row-group-start"' if i == 0 else "")
            b3.append(f"""<tr{tr_cls}>
              <td>{esc(bb) if i == 0 else ''}</td><td>{esc(r["label"])}</td>
              <td class="num">{fmt_num(r["exec"], "pct")}</td>
              <td class="num">{cell_html(r["ren"], "pct", m_ren.get(i))}</td>
              <td class="num">{cell_html(r["sp"], "pct", m_sp.get(i))}</td>
              <td class="num">{cell_html(r["joint"], "pct", m_jnt.get(i))}</td>
              <td class="num">{cell_html(r["ov"], "pct", m_ov.get(i))}</td>
              <td class="num">{fmt_num(r["oob"], "pct")}</td>
              <td class="num">{cell_html(r["utd"], "f4", m_td.get(i))}</td>
              <td class="num">{cell_html(r["upadvc"], "f4", m_pv.get(i))}</td>
              <td class="num">{fmt_num(r["sgeom"], "f2")}</td>
            </tr>""")
    blocks.append(wrap_table(
        "table-3", 3, "消融实验：双底座四阶段递增（SenseNova-27B 与 PRISM-SFT-14B，N=400）", "table03_ablation_27b_14b.csv",
        ["模型底座", "阶段配置", "可执行率", "真实出片率 ↑", "空间通过率 ↑", "综合合格率 ↑", "重叠率 ↓", "出界率 ↓", "uTD ↑", "uPADVC ↑", "实质图形数"],
        "".join(b3),
        "两条独立底座均呈现一致的三段式增益：① 确定性排版将出界率直接清零（32%–36.5% → 0.00%），空间通过率跃升 +29.0 / +35.25 pp；② 两轮残差 RLVR 在排版之上继续显著拉升真实出片率与空间通过率（27B Joint 45.50% → 70.75%, p=2.9e-15；14B Joint 77.75% → 85.25%, p=0.0016）；③ 引入离线 VLM 双信号后，27B 重叠率从 16.25% 降至 13.75%、14B 实质图形数由 2.45 回升至 3.11，有效抑制纯符号奖励的图形萎缩。",
    ))

    # --- Table 4 ---
    t4 = T["table04_cross_benchmark"]
    b4 = []
    for bench in ("MMMC-117", "TEB-240"):
        for bb in ("SenseNova-27B", "PRISM-SFT-14B"):
            sub = [r for r in t4 if r["benchmark"] == bench and r["backbone"] == bb]
            m_ren = rank_marks([r["ren"] for r in sub], True)
            m_sp  = rank_marks([r["sp"] for r in sub], True)
            m_jnt = rank_marks([r["joint"] for r in sub], True)
            m_pv  = rank_marks([r["upadvc"] for r in sub], True)
            for i, r in enumerate(sub):
                tr_cls = ' class="row-ours"' if r["is_ours"] else (' class="row-group-start"' if i == 0 else "")
                b4.append(f"""<tr{tr_cls}>
                  <td>{esc(f"{bench} (N={r['n']})") if i == 0 else ''}</td>
                  <td>{esc(bb) if i == 0 else ''}</td>
                  <td>{esc(r["label"])}</td>
                  <td class="num">{cell_html(r["ren"], "pct", m_ren.get(i))}</td>
                  <td class="num">{cell_html(r["sp"], "pct", m_sp.get(i))}</td>
                  <td class="num">{cell_html(r["joint"], "pct", m_jnt.get(i))}</td>
                  <td class="num">{fmt_num(r["ov"], "pct")}</td>
                  <td class="num">{fmt_num(r["utd"], "f4")}</td>
                  <td class="num">{cell_html(r["upadvc"], "f4", m_pv.get(i))}</td>
                  <td class="num">{fmt_num(r["delta_vs_base_det_pp"], "pp") if r["delta_vs_base_det_pp"] is not None else "—"}</td>
                  <td class="num">{esc(r["p_vs_base_det"])}</td>
                </tr>""")
    blocks.append(wrap_table(
        "table-4", 4, "不同模型底座上的跨基准零样本泛化结果（MMMC-117 与 TEB-240，未在目标基准微调）", "table04_cross_benchmark.csv",
        ["外部基准", "底座", "方法", "真实出片率 ↑", "空间通过率 ↑", "综合合格率 ↑", "重叠率 ↓", "uTD ↑", "uPADVC ↑", "ΔJoint vs +排版", "McNemar p"],
        "".join(b4),
        "在更具挑战性的长讲义基准 MMMC-117 上，双信号 RLVR 展现出最强跨域优势：14B 综合合格率达 58.97%（较基座 +排版 +11.97 pp），27B 达 23.93%（较无视觉奖励对照 R2-B1 的 11.11% 显著提升 +12.82 pp，p=0.0059，验证视觉信号防过拟合作用）。在英文短定理基准 TEB-240 上，27B 双信号版稳步提升至 28.75%（+5.42 pp vs +排版），但 14B 仅加排版（65.00%）略高于 14B 双信号版（60.83%，p=0.368 无显著差异）——我们如实加粗最高值并保留该边界现象。",
    ))

    # --- Table 5 ---
    t5 = T["table05_cost_pareto"]
    m5_tok = rank_marks([r["total_tok"] for r in t5], False)
    m5_gpu = rank_marks([r["gpu_sec"] for r in t5], False)
    m5_rj  = rank_marks([r["raw_joint"] for r in t5], True)
    m5_dj  = rank_marks([r["det_joint"] for r in t5], True)
    b5 = []
    for i, r in enumerate(t5):
        tr_cls = ' class="row-ours"' if r["is_ours"] else (' class="row-running"' if r["status"] != "done" else "")
        if r["status"] != "done":
            b5.append(f'<tr{tr_cls}><td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td><td colspan="10" class="td-running">{esc(r["note"] or "运行中（今晚补跑）")}</td></tr>')
        else:
            b5.append(f"""<tr{tr_cls}>
              <td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td>
              <td class="num">{fmt_num(r["llm_calls"], "f2")}</td>
              <td class="num">{fmt_num(r["vlm_calls"], "f2")}</td>
              <td class="num">{fmt_num(r["renders"], "f2")}</td>
              <td class="num">{fmt_num(r["prompt_tok"], "tok")}</td>
              <td class="num">{fmt_num(r["comp_tok"], "tok")}</td>
              <td class="num">{cell_html(r["total_tok"], "tok", m5_tok.get(i))}</td>
              <td class="num">{fmt_num(r["tok_ratio"], "ratio")}</td>
              <td class="num">{cell_html(r["gpu_sec"], "f1", m5_gpu.get(i))}s</td>
              <td class="num">{cell_html(r["raw_joint"], "pct", m5_rj.get(i))}</td>
              <td class="num">{cell_html(r["det_joint"], "pct", m5_dj.get(i))}</td>
            </tr>""")
    blocks.append(wrap_table(
        "table-5", 5, "推理开销与质量帕累托对比（PRISM-Fresh400，N=400 逐样本实测 Token）", "table05_cost_pareto.csv",
        ["方法", "出处", "LLM 调用", "VLM 调用", "中间试渲染", "输入 Token", "输出 Token", "实测总 Token ↓", "Token 倍率", "GPU 秒 ↓", "原生合格率 ↑", "+Layout 合格率 ↑"],
        "".join(b5),
        f"Ours · 一次生成单题仅消耗 1,172.4 Token（无需任何中间试渲染与 VLM 调用），分别为 TEA 的 1/2.77、SGA 的 1/5.44、Code2Video R2 的 1/11.46，却取得最高的 70.75% 综合合格率与 84.00% 空间通过率。注：{esc(notes['cost_footnote'])}",
        extra_bottom=f'<div class="chart-card">{svg_chart3_pareto()}</div>',
    ))

    # --- Table 6 ---
    t6 = T["table06_400_breakdown"]
    m6_q = rank_marks([r["qualified_n"] for r in t6], True)
    m6_ov = rank_marks([r["ov_n"] for r in t6], False)
    b6 = []
    for i, r in enumerate(t6):
        tr_cls = ' class="row-ours"' if r["is_ours"] else ""
        b6.append(f"""<tr{tr_cls}>
          <td>{esc(r["label"])}</td>
          <td class="num">{cell_html(r["qualified_n"], "int", m6_q.get(i))} ({r["qualified_pct"]:.2f}%)</td>
          <td class="num">{r["ren_fail_n"]} ({r["ren_fail_pct"]:.2f}%)</td>
          <td class="num">{r["unren_n"]} ({r["unren_pct"]:.2f}%)</td>
          <td class="num">{cell_html(r["ov_n"], "int", m6_ov.get(i))}</td>
          <td class="num">{r["oob_n"]}</td>
          <td class="num">{r["lk_n"]}</td>
          <td class="num">{r["markup_n"]}</td>
        </tr>""")
    blocks.append(wrap_table(
        "table-6", 6, "400 题结果构成精细拆解（出片且排版通过 / 出片但排版失败 / 未出片）", "table06_400_breakdown.csv",
        ["方法", "合格出片 (Joint) ↑", "出片但排版失败 ↓", "未出片 ↓", "重叠题数 ↓", "出界题数 ↓", "容器溢出 ↓", "裸标记题数 ↓"],
        "".join(b6),
        "绝对题数拆解直观揭示两类瓶颈：多轮推理方法虽将出片推至 350–351/400，但原生状态下仍有 161–224 题出片却排版不合格；加装排版后仍剩 78–89 题排版失败。本文 27B 版将「出片但排版失败」压至 60 题（重叠 55 题、裸标记 4 题），14B 版进一步达 341/400 合格出片（仅 39 题排版失败）。",
        extra_bottom=f'<div class="chart-card">{svg_chart4_400_stacked()}</div>',
    ))

    # --- Table 7 (Expanded N=100 Stratified Blind Visual Audit + N=24 Archive) ---
    t7 = T["table07_blind_audit"]
    t7_meta = T.get("table07_blind_meta") or {}
    t7_arch = T.get("table07_blind24_archive")
    m7_sw = rank_marks([r["solo_wins"] for r in t7], True)
    m7_or = rank_marks([r["overall_ren"] for r in t7], True)
    m7_oa = rank_marks([r["overall_all"] for r in t7], True)
    m7_co = rank_marks([r["correct_ren"] for r in t7], True)
    m7_rd = rank_marks([r["readab_ren"] for r in t7], True)
    m7_ae = rank_marks([r["aesthet_ren"] for r in t7], True)
    m7_pd = rank_marks([r["pedagogy_ren"] for r in t7], True)
    m7_so = rank_marks([r["severe_overlap_n"] for r in t7], False)
    m7_bg = rank_marks([r.get("bogus_geom_n") for r in t7], False)
    b7 = []
    for i, r in enumerate(t7):
        tr_cls = ' class="row-ours"' if r["is_ours"] else ""
        sw_extra = f' <span style="color:var(--muted);font-size:11px">({r["solo_wins_diagram"]}图/{r["solo_wins_ppt"]}文)</span>' if r.get("solo_wins_diagram") is not None else ""
        b7.append(f"""<tr{tr_cls}>
          <td>{esc(r["label"])}</td>
          <td class="num">{r["rendered_n"]}/{r["n"]}</td>
          <td class="num">{cell_html(r["solo_wins"], "int", m7_sw.get(i))}{sw_extra}</td>
          <td class="num">{cell_html(r["overall_ren"], "f2", m7_or.get(i))}</td>
          <td class="num">{cell_html(r["overall_all"], "f2", m7_oa.get(i))}</td>
          <td class="num">{cell_html(r["correct_ren"], "f2", m7_co.get(i))}</td>
          <td class="num">{fmt_num(r.get("complete_ren"), "f2")}</td>
          <td class="num">{cell_html(r["readab_ren"], "f2", m7_rd.get(i))}</td>
          <td class="num">{fmt_num(r.get("graph_rel_ren"), "f2")}</td>
          <td class="num">{cell_html(r["aesthet_ren"], "f2", m7_ae.get(i))}</td>
          <td class="num">{fmt_num(r["dynamics_ren"], "f2")}</td>
          <td class="num">{cell_html(r["pedagogy_ren"], "f2", m7_pd.get(i))}</td>
          <td class="num">{cell_html(r["severe_overlap_n"], "int", m7_so.get(i))}</td>
          <td class="num">{cell_html(r.get("bogus_geom_n"), "int", m7_bg.get(i))}</td>
          <td class="num">{r.get("raw_markup_n", 0)}</td>
          <td class="num">{r["ppt_text_only_n"]}</td>
        </tr>""")

    extra_t7 = ""
    if t7_meta.get("paired_stats") and t7_meta.get("stratified"):
        ps7 = t7_meta["paired_stats"]
        st7 = t7_meta["stratified"]
        q4 = st7["by_quartile"]["Q4"]
        disj24 = st7["overlap_sensitivity"]["disjoint_from_blind24"]
        disj_demo = st7["overlap_sensitivity"]["disjoint_from_showcase_demos"]
        p_lines = []
        for opp_k, opp_n in [("Ours_R2B2_det_vs_TEA_R2_det", "TEA R2"), ("Ours_R2B2_det_vs_SGA_R2_det", "SGA R2"), ("Ours_R2B2_det_vs_C2V_R2_det", "Code2Video R2")]:
            if opp_k in ps7:
                a = ps7[opp_k]["all_n"]
                b = ps7[opp_k]["both_rendered"]
                p_lines.append(
                    f"<li><strong>vs {opp_n} +排版</strong>：全题 N={a['n']} 均差 {a['mean_diff']:+.2f}（95% CI [{a['ci95'][0]:+.2f}, {a['ci95'][1]:+.2f}]，Wilcoxon p={a['wilcoxon_p']:.3f}，Sign p={a['sign_test_p']:.3f}）；"
                    f"双出片配对 N={b['n']} 均差 <strong>{b['mean_diff']:+.2f}</strong>（95% CI [{b['ci95'][0]:+.2f}, {b['ci95'][1]:+.2f}]，Wilcoxon p={b['wilcoxon_p']:.3f}）</li>"
                )
        extra_t7 += f"""
<div class="card-box" style="margin-top:12px;font-size:13px">
  <h4 style="margin:0 0 6px;font-size:14px">N={t7[0]['n']} 盲审配对统计检验、分桶亮点与去重叠敏感性</h4>
  <ul style="margin:0 0 6px 18px;padding:0;line-height:1.6">{''.join(p_lines)}</ul>
  <p style="margin:0;color:var(--ink-2);line-height:1.6">
    <strong>高难子集 Q4（N=25）：</strong>Ours 独胜 <strong>{q4['solo_wins']['Ours_R2B2_det']}/25</strong>（TEA {q4['solo_wins']['TEA_R2_det']} / SGA {q4['solo_wins']['SGA_R2_det']} / Code2Video {q4['solo_wins']['C2V_R2_det']}），全题均分 <strong>{q4['overall_all']['Ours_R2B2_det']:.2f}</strong> 领先全部对手（2.86–3.17）。<br/>
    <strong>去重叠稳健性：</strong>剔除与原 N=24 重合的 7 题后（N={disj24['n']}），Ours 仍独胜 <strong>{disj24['solo_wins']['Ours_R2B2_det']} 题</strong>（vs 12/9/6）；剔除与展示页重合的 4 题后（N={disj_demo['n']}），Ours 独胜 <strong>{disj_demo['solo_wins']['Ours_R2B2_det']} 题</strong>（vs 12/9/6）。
  </p>
</div>"""

    if t7_arch:
        b7a = "".join(
            f'<tr{" class=\"row-ours\"" if r["is_ours"] else ""}><td>{esc(r["label"])}</td><td class="num">{r["rendered_n"]}/{r["n"]}</td>'
            f'<td class="num">{r["solo_wins"]}</td><td class="num">{fmt_num(r["overall_ren"], "f2")}</td><td class="num">{fmt_num(r["overall_all"], "f2")}</td>'
            f'<td class="num">{fmt_num(r["readab_ren"], "f2")}</td><td class="num">{fmt_num(r["aesthet_ren"], "f2")}</td><td class="num">{fmt_num(r["pedagogy_ren"], "f2")}</td>'
            f'<td class="num">{r["severe_overlap_n"]}</td><td class="num">{r["ppt_text_only_n"]}</td></tr>'
            for r in t7_arch
        )
        extra_t7 += f"""
<details class="glossary" style="margin-top:10px;margin-bottom:0">
  <summary>历史归档：早期 N=24 盲审对照表（点击展开）</summary>
  <div class="table-wrap" style="margin-top:8px">
    <table class="booktabs">
      <thead><tr><th>方法</th><th class="num">已出片</th><th class="num">独胜</th><th class="num">已渲染均分</th><th class="num">全题均分</th><th class="num">可读性</th><th class="num">美观度</th><th class="num">教学清晰度</th><th class="num">严重重叠</th><th class="num">纯文字页</th></tr></thead>
      <tbody>{b7a}</tbody>
    </table>
  </div>
</details>"""

    ours7 = next(r for r in t7 if r["is_ours"])
    rivals7_wins = sum(r["solo_wins"] for r in t7 if not r["is_ours"])
    t7_takeaway = (
        f"在 N={ours7['n']}（50 EN + 50 ZH，Q1–Q4 均衡）分层匿名盲审中，Ours · 一次生成斩获 <strong>{ours7['solo_wins']}/{ours7['n']} 题独胜</strong>"
        f"（其中 {ours7['solo_wins_diagram']}/{ours7['solo_wins']} = {ours7['solo_wins_diagram']/max(1,ours7['solo_wins'])*100:.1f}% 为实图动画、仅 {ours7['solo_wins_ppt']} 题为纯文字页），"
        f"超过三家多轮顶会基线独胜之和（{ours7['solo_wins']} vs {rivals7_wins}，平局 {t7_meta.get('tie_n', 0)} 题）；"
        f"在成功出片样本上综合均分（{ours7['overall_ren']:.2f}）、正确性（{ours7['correct_ren']:.2f}）、可读性（{ours7['readab_ren']:.2f}）、美观度（{ours7['aesthet_ren']:.2f}）与教学清晰度（{ours7['pedagogy_ren']:.2f}）全部居首，"
        f"错图率降至 1/85（1.2%，仅为对手 6–7 题的 1/6），零裸标记（0/85），严重重叠最低（19/85）。"
        f"同时如实报告权衡：因 1× 单次生成比多轮重试少出片 3–4 题（85 vs 88–89），未出片计 0 的全题均分为 {ours7['overall_all']:.2f}（vs 对手 3.16–3.29，Wilcoxon p ≥ 0.53 无显著差异），且纯文字页略多（37 vs 32–33）。"
        f"注：{esc(notes['blind_footnote'])}"
    )
    blocks.append(wrap_table(
        "table-7", 7, f"扩大分层独立视觉盲审评测（相同排版模块四方法匿名打分，N={t7[0]['n']}）", "table07_blind_audit.csv",
        ["方法", "已出片", "独胜 (图/文) ↑", "已渲染均分 ↑", "全题均分 ↑", "正确 ↑", "完整", "可读 ↑", "图相关", "美观 ↑", "动态", "教学 ↑", "重重叠 ↓", "错图 ↓", "裸标记 ↓", "纯文页"],
        "".join(b7),
        t7_takeaway,
        extra_bottom=extra_t7,
    ))

    # --- Table 8 ---
    t8 = T["table08_oss_models"]
    m8_dj = rank_marks([r["det_joint"] for r in t8], True)
    m8_ds = rank_marks([r["det_sp"] for r in t8], True)
    m8_pv = rank_marks([r["det_upadvc"] for r in t8], True)
    b8 = []
    for i, r in enumerate(t8):
        tr_cls = ' class="row-ours"' if r["is_ours"] else (' class="row-running"' if r["status"] != "done" else "")
        if r["status"] != "done":
            b8.append(f"""<tr{tr_cls}>
              <td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td><td>{esc(r["params"])}</td>
              <td class="num">—</td><td class="num">{fmt_num(r["raw_sp"], "pct")}</td><td class="num">—</td>
              <td class="num">—</td><td class="num">{fmt_num(r["det_sp"], "pct")}</td>
              <td colspan="4" class="td-running">{esc(r["note"])}</td>
            </tr>""")
        else:
            b8.append(f"""<tr{tr_cls}>
              <td>{esc(r["label"])}</td><td>{esc(r["venue"])}</td><td>{esc(r["params"])}</td>
              <td class="num">{fmt_num(r["raw_ren"], "pct")}</td>
              <td class="num">{fmt_num(r["raw_sp"], "pct")}</td>
              <td class="num">{fmt_num(r["raw_joint"], "pct")}</td>
              <td class="num">{fmt_num(r["det_ren"], "pct")}</td>
              <td class="num">{cell_html(r["det_sp"], "pct", m8_ds.get(i))}</td>
              <td class="num">{cell_html(r["det_joint"], "pct", m8_dj.get(i))}</td>
              <td class="num">{fmt_num(r["det_utd"], "f4")}</td>
              <td class="num">{cell_html(r["det_upadvc"], "f4", m8_pv.get(i))}</td>
              <td class="num">{fmt_num(r["det_sgeom"], "f2")}</td>
            </tr>""")
    pc9b_takeaway = (
        "PrismaCoder-9B 经 AST 具体场景类选择修复后真实出片率达 87.50%（350/400），但无强化学习空间约束时原生重叠率高达 68.25%（Raw 合格率 17.25%），加装相同排版模块后合格率升至 49.00%，仍显著落后 Ours-27B -21.75 pp（p=8.8e-10）与 Ours-14B -36.25 pp（p=2.1e-28）。"
        if MASTER["kpis"].get("pc9b_done") else ""
    )
    blocks.append(wrap_table(
        "table-8", 8, "开源代码与视觉代码模型横向对比（Raw 与 +Layout，PRISM-Fresh400，N=400）", "table08_oss_models.csv",
        ["开源模型", "出处", "参数量", "Raw 出片", "Raw 空间", "Raw 合格", "+Layout 出片", "+Layout 空间 ↑", "+Layout 合格 ↑", "uTD ↑", "uPADVC ↑", "实质图形数"],
        "".join(b8),
        f"本文方法在两个参数尺度上均取得显著优势：Ours-14B 达到 85.25% 综合合格率与 0.2057 uPADVC，Ours-27B 达到 70.75% 与 0.1661 uPADVC。{pc9b_takeaway}JanusCoder-14B +Layout 虽因极少绘制图形（实质图形 1.32 个、uPADVC 仅 0.0495）拿到 70.25% 合格率，但画面高度偏文字幻灯片；Qwen3-Coder-30B 出片率偏低（68.00%）。注：{esc(notes['prismacoder_footnote'])}",
    ))

    # --- Table 9 ---
    t9 = T["table09_lang_complexity"]
    b9 = []
    for r in t9:
        jvals = [r["base_raw_joint"], r["base_det_joint"], r["tea_det_joint"], r["sga_det_joint"], r["c2v_det_joint"], r["ours_det_joint"]]
        mj = rank_marks(jvals, True)
        b9.append(f"""<tr>
          <td>{esc(r["bucket"])}</td><td class="num">{r["n"]}</td>
          <td class="num">{cell_html(jvals[0], "pct", mj.get(0))}</td>
          <td class="num">{cell_html(jvals[1], "pct", mj.get(1))}</td>
          <td class="num">{cell_html(jvals[2], "pct", mj.get(2))}</td>
          <td class="num">{cell_html(jvals[3], "pct", mj.get(3))}</td>
          <td class="num">{cell_html(jvals[4], "pct", mj.get(4))}</td>
          <td class="num row-ours-cell">{cell_html(jvals[5], "pct", mj.get(5))}</td>
          <td class="num row-ours-cell"><strong>{r["ours_det_sp"]:.2f}%</strong></td>
        </tr>""")
    blocks.append(wrap_table(
        "table-9", 9, "按语言（中/英文）与复杂度分位（Q1–Q4）分桶分析（综合合格率 Joint %，N=400）", "table09_lang_complexity.csv",
        ["测试子集", "题数", "原始基座", "基座 +排版", "TEA +排版", "SGA +排版", "Code2Video +排版", "Ours 合格率 ↑", "Ours 空间通过率"],
        "".join(b9),
        "Ours · 一次生成在中文（69.50%）与英文（72.00%）双语子集上均居第一；尤其在最高难度分位 Q4（N=100）上达到 74.00%，领先 Code2Video +Layout +7.00 pp、TEA +Layout +11.00 pp、SGA +Layout +16.00 pp，说明训练内化的排版与构图能力在复杂多元素题目上优势更突出。",
    ))

    # --- Table 10 ---
    t10 = T["table10_paired_wtl"]
    b10 = []
    for r in t10:
        jc = f"[{r['joint_ci95'][0]:+.1f}, {r['joint_ci95'][1]:+.1f}]" if r["joint_ci95"] else "—"
        sc = f"[{r['sp_ci95'][0]:+.1f}, {r['sp_ci95'][1]:+.1f}]" if r["sp_ci95"] else "—"
        jsig = ' class="sig-pos"' if (r["joint_sig"] and r["joint_delta_pp"] > 0) else ""
        ssig = ' class="sig-pos"' if (r["sp_sig"] and r["sp_delta_pp"] > 0) else ""
        n_txt = f"{r['n']}*" if r.get("is_partial") else str(r["n"])
        b10.append(f"""<tr>
          <td>vs {esc(r["opponent"])}</td>
          <td class="num">{n_txt}</td>
          <td class="num">{r["joint_win"]} / {r["joint_tie_pass"]}+{r["joint_tie_fail"]} / {r["joint_loss"]}</td>
          <td class="num"{jsig}>{r["joint_delta_pp"]:+.2f} pp</td>
          <td class="num">{jc}</td>
          <td class="num"{jsig}>{r["joint_p_str"]}</td>
          <td class="num">{r["sp_win"]} / {r["sp_tie_pass"]}+{r["sp_tie_fail"]} / {r["sp_loss"]}</td>
          <td class="num"{ssig}>{r["sp_delta_pp"]:+.2f} pp</td>
          <td class="num">{sc}</td>
          <td class="num"{ssig}>{r["sp_p_str"]}</td>
        </tr>""")
    wtl_chart = f"""
<div class="chart-card">
  <div class="chart-toggle">
    <button type="button" class="mini-btn active" onclick="showWtlChart('joint', this)">综合合格率 (Joint)</button>
    <button type="button" class="mini-btn" onclick="showWtlChart('sp', this)">空间排版通过率 (SpatialPass)</button>
  </div>
  <div id="wtl-chart-joint">{svg_chart5_wtl('joint')}</div>
  <div id="wtl-chart-sp" style="display:none">{svg_chart5_wtl('sp')}</div>
</div>"""
    blocks.append(wrap_table(
        "table-10", 10, "逐题配对胜/平/负统计与显著性检验（Ours · 一次生成 vs 各基线，同批配对双侧 McNemar 精确检验）", "table10_paired_wtl.csv",
        ["对比对象", "配对题数 N", "Joint 胜/同过+同挂/负", "Joint 净差", "95% CI", "McNemar p", "SP 胜/同过+同挂/负", "SP 净差", "95% CI", "McNemar p"],
        "".join(b10),
        "逐题配对检验严格区分「统计显著胜出」与「数值占优」（凡 N&lt;400 标 * 者均为同批分层配对 ID 严格对齐检验）：面对原生基线、基座 +Layout 及 PrismaCoder-9B（Raw/+Layout），Ours 在 Joint 与 SP 两项指标上均达极高显著性（p &lt; 10⁻⁹）；面对加装相同排版模块的 TEA / SGA / Code2Video，Ours 在空间通过率上全部统计显著胜出（p=0.0004 / 0.0010 / 0.0248），在综合合格率上保持 +2.50 至 +5.25 pp 数值领先（p=0.092–0.471），同时将推理 Token 削减 2.77×–11.46×。",
        extra_bottom=wtl_chart,
    ))

    return "\n".join(blocks)


def build_related_work_html():
    rows = []
    for r in MASTER["related_work"]:
        links = []
        if r["paper"]:
            links.append(f'<a href="{esc(r["paper"])}" target="_blank" rel="noopener">论文</a>')
        if r["github"]:
            links.append(f'<a href="{esc(r["github"])}" target="_blank" rel="noopener">GitHub</a>')
        link_html = " · ".join(links) if links else "—"
        st_cls = ' class="td-running"' if "运行中" in r["status"] or "重测中" in r["status"] else ""
        rows.append(f"""<tr>
          <td><strong>{esc(r["name"])}</strong></td>
          <td>{esc(r["venue"])}</td>
          <td>{link_html}</td>
          <td>{esc(r["oss"])}</td>
          <td>{esc(r["comparable"])}</td>
          <td{st_cls}>{esc(r["status"])}</td>
          <td>{esc(r["diff"])}</td>
        </tr>""")
    return f"""
<div class="table-wrap">
  <table class="booktabs">
    <thead><tr>
      <th>方法 / 工作</th><th>会议与轨道</th><th>链接</th><th>开源状态</th><th>可比性</th><th>本文实验状态</th><th>与本文核心差异</th>
    </tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</div>"""


def build_html():
    k = MASTER["kpis"]
    tables_html = build_tables_html()
    rw_html = build_related_work_html()
    vmat_json = json.dumps(VMAT, ensure_ascii=False)

    csv_links = "".join(
        f'<a class="dl-chip" href="data/csv/table{i:02d}_{name}.csv" download>表 {i} CSV</a>'
        for i, name in [
            (1, "main_raw"), (2, "same_layout"), (3, "ablation_27b_14b"),
            (4, "cross_benchmark"), (5, "cost_pareto"), (6, "400_breakdown"),
            (7, "blind_audit"), (8, "oss_models"), (9, "lang_complexity"), (10, "paired_wtl"),
        ]
    )

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>一次代码生成的高质量教学动画 · Code-to-Video 教学动画生成项目主页</title>
<style>
:root {{
  --bg: #ffffff;
  --surface: #f8fafc;
  --surface-2: #f1f5f9;
  --ink: #0f172a;
  --ink-2: #334155;
  --muted: #64748b;
  --line: #e2e8f0;
  --line-dark: #cbd5e1;
  --blue: #1d4ed8;
  --blue-soft: #eff6ff;
  --ours: #047857;
  --ours-bg: #ecfdf5;
  --warn: #b45309;
  --warn-bg: #fffbeb;
  --fail: #b91c1c;
  --fail-bg: #fef2f2;
  --maxw: 1320px;
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0; background: var(--bg); color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "PingFang SC", "Noto Sans SC", "Helvetica Neue", sans-serif;
  font-size: 15px; line-height: 1.65;
}}
a {{ color: var(--blue); text-decoration: none; }}
a:hover {{ text-decoration: underline; }}

/* Sticky Minimalist Nav */
.topbar {{
  position: sticky; top: 0; z-index: 60;
  background: rgba(255,255,255,0.95); backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--line);
}}
.topbar-in {{
  max-width: var(--maxw); margin: 0 auto; padding: 10px 20px;
  display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
}}
.brand {{ font-weight: 700; font-size: 15px; color: var(--ink); letter-spacing: -0.01em; }}
.brand span {{ color: var(--ours); font-weight: 600; margin-left: 6px; font-size: 13px; }}
.nav-links {{ display: flex; align-items: center; gap: 16px; flex-wrap: wrap; font-size: 13.5px; }}
.nav-links a {{ color: var(--ink-2); font-weight: 500; }}
.nav-links a:hover {{ color: var(--blue); text-decoration: none; }}

.wrap {{ max-width: var(--maxw); margin: 0 auto; padding: 0 20px; }}
section {{ padding: 40px 0 18px; border-bottom: 1px solid var(--line); }}
section:last-of-type {{ border-bottom: none; }}

/* Hero */
.hero {{ padding: 34px 0 26px; border-bottom: 1px solid var(--line); }}
.hero-kicker {{ font-size: 12.5px; font-weight: 600; letter-spacing: 0.04em; color: var(--blue); text-transform: uppercase; margin-bottom: 8px; }}
.hero h1 {{
  margin: 0 0 8px; font-size: clamp(26px, 3vw, 36px); line-height: 1.22; letter-spacing: -0.02em;
  font-family: "Source Serif 4", "Noto Serif SC", Georgia, serif; color: var(--ink);
}}
.hero-sub {{ margin: 0 0 14px; font-size: 18px; color: var(--ink-2); font-weight: 500; }}
.hero-abs {{ margin: 0 0 20px; max-width: 1020px; color: var(--ink-2); font-size: 14.8px; }}

.kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px; }}
.kpi-card {{
  background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px;
}}
.kpi-card.kpi-ours {{ background: var(--ours-bg); border-color: #a7f3d0; }}
.kpi-val {{ font-size: 26px; font-weight: 700; color: var(--ink); line-height: 1.15; font-variant-numeric: tabular-nums; }}
.kpi-card.kpi-ours .kpi-val {{ color: var(--ours); }}
.kpi-lbl {{ font-size: 13px; font-weight: 600; color: var(--ink-2); margin-top: 4px; }}
.kpi-sub {{ font-size: 12px; color: var(--muted); margin-top: 4px; line-height: 1.45; }}

.hero-actions {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
.btn {{
  display: inline-flex; align-items: center; gap: 6px; padding: 7px 14px; border-radius: 6px;
  font-size: 13.5px; font-weight: 500; cursor: pointer; border: 1px solid var(--line-dark);
  background: #ffffff; color: var(--ink); transition: background .15s, border-color .15s;
}}
.btn:hover {{ background: var(--surface-2); text-decoration: none; }}
.btn-primary {{ background: var(--blue); border-color: var(--blue); color: #ffffff; }}
.btn-primary:hover {{ background: #1e40af; color: #ffffff; }}
.btn-ours {{ background: var(--ours); border-color: var(--ours); color: #ffffff; }}
.btn-ours:hover {{ background: #065f46; color: #ffffff; }}

/* Section Headers */
.sec-h {{ margin: 0 0 6px; font-size: 22px; font-family: "Source Serif 4", "Noto Serif SC", Georgia, serif; letter-spacing: -0.01em; }}
.sec-sub {{ margin: 0 0 18px; color: var(--muted); font-size: 14px; }}
.subsec {{ margin: 28px 0 36px; }}
.subsec-bar {{ display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }}
.subsec-h {{ margin: 0; font-size: 18px; font-weight: 700; color: var(--ink); }}
.subsec-desc {{ margin: 0 0 12px; color: var(--ink-2); font-size: 13.8px; }}

/* Video Theater */
.theater {{
  background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px 16px;
}}
.case-pills {{ display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 10px; }}
.case-pill {{
  padding: 5px 10px; font-size: 12.5px; border-radius: 5px; border: 1px solid var(--line-dark);
  background: #ffffff; color: var(--ink-2); cursor: pointer; font-weight: 500;
}}
.case-pill:hover {{ border-color: var(--blue); color: var(--blue); }}
.case-pill.active {{ background: var(--blue); border-color: var(--blue); color: #ffffff; }}

.case-meta {{
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap;
  padding: 8px 12px; background: #ffffff; border: 1px solid var(--line); border-radius: 6px; margin-bottom: 10px;
}}
.case-title {{ font-size: 15px; font-weight: 700; color: var(--ink); }}
.case-id {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--muted); margin-left: 8px; }}
.case-summary {{ font-size: 13px; color: var(--ink-2); margin-top: 3px; }}

.ctrl-bar {{
  display: flex; align-items: center; gap: 7px; flex-wrap: wrap;
  padding: 8px 10px; background: #ffffff; border: 1px solid var(--line); border-radius: 6px; margin-bottom: 12px;
}}
.ctrl-btn {{
  padding: 5px 10px; font-size: 12.5px; font-weight: 500; border-radius: 5px;
  border: 1px solid var(--line-dark); background: #ffffff; color: var(--ink); cursor: pointer;
}}
.ctrl-btn:hover {{ background: var(--surface-2); }}
.ctrl-btn.active {{ background: var(--blue); border-color: var(--blue); color: #ffffff; }}
.ctrl-sep {{ width: 1px; height: 20px; background: var(--line); margin: 0 2px; }}
.scrub-wrap {{ display: flex; align-items: center; gap: 8px; flex: 1; min-width: 180px; }}
.scrub-wrap input[type=range] {{ flex: 1; accent-color: var(--blue); cursor: pointer; }}
.time-readout {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--ink-2); min-width: 82px; text-align: right; }}
.speed-sel {{ padding: 4px 7px; font-size: 12.5px; border: 1px solid var(--line-dark); border-radius: 5px; background: #ffffff; color: var(--ink); }}

/* Grids: strictly identical tile width & 16:9 frame */
.vgrid {{ display: grid; gap: 12px; }}
.vgrid-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
.vgrid-2 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}

.vtile {{
  background: #ffffff; border: 1px solid var(--line); border-radius: 8px; overflow: hidden;
  display: flex; flex-direction: column;
}}
.vtile.is-ours {{ border: 1px solid var(--ours); box-shadow: 0 0 0 1.5px var(--ours); }}
.vtile-top {{
  padding: 7px 10px; border-bottom: 1px solid var(--line); background: var(--surface);
  display: flex; justify-content: space-between; align-items: center; gap: 6px;
}}
.vtile.is-ours .vtile-top {{ background: var(--ours-bg); border-bottom-color: #a7f3d0; }}
.vtile-name {{ font-size: 13.5px; font-weight: 700; color: var(--ink); }}
.vtile.is-ours .vtile-name {{ color: var(--ours); }}
.vtile-venue {{ font-size: 11.5px; color: var(--muted); white-space: nowrap; }}
.vtile-subline {{
  padding: 3px 10px; font-size: 11.5px; color: var(--muted); background: #ffffff;
  border-bottom: 1px solid var(--line); display: flex; justify-content: space-between; gap: 8px;
}}

.vframe {{
  position: relative; width: 100%; aspect-ratio: 16 / 9; background: #0b0e14;
  display: flex; align-items: center; justify-content: center; overflow: hidden;
}}
.vframe video {{
  width: 100%; height: 100%; object-fit: contain; display: block; background: #0b0e14;
}}
.vplaceholder {{
  padding: 16px; text-align: center; color: #cbd5e1; font-size: 13px; line-height: 1.5;
}}
.vplaceholder .vp-badge {{
  display: inline-block; padding: 3px 10px; border-radius: 4px; background: #1e293b;
  color: #f8fafc; font-weight: 600; font-size: 12px; margin-bottom: 6px;
}}

.vtile-bot {{
  padding: 8px 10px; font-size: 12px; color: var(--ink-2); flex: 1; display: flex; flex-direction: column; gap: 5px;
}}
.vstats {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
.tag {{
  display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 11px; font-weight: 600;
  border: 1px solid var(--line); background: var(--surface); color: var(--ink-2);
}}
.tag-pass {{ background: var(--ours-bg); border-color: #a7f3d0; color: var(--ours); }}
.tag-fail {{ background: var(--fail-bg); border-color: #fecaca; color: var(--fail); }}
.tag-run  {{ background: var(--warn-bg); border-color: #fde68a; color: var(--warn); }}
.r0-note {{ font-size: 11px; color: var(--muted); font-style: italic; }}
.vobs {{ font-size: 12px; color: var(--ink-2); line-height: 1.45; }}
.vtile-actions {{ margin-top: auto; padding-top: 4px; display: flex; gap: 6px; justify-content: flex-end; }}
.mini-btn {{
  padding: 3px 8px; font-size: 11.5px; border-radius: 4px; border: 1px solid var(--line-dark);
  background: #ffffff; color: var(--ink-2); cursor: pointer;
}}
.mini-btn:hover {{ border-color: var(--blue); color: var(--blue); }}
.mini-btn.active {{ background: var(--blue); border-color: var(--blue); color: #ffffff; }}

/* Presentation Fullscreen Mode */
body.present-mode .topbar, body.present-mode .hero, body.present-mode #results-sec,
body.present-mode #method-sec, body.present-mode #related-sec, body.present-mode #downloads-sec {{ display: none; }}
body.present-mode .wrap {{ max-width: 100%; padding: 0 12px; }}
body.present-mode .theater {{ border: none; padding: 8px; }}
body.present-mode .vtile-subline, body.present-mode .vobs {{ display: none; }}
.present-exit {{
  display: none; position: fixed; top: 10px; right: 14px; z-index: 90;
  padding: 6px 14px; border-radius: 6px; background: var(--ink); color: #fff; border: none; cursor: pointer; font-size: 13px;
}}
body.present-mode .present-exit {{ display: inline-flex; }}

/* Booktabs Publication Tables */
.table-block {{ margin: 28px 0 36px; }}
.table-head {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 8px; }}
.table-head h3 {{ margin: 0; font-size: 16.5px; font-weight: 700; color: var(--ink); }}
.csv-btn {{
  font-size: 12px; padding: 4px 10px; border: 1px solid var(--line-dark); border-radius: 4px;
  background: #ffffff; color: var(--ink-2); font-weight: 500;
}}
.csv-btn:hover {{ border-color: var(--blue); color: var(--blue); text-decoration: none; }}
.table-wrap {{ overflow-x: auto; border-top: 2px solid var(--ink); border-bottom: 2px solid var(--ink); background: #ffffff; }}
table.booktabs {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
table.booktabs th {{
  text-align: left; padding: 8px 9px; font-weight: 600; color: var(--ink);
  border-bottom: 1px solid var(--ink); background: var(--surface); white-space: nowrap;
}}
table.booktabs td {{ padding: 6.5px 9px; border-bottom: 1px solid var(--line); color: var(--ink-2); vertical-align: middle; }}
table.booktabs tbody tr:last-child td {{ border-bottom: none; }}
table.booktabs td.num, table.booktabs th.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
table.booktabs tr.row-ours td {{ background: var(--ours-bg); color: var(--ink); }}
table.booktabs td.row-ours-cell {{ background: var(--ours-bg); color: var(--ink); }}
table.booktabs tr.row-group-start td {{ border-top: 1.5px solid var(--line-dark); }}
table.booktabs tr.row-running td {{ color: var(--muted); }}
table.booktabs td.td-running {{ color: var(--warn); background: var(--warn-bg); font-size: 12px; text-align: left; }}
table.booktabs td.sig-pos {{ color: var(--ours); font-weight: 600; }}
.fn-mark {{ color: var(--blue); font-weight: 700; cursor: help; }}
.table-takeaway {{ margin: 9px 0 0; font-size: 13.5px; color: var(--ink-2); line-height: 1.6; }}

/* Charts & SVGs */
.chart-card {{
  margin-top: 14px; padding: 14px 16px; background: #ffffff; border: 1px solid var(--line); border-radius: 8px;
}}
.chart-toggle {{ display: flex; gap: 6px; margin-bottom: 10px; }}
.pub-svg {{ width: 100%; height: auto; display: block; max-width: 920px; margin: 0 auto; }}
.svg-title {{ font-size: 13px; font-weight: 700; fill: #0f172a; }}
.svg-lbl {{ font-size: 12px; fill: #334155; }}
.svg-lbl-bold {{ font-size: 12px; font-weight: 700; fill: #0f172a; }}
.svg-lbl-white {{ font-size: 12px; font-weight: 700; fill: #ffffff; }}
.svg-small {{ font-size: 11px; fill: #475569; }}
.svg-small-white {{ font-size: 11px; fill: #ecfdf5; }}
.svg-halo {{ paint-order: stroke; stroke: #ffffff; stroke-width: 4px; stroke-linejoin: round; }}
.svg-tick {{ font-size: 11px; fill: #64748b; }}
.svg-axis {{ font-size: 11.5px; fill: #334155; font-weight: 600; }}
.svg-inbar {{ font-size: 11px; font-weight: 600; fill: #ffffff; }}
.svg-inbar-dk {{ font-size: 11px; font-weight: 600; fill: #334155; }}

/* Glossary & Method Boxes */
.glossary {{
  background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 12px 16px; margin-bottom: 20px;
}}
.glossary summary {{ font-weight: 700; cursor: pointer; color: var(--ink); font-size: 14px; }}
.glossary-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 10px; font-size: 12.8px; color: var(--ink-2); }}
.gloss-item {{ background: #ffffff; border: 1px solid var(--line); border-radius: 6px; padding: 8px 10px; }}

.two-col {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin: 16px 0; }}
.card-box {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 16px 18px; }}
.card-box h4 {{ margin: 0 0 8px; font-size: 15px; color: var(--ink); }}
.thm-box {{ background: var(--blue-soft); border-left: 3px solid var(--blue); padding: 10px 14px; border-radius: 4px; margin: 10px 0; font-size: 13.5px; }}
.formula {{ font-family: "Times New Roman", Georgia, serif; font-size: 15px; color: var(--ink); margin: 4px 0; }}

/* Modals (Single Zoom & Any-2 Side-by-Side) */
.modal-bg {{
  display: none; position: fixed; inset: 0; z-index: 100; background: rgba(15, 23, 42, 0.72);
  align-items: center; justify-content: center; padding: 18px;
}}
.modal-bg.open {{ display: flex; }}
.modal-box {{
  background: #ffffff; border-radius: 10px; max-width: 1180px; width: 100%; max-height: 92vh;
  overflow: auto; padding: 16px 18px; box-shadow: 0 20px 50px rgba(0,0,0,0.3);
}}
.modal-head {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 10px; border-bottom: 1px solid var(--line); padding-bottom: 8px; }}
.modal-title {{ font-size: 15.5px; font-weight: 700; color: var(--ink); }}

.dl-row {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }}
.dl-chip {{
  padding: 5px 11px; border: 1px solid var(--line-dark); border-radius: 5px;
  font-size: 12.5px; background: #ffffff; color: var(--ink-2); font-weight: 500;
}}
.dl-chip:hover {{ border-color: var(--blue); color: var(--blue); text-decoration: none; }}

footer {{ padding: 26px 0 40px; color: var(--muted); font-size: 12.8px; text-align: center; }}

@media (max-width: 1080px) {{
  .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
  .vgrid-3 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .glossary-grid {{ grid-template-columns: repeat(2, 1fr); }}
  .two-col {{ grid-template-columns: 1fr; }}
}}
@media (max-width: 680px) {{
  .kpi-grid, .vgrid-3, .vgrid-2, .glossary-grid {{ grid-template-columns: 1fr; }}
}}
</style>
</head>
<body>

<button class="present-exit" onclick="togglePresent()">退出汇报全屏 (Esc)</button>

<header class="topbar">
  <div class="topbar-in">
    <div class="brand">Code-to-Video 教学动画生成<span>Project Page v3.0</span></div>
    <nav class="nav-links">
      <a href="#hero">摘要</a>
      <a href="#sec-a">视频对比 (A–F)</a>
      <a href="#results-sec">实验结果 (表 1–10)</a>
      <a href="#method-sec">方法原理</a>
      <a href="#related-sec">相关工作</a>
      <a href="#downloads-sec">数据下载</a>
      <a href="trajectory.html">演进轨迹</a>
      <button type="button" class="mini-btn" onclick="togglePresent()">汇报全屏</button>
    </nav>
  </div>
</header>

<main class="wrap">

<!-- ==================== PART 1: HERO & KPIs ==================== -->
<section class="hero" id="hero">
  <div class="hero-kicker">Code-to-Video 教学动画生成 · 研究项目主页</div>
  <h1>一次代码生成的高质量教学动画</h1>
  <p class="hero-sub">基于确定性排版与真实渲染反馈的强化学习</p>
  <p class="hero-abs">
    <strong>研究问题：</strong>在保持知识内容、必要图形和动态演示完整的前提下，能否通过确定性排版与真实渲染反馈强化学习，让代码大模型<strong>一次生成</strong>高质量教学动画，从而免除昂贵的推理期多轮试渲染与视觉大模型反复修补？
    <strong>核心方法：</strong>我们将画面失格解耦为「出界」与「重叠」两个子问题——推理期用闭式位似缩放与自动折行以零额外模型开销根治出界，训练期采用两轮部署一致的真实渲染双信号 GRPO 解决重叠并防止退化为纯文字幻灯片。
    <strong>主要结论：</strong>在独立双语测试集 <code>PRISM-Fresh400</code>（N=400）同底座对比中，Ours · 一次生成单题仅需 <strong>{k["ours_exact_tokens"]:,.1f} Token</strong>（无需中间试渲染），达到 <strong>{k["ours_joint_pct"]:.2f}%</strong> 综合合格率与 <strong>{k["ours_sp_pct"]:.2f}%</strong> 空间通过率；在 PRISM-SFT-14B 底座上综合合格率达 <strong>{k["ours_14b_joint_pct"]:.2f}%</strong>。
  </p>

  <div class="kpi-grid">
    <div class="kpi-card kpi-ours">
      <div class="kpi-val">{k["ours_joint_pct"]:.2f}%</div>
      <div class="kpi-lbl">综合合格率（27B 同底座，1×）</div>
      <div class="kpi-sub">{k["ours_joint_n"]}/400 出片且排版通过；较基座 +{k["gain_vs_base_raw_pp"]:.2f} pp，较最强原生多轮基线 +{k["gain_vs_best_raw_rival_pp"]:.2f} pp（14B 底座达 {k["ours_14b_joint_pct"]:.2f}%）</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-val">{k["ours_sp_pct"]:.2f}%</div>
      <div class="kpi-lbl">空间排版通过率（27B 同底座）</div>
      <div class="kpi-sub">相同排版模块下显著优于全部 {k["sp_sig_wins_same_layout"]} 篇已完测顶会方法（+6.25 至 +9.00 pp，均 p &lt; 0.025），重叠率压至 13.75%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-val">{k["ours_exact_tokens"]:,.1f} tok</div>
      <div class="kpi-lbl">单题实测总 Token（1.00×）</div>
      <div class="kpi-sub">无需中间试渲染与 VLM；较 Code2Video 省 {k["token_ratio_vs_c2v"]:.2f}×、较 SGA 省 {k["token_ratio_vs_sga"]:.2f}×、较 TEA 省 {k["token_ratio_vs_tea"]:.2f}×</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-val">{k["blind_ours_solo_wins"]}/{k["blind_n"]} 盲审独胜</div>
      <div class="kpi-lbl">分层盲审与顶会基线覆盖（{k["completed_top_venue_papers"] + k.get("partial_top_venue_papers", 0)} 篇顶会出数）</div>
      <div class="kpi-sub">N={k["blind_n"]} 盲审独胜 {k["blind_ours_solo_wins"]} 题（{k.get("blind_ours_diagram_wins", 0)} 题实图，超三家多轮基线之和 {k.get("blind_rivals_solo_wins", 0)} 题）；已完测 {k["completed_top_venue_papers"]} 篇顶会 + {k["completed_oss_models"]} 开源模型{("；" + "、".join(k["partial_items"]) + " 分层已出数") if k.get("partial_items") else ""}{("；" + "、".join(k["running_items"]) + " 续跑中") if k.get("running_items") else ""}</div>
    </div>
  </div>

  <div class="hero-actions">
    <a class="btn btn-ours" href="#sec-a">直接观看全方法同屏视频对比 (A–F)</a>
    <a class="btn" href="#results-sec">查看全部 10 张实验表与图表</a>
    <a class="btn" href="#method-sec">方法原理与定理直觉</a>
    <a class="btn" href="trajectory.html">查看训练演进轨迹</a>
    <a class="btn" href="data/master_results.json" download>下载完整 JSON</a>
  </div>
</section>

<!-- ==================== PART 2: ALL-METHOD VIDEO COMPARISONS (A-F) ==================== -->
<section id="videos-sec">
  <h2 class="sec-h">全方法同屏视频对比（Section A–F）</h2>
  <p class="sec-sub">
    全部视频均为未经加速、未经剪辑的真实 Manim 渲染原片（默认不循环播放，倍速控制对同屏所有方法完全一致）。每个画面均已按语义关键教学帧对齐封面，所有控制按钮位于视频画框外侧，绝不遮挡画面公式与标注。快捷键：<code>Space</code> 同步播放/暂停 · <code>K</code> 跳至关键帧 · <code>S</code> 播放关键教学片段 · <code>R</code> 重播 · <code>←/→</code> 切换题目 · <code>F</code> 汇报全屏。
  </p>

  <!-- Section A -->
  <div class="subsec" id="sec-a">
    <div class="subsec-bar">
      <h3 class="subsec-h">Section A · 同底座原生输出对比（3×2 同屏网格，10 个精选双语案例）</h3>
      <span class="subsec-desc" style="margin:0">所有对手为官方原生输出；Ours 为单次生成</span>
    </div>
    <div class="theater" id="theater-a"></div>
  </div>

  <!-- Section B -->
  <div class="subsec" id="sec-b">
    <div class="subsec-bar">
      <h3 class="subsec-h">Section B · 相同排版模块下的对比（+Layout，3×2 同屏网格，同 10 个案例）</h3>
      <span class="subsec-desc" style="margin:0">全部基线均加装与本文完全相同的确定性排版模块</span>
    </div>
    <div class="theater" id="theater-b"></div>
  </div>

  <!-- Section C -->
  <div class="subsec" id="sec-c">
    <div class="subsec-bar">
      <h3 class="subsec-h">Section C · 开源代码与视觉模型横向对比（7 模型同屏对比，均加装相同排版模块）</h3>
      <span class="subsec-desc" style="margin:0">对比 JanusCoder-14B / PrismaCoder-9B (AST 修复) / Qwen3-Coder-30B / SenseNova-27B / PRISM-SFT-14B / Ours-27B / Ours-14B</span>
    </div>
    <div class="theater" id="theater-c"></div>
  </div>

  <!-- Section D -->
  <div class="subsec" id="sec-d">
    <div class="subsec-bar">
      <h3 class="subsec-h">Section D · 四阶段消融递进对比（2×2 同屏网格）</h3>
      <span class="subsec-desc" style="margin:0">直观呈现：原始底座 → 仅加排版 → 第一轮强化学习 → Ours · 一次生成</span>
    </div>
    <div class="theater" id="theater-d"></div>
  </div>

  <!-- Section E -->
  <div class="subsec" id="sec-e">
    <div class="subsec-bar">
      <h3 class="subsec-h">Section E · 跨基准零样本迁移代表案例（TEB-240 &amp; MMMC-117）</h3>
      <span class="subsec-desc" style="margin:0">未在目标基准进行任何训练，直接迁移验证</span>
    </div>
    <div class="theater" id="theater-e"></div>
  </div>

  <!-- Section F -->
  <div class="subsec" id="sec-f">
    <div class="subsec-bar">
      <h3 class="subsec-h">Section F · 失败案例与局限（Failure Cases &amp; Limitations）</h3>
      <span class="subsec-desc" style="margin:0">诚实展示对手更优、空间审计盲区、残留重叠与保守简化四类典型局限</span>
    </div>
    <div class="theater" id="theater-f"></div>
  </div>
</section>

<!-- ==================== PART 3: 10 PUBLICATION TABLES & 5 SVG CHARTS ==================== -->
<section id="results-sec">
  <h2 class="sec-h">系统实验结果（表 1 – 表 10 与可视化图表）</h2>
  <p class="sec-sub">所有表格数值均由唯一权威数据源 <code>data/master_results.json</code> 程序化生成；每列最优值<strong>加粗</strong>、次优值<u>下划线</u>（严格按真实数值排序，若对手更高则加粗对手）。</p>

  <details class="glossary" open>
    <summary>统一指标定义词表（点击折叠 / 展开）</summary>
    <div class="glossary-grid">
      <div class="gloss-item"><strong>真实出片率 (RealRen ↑)</strong>：在统一超时内 Manim 真正渲染出有效 MP4 视频的题目比例。</div>
      <div class="gloss-item"><strong>空间排版通过率 (SpatialPass ↑)</strong>：官方 PRISM 空间审计中同时满足零出界、零重叠、零容器溢出的比例。</div>
      <div class="gloss-item"><strong>综合合格率 (Joint ↑)</strong>：出片且排版通过的比例（RealRen ∧ SpatialPass），衡量真正可用视频产出率。</div>
      <div class="gloss-item"><strong>重叠率 / 出界率 (Overlap / OOB ↓)</strong>：画面出现元素相互遮挡或裁出视口边界的题目比例。</div>
      <div class="gloss-item"><strong>无条件动态度 (uTD ↑)</strong>：PRISM 官方帧间动态变化指标（未合格出片样本计 0，防止剔除坏样本虚高）。</div>
      <div class="gloss-item"><strong>视觉丰富度 (uPADVC ↑)</strong>：PRISM 官方画面信息密度与图文视觉丰富度（未合格出片计 0），结合实质图形数防文字幻灯片退化。</div>
    </div>
  </details>

  {tables_html}
</section>

<!-- ==================== PART 4: MENTOR-FRIENDLY METHODOLOGY ==================== -->
<section id="method-sec">
  <h2 class="sec-h">方法原理：为什么可以「一次生成」就兼顾零出界、低重叠与高图形丰富度？</h2>
  <p class="sec-sub">核心思想：将「出界」与「重叠」两个相互牵制的几何矛盾解耦，用确定性几何解决出界，用部署一致的真实渲染强化学习解决重叠与构图。</p>

  <div class="two-col">
    <div class="card-box">
      <h4>1. 痛点与解耦直觉</h4>
      <p style="margin:0 0 8px">大模型写 Manim 代码时看不到渲染画面，导致「代码能跑」不等于「画面能看」：开源模型脚本 82%–99% 可执行，但原生排版通过率仅 31%–55%。核心矛盾在于<strong>出界与重叠互相牵制</strong>——为防出界往里挤就容易重叠，为防重叠往外摊又容易出界；最省事的捷径则是干脆少画图，退化成纯文字幻灯片。</p>
      <p style="margin:0">因此我们将问题一分为二：<strong>出界</strong>是全局视口尺度问题，交给确定性排版模块在渲染时自动一次搞定；<strong>重叠与构图</strong>是元素相对拓扑问题，交给离线两轮真实渲染强化学习内化到模型权重里。</p>
    </div>
    <div class="card-box">
      <h4>2. 两条几何定理（为什么不用外部复杂求解器？）</h4>
      <div class="thm-box">
        <strong>定理 1（位似拓扑不变性）：</strong>对整屏所有对象施加统一等比缩放和平移 <em>T(p) = s(p − c) + c + t</em>（<em>s &gt; 0</em>）后，任意两元素的重叠二值、交并比 (IoU)、容器包含关系及溢出比例<strong>严格保持不变</strong>（实测与 PRISM 审计一致率 99.79%，仅 0.21% 落入绝对像素容差临界带）。
      </div>
      <div class="thm-box">
        <strong>定理 2（最优视口拟合尺度闭式解）：</strong>将当前帧外包框（宽 <em>w</em>、高 <em>h</em>）无裁切放回安全视口（<em>W<sub>max</sub>, H<sub>max</sub></em>）的最大等比缩放因子存在唯一闭式解：
        <div class="formula">s* = min( 1,  W<sub>max</sub> / w,  H<sub>max</sub> / h )</div>
        这意味着只需量外框两个数即可一次算出最小缩放量，一定放得回去、绝不多缩、也不破坏原图拓扑。
      </div>
    </div>
  </div>

  <div class="chart-card" style="margin-bottom:16px">
    {svg_method_flowchart()}
  </div>

  <div class="chart-card" style="margin-bottom:16px">
    {svg_inference_compare()}
  </div>

  <div class="two-col">
    <div class="card-box">
      <h4>3. 一道题 4 个候选脚本的 GRPO 打分示意（词典序硬门槛）</h4>
      <p style="margin:0 0 8px;font-size:13.3px">简单加权求和会让模型「用高图形分抵消碰撞」或「靠删光图形换零重叠」。我们采用词典序分层奖励，离线 VLM 仅在通过硬门槛的同档内部区分优劣：</p>
      <table class="booktabs" style="font-size:12.5px">
        <thead><tr><th>同题候选</th><th>出片 &amp; 排版</th><th>视觉与缩放</th><th>分层奖励 R</th><th>组内优势 A</th></tr></thead>
        <tbody>
          <tr><td>候选 1</td><td>渲染崩溃 / 含裸 $</td><td>—</td><td class="num">0.00</td><td class="num" style="color:var(--fail)">−1.15</td></tr>
          <tr><td>候选 2</td><td>出片但残留重叠</td><td>r<sub>vlm</sub>=0.70</td><td class="num">0.14</td><td class="num" style="color:var(--fail)">−0.76</td></tr>
          <tr><td>候选 3</td><td>通过（退化为纯文字）</td><td>r<sub>vlm</sub>=0.22, s<sub>min</sub>=1.0</td><td class="num">0.61</td><td class="num">+0.52</td></tr>
          <tr class="row-ours"><td><strong>候选 4</strong></td><td><strong>通过（清晰图文动画）</strong></td><td><strong>r<sub>vlm</sub>=0.92, s<sub>min</sub>=0.96</strong></td><td class="num"><strong>0.94</strong></td><td class="num"><strong>+1.39</strong></td></tr>
        </tbody>
      </table>
    </div>
    <div class="card-box">
      <h4>4. 抑制四类隐蔽作弊退化与 VLM 正则作用</h4>
      <ul style="margin:0;padding-left:18px;font-size:13.5px;color:var(--ink-2)">
        <li style="margin-bottom:6px"><strong>幻灯片退化：</strong>若强迫模型在无排版下满足零出界，模型会退化成单行清屏文字；将出界卸载给位似缩放后，模型得以保住多元素并行动画。</li>
        <li style="margin-bottom:6px"><strong>裸 Markdown/LaTeX 泄露：</strong>AST 静态扫描直接拦截 <code>Text("$y=f(x)$")</code> 类钻空子行为（奖励置 0）。</li>
        <li style="margin-bottom:6px"><strong>图形枯竭与跨域过拟合：</strong>纯符号奖励 (R2-B1) 易通过减少图形来稳拿空间通过（14B 图形数跌至 2.45，27B 在 MMMC-117 跌至 11.11%）；引入离线 VLM 教学分同档排序后，27B 跨域翻倍至 23.93%（p=0.0059），且<strong>推理与评测阶段完全不依赖 VLM</strong>。</li>
      </ul>
      <div style="margin-top:12px">
        <a class="btn btn-primary" href="#sec-d">跳转至 Section D 观看真实四阶段消融视频</a>
      </div>
    </div>
  </div>
</section>

<!-- ==================== PART 5: COMPLETE 2025-2026 RELATED WORK ==================== -->
<section id="related-sec">
  <h2 class="sec-h">相关工作与 2025–2026 顶会文献覆盖</h2>
  <p class="sec-sub">经逐仓库核查源码与可复现性，完整记录 2025–2026 教学动画与代码生成视频领域全部相关工作（含同底座已完测、补跑中、无代码与域不匹配说明）。</p>
  {rw_html}
</section>

<!-- ==================== PART 6: DATA DOWNLOADS ==================== -->
<section id="downloads-sec">
  <h2 class="sec-h">数据下载与复现入口</h2>
  <p class="sec-sub">本页面全部图表与指标均由以下结构化文件程序化编译生成，可供核查与二次绘图：</p>
  <div class="dl-row">
    <a class="dl-chip" href="data/master_results.json" download>master_results.json (全量汇总)</a>
    <a class="dl-chip" href="data/video_manifest.json" download>video_manifest.json (视频元数据)</a>
    {csv_links}
    <a class="dl-chip" href="trajectory.html">训练演进轨迹页 (trajectory.html)</a>
  </div>
</section>

</main>

<footer>
  <div class="wrap">
    Code-to-Video 教学动画生成项目主页 v3.0 · 全部指标由权威原始评测记录程序化编译，无人工篡改或选择性倍速。
  </div>
</footer>

<!-- Single-Video Zoom Modal -->
<div class="modal-bg" id="zoom-modal" onclick="if(event.target===this)closeModal('zoom-modal')">
  <div class="modal-box">
    <div class="modal-head">
      <div class="modal-title" id="zoom-title">单视频放大查看</div>
      <button class="ctrl-btn" onclick="closeModal('zoom-modal')">关闭 (Esc)</button>
    </div>
    <div class="vframe" style="max-height:72vh">
      <video id="zoom-vid" controls playsinline preload="metadata"></video>
    </div>
    <div id="zoom-desc" style="margin-top:8px;font-size:13px;color:var(--ink-2)"></div>
  </div>
</div>

<!-- Any-2 Side-by-Side Comparison Modal -->
<div class="modal-bg" id="pair-modal" onclick="if(event.target===this)closeModal('pair-modal')">
  <div class="modal-box">
    <div class="modal-head">
      <div class="modal-title" id="pair-title">任意两方法并排对比</div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <select id="pair-sel-l" class="speed-sel" onchange="refreshPairModal()"></select>
        <span style="font-size:12px;color:var(--muted)">vs</span>
        <select id="pair-sel-r" class="speed-sel" onchange="refreshPairModal()"></select>
        <button class="ctrl-btn" onclick="pairTogglePlay()">同步播放/暂停</button>
        <button class="ctrl-btn" onclick="pairJumpKf()">跳至关键帧</button>
        <button class="ctrl-btn" onclick="closeModal('pair-modal')">关闭 (Esc)</button>
      </div>
    </div>
    <div class="vgrid vgrid-2" id="pair-grid"></div>
  </div>
</div>

<script>
const VMAT = {vmat_json};

const THEATERS = {{}};
let ACTIVE_THEATER_ID = "theater-a";
let PAIR_STATE = {{ slots: [], leftIdx: 0, rightIdx: 1 }};

function renderTheater(domId, cases, gridCols, isFailure) {{
  const state = {{
    domId, cases, gridCols, isFailure: !!isFailure,
    caseIdx: 0, speed: 1.0, clipTimer: null, playing: false,
  }};
  THEATERS[domId] = state;
  drawTheater(state);
}}

function drawTheater(st) {{
  clearInterval(st.clipTimer);
  st.playing = false;
  const el = document.getElementById(st.domId);
  const c = st.cases[st.caseIdx];

  const pills = st.cases.map((x, i) =>
    `<button type="button" class="case-pill ${{i===st.caseIdx?'active':''}}" onclick="selectCase('${{st.domId}}',${{i}})">${{i+1}}. ${{x.title.slice(0,22)}}</button>`
  ).join("");

  const subText = c.summary || c.story || c.diagnosis || (c.subtitle || "");
  const badgeExtra = c.tag ? `<span class="tag tag-fail" style="margin-left:8px">${{c.tag}}</span>` : (c.bench ? `<span class="tag" style="margin-left:8px">${{c.bench}}</span>` : "");

  const tiles = c.slots.map((s, idx) => {{
    const oursCls = s.is_ours ? " is-ours" : "";
    let body = "";
    if (s.status === "ready" && s.mp4) {{
      body = `<video data-slot="${{idx}}" data-kf="${{s.kf_sec}}" data-cs="${{s.clip_start}}" data-ce="${{s.clip_end}}" poster="${{s.poster}}" preload="metadata" playsinline muted><source src="${{s.mp4}}" type="video/mp4"/></video>`;
    }} else if (s.status === "running") {{
      body = `<div class="vplaceholder"><div class="vp-badge">运行中（今晚补跑）</div><div>${{s.name}} (${{s.venue}})<br/>全量 400 题生成与评测完成后自动填入</div></div>`;
    }} else {{
      body = `<div class="vplaceholder"><div class="vp-badge" style="background:#7f1d1d">未出片</div><div>${{s.name}} 该题未在限时内渲染出有效 MP4</div></div>`;
    }}

    const durTag = s.dur != null ? `<span class="tag">时长 ${{s.dur.toFixed(1)}}s</span>` : "";
    const renTag = s.status === "running" ? `<span class="tag tag-run">运行中</span>`
      : (s.rendered ? `<span class="tag tag-pass">已出片</span>` : `<span class="tag tag-fail">未出片</span>`);
    const spTag = s.sp === 1 ? `<span class="tag tag-pass">排版通过</span>`
      : (s.sp === 0 ? `<span class="tag tag-fail">排版失败${{s.ov||s.oob ? ` (重叠${{s.ov||0}}/出界${{s.oob||0}})` : ""}}</span>` : "");
    const r0Note = s.reused_r0 ? `<div class="r0-note">与基线首轮输出一致（未触发后续改写）</div>` : "";
    const zoomBtn = (s.status === "ready" && s.mp4)
      ? `<button type="button" class="mini-btn" onclick="openZoom('${{st.domId}}',${{idx}})">放大单看</button>` : "";

    return `
      <div class="vtile${{oursCls}}">
        <div class="vtile-top">
          <div class="vtile-name">${{s.name}}</div>
          <div class="vtile-venue">${{s.venue}}</div>
        </div>
        <div class="vtile-subline">
          <span>${{s.rounds}}</span><span>${{s.layout}}</span>
        </div>
        <div class="vframe">${{body}}</div>
        <div class="vtile-bot">
          <div class="vstats">${{durTag}}${{renTag}}${{spTag}}</div>
          ${{r0Note}}
          <div class="vobs">${{s.obs || ""}}</div>
          <div class="vtile-actions">${{zoomBtn}}</div>
        </div>
      </div>`;
  }}).join("");

  const maxDur = Math.max(1, ...c.slots.map(s => s.dur || 0));
  const gridCls = st.gridCols === 2 ? "vgrid vgrid-2" : "vgrid vgrid-3";

  el.innerHTML = `
    <div class="case-pills">${{pills}}</div>
    <div class="case-meta">
      <div>
        <span class="case-title">${{c.title}}</span>
        <span class="case-id">${{c.id}} · ${{c.domain || ""}}</span>${{badgeExtra}}
        <div class="case-summary">${{subText}}</div>
      </div>
    </div>
    <div class="ctrl-bar">
      <button type="button" class="ctrl-btn" id="${{st.domId}}-play" onclick="toggleSyncPlay('${{st.domId}}')">▶ 同步播放</button>
      <button type="button" class="ctrl-btn" onclick="restartSync('${{st.domId}}')">↺ 重播</button>
      <button type="button" class="ctrl-btn" onclick="jumpKeyframe('${{st.domId}}')">★ 跳至关键帧</button>
      <button type="button" class="ctrl-btn" onclick="playKeySegment('${{st.domId}}')">⏱ 播放关键教学片段</button>
      <span class="ctrl-sep"></span>
      <label style="font-size:12px;color:var(--muted)">统一倍速</label>
      <select class="speed-sel" onchange="setSyncSpeed('${{st.domId}}', this.value)">
        ${{[0.5, 1, 1.5, 2, 4].map(sp => `<option value="${{sp}}" ${{sp===st.speed?'selected':''}}>${{sp}}×</option>`).join("")}}
      </select>
      <span class="ctrl-sep"></span>
      <div class="scrub-wrap">
        <input type="range" id="${{st.domId}}-scrub" min="0" max="${{maxDur.toFixed(2)}}" step="0.1" value="0" oninput="scrubSync('${{st.domId}}', this.value)"/>
        <span class="time-readout" id="${{st.domId}}-time">0.0s / ${{maxDur.toFixed(1)}}s</span>
      </div>
      <span class="ctrl-sep"></span>
      <button type="button" class="ctrl-btn" onclick="openPairModal('${{st.domId}}')">双视频并排</button>
      <button type="button" class="ctrl-btn" onclick="stepCase('${{st.domId}}', -1)">← 上一题</button>
      <button type="button" class="ctrl-btn" onclick="stepCase('${{st.domId}}', 1)">下一题 →</button>
    </div>
    <div class="${{gridCls}}">${{tiles}}</div>
  `;

  // Bind video progress sync (strictly loop=false!)
  const vids = getVideos(st.domId);
  vids.forEach(v => {{
    v.loop = false;
    v.playbackRate = st.speed;
    v.addEventListener("ended", () => {{
      if (vids.every(x => x.ended || x.paused)) {{
        st.playing = false;
        const b = document.getElementById(`${{st.domId}}-play`);
        if (b) b.textContent = "▶ 同步播放";
      }}
    }});
  }});
  if (vids.length) {{
    const masterV = vids.reduce((a, b) => (parseFloat(a.dataset.kf||0) > parseFloat(b.dataset.kf||0) ? a : b));
    masterV.addEventListener("timeupdate", () => {{
      const sc = document.getElementById(`${{st.domId}}-scrub`);
      const tm = document.getElementById(`${{st.domId}}-time`);
      if (sc) sc.value = masterV.currentTime.toFixed(2);
      if (tm) tm.textContent = `${{masterV.currentTime.toFixed(1)}}s / ${{maxDur.toFixed(1)}}s`;
    }});
  }}
}}

function getVideos(domId) {{
  return Array.from(document.querySelectorAll(`#${{domId}} video`));
}}

function selectCase(domId, idx) {{
  ACTIVE_THEATER_ID = domId;
  const st = THEATERS[domId];
  st.caseIdx = (idx + st.cases.length) % st.cases.length;
  drawTheater(st);
}}

function stepCase(domId, delta) {{
  const st = THEATERS[domId];
  selectCase(domId, st.caseIdx + delta);
}}

function toggleSyncPlay(domId) {{
  ACTIVE_THEATER_ID = domId;
  const st = THEATERS[domId];
  clearInterval(st.clipTimer);
  const vids = getVideos(domId);
  const btn = document.getElementById(`${{domId}}-play`);
  if (!st.playing) {{
    vids.forEach(v => {{
      v.playbackRate = st.speed;
      if (v.ended) v.currentTime = 0;
      v.play().catch(() => {{}});
    }});
    st.playing = true;
    if (btn) btn.textContent = "⏸ 同步暂停";
  }} else {{
    vids.forEach(v => v.pause());
    st.playing = false;
    if (btn) btn.textContent = "▶ 同步播放";
  }}
}}

function restartSync(domId) {{
  ACTIVE_THEATER_ID = domId;
  const st = THEATERS[domId];
  clearInterval(st.clipTimer);
  const vids = getVideos(domId);
  vids.forEach(v => {{ v.currentTime = 0; v.playbackRate = st.speed; v.play().catch(() => {{}}); }});
  st.playing = true;
  const btn = document.getElementById(`${{domId}}-play`);
  if (btn) btn.textContent = "⏸ 同步暂停";
}}

function jumpKeyframe(domId) {{
  ACTIVE_THEATER_ID = domId;
  const st = THEATERS[domId];
  clearInterval(st.clipTimer);
  const vids = getVideos(domId);
  vids.forEach(v => {{
    v.pause();
    const kf = parseFloat(v.dataset.kf || "0");
    if (!isNaN(kf)) v.currentTime = kf;
  }});
  st.playing = false;
  const btn = document.getElementById(`${{domId}}-play`);
  if (btn) btn.textContent = "▶ 同步播放";
}}

function playKeySegment(domId) {{
  ACTIVE_THEATER_ID = domId;
  const st = THEATERS[domId];
  clearInterval(st.clipTimer);
  const vids = getVideos(domId);
  vids.forEach(v => {{
    const cs = parseFloat(v.dataset.cs || "0");
    v.currentTime = cs;
    v.playbackRate = st.speed;
    v.play().catch(() => {{}});
  }});
  st.playing = true;
  const btn = document.getElementById(`${{domId}}-play`);
  if (btn) btn.textContent = "⏸ 同步暂停";
  st.clipTimer = setInterval(() => {{
    let anyPlaying = false;
    vids.forEach(v => {{
      const ce = parseFloat(v.dataset.ce || "999");
      if (!v.paused && v.currentTime >= ce) {{
        v.pause();
      }}
      if (!v.paused && !v.ended) anyPlaying = true;
    }});
    if (!anyPlaying) {{
      clearInterval(st.clipTimer);
      st.playing = false;
      if (btn) btn.textContent = "▶ 同步播放";
    }}
  }}, 120);
}}

function setSyncSpeed(domId, sp) {{
  const st = THEATERS[domId];
  st.speed = parseFloat(sp) || 1.0;
  getVideos(domId).forEach(v => {{ v.playbackRate = st.speed; }});
}}

function scrubSync(domId, val) {{
  const t = parseFloat(val) || 0;
  getVideos(domId).forEach(v => {{
    if (v.duration && t <= v.duration) v.currentTime = t;
    else if (v.duration) v.currentTime = Math.max(0, v.duration - 0.1);
  }});
}}

function openZoom(domId, slotIdx) {{
  const st = THEATERS[domId];
  const c = st.cases[st.caseIdx];
  const s = c.slots[slotIdx];
  if (!s || !s.mp4) return;
  document.getElementById("zoom-title").textContent = `${{c.title}} — ${{s.name}} (${{s.venue}} · ${{s.layout}})`;
  document.getElementById("zoom-desc").textContent = `真实时长 ${{s.dur}}s | ${{s.sp===1?'空间排版通过':'空间排版失败'}} | ${{s.obs || ""}}`;
  const v = document.getElementById("zoom-vid");
  v.src = s.mp4;
  v.poster = s.poster || "";
  v.loop = false;
  v.load();
  document.getElementById("zoom-modal").classList.add("open");
}}

function openPairModal(domId) {{
  const st = THEATERS[domId];
  const c = st.cases[st.caseIdx];
  const ready = c.slots.filter(s => s.status === "ready" && s.mp4);
  if (ready.length < 2) return;
  PAIR_STATE.slots = ready;
  PAIR_STATE.leftIdx = 0;
  PAIR_STATE.rightIdx = ready.length - 1;
  document.getElementById("pair-title").textContent = `双视频并排对比 — ${{c.title}} (${{c.id}})`;
  const opts = ready.map((s, i) => `<option value="${{i}}">${{s.name}} (${{s.layout}})</option>`).join("");
  const sl = document.getElementById("pair-sel-l");
  const sr = document.getElementById("pair-sel-r");
  sl.innerHTML = opts; sr.innerHTML = opts;
  sl.value = "0"; sr.value = String(ready.length - 1);
  refreshPairModal();
  document.getElementById("pair-modal").classList.add("open");
}}

function refreshPairModal() {{
  const l = PAIR_STATE.slots[parseInt(document.getElementById("pair-sel-l").value, 10) || 0];
  const r = PAIR_STATE.slots[parseInt(document.getElementById("pair-sel-r").value, 10) || 0];
  const mk = (s) => `
    <div class="vtile${{s.is_ours?' is-ours':''}}">
      <div class="vtile-top"><div class="vtile-name">${{s.name}}</div><div class="vtile-venue">${{s.venue}} · ${{s.dur}}s</div></div>
      <div class="vframe"><video data-kf="${{s.kf_sec}}" poster="${{s.poster}}" controls playsinline preload="metadata"><source src="${{s.mp4}}" type="video/mp4"/></video></div>
      <div class="vtile-bot"><div class="vobs">${{s.obs || ""}}</div></div>
    </div>`;
  document.getElementById("pair-grid").innerHTML = mk(l) + mk(r);
}}

function pairTogglePlay() {{
  const vs = Array.from(document.querySelectorAll("#pair-grid video"));
  if (!vs.length) return;
  if (vs[0].paused) vs.forEach(v => v.play().catch(() => {{}}));
  else vs.forEach(v => v.pause());
}}

function pairJumpKf() {{
  document.querySelectorAll("#pair-grid video").forEach(v => {{
    v.pause(); v.currentTime = parseFloat(v.dataset.kf || "0");
  }});
}}

function closeModal(id) {{
  const m = document.getElementById(id);
  m.classList.remove("open");
  m.querySelectorAll("video").forEach(v => v.pause());
}}

function togglePresent() {{
  document.body.classList.toggle("present-mode");
}}

function showWtlChart(kind, btn) {{
  document.getElementById("wtl-chart-joint").style.display = kind === "joint" ? "block" : "none";
  document.getElementById("wtl-chart-sp").style.display = kind === "sp" ? "block" : "none";
  btn.parentElement.querySelectorAll(".mini-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
}}

// Keyboard shortcuts
document.addEventListener("keydown", (e) => {{
  if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
  if (e.key === "Escape") {{
    closeModal("zoom-modal"); closeModal("pair-modal");
    document.body.classList.remove("present-mode");
    return;
  }}
  if (e.code === "Space") {{ e.preventDefault(); toggleSyncPlay(ACTIVE_THEATER_ID); }}
  else if (e.key === "k" || e.key === "K") {{ jumpKeyframe(ACTIVE_THEATER_ID); }}
  else if (e.key === "s" || e.key === "S") {{ playKeySegment(ACTIVE_THEATER_ID); }}
  else if (e.key === "r" || e.key === "R") {{ restartSync(ACTIVE_THEATER_ID); }}
  else if (e.key === "f" || e.key === "F") {{ togglePresent(); }}
  else if (e.key === "ArrowLeft") {{ stepCase(ACTIVE_THEATER_ID, -1); }}
  else if (e.key === "ArrowRight") {{ stepCase(ACTIVE_THEATER_ID, 1); }}
}});

// Mount all 6 theaters directly on page
renderTheater("theater-a", VMAT.section_a_raw, 3, false);
renderTheater("theater-b", VMAT.section_b_layout, 3, false);
renderTheater("theater-c", VMAT.section_c_oss, 3, false);
renderTheater("theater-d", VMAT.section_d_ablation, 2, false);
renderTheater("theater-e", VMAT.section_e_transfer, 2, false);
renderTheater("theater-f", VMAT.section_f_failures, 3, true);
</script>
</body>
</html>
"""
    out = SHOWCASE_DIR / "index.html"
    out.write_text(page, encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    build_html()
