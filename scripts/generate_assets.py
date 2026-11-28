#!/usr/bin/env python3
"""
Borderless 3D SVG Generator for atharva081106 GitHub Profile README.

Generates transparent-background dark and light SVG variants (*-dark.svg, *-light.svg)
with zero outer card rectangles, zero inner boxes, curved orbital topology, 3D hexagonal
prisms, smooth cubic-bezier capability splines, and a 3D wireframe terrain footer.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import html
import json
import math
import os
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "telemetry_snapshot.json"
ASSETS_DIR = ROOT / "assets"

THEMES = {
    "dark": {
        "accent": "#7aa2b8",
        "accent_mid": "#54768a",
        "accent_dim": "#334857",
        "accent_faint": "#212d38",
        "peak": "#c4a476",
        "peak_mid": "#997f5b",
        "peak_dim": "#735f43",
        "live": "#689f84",
        "text_1": "#e6edf3",
        "text_2": "#9aa4b0",
        "text_3": "#6e7781",
        "line": "#2a313c",
        "line_soft": "#1d222b",
        "empty_tile": "#161b22",
        "empty_stroke": "#242b36",
        "void": "#0d1117",
        "pillar_ramp": [
            ("#7aa2b8", "#59798c", "#435c6b"),
            ("#637d91", "#4c6273", "#3a4b59"),
            ("#506373", "#3e4e5c", "#303d47"),
            ("#414f5c", "#333f4a", "#273038"),
            ("#343e47", "#293138", "#20262c"),
            ("#282f36", "#20262b", "#181d21"),
        ],
        "iso_tiers": [
            ("#334d5c", "#263a45", "#1c2b33", "#446578"),
            ("#4c758a", "#3a5b6b", "#2c4654", "#6596b0"),
            ("#73a0b8", "#587c8f", "#446170", "#8fbcd4"),
            ("#c4a476", "#997f5b", "#786347", "#dbc095"),
        ],
    },
    "light": {
        "accent": "#2f6f8f",
        "accent_mid": "#4e86a3",
        "accent_dim": "#8eb4c9",
        "accent_faint": "#c7dce8",
        "peak": "#a67537",
        "peak_mid": "#855c29",
        "peak_dim": "#63431c",
        "live": "#2e7d57",
        "text_1": "#1f2328",
        "text_2": "#59636e",
        "text_3": "#818b98",
        "line": "#d0d7de",
        "line_soft": "#e5e9ef",
        "empty_tile": "#eef2f6",
        "empty_stroke": "#d8dee4",
        "void": "#ffffff",
        "pillar_ramp": [
            ("#2f6f8f", "#245770", "#1b4357"),
            ("#4a7c96", "#3a6378", "#2d4e5e"),
            ("#648ba1", "#4f7082", "#3e5866"),
            ("#7e9bab", "#657f8c", "#4f6570"),
            ("#97abb5", "#7a8d96", "#62727a"),
            ("#b2c0c7", "#93a0a6", "#778387"),
        ],
        "iso_tiers": [
            ("#9bc0d4", "#7da3b8", "#618499", "#7ea7bd"),
            ("#6096b3", "#4b7991", "#3b6073", "#4c84a1"),
            ("#2f6f8f", "#235770", "#1a4257", "#275f7a"),
            ("#b88644", "#946a34", "#735126", "#9c6f33"),
        ],
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'Cascadia Mono', Menlo, Consolas, monospace"


def esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def fetch_live_snapshot(existing: dict) -> dict:
    username = existing.get("username", "atharva081106")
    headers = {"User-Agent": "atharva081106-telemetry-bot"}
    token = os.environ.get("GITHUB_TOKEN")

    try:
        req = urllib.request.Request(
            f"https://github.com/users/{username}/contributions", headers=headers
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            page = r.read().decode("utf-8", errors="replace")

        m_total = re.search(r"(\d[\d,]*)\s+contributions?\s+in\s+the\s+last\s+year", page)
        declared_total = int(m_total.group(1).replace(",", "")) if m_total else None

        cells = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"[^>]*data-level="(\d)"',
            page,
        )
        if not cells:
            cells = re.findall(
                r'id="([^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"',
                page,
            )
            id_to_date = {cid: (dt, int(lvl)) for cid, dt, lvl in cells}
        else:
            id_to_date = {cid: (dt, int(lvl)) for dt, cid, lvl in cells}

        tips = re.findall(r'for="([^"]+)"[^>]*>([^<]+)</tool-tip>', page)
        daily = []
        for cid, txt in tips:
            if cid in id_to_date:
                dt, lvl = id_to_date[cid]
                m = re.search(r"(\d+)\s+contribution", txt)
                cnt = int(m.group(1)) if m else 0
                daily.append({"date": dt, "count": cnt, "level": lvl})
        daily.sort(key=lambda d: d["date"])

        if daily:
            active_days = sum(1 for d in daily if d["count"] > 0)
            cur, best = 0, 0
            for d in daily:
                if d["count"] > 0:
                    cur += 1
                    best = max(best, cur)
                else:
                    cur = 0
            best_day = max(daily, key=lambda d: d["count"])
            monthly = defaultdict(int)
            for d in daily:
                monthly[d["date"][:7]] += d["count"]

            existing["contributions"] = {
                "total_last_year": declared_total or sum(d["count"] for d in daily),
                "active_days": active_days,
                "total_days": len(daily),
                "best_streak": best,
                "peak_day": best_day,
                "monthly": dict(sorted(monthly.items())),
                "daily": daily,
            }
    except Exception as exc:
        print(f"[warn] Could not refresh contribution calendar: {exc}")

    api_headers = {
        "User-Agent": "atharva081106-telemetry-bot",
        "Accept": "application/vnd.github+json",
    }
    if token:
        api_headers["Authorization"] = f"Bearer {token}"

    try:
        req = urllib.request.Request(
            f"https://api.github.com/users/{username}", headers=api_headers
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            user = json.loads(r.read().decode())
        existing["public_repos"] = user.get("public_repos", existing.get("public_repos"))

        req_r = urllib.request.Request(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner",
            headers=api_headers,
        )
        with urllib.request.urlopen(req_r, timeout=20) as r:
            repos = json.loads(r.read().decode())

        if isinstance(repos, list) and repos:
            orig = [rp for rp in repos if not rp.get("fork")]
            forks = [rp for rp in repos if rp.get("fork")]
            existing["original_public_repos"] = len(orig)
            existing["forked_public_repos"] = len(forks)

            lang_totals: dict[str, int] = defaultdict(int)
            for rp in orig:
                try:
                    req_l = urllib.request.Request(rp["languages_url"], headers=api_headers)
                    with urllib.request.urlopen(req_l, timeout=15) as rl:
                        ls = json.loads(rl.read().decode())
                    for k, v in ls.items():
                        lang_totals[k] += int(v)
                except Exception:
                    pass
            if lang_totals:
                existing["languages_public_bytes"] = dict(
                    sorted(lang_totals.items(), key=lambda x: -x[1])
                )
    except Exception as exc:
        print(f"[warn] Could not refresh REST API stats: {exc}")

    existing["refreshed_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return existing


def catmull_rom_closed_path(pts: list[tuple[float, float]], tension: float = 0.28) -> str:
    """Smooth closed cubic-bezier loop through polygon vertices."""
    n = len(pts)
    d = [f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        c1x = p1[0] + (p2[0] - p0[0]) * tension
        c1y = p1[1] + (p2[1] - p0[1]) * tension
        c2x = p2[0] - (p3[0] - p1[0]) * tension
        c2y = p2[1] - (p3[1] - p1[1]) * tension
        d.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    d.append("Z")
    return " ".join(d)


# =============================================================================
# 1. BORDERLESS 4D->3D WIREFRAME HERO + OPEN TYPOGRAPHY
# =============================================================================
def build_hero_svg(snap: dict, theme: str) -> str:
    c = THEMES[theme]
    contribs = snap["contributions"]
    total_contribs = contribs["total_last_year"]
    active_days = contribs["active_days"]
    peak_cnt = contribs["peak_day"]["count"]
    public_repos = snap.get("public_repos", 18)

    verts_4d = [
        (
            1.0 if (i & 1) else -1.0,
            1.0 if (i & 2) else -1.0,
            1.0 if (i & 4) else -1.0,
            1.0 if (i & 8) else -1.0,
        )
        for i in range(16)
    ]
    edges_4d = [
        (i, i ^ bit, bit == 8)
        for i in range(16)
        for bit in (1, 2, 4, 8)
        if i < (i ^ bit)
    ]

    oct_verts = [
        (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
        (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0),
    ]
    oct_faces = [
        (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
        (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4),
    ]

    cx0, cy0 = 186.0, 166.0
    n_frames = 49

    def project_4d_point(v4, a_xw, a_yz, a_xz):
        x, y, z, w = v4
        ca, sa = math.cos(a_xw), math.sin(a_xw)
        x, w = x * ca - w * sa, x * sa + w * ca
        ca, sa = math.cos(a_yz), math.sin(a_yz)
        y, z = y * ca - z * sa, y * sa + z * ca
        ca, sa = math.cos(a_xz), math.sin(a_xz)
        x, z = x * ca - z * sa, x * sa + z * ca
        scale3 = 2.05 / (2.68 - w)
        x3, y3, z3 = x * scale3, y * scale3, z * scale3
        scale2 = 178.0 / (4.35 - z3)
        return cx0 + x3 * scale2, cy0 + y3 * scale2, z3

    def rotate_3d_point(v3, ax, ay):
        x, y, z = v3
        ca, sa = math.cos(ay), math.sin(ay)
        x, z = x * ca - z * sa, x * sa + z * ca
        ca, sa = math.cos(ax), math.sin(ax)
        y, z = y * ca - z * sa, y * sa + z * ca
        scale2 = 178.0 / (4.35 - z)
        return cx0 + x * scale2, cy0 + y * scale2, (x, y, z)

    v_frames = [[] for _ in range(16)]
    for fi in range(n_frames):
        t = (fi / (n_frames - 1)) * 2.0 * math.pi
        for vi, v4 in enumerate(verts_4d):
            v_frames[vi].append(project_4d_point(v4, t, 0.42 + 0.32 * math.sin(t), t * 0.5))

    oct_face_frames = [[] for _ in range(len(oct_faces))]
    for fi in range(n_frames):
        t = (fi / (n_frames - 1)) * 2.0 * math.pi
        pts_3d = [rotate_3d_point(v, 0.45 + 0.25 * math.cos(t), -t) for v in oct_verts]
        for idx, (a, b, c_idx) in enumerate(oct_faces):
            pa, pb, pc = pts_3d[a], pts_3d[b], pts_3d[c_idx]
            ux, uy, uz = pb[2][0] - pa[2][0], pb[2][1] - pa[2][1], pb[2][2] - pa[2][2]
            vx, vy, vz = pc[2][0] - pa[2][0], pc[2][1] - pa[2][1], pc[2][2] - pa[2][2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            norm_len = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            dot = (nx * -0.35 + ny * -0.45 + nz * 0.82) / norm_len
            op = max(0.05, min(0.24, 0.08 + 0.16 * dot))
            pts_str = f"{pa[0]:.1f},{pa[1]:.1f} {pb[0]:.1f},{pb[1]:.1f} {pc[0]:.1f},{pc[1]:.1f}"
            oct_face_frames[idx].append((pts_str, op))

    oct_svg = []
    for idx, frames in enumerate(oct_face_frames):
        pts_vals = ";".join(f[0] for f in frames)
        op_vals = ";".join(f"{f[1]:.2f}" for f in frames)
        fill = c["accent"] if idx % 2 == 0 else c["accent_mid"]
        oct_svg.append(
            f'<polygon points="{frames[0][0]}" fill="{fill}" fill-opacity="{frames[0][1]:.2f}" '
            f'stroke="{c["text_2"]}" stroke-opacity="0.28" stroke-width="0.75">'
            f'<animate attributeName="points" values="{pts_vals}" dur="18s" repeatCount="indefinite"/>'
            f'<animate attributeName="fill-opacity" values="{op_vals}" dur="18s" repeatCount="indefinite"/>'
            f"</polygon>"
        )

    edge_svg = []
    for i, j, is_w in edges_4d:
        x1_vals = ";".join(f"{v_frames[i][fi][0]:.1f}" for fi in range(n_frames))
        y1_vals = ";".join(f"{v_frames[i][fi][1]:.1f}" for fi in range(n_frames))
        x2_vals = ";".join(f"{v_frames[j][fi][0]:.1f}" for fi in range(n_frames))
        y2_vals = ";".join(f"{v_frames[j][fi][1]:.1f}" for fi in range(n_frames))
        stroke = c["accent_mid"] if is_w else (c["accent"] if (i & 8) else c["text_3"])
        opacity = "0.48" if is_w else ("0.85" if (i & 8) else "0.35")
        width = "0.9" if is_w else ("1.35" if (i & 8) else "0.9")
        edge_svg.append(
            f'<line x1="{v_frames[i][0][0]:.1f}" y1="{v_frames[i][0][1]:.1f}" '
            f'x2="{v_frames[j][0][0]:.1f}" y2="{v_frames[j][0][1]:.1f}" '
            f'stroke="{stroke}" stroke-opacity="{opacity}" stroke-width="{width}" stroke-linecap="round">'
            f'<animate attributeName="x1" values="{x1_vals}" dur="18s" repeatCount="indefinite"/>'
            f'<animate attributeName="y1" values="{y1_vals}" dur="18s" repeatCount="indefinite"/>'
            f'<animate attributeName="x2" values="{x2_vals}" dur="18s" repeatCount="indefinite"/>'
            f'<animate attributeName="y2" values="{y2_vals}" dur="18s" repeatCount="indefinite"/>'
            f"</line>"
        )

    node_svg = []
    for vi in range(16):
        cx_vals = ";".join(f"{v_frames[vi][fi][0]:.1f}" for fi in range(n_frames))
        cy_vals = ";".join(f"{v_frames[vi][fi][1]:.1f}" for fi in range(n_frames))
        col = c["accent"] if (vi & 8) else c["text_3"]
        node_svg.append(
            f'<circle cx="{v_frames[vi][0][0]:.1f}" cy="{v_frames[vi][0][1]:.1f}" r="2.3" '
            f'fill="{col}" stroke="{c["void"]}" stroke-width="0.8">'
            f'<animate attributeName="cx" values="{cx_vals}" dur="18s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{cy_vals}" dur="18s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 330" width="960" height="330" role="img" aria-label="Atharva Upendra Wani overview and rotating 4D wireframe">
  <ellipse cx="{cx0}" cy="{cy0}" rx="146" ry="44" transform="rotate(-11 {cx0} {cy0})" fill="none" stroke="{c["line"]}" stroke-opacity="0.7" stroke-width="0.85"/>
  <ellipse cx="{cx0}" cy="{cy0}" rx="124" ry="46" transform="rotate(14 {cx0} {cy0})" fill="none" stroke="{c["line"]}" stroke-opacity="0.45" stroke-width="0.85" stroke-dasharray="3 4"/>

  {"".join(oct_svg)}
  {"".join(edge_svg)}
  {"".join(node_svg)}

  <!-- Unboxed editorial typography and open metric columns -->
  <text x="410" y="60" font-family="{FONT_MONO}" font-size="11.5" fill="{c["accent"]}">Pune, India</text>
  <text x="410" y="98" font-family="{FONT_SANS}" font-size="31" font-weight="600" fill="{c["text_1"]}">Atharva Upendra Wani</text>
  <text x="410" y="126" font-family="{FONT_SANS}" font-size="14.5" fill="{c["text_2"]}">AI and ML Engineer · Agentic systems, multimodal vision, FastAPI</text>
  <text x="410" y="149" font-family="{FONT_SANS}" font-size="12.5" fill="{c["text_3"]}">B.Tech AI/ML (8.90 CGPA) · IIT Madras BS Data Science · Ex-Boatigo AI Intern</text>

  <line x1="410" y1="176" x2="932" y2="176" stroke="{c["line"]}" stroke-width="1"/>

  <!-- Four unboxed stat columns -->
  <text x="410" y="216" font-family="{FONT_MONO}" font-size="24" font-weight="600" fill="{c["text_1"]}">{total_contribs}</text>
  <text x="410" y="236" font-family="{FONT_SANS}" font-size="12" fill="{c["text_2"]}">Contributions (12m)</text>
  <text x="410" y="252" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">{active_days} active · peak {peak_cnt}/d</text>

  <text x="556" y="216" font-family="{FONT_MONO}" font-size="24" font-weight="600" fill="{c["text_1"]}">477</text>
  <text x="556" y="236" font-family="{FONT_SANS}" font-size="12" fill="{c["text_2"]}">Verified tests</text>
  <text x="556" y="252" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">389 + 81 + 7 suites</text>

  <text x="692" y="216" font-family="{FONT_MONO}" font-size="24" font-weight="600" fill="{c["accent"]}">&lt;200 ms</text>
  <text x="692" y="236" font-family="{FONT_SANS}" font-size="12" fill="{c["text_2"]}">FastAPI &amp; ONNX</text>
  <text x="692" y="252" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">3.4 ms INT8 tile</text>

  <text x="838" y="216" font-family="{FONT_MONO}" font-size="24" font-weight="600" fill="{c["text_1"]}">{public_repos}/3</text>
  <text x="838" y="236" font-family="{FONT_SANS}" font-size="12" fill="{c["text_2"]}">Repos / live</text>
  <text x="838" y="252" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">3 deployed apps</text>
</svg>'''


# =============================================================================
# 2. BORDERLESS 3D ISOMETRIC CONTRIBUTION TERRAIN
# =============================================================================
def build_contrib_skyline_svg(snap: dict, theme: str) -> str:
    c = THEMES[theme]
    contribs = snap["contributions"]
    daily = contribs["daily"]
    total = contribs["total_last_year"]
    active_days = contribs["active_days"]
    best_streak = contribs["best_streak"]
    peak = contribs["peak_day"]
    monthly = contribs["monthly"]

    grid = [(idx // 7, idx % 7, item["date"], item["count"]) for idx, item in enumerate(daily)]
    max_w = max((g[0] for g in grid), default=52)

    ox, oy = 112.0, 126.0
    wx, wy = 14.2, 1.95
    ux, uy = -11.3, 11.8

    def iso_pt(w: float, d: float, h: float = 0.0) -> tuple[float, float]:
        return ox + w * wx + d * ux, oy + w * wy + d * uy - h

    def prism_height(cnt: int) -> float:
        return 0.0 if cnt <= 0 else 6.0 + 10.4 * (cnt ** 0.56)

    def prism_colors(cnt: int) -> tuple[str, str, str, str]:
        if cnt <= 0:
            return c["empty_tile"], c["empty_tile"], c["empty_tile"], c["empty_stroke"]
        if cnt <= 3:
            return c["iso_tiers"][0]
        if cnt <= 11:
            return c["iso_tiers"][1]
        if cnt <= 29:
            return c["iso_tiers"][2]
        return c["iso_tiers"][3]

    grid_sorted = sorted(grid, key=lambda g: (g[1], g[0]))
    prisms = []
    peak_top_xy = None
    sep_anchor_xy = None

    pad = 0.14
    for w, d, dt, cnt in grid_sorted:
        h = prism_height(cnt)
        top_c, left_c, right_c, stroke_c = prism_colors(cnt)
        p_back = iso_pt(w + pad, d + pad, h)
        p_right = iso_pt(w + 1 - pad, d + pad, h)
        p_front = iso_pt(w + 1 - pad, d + 1 - pad, h)
        p_left = iso_pt(w + pad, d + 1 - pad, h)

        if h <= 0.1:
            pts = f"{p_back[0]:.1f},{p_back[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {p_front[0]:.1f},{p_front[1]:.1f} {p_left[0]:.1f},{p_left[1]:.1f}"
            prisms.append(f'<polygon points="{pts}" fill="{top_c}" stroke="{stroke_c}" stroke-width="0.45"/>')
            continue

        b_right = iso_pt(w + 1 - pad, d + pad, 0)
        b_front = iso_pt(w + 1 - pad, d + 1 - pad, 0)
        b_left = iso_pt(w + pad, d + 1 - pad, 0)

        left_pts = f"{p_left[0]:.1f},{p_left[1]:.1f} {p_front[0]:.1f},{p_front[1]:.1f} {b_front[0]:.1f},{b_front[1]:.1f} {b_left[0]:.1f},{b_left[1]:.1f}"
        right_pts = f"{p_front[0]:.1f},{p_front[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {b_right[0]:.1f},{b_right[1]:.1f} {b_front[0]:.1f},{b_front[1]:.1f}"
        top_pts = f"{p_back[0]:.1f},{p_back[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {p_front[0]:.1f},{p_front[1]:.1f} {p_left[0]:.1f},{p_left[1]:.1f}"

        prisms.append(
            f'<polygon points="{left_pts}" fill="{left_c}" stroke="{c["void"]}" stroke-opacity="0.35" stroke-width="0.35"/>'
            f'<polygon points="{right_pts}" fill="{right_c}" stroke="{c["void"]}" stroke-opacity="0.35" stroke-width="0.35"/>'
            f'<polygon points="{top_pts}" fill="{top_c}" stroke="{stroke_c}" stroke-width="0.5"/>'
        )

        cx_top = (p_back[0] + p_front[0]) * 0.5
        cy_top = (p_back[1] + p_front[1]) * 0.5
        if dt == peak["date"]:
            peak_top_xy = (cx_top, cy_top)
        if dt.startswith("2026-09") and cnt >= 25 and sep_anchor_xy is None:
            sep_anchor_xy = (cx_top, cy_top)

    if not peak_top_xy:
        peak_top_xy = iso_pt(max_w - 2, 0, 100)
    if not sep_anchor_xy:
        sep_anchor_xy = iso_pt(42, 3, 70)

    month_labels = []
    seen_m = set()
    for w, d, dt, _ in grid:
        if d == 6:
            ym = dt[:7]
            if ym not in seen_m and int(dt[8:10]) <= 10:
                seen_m.add(ym)
                mx, my = iso_pt(w + 0.4, 7.85, 0)
                lbl = datetime.strptime(ym, "%Y-%m").strftime("%b")
                month_labels.append(
                    f'<text x="{mx:.1f}" y="{my:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}" text-anchor="middle">{lbl}</text>'
                )

    sep_total = monthly.get("2026-09", max(monthly.values()) if monthly else 0)
    nov_total = monthly.get("2026-11", 0)
    px, py = peak_top_xy
    sx, sy = sep_anchor_xy

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 390" width="960" height="390" role="img" aria-label="Isometric 3D view of {total} GitHub contributions across 371 days">
  <text x="16" y="26" font-family="{FONT_MONO}" font-size="11" fill="{c["text_3"]}">371 days (53 × 7 isometric terrain) · github.com/users/atharva081106/contributions</text>

  <g>{"".join(prisms)}</g>
  {"".join(month_labels)}

  <!-- Unboxed leader annotations -->
  <circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{c["peak"]}" stroke="{c["void"]}" stroke-width="0.9"/>
  <polyline points="{px:.1f},{py:.1f} {px-20:.1f},{py-22:.1f} {px-172:.1f},{py-22:.1f}" fill="none" stroke="{c["peak"]}" stroke-opacity="0.7" stroke-width="1"/>
  <text x="{px-24:.1f}" y="{py-27:.1f}" font-family="{FONT_MONO}" font-size="10" fill="{c["peak"]}" text-anchor="end">Peak {peak["date"]}: {peak["count"]}</text>

  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.8" fill="{c["accent"]}"/>
  <polyline points="{sx:.1f},{sy:.1f} {sx-18:.1f},{sy-38:.1f} {sx-158:.1f},{sy-38:.1f}" fill="none" stroke="{c["accent"]}" stroke-opacity="0.7" stroke-width="1"/>
  <text x="{sx-22:.1f}" y="{sy-43:.1f}" font-family="{FONT_MONO}" font-size="10" fill="{c["accent"]}" text-anchor="end">Sep 2026: {sep_total} contribs</text>

  <!-- Unboxed summary strip -->
  <line x1="16" y1="350" x2="944" y2="350" stroke="{c["line"]}" stroke-width="0.8"/>
  <text x="16" y="374" font-family="{FONT_MONO}" font-size="11" fill="{c["text_1"]}">Total {total}</text>
  <text x="128" y="374" font-family="{FONT_MONO}" font-size="11" fill="{c["text_2"]}">Active {active_days}/371</text>
  <text x="272" y="374" font-family="{FONT_MONO}" font-size="11" fill="{c["text_2"]}">Streak {best_streak}d</text>
  <text x="388" y="374" font-family="{FONT_MONO}" font-size="11" fill="{c["text_2"]}">Nov {nov_total}</text>

  <circle cx="806" cy="370" r="4" fill="{c["empty_tile"]}" stroke="{c["empty_stroke"]}"/>
  <circle cx="822" cy="370" r="4" fill="{c["iso_tiers"][0][0]}"/>
  <circle cx="838" cy="370" r="4" fill="{c["iso_tiers"][1][0]}"/>
  <circle cx="854" cy="370" r="4" fill="{c["iso_tiers"][2][0]}"/>
  <circle cx="870" cy="370" r="4" fill="{c["iso_tiers"][3][0]}"/>
  <text x="882" y="374" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}">0 → {peak["count"]}/day</text>
</svg>'''


# =============================================================================
# 3. BORDERLESS 3D HEXAGONAL PRISM PILLARS + SMOOTH SPLINE CAPABILITY LOOP
# =============================================================================
def build_stack_prisms_svg(snap: dict, theme: str) -> str:
    c = THEMES[theme]
    langs = snap["languages_public_bytes"]
    total_bytes = sum(langs.values()) or 1

    py_b = langs.get("Python", 0)
    nb_b = langs.get("Jupyter Notebook", 0)
    ts_b = langs.get("TypeScript", 0)
    js_b = langs.get("JavaScript", 0)
    web_b = langs.get("CSS", 0) + langs.get("HTML", 0)
    ops_b = total_bytes - (py_b + nb_b + ts_b + js_b + web_b)

    bars = [
        ("Python", py_b),
        ("Jupyter", nb_b),
        ("TypeScript", ts_b),
        ("JavaScript", js_b),
        ("HTML/CSS", web_b),
        ("SQL/Ops", ops_b),
    ]

    # 3D Isometric Hexagonal Prisms (much softer silhouette than rectangular pillars!)
    pillars_svg = []
    max_pct = max((b[1] / total_bytes) for b in bars) or 0.35
    rx, ry = 18.0, 9.0
    angles = [math.radians(a) for a in (0, 60, 120, 180, 240, 300)]

    for idx, (label, b_val) in enumerate(bars):
        pct = (b_val / total_bytes) * 100.0
        h = max(14.0, (b_val / total_bytes) / max_pct * 164.0)
        bx = 58.0 + idx * 69.0
        by = 266.0
        top_c, mid_c, dark_c = c["pillar_ramp"][idx]

        top_pts = [(bx + rx * math.cos(a), by - h + ry * math.sin(a)) for a in angles]
        bot_pts = [(bx + rx * math.cos(a), by + ry * math.sin(a)) for a in angles]

        # Front 3 visible faces of hexagon: (0->1), (1->2), (2->3)
        face_cols = [dark_c, mid_c, top_c]
        for fi in range(3):
            p0, p1 = top_pts[fi], top_pts[fi + 1]
            q1, q0 = bot_pts[fi + 1], bot_pts[fi]
            f_str = f"{p0[0]:.1f},{p0[1]:.1f} {p1[0]:.1f},{p1[1]:.1f} {q1[0]:.1f},{q1[1]:.1f} {q0[0]:.1f},{q0[1]:.1f}"
            pillars_svg.append(f'<polygon points="{f_str}" fill="{face_cols[fi]}"/>')

        t_str = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in top_pts)
        pillars_svg.append(
            f'<polygon points="{t_str}" fill="{top_c}" stroke="{c["void"]}" stroke-opacity="0.25" stroke-width="0.6"/>'
        )
        size_str = f"{b_val/1e6:.2f}M" if b_val >= 1_000_000 else f"{b_val/1e3:.0f}K"
        val_col = c["accent"] if idx == 0 else c["text_2"]
        pillars_svg.append(
            f'<text x="{bx:.1f}" y="{by - h - 16:.1f}" font-family="{FONT_MONO}" font-size="10.5" fill="{val_col}" text-anchor="middle">{pct:.1f}%</text>'
            f'<text x="{bx:.1f}" y="{by + 26:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="{c["text_1"]}" text-anchor="middle">{label}</text>'
            f'<text x="{bx:.1f}" y="{by + 40:.1f}" font-family="{FONT_MONO}" font-size="9" fill="{c["text_3"]}" text-anchor="middle">{size_str}B</text>'
        )

    # Right half: Concentric ellipses + smooth closed Catmull-Rom radar curve (no angular polygons)
    rcx, rcy = 720.0, 186.0
    radar_axes = [
        ("Agentic AI", 0.95, "LangGraph · HITL"),
        ("Multimodal CV", 0.93, "VLM · SAR · MediaPipe"),
        ("MLOps & ONNX", 0.91, "Optuna · INT8 · SHA-256"),
        ("FastAPI & SQL", 0.90, "<200ms · Guardrails"),
        ("RAG & Vectors", 0.88, "Qdrant · Grounding"),
        ("Web & 3D UI", 0.86, "Next 15 · Scroll 3D"),
    ]

    rings = [
        f'<ellipse cx="{rcx}" cy="{rcy}" rx="{96 * s:.1f}" ry="{78 * s:.1f}" fill="none" stroke="{c["line"]}" stroke-opacity="0.75" stroke-width="0.85"/>'
        for s in (0.3, 0.55, 0.78, 1.0)
    ]

    axis_lines, data_pts, dots, labels = [], [], [], []
    for k, (title, score, sub) in enumerate(radar_axes):
        ang = math.radians(-90 + k * 60)
        ex, ey = rcx + 96 * math.cos(ang), rcy + 78 * math.sin(ang)
        axis_lines.append(
            f'<line x1="{rcx}" y1="{rcy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{c["line"]}" stroke-opacity="0.7" stroke-width="0.8"/>'
        )
        vx, vy = rcx + 96 * score * math.cos(ang), rcy + 78 * score * math.sin(ang)
        data_pts.append((vx, vy))
        dots.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="3.2" fill="{c["accent"]}" stroke="{c["void"]}" stroke-width="0.9"/>')
        if k == 0:
            lx, ly, anchor = rcx, rcy - 98, "middle"
        elif k == 1:
            lx, ly, anchor = rcx + 110, rcy - 44, "start"
        elif k == 2:
            lx, ly, anchor = rcx + 110, rcy + 44, "start"
        elif k == 3:
            lx, ly, anchor = rcx, rcy + 100, "middle"
        elif k == 4:
            lx, ly, anchor = rcx - 110, rcy + 44, "end"
        else:
            lx, ly, anchor = rcx - 110, rcy - 44, "end"

        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{c["text_1"]}" text-anchor="{anchor}">{esc(title)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 14:.1f}" font-family="{FONT_MONO}" font-size="9" fill="{c["text_3"]}" text-anchor="{anchor}">{esc(sub)}</text>'
        )

    smooth_d = catmull_rom_closed_path(data_pts, tension=0.22)

    orig_repos = snap.get("original_public_repos", 16)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 330" width="960" height="330" role="img" aria-label="3D hexagonal language distribution and capability curve">
  <text x="16" y="24" font-family="{FONT_SANS}" font-size="15.5" font-weight="600" fill="{c["text_1"]}">{total_bytes/1e6:.2f} MB public source</text>
  <text x="16" y="42" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">{orig_repos} public repos · plus 1.56 MB Py, 452 KB TSX in SatQuery-AI</text>

  {"".join(pillars_svg)}

  <text x="506" y="24" font-family="{FONT_SANS}" font-size="15.5" font-weight="600" fill="{c["text_1"]}">Engineering focus areas</text>
  <text x="506" y="42" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">Covered across 7 shipped repositories</text>

  {"".join(rings)}
  {"".join(axis_lines)}
  <path d="{smooth_d}" fill="{c["accent"]}" fill-opacity="0.18" stroke="{c["accent"]}" stroke-width="1.5"/>
  {"".join(dots)}
  {"".join(labels)}
</svg>'''


# =============================================================================
# 4. BORDERLESS 3D ORBITAL CONSTELLATION (ZERO BOXES, CURVED ARCS & NODES)
# =============================================================================
def build_projects_topology_svg(snap: dict, theme: str) -> str:
    c = THEMES[theme]
    cx, cy = 480.0, 200.0

    # Organic orbital ellipses + curved Bezier links instead of stacked boxes
    nodes = [
        # (x, y, r, title, meta, is_live, align, dx, dy)
        (348.0, 198.0, 11.5, "SatQuery-AI", "69.04% CDVQA · 3.4ms INT8", True, "end", -18, -2),
        (612.0, 198.0, 11.5, "neoforge", "0.8980 F1 · 389 tests", True, "start", 18, -2),
        (268.0, 102.0, 9.0, "Coldpulse-Ops", "32,065 rows · LangGraph HITL", False, "end", -16, -2),
        (480.0, 74.0, 9.0, "Voice-Enabled_RAG", "5-stage LangGraph · Qdrant", False, "middle", 0, -34),
        (692.0, 102.0, 9.0, "costomer-churn-predictor-", "80.2% RF · FastAPI · Gauge", False, "start", 16, -2),
        (286.0, 298.0, 9.5, "me.atharva", "1,413 frames · Next.js 15", True, "end", -16, 4),
        (674.0, 298.0, 8.5, "GestureStrike", "21-landmark CV · 4-state FSM", False, "start", 16, 4),
    ]

    arcs = []
    for nx, ny, _, _, _, is_live, *_ in nodes:
        mx = (cx + nx) * 0.5
        my = (cy + ny) * 0.5 - (24 if ny < cy else -24)
        stroke = c["accent"] if is_live else c["line"]
        op = "0.55" if is_live else "0.85"
        arcs.append(
            f'<path d="M {cx},{cy} Q {mx:.1f},{my:.1f} {nx:.1f},{ny:.1f}" fill="none" stroke="{stroke}" stroke-opacity="{op}" stroke-width="1.2" stroke-dasharray="{"" if is_live else "3 4"}"/>'
        )

    node_svg = []
    for nx, ny, r, title, meta, is_live, align, dx, dy in nodes:
        ring_col = c["live"] if is_live else c["accent"]
        node_svg.append(
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{r + 5:.1f}" fill="none" stroke="{ring_col}" stroke-opacity="0.35" stroke-width="1"/>'
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{r:.1f}" fill="{ring_col}" fill-opacity="0.22" stroke="{ring_col}" stroke-width="1.5"/>'
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="3.2" fill="{ring_col}"/>'
            f'<text x="{nx + dx:.1f}" y="{ny + dy:.1f}" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{c["text_1"]}" text-anchor="{align}">{esc(title)}</text>'
            f'<text x="{nx + dx:.1f}" y="{ny + dy + 15:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_2"]}" text-anchor="{align}">{esc(meta)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 364" width="960" height="364" role="img" aria-label="Orbital system graph connecting seven repositories">
  <!-- 3D tilted orbital ellipses -->
  <ellipse cx="{cx}" cy="{cy}" rx="175" ry="56" fill="none" stroke="{c["line"]}" stroke-opacity="0.8" stroke-width="0.9"/>
  <ellipse cx="{cx}" cy="{cy}" rx="320" ry="118" fill="none" stroke="{c["line"]}" stroke-opacity="0.65" stroke-width="0.9"/>
  <ellipse cx="{cx}" cy="{cy}" rx="415" ry="152" fill="none" stroke="{c["line_soft"]}" stroke-opacity="0.8" stroke-width="0.8" stroke-dasharray="3 5"/>

  {"".join(arcs)}

  <!-- Center core anchor -->
  <circle cx="{cx}" cy="{cy}" r="22" fill="{c["accent"]}" fill-opacity="0.10" stroke="{c["accent"]}" stroke-opacity="0.55" stroke-width="1"/>
  <circle cx="{cx}" cy="{cy}" r="5" fill="{c["accent"]}"/>
  <text x="{cx}" y="{cy + 38}" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}" text-anchor="middle">7 shipped systems</text>

  {"".join(node_svg)}
</svg>'''


# =============================================================================
# 5. BORDERLESS 3D FLOWING SINE-WAVE MESH FOOTER
# =============================================================================
def build_footer_svg(theme: str) -> str:
    c = THEMES[theme]
    # 9 perspective 3D curved wave slices
    waves = []
    for row in range(8):
        depth = row / 7.0
        base_y = 26.0 + depth * 72.0
        amp = 6.0 + depth * 10.0
        pts = []
        for col in range(49):
            u = col / 48.0
            x = 24.0 + u * 912.0
            y = base_y + amp * math.sin(u * 3.1 * math.pi + depth * 1.4) * math.cos(u * 1.2 * math.pi)
            pts.append(f"{x:.1f},{y:.1f}")
        op = 0.16 + 0.34 * (1.0 - abs(depth - 0.5) * 1.6)
        col = c["accent"] if row in (3, 4) else c["line"]
        waves.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-opacity="{max(0.12, op):.2f}" stroke-width="0.9"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 116" width="960" height="116" role="img" aria-label="3D topographic wave footer">
  {"".join(waves)}
  <text x="480" y="54" font-family="{FONT_SANS}" font-size="13.5" font-weight="500" fill="{c["text_1"]}" text-anchor="middle">Atharva Upendra Wani · Pune, India</text>
  <text x="480" y="74" font-family="{FONT_MONO}" font-size="10.5" fill="{c["accent"]}" text-anchor="middle">me-atharva.vercel.app  ·  atharva.upendra.wani@gmail.com</text>
</svg>'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate borderless 3D SVG assets for profile README.")
    parser.add_argument("--fetch", action="store_true", help="Refresh telemetry_snapshot.json from GitHub")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("r", encoding="utf-8") as fh:
        snap = json.load(fh)

    if args.fetch:
        snap = fetch_live_snapshot(snap)
        with DATA_FILE.open("w", encoding="utf-8") as fh:
            json.dump(snap, fh, indent=2)

    builders = {
        "hero-3d-neural-core": lambda t: build_hero_svg(snap, t),
        "contrib-3d-skyline": lambda t: build_contrib_skyline_svg(snap, t),
        "stack-3d-prisms": lambda t: build_stack_prisms_svg(snap, t),
        "projects-3d-topology": lambda t: build_projects_topology_svg(snap, t),
        "footer-3d-horizon": lambda t: build_footer_svg(t),
    }

    for base_name, fn in builders.items():
        for theme in ("dark", "light"):
            svg_text = fn(theme)
            target = ASSETS_DIR / f"{base_name}-{theme}.svg"
            target.write_text(svg_text, encoding="utf-8")
            print(f"Wrote {target.relative_to(ROOT)} ({len(svg_text):,} bytes)")

    # Remove legacy single-theme SVGs if present
    for old in ("hero-3d-neural-core.svg", "contrib-3d-skyline.svg", "stack-3d-prisms.svg", "projects-3d-topology.svg", "footer-3d-horizon.svg"):
        old_path = ASSETS_DIR / old
        if old_path.exists():
            old_path.unlink()


if __name__ == "__main__":
    main()
