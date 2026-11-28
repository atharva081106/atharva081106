#!/usr/bin/env python3
"""
Deterministic 3D SVG Generator for atharva081106 GitHub Profile README.

Palette: Quiet graphite/slate surfaces with a single muted steel-teal accent (#7aa2b8)
and warm sandstone (#c4a476) reserved strictly for peak activity highlights.
Zero neon glows, zero laser sweeps, zero external font dependencies.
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

# Subtle Graphite & Steel-Teal Ramp
BG_OUTER = "#0b0d11"
BG_CARD = "#11141a"
BG_PANEL = "#151922"
BG_SUBTILE = "#141820"
BORDER_HAIRLINE = "#252a35"
BORDER_STRONG = "#323948"

ACCENT = "#7aa2b8"        # Muted steel-teal
ACCENT_SOFT = "#4f7285"
ACCENT_DEEP = "#2b4250"
PEAK_WARM = "#c4a476"     # Muted sandstone for peaks
SAGE_LIVE = "#689f84"     # Quiet sage for live HTTP 200 status

TEXT_PRIMARY = "#e6e8ec"
TEXT_SECONDARY = "#9aa2ae"
TEXT_MUTED = "#6d7582"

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


# =============================================================================
# 1. HERO: 4D->3D WIREFRAME TESSERACT + QUIET SUMMARY PANEL
# =============================================================================
def build_hero_svg(snap: dict) -> str:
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

    edges_4d = []
    for i in range(16):
        for bit in (1, 2, 4, 8):
            j = i ^ bit
            if i < j:
                edges_4d.append((i, j, bit == 8))

    oct_verts = [
        (0.0, -1.0, 0.0),
        (1.0, 0.0, 0.0),
        (0.0, 0.0, 1.0),
        (-1.0, 0.0, 0.0),
        (0.0, 0.0, -1.0),
        (0.0, 1.0, 0.0),
    ]
    oct_faces = [
        (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
        (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4),
    ]

    cx0, cy0 = 196.0, 186.0
    n_frames = 49

    def project_4d_point(v4, a_xw, a_yz, a_xz):
        x, y, z, w = v4
        c, s = math.cos(a_xw), math.sin(a_xw)
        x, w = x * c - w * s, x * s + w * c
        c, s = math.cos(a_yz), math.sin(a_yz)
        y, z = y * c - z * s, y * s + z * c
        c, s = math.cos(a_xz), math.sin(a_xz)
        x, z = x * c - z * s, x * s + z * c
        scale3 = 2.0 / (2.7 - w)
        x3, y3, z3 = x * scale3, y * scale3, z * scale3
        scale2 = 175.0 / (4.4 - z3)
        return cx0 + x3 * scale2, cy0 + y3 * scale2, z3

    def rotate_3d_point(v3, ax, ay):
        x, y, z = v3
        c, s = math.cos(ay), math.sin(ay)
        x, z = x * c - z * s, x * s + z * c
        c, s = math.cos(ax), math.sin(ax)
        y, z = y * c - z * s, y * s + z * c
        scale2 = 175.0 / (4.4 - z)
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
            op = max(0.05, min(0.28, 0.08 + 0.20 * dot))
            pts_str = f"{pa[0]:.1f},{pa[1]:.1f} {pb[0]:.1f},{pb[1]:.1f} {pc[0]:.1f},{pc[1]:.1f}"
            oct_face_frames[idx].append((pts_str, op))

    oct_svg = []
    for idx, frames in enumerate(oct_face_frames):
        pts_vals = ";".join(f[0] for f in frames)
        op_vals = ";".join(f"{f[1]:.2f}" for f in frames)
        fill = ACCENT if idx % 2 == 0 else "#495466"
        oct_svg.append(
            f'<polygon points="{frames[0][0]}" fill="{fill}" fill-opacity="{frames[0][1]:.2f}" '
            f'stroke="#9aa2ae" stroke-opacity="0.30" stroke-width="0.8">'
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
        stroke = "#506478" if is_w else (ACCENT if (i & 8) else "#3c4657")
        opacity = "0.52" if is_w else ("0.85" if (i & 8) else "0.42")
        width = "0.95" if is_w else ("1.35" if (i & 8) else "0.95")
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
        col = ACCENT if (vi & 8) else "#7c8696"
        node_svg.append(
            f'<circle cx="{v_frames[vi][0][0]:.1f}" cy="{v_frames[vi][0][1]:.1f}" r="2.4" '
            f'fill="{col}" stroke="{BG_CARD}" stroke-width="0.8">'
            f'<animate attributeName="cx" values="{cx_vals}" dur="18s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{cy_vals}" dur="18s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 368" width="960" height="368" role="img" aria-label="Atharva Upendra Wani profile overview and rotating 4D wireframe">
  <rect width="960" height="368" rx="14" fill="{BG_CARD}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <!-- Quiet orbital reference circles -->
  <ellipse cx="{cx0}" cy="{cy0}" rx="146" ry="44" transform="rotate(-10 {cx0} {cy0})" fill="none" stroke="#1f2530" stroke-width="0.9"/>
  <ellipse cx="{cx0}" cy="{cy0}" rx="124" ry="46" transform="rotate(14 {cx0} {cy0})" fill="none" stroke="#1c212b" stroke-width="0.9" stroke-dasharray="3 4"/>

  <!-- 3D Inner Octahedron & 4D Tesseract Wireframe -->
  {"".join(oct_svg)}
  {"".join(edge_svg)}
  {"".join(node_svg)}

  <text x="196" y="340" font-family="{FONT_MONO}" font-size="10" fill="{TEXT_MUTED}" text-anchor="middle">4D stereographic wireframe</text>

  <!-- Vertical hairline separator -->
  <line x1="392" y1="28" x2="392" y2="340" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <!-- Right editorial summary -->
  <text x="424" y="56" font-family="{FONT_MONO}" font-size="11.5" fill="{ACCENT}">Pune, India</text>
  <text x="424" y="92" font-family="{FONT_SANS}" font-size="28" font-weight="600" fill="{TEXT_PRIMARY}">Atharva Upendra Wani</text>
  <text x="424" y="118" font-family="{FONT_SANS}" font-size="14" fill="{TEXT_SECONDARY}">AI and ML Engineer · Agentic systems, multimodal vision, FastAPI</text>
  <text x="424" y="140" font-family="{FONT_SANS}" font-size="12.5" fill="{TEXT_MUTED}">B.Tech AI/ML (8.90 CGPA) · IIT Madras BS Data Science · Ex-Boatigo AI Intern</text>

  <line x1="424" y1="162" x2="928" y2="162" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <!-- 2x2 Quiet Metric Grid -->
  <rect x="424" y="180" width="244" height="72" rx="8" fill="{BG_PANEL}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="440" y="210" font-family="{FONT_MONO}" font-size="22" font-weight="600" fill="{TEXT_PRIMARY}">{total_contribs}</text>
  <text x="440" y="228" font-family="{FONT_SANS}" font-size="11.5" fill="{TEXT_SECONDARY}">Contributions (12 months)</text>
  <text x="440" y="242" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">{active_days} active days · peak {peak_cnt}/day</text>

  <rect x="684" y="180" width="244" height="72" rx="8" fill="{BG_PANEL}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="700" y="210" font-family="{FONT_MONO}" font-size="22" font-weight="600" fill="{TEXT_PRIMARY}">477</text>
  <text x="700" y="228" font-family="{FONT_SANS}" font-size="11.5" fill="{TEXT_SECONDARY}">Verified pytest cases</text>
  <text x="700" y="242" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">389 NeoForge · 81 SatQuery · 7 Ops</text>

  <rect x="424" y="266" width="244" height="72" rx="8" fill="{BG_PANEL}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="440" y="296" font-family="{FONT_MONO}" font-size="22" font-weight="600" fill="{ACCENT}">&lt; 200 ms</text>
  <text x="440" y="314" font-family="{FONT_SANS}" font-size="11.5" fill="{TEXT_SECONDARY}">FastAPI &amp; ONNX latency</text>
  <text x="440" y="328" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">Boatigo API · 3.4 ms SatQuery INT8</text>

  <rect x="684" y="266" width="244" height="72" rx="8" fill="{BG_PANEL}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="700" y="296" font-family="{FONT_MONO}" font-size="22" font-weight="600" fill="{TEXT_PRIMARY}">{public_repos} / 3</text>
  <text x="700" y="314" font-family="{FONT_SANS}" font-size="11.5" fill="{TEXT_SECONDARY}">Public repos / live apps</text>
  <text x="700" y="328" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">me.atharva · SatQuery · NeoForge</text>
</svg>'''


# =============================================================================
# 2. 3D ISOMETRIC CONTRIBUTION SKYLINE (SUBTLE SLATE -> STEEL-TEAL -> SANDSTONE)
# =============================================================================
def build_contrib_skyline_svg(snap: dict) -> str:
    contribs = snap["contributions"]
    daily = contribs["daily"]
    total = contribs["total_last_year"]
    active_days = contribs["active_days"]
    best_streak = contribs["best_streak"]
    peak = contribs["peak_day"]
    monthly = contribs["monthly"]

    grid = [(idx // 7, idx % 7, item["date"], item["count"]) for idx, item in enumerate(daily)]
    max_w = max((g[0] for g in grid), default=52)

    ox, oy = 112.0, 152.0
    wx, wy = 13.8, 1.9
    ux, uy = -11.0, 11.4

    def iso_pt(w: float, d: float, h: float = 0.0) -> tuple[float, float]:
        return ox + w * wx + d * ux, oy + w * wy + d * uy - h

    def prism_height(cnt: int) -> float:
        if cnt <= 0:
            return 0.0
        return 6.0 + 10.4 * (cnt ** 0.56)

    def prism_colors(cnt: int) -> tuple[str, str, str, str]:
        # Cohesive slate -> steel-teal -> warm sandstone for top spikes
        if cnt <= 0:
            return "#141820", "#11151d", "#141820", "#1e2430"
        if cnt <= 3:
            return "#334d5c", "#263a45", "#1e2e37", "#446578"
        if cnt <= 11:
            return "#4c758a", "#3a5b6b", "#2d4754", "#6596b0"
        if cnt <= 29:
            return "#73a0b8", "#587c8f", "#446170", "#8fbcd4"
        return "#c4a476", "#997f5b", "#786347", "#dbc095"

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
            f'<polygon points="{left_pts}" fill="{left_c}" stroke="{BG_CARD}" stroke-width="0.4"/>'
            f'<polygon points="{right_pts}" fill="{right_c}" stroke="{BG_CARD}" stroke-width="0.4"/>'
            f'<polygon points="{top_pts}" fill="{top_c}" stroke="{stroke_c}" stroke-width="0.55"/>'
        )

        cx_top = (p_back[0] + p_front[0]) * 0.5
        cy_top = (p_back[1] + p_front[1]) * 0.5
        if dt == peak["date"]:
            peak_top_xy = (cx_top, cy_top)
        if dt.startswith("2026-09") and cnt >= 25 and sep_anchor_xy is None:
            sep_anchor_xy = (cx_top, cy_top, dt, cnt)

    if not peak_top_xy:
        peak_top_xy = iso_pt(max_w - 2, 0, 100)
    if not sep_anchor_xy:
        sep_anchor_xy = (*iso_pt(42, 3, 70), "2026-09", monthly.get("2026-09", 0))

    month_labels = []
    seen_m = set()
    for w, d, dt, _ in grid:
        if d == 6:
            ym = dt[:7]
            if ym not in seen_m and int(dt[8:10]) <= 10:
                seen_m.add(ym)
                mx, my = iso_pt(w + 0.4, 7.8, 0)
                lbl = datetime.strptime(ym, "%Y-%m").strftime("%b")
                month_labels.append(
                    f'<text x="{mx:.1f}" y="{my:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}" text-anchor="middle">{lbl}</text>'
                )

    sep_total = monthly.get("2026-09", max(monthly.values()) if monthly else 0)
    nov_total = monthly.get("2026-11", 0)
    px, py = peak_top_xy
    sx, sy = sep_anchor_xy[0], sep_anchor_xy[1]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 436" width="960" height="436" role="img" aria-label="Isometric 3D view of {total} GitHub contributions across 371 days">
  <rect width="960" height="436" rx="14" fill="{BG_CARD}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <text x="32" y="42" font-family="{FONT_SANS}" font-size="18" font-weight="600" fill="{TEXT_PRIMARY}">Contributions over the last 12 months</text>
  <text x="32" y="61" font-family="{FONT_MONO}" font-size="11" fill="{TEXT_MUTED}">371 days (53 × 7 isometric grid) · height scaled by daily count</text>
  <text x="928" y="42" font-family="{FONT_MONO}" font-size="10.5" fill="{TEXT_MUTED}" text-anchor="end">github.com/users/atharva081106/contributions</text>

  <polygon points="{iso_pt(0,0)[0]:.1f},{iso_pt(0,0)[1]:.1f} {iso_pt(max_w+1,0)[0]:.1f},{iso_pt(max_w+1,0)[1]:.1f} {iso_pt(max_w+1,7)[0]:.1f},{iso_pt(max_w+1,7)[1]:.1f} {iso_pt(0,7)[0]:.1f},{iso_pt(0,7)[1]:.1f}" fill="#0e1117" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <g>{"".join(prisms)}</g>
  {"".join(month_labels)}

  <!-- Peak day callout -->
  <circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="{PEAK_WARM}" stroke="{BG_CARD}" stroke-width="1"/>
  <polyline points="{px:.1f},{py:.1f} {px-20:.1f},{py-22:.1f} {px-178:.1f},{py-22:.1f}" fill="none" stroke="{PEAK_WARM}" stroke-opacity="0.75" stroke-width="1"/>
  <rect x="{px-198:.1f}" y="{py-41:.1f}" width="174" height="20" rx="4" fill="{BG_PANEL}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="{px-111:.1f}" y="{py-27.5:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{PEAK_WARM}" text-anchor="middle">Peak {peak["date"]}: {peak["count"]}</text>

  <!-- September surge callout -->
  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="3" fill="{ACCENT}"/>
  <polyline points="{sx:.1f},{sy:.1f} {sx-18:.1f},{sy-40:.1f} {sx-166:.1f},{sy-40:.1f}" fill="none" stroke="{ACCENT}" stroke-opacity="0.7" stroke-width="1"/>
  <rect x="{sx-184:.1f}" y="{sy-59:.1f}" width="160" height="20" rx="4" fill="{BG_PANEL}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="{sx-104:.1f}" y="{sy-45.5:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{ACCENT}" text-anchor="middle">Sep 2026: {sep_total} contribs</text>

  <!-- Quiet footer bar -->
  <rect x="32" y="376" width="896" height="36" rx="7" fill="{BG_PANEL}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="50" y="398" font-family="{FONT_MONO}" font-size="11" fill="{TEXT_PRIMARY}">Total: {total}</text>
  <text x="175" y="398" font-family="{FONT_MONO}" font-size="11" fill="{TEXT_SECONDARY}">Active days: {active_days}/371</text>
  <text x="355" y="398" font-family="{FONT_MONO}" font-size="11" fill="{TEXT_SECONDARY}">Longest streak: {best_streak}d</text>
  <text x="530" y="398" font-family="{FONT_MONO}" font-size="11" fill="{TEXT_SECONDARY}">Nov 2026: {nov_total}</text>

  <rect x="742" y="388" width="10" height="10" rx="2" fill="#141820" stroke="#283040"/>
  <rect x="758" y="388" width="10" height="10" rx="2" fill="#334d5c"/>
  <rect x="774" y="388" width="10" height="10" rx="2" fill="#4c758a"/>
  <rect x="790" y="388" width="10" height="10" rx="2" fill="#73a0b8"/>
  <rect x="806" y="388" width="10" height="10" rx="2" fill="#c4a476"/>
  <text x="826" y="397" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">0 → {peak["count"]}/day</text>
</svg>'''


# =============================================================================
# 3. 3D ISOMETRIC LANGUAGE PRISMS + QUIET HEXAGONAL RADAR
# =============================================================================
def build_stack_prisms_svg(snap: dict) -> str:
    langs = snap["languages_public_bytes"]
    total_bytes = sum(langs.values()) or 1

    py_b = langs.get("Python", 0)
    nb_b = langs.get("Jupyter Notebook", 0)
    ts_b = langs.get("TypeScript", 0)
    js_b = langs.get("JavaScript", 0)
    web_b = langs.get("CSS", 0) + langs.get("HTML", 0)
    ops_b = total_bytes - (py_b + nb_b + ts_b + js_b + web_b)

    # Single tonal steel-teal -> slate ramp (accent on leading Python bar)
    bars = [
        ("Python", py_b, "#7aa2b8", "#5b7d91", "#466070"),
        ("Jupyter", nb_b, "#607c8f", "#4b6273", "#3a4d5c"),
        ("TypeScript", ts_b, "#516575", "#40515e", "#32404a"),
        ("JavaScript", js_b, "#455260", "#37424f", "#2c3540"),
        ("HTML/CSS", web_b, "#39434f", "#2e3640", "#242a33"),
        ("SQL/Ops", ops_b, "#2e3540", "#252b34", "#1d2229"),
    ]

    pillars_svg = []
    max_pct = max((b[1] / total_bytes) for b in bars) or 0.35
    for idx, (label, b_val, top_c, left_c, right_c) in enumerate(bars):
        pct = (b_val / total_bytes) * 100.0
        h = max(14.0, (b_val / total_bytes) / max_pct * 160.0)
        bx = 76.0 + idx * 62.0
        by = 278.0
        w = 20.0
        d = 9.5
        t_top = (bx, by - d - h)
        t_right = (bx + w, by - h)
        t_front = (bx, by + d - h)
        t_left = (bx - w, by - h)
        b_right = (bx + w, by)
        b_front = (bx, by + d)
        b_left = (bx - w, by)

        left_pts = f"{t_left[0]:.1f},{t_left[1]:.1f} {t_front[0]:.1f},{t_front[1]:.1f} {b_front[0]:.1f},{b_front[1]:.1f} {b_left[0]:.1f},{b_left[1]:.1f}"
        right_pts = f"{t_front[0]:.1f},{t_front[1]:.1f} {t_right[0]:.1f},{t_right[1]:.1f} {b_right[0]:.1f},{b_right[1]:.1f} {b_front[0]:.1f},{b_front[1]:.1f}"
        top_pts = f"{t_top[0]:.1f},{t_top[1]:.1f} {t_right[0]:.1f},{t_right[1]:.1f} {t_front[0]:.1f},{t_front[1]:.1f} {t_left[0]:.1f},{t_left[1]:.1f}"

        size_str = f"{b_val/1e6:.2f}M" if b_val >= 1_000_000 else f"{b_val/1e3:.0f}K"
        val_col = ACCENT if idx == 0 else TEXT_SECONDARY
        pillars_svg.append(
            f'<polygon points="{left_pts}" fill="{left_c}" stroke="{BG_CARD}" stroke-width="0.6"/>'
            f'<polygon points="{right_pts}" fill="{right_c}" stroke="{BG_CARD}" stroke-width="0.6"/>'
            f'<polygon points="{top_pts}" fill="{top_c}" stroke="#9aa2ae" stroke-opacity="0.25" stroke-width="0.6"/>'
            f'<text x="{bx:.1f}" y="{t_top[1] - 9:.1f}" font-family="{FONT_MONO}" font-size="10.5" fill="{val_col}" text-anchor="middle">{pct:.1f}%</text>'
            f'<text x="{bx:.1f}" y="{by + 26:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="{TEXT_PRIMARY}" text-anchor="middle">{label}</text>'
            f'<text x="{bx:.1f}" y="{by + 40:.1f}" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}" text-anchor="middle">{size_str}B</text>'
        )

    rcx, rcy = 716.0, 198.0
    radar_axes = [
        ("Agentic AI", 0.95, "LangGraph · HITL"),
        ("Multimodal CV", 0.93, "VLM · SAR · MediaPipe"),
        ("MLOps & ONNX", 0.91, "Optuna · INT8 · SHA-256"),
        ("FastAPI & SQL", 0.90, "<200ms · Guardrails"),
        ("RAG & Vectors", 0.88, "Qdrant · Grounding"),
        ("Web & 3D UI", 0.86, "Next 15 · Scroll 3D"),
    ]

    ring_polys = []
    for scale in (0.28, 0.52, 0.76, 1.0):
        pts = []
        for k in range(6):
            ang = math.radians(-90 + k * 60)
            rx = rcx + 96.0 * scale * math.cos(ang)
            ry = rcy + 78.0 * scale * math.sin(ang)
            pts.append(f"{rx:.1f},{ry:.1f}")
        ring_polys.append(
            f'<polygon points="{" ".join(pts)}" fill="none" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>'
        )

    axis_lines, data_pts, vertex_dots, label_nodes = [], [], [], []
    for k, (title, score, sub) in enumerate(radar_axes):
        ang = math.radians(-90 + k * 60)
        ex, ey = rcx + 96.0 * math.cos(ang), rcy + 78.0 * math.sin(ang)
        axis_lines.append(
            f'<line x1="{rcx}" y1="{rcy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{BORDER_HAIRLINE}" stroke-width="0.9"/>'
        )
        vx, vy = rcx + 96.0 * score * math.cos(ang), rcy + 78.0 * score * math.sin(ang)
        data_pts.append(f"{vx:.1f},{vy:.1f}")
        vertex_dots.append(
            f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="3.4" fill="{ACCENT}" stroke="{BG_CARD}" stroke-width="1"/>'
        )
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

        label_nodes.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{TEXT_PRIMARY}" text-anchor="{anchor}">{esc(title)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 14:.1f}" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}" text-anchor="{anchor}">{esc(sub)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 364" width="960" height="364" role="img" aria-label="Language distribution and capability profile across repositories">
  <!-- Left Card -->
  <rect x="0" y="0" width="470" height="364" rx="14" fill="{BG_CARD}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="26" y="38" font-family="{FONT_SANS}" font-size="17" font-weight="600" fill="{TEXT_PRIMARY}">{total_bytes/1e6:.2f} MB public source</text>
  <text x="26" y="57" font-family="{FONT_MONO}" font-size="10" fill="{TEXT_MUTED}">15 original public repos · plus 1.56 MB Py, 452 KB TSX in SatQuery-AI</text>

  <polygon points="36,282 436,282 418,298 18,298" fill="#0d1016" stroke="{BORDER_HAIRLINE}" stroke-width="0.8"/>
  {"".join(pillars_svg)}

  <!-- Right Card -->
  <rect x="490" y="0" width="470" height="364" rx="14" fill="{BG_CARD}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>
  <text x="516" y="38" font-family="{FONT_SANS}" font-size="17" font-weight="600" fill="{TEXT_PRIMARY}">Engineering focus areas</text>
  <text x="516" y="57" font-family="{FONT_MONO}" font-size="10" fill="{TEXT_MUTED}">Covered across 7 shipped repositories</text>

  {"".join(ring_polys)}
  {"".join(axis_lines)}
  <polygon points="{" ".join(data_pts)}" fill="{ACCENT}" fill-opacity="0.16" stroke="{ACCENT}" stroke-width="1.5"/>
  {"".join(vertex_dots)}
  {"".join(label_nodes)}
</svg>'''


# =============================================================================
# 4. 3D ISOMETRIC THREE-TIER TOPOLOGY OF ALL 7 FEATURED SYSTEMS
# =============================================================================
def build_projects_topology_svg(snap: dict) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 440" width="960" height="440" role="img" aria-label="Three-tier architecture overview of all seven repositories">
  <defs>
    <path id="busL" d="M250,340 C250,280 210,275 210,220 C210,175 270,155 270,115"/>
    <path id="busM" d="M480,340 C480,280 480,260 480,220 C480,175 480,155 480,115"/>
    <path id="busR" d="M710,340 C710,280 750,275 750,220 C750,175 690,155 690,115"/>
  </defs>

  <rect width="960" height="440" rx="14" fill="{BG_CARD}" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <text x="32" y="40" font-family="{FONT_SANS}" font-size="17.5" font-weight="600" fill="{TEXT_PRIMARY}">System layers across seven repositories</text>
  <text x="32" y="59" font-family="{FONT_MONO}" font-size="10" fill="{TEXT_MUTED}">Interfaces on top, agentic orchestration in the middle, ML and GeoAI cores at the base</text>

  <!-- Subtle dashed connecting fibers -->
  <use href="#busL" fill="none" stroke="{BORDER_STRONG}" stroke-width="1.2" stroke-dasharray="3 4"/>
  <use href="#busM" fill="none" stroke="{BORDER_STRONG}" stroke-width="1.2" stroke-dasharray="3 4"/>
  <use href="#busR" fill="none" stroke="{BORDER_STRONG}" stroke-width="1.2" stroke-dasharray="3 4"/>

  <!-- Tier 3 Plane -->
  <polygon points="86,80 874,80 916,166 44,166" fill="{BG_PANEL}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="102" y="97" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">Layer 3 · Interfaces and vision</text>

  <rect x="136" y="106" width="308" height="52" rx="7" fill="{BG_CARD}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <circle cx="152" cy="124" r="3.2" fill="{SAGE_LIVE}"/>
  <text x="163" y="127.5" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{TEXT_PRIMARY}">me.atharva</text>
  <text x="430" y="127" font-family="{FONT_MONO}" font-size="9" fill="{SAGE_LIVE}" text-anchor="end">live</text>
  <text x="150" y="145" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_SECONDARY}">1,413 frames · 2000vh scroll · Next.js 15</text>

  <rect x="516" y="106" width="308" height="52" rx="7" fill="{BG_CARD}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <circle cx="532" cy="124" r="3.2" fill="{ACCENT}"/>
  <text x="543" y="127.5" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{TEXT_PRIMARY}">GestureStrike</text>
  <text x="810" y="127" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}" text-anchor="end">python cv</text>
  <text x="530" y="145" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_SECONDARY}">21-landmark hand CV · 4-state enemy FSM</text>

  <!-- Tier 2 Plane -->
  <polygon points="74,194 886,194 926,286 34,286" fill="{BG_PANEL}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="90" y="211" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">Layer 2 · Agentic orchestration and serving</text>

  <rect x="54" y="220" width="270" height="54" rx="7" fill="{BG_CARD}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="68" y="240" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{TEXT_PRIMARY}">Coldpulse-Ops</text>
  <text x="310" y="240" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}" text-anchor="end">7 tests</text>
  <text x="68" y="259" font-family="{FONT_MONO}" font-size="9.3" fill="{TEXT_SECONDARY}">32,065 rows · LangGraph HITL · SQL guard</text>

  <rect x="345" y="220" width="270" height="54" rx="7" fill="{BG_CARD}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="359" y="240" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{TEXT_PRIMARY}">Voice-Enabled_RAG</text>
  <text x="601" y="240" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}" text-anchor="end">17 commits</text>
  <text x="359" y="259" font-family="{FONT_MONO}" font-size="9.3" fill="{TEXT_SECONDARY}">5-stage LangGraph · Qdrant · Grounding</text>

  <rect x="636" y="220" width="270" height="54" rx="7" fill="{BG_CARD}" stroke="{BORDER_STRONG}" stroke-width="1"/>
  <text x="650" y="240" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{TEXT_PRIMARY}">costomer-churn-predictor-</text>
  <text x="892" y="240" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}" text-anchor="end">render</text>
  <text x="650" y="259" font-family="{FONT_MONO}" font-size="9.3" fill="{TEXT_SECONDARY}">80.2% RF accuracy · FastAPI · SVG gauge</text>

  <!-- Tier 1 Plane -->
  <polygon points="62,314 898,314 938,412 22,412" fill="{BG_PANEL}" stroke="{ACCENT_DEEP}" stroke-width="1.1"/>
  <text x="78" y="332" font-family="{FONT_MONO}" font-size="9.5" fill="{ACCENT}">Layer 1 · Core ML and GeoAI engines</text>

  <rect x="78" y="344" width="388" height="56" rx="7" fill="{BG_CARD}" stroke="{ACCENT_SOFT}" stroke-width="1"/>
  <circle cx="96" cy="364" r="3.4" fill="{SAGE_LIVE}"/>
  <text x="108" y="368" font-family="{FONT_SANS}" font-size="13.5" font-weight="600" fill="{TEXT_PRIMARY}">SatQuery-AI (ISRO SAC PS26167)</text>
  <text x="452" y="368" font-family="{FONT_MONO}" font-size="9" fill="{SAGE_LIVE}" text-anchor="end">live · 210 commits</text>
  <text x="94" y="387" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_SECONDARY}">69.04% CDVQA · 91.02% routing · 3.4ms ONNX · 81 tests</text>

  <rect x="494" y="344" width="388" height="56" rx="7" fill="{BG_CARD}" stroke="{ACCENT_SOFT}" stroke-width="1"/>
  <circle cx="512" cy="364" r="3.4" fill="{SAGE_LIVE}"/>
  <text x="524" y="368" font-family="{FONT_SANS}" font-size="13.5" font-weight="600" fill="{TEXT_PRIMARY}">neoforge (NeuroForge)</text>
  <text x="868" y="368" font-family="{FONT_MONO}" font-size="9" fill="{SAGE_LIVE}" text-anchor="end">live · 389 tests</text>
  <text x="510" y="387" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_SECONDARY}">0.8980 F1 · 6.87ms p95 · SHA-256 registry · Workers</text>
</svg>'''


# =============================================================================
# 5. QUIET 3D PERSPECTIVE WIREFRAME FOOTER
# =============================================================================
def build_footer_svg() -> str:
    vx, vy = 480.0, 14.0
    bottom_y = 118.0
    rad_lines = [
        f'<line x1="{vx}" y1="{vy}" x2="{480.0 + k * 56.0:.1f}" y2="{bottom_y}" stroke="{BORDER_HAIRLINE}" stroke-width="0.8"/>'
        for k in range(-11, 12)
    ]
    h_lines = [
        f'<line x1="0" y1="{vy + (bottom_y - vy) * ((step / 6.0) ** 2.1):.1f}" x2="960" y2="{vy + (bottom_y - vy) * ((step / 6.0) ** 2.1):.1f}" stroke="{BORDER_HAIRLINE}" stroke-width="0.8"/>'
        for step in range(1, 7)
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 118" width="960" height="118" role="img" aria-label="Perspective wireframe footer with contact links">
  <defs>
    <clipPath id="footClip">
      <rect x="0" y="0" width="960" height="118" rx="14"/>
    </clipPath>
    <linearGradient id="fadeTop" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{BG_CARD}" stop-opacity="1"/>
      <stop offset="60%" stop-color="{BG_CARD}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{BG_CARD}" stop-opacity="0.15"/>
    </linearGradient>
  </defs>

  <rect width="960" height="118" rx="14" fill="{BG_CARD}"/>
  <g clip-path="url(#footClip)">
    {"".join(rad_lines)}
    {"".join(h_lines)}
    <rect width="960" height="118" fill="url(#fadeTop)"/>
  </g>
  <rect width="960" height="118" rx="14" fill="none" stroke="{BORDER_HAIRLINE}" stroke-width="1"/>

  <text x="480" y="52" font-family="{FONT_SANS}" font-size="14" font-weight="500" fill="{TEXT_PRIMARY}" text-anchor="middle">Atharva Upendra Wani · Pune, India</text>
  <text x="480" y="74" font-family="{FONT_MONO}" font-size="11" fill="{ACCENT}" text-anchor="middle">me-atharva.vercel.app  ·  atharva.upendra.wani@gmail.com</text>
</svg>'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 3D SVG assets for profile README.")
    parser.add_argument("--fetch", action="store_true", help="Refresh telemetry_snapshot.json from GitHub")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("r", encoding="utf-8") as fh:
        snap = json.load(fh)

    if args.fetch:
        snap = fetch_live_snapshot(snap)
        with DATA_FILE.open("w", encoding="utf-8") as fh:
            json.dump(snap, fh, indent=2)

    outputs = {
        "hero-3d-neural-core.svg": build_hero_svg(snap),
        "contrib-3d-skyline.svg": build_contrib_skyline_svg(snap),
        "stack-3d-prisms.svg": build_stack_prisms_svg(snap),
        "projects-3d-topology.svg": build_projects_topology_svg(snap),
        "footer-3d-horizon.svg": build_footer_svg(),
    }

    for fname, svg_text in outputs.items():
        target = ASSETS_DIR / fname
        target.write_text(svg_text, encoding="utf-8")
        print(f"Wrote {target.relative_to(ROOT)} ({len(svg_text):,} bytes)")


if __name__ == "__main__":
    main()
