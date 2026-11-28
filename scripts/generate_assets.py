#!/usr/bin/env python3
"""
Breaking Bad Inspired Borderless 3D SVG Generator for atharva081106 Profile README.

Generates transparent dark and light SVG variants (*-dark.svg, *-light.svg) with:
  1. Hero: 49-frame 3D rotating Dodecahedron/Crystal Cage + [At]harva Upendra [W]ani periodic wordmark
  2. Skyline: 3D isometric desert mesa & crystal contribution terrain (371 days)
  3. Stack: 3D graduated chemistry cylinders + benzene-ring capability curve
  4. Topology: Covalent molecular synthesis graph linking all 7 repositories
  5. Footer: 3D perspective New Mexico desert mesa wireframe horizon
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
        "chem_tile_top": "#4c6e39",
        "chem_tile_bot": "#2d4522",
        "chem_tile_border": "#6f9c56",
        "chem": "#6f9c56",
        "chem_mid": "#4c6b3b",
        "chem_dim": "#314526",
        "crystal": "#6fa8c7",
        "crystal_mid": "#4b7994",
        "crystal_dim": "#2d4b5c",
        "ochre": "#c79a52",
        "ochre_mid": "#96723a",
        "ochre_dim": "#6e5227",
        "text_1": "#e6edf3",
        "text_2": "#9aa4b0",
        "text_3": "#707985",
        "line": "#2c333d",
        "line_soft": "#1f242c",
        "empty_tile": "#161b22",
        "empty_stroke": "#252c36",
        "glass_stroke": "#3a4350",
        "void": "#0d1117",
        "iso_tiers": [
            ("#435936", "#334529", "#26331e", "#587547"),
            ("#63874e", "#4d693c", "#3a502d", "#7da864"),
            ("#649bb8", "#4c788f", "#3a5d70", "#84bddb"),
            ("#c79a52", "#99753c", "#75592c", "#deb46f"),
        ],
        "beaker_liquids": [
            ("#6fa8c7", "#50809c", "#89bfe0"),  # Python - Crystal Blue
            ("#6f9c56", "#50733d", "#8ab870"),  # Jupyter - Lab Green
            ("#5c879e", "#426375", "#76a2ba"),  # TypeScript
            ("#c79a52", "#96723a", "#dbb06b"),  # JavaScript - Desert Ochre
            ("#5b784a", "#435936", "#749660"),  # HTML/CSS
            ("#4f616e", "#3a4852", "#677c8c"),  # SQL/Ops
        ],
    },
    "light": {
        "chem_tile_top": "#3e692c",
        "chem_tile_bot": "#26441a",
        "chem_tile_border": "#588c42",
        "chem": "#376926",
        "chem_mid": "#50823e",
        "chem_dim": "#89ad7b",
        "crystal": "#2b6e91",
        "crystal_mid": "#4c88a8",
        "crystal_dim": "#8db8cf",
        "ochre": "#a16e23",
        "ochre_mid": "#b8863d",
        "ochre_dim": "#cfa86e",
        "text_1": "#1f2328",
        "text_2": "#59636e",
        "text_3": "#7d8793",
        "line": "#d0d7de",
        "line_soft": "#e5e9ef",
        "empty_tile": "#eef2f6",
        "empty_stroke": "#d8dee4",
        "glass_stroke": "#9da7b3",
        "void": "#ffffff",
        "iso_tiers": [
            ("#8fb07d", "#749464", "#5c784e", "#769964"),
            ("#4c7d3b", "#3a612d", "#2c4a22", "#3b692c"),
            ("#327699", "#245a75", "#1b4459", "#2b6a8a"),
            ("#b57d2c", "#8f611f", "#6e4915", "#996822"),
        ],
        "beaker_liquids": [
            ("#2b6e91", "#1e516b", "#458cb0"),
            ("#3d7329", "#2c541d", "#55943e"),
            ("#497b96", "#355c70", "#6598b3"),
            ("#a67329", "#7d551b", "#c48e3f"),
            ("#5c804e", "#446139", "#749c64"),
            ("#6d7b85", "#515d66", "#8796a1"),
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


def catmull_rom_closed_path(pts: list[tuple[float, float]], tension: float = 0.24) -> str:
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
# 1. HERO: 3D ROTATING CRYSTAL DODECAHEDRON + [At]harva Upendra [W]ani WORDMARK
# =============================================================================
def build_hero_svg(snap: dict, theme: str) -> str:
    c = THEMES[theme]
    contribs = snap["contributions"]
    total_contribs = contribs["total_last_year"]
    active_days = contribs["active_days"]
    peak_cnt = contribs["peak_day"]["count"]
    public_repos = snap.get("public_repos", 19)

    # Regular 3D Dodecahedron (20 vertices, 30 covalent edges) around golden ratio phi
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    inv = 1.0 / phi
    raw_verts = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                raw_verts.append((sx, sy, sz))
    for s1 in (-1.0, 1.0):
        for s2 in (-1.0, 1.0):
            raw_verts.append((0.0, s1 * inv, s2 * phi))
            raw_verts.append((s1 * inv, s2 * phi, 0.0))
            raw_verts.append((s1 * phi, 0.0, s2 * inv))

    # Normalize radius to 1.0
    verts_3d = []
    for x, y, z in raw_verts:
        r = math.sqrt(x * x + y * y + z * z)
        verts_3d.append((x / r, y / r, z / r))

    # Edges connect vertices at distance 2/phi / sqrt(3) ~ 0.7136
    edges = []
    for i in range(len(verts_3d)):
        for j in range(i + 1, len(verts_3d)):
            dx = verts_3d[i][0] - verts_3d[j][0]
            dy = verts_3d[i][1] - verts_3d[j][1]
            dz = verts_3d[i][2] - verts_3d[j][2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            if dist < 0.80:
                edges.append((i, j))

    # Inner crystal octahedron (6 vertices, 8 shaded facets)
    oct_verts = [
        (0.0, -0.52, 0.0), (0.52, 0.0, 0.0), (0.0, 0.0, 0.52),
        (-0.52, 0.0, 0.0), (0.0, 0.0, -0.52), (0.0, 0.52, 0.0),
    ]
    oct_faces = [
        (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
        (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4),
    ]

    cx0, cy0 = 178.0, 168.0
    n_frames = 49

    def rot_proj(v, ax, ay, az):
        x, y, z = v
        ca, sa = math.cos(ay), math.sin(ay)
        x, z = x * ca - z * sa, x * sa + z * ca
        ca, sa = math.cos(ax), math.sin(ax)
        y, z = y * ca - z * sa, y * sa + z * ca
        ca, sa = math.cos(az), math.sin(az)
        x, y = x * ca - y * sa, x * sa + y * ca
        scale = 275.0 / (2.7 - z)
        return cx0 + x * scale, cy0 + y * scale, (x, y, z)

    v_frames = [[] for _ in range(len(verts_3d))]
    oct_face_frames = [[] for _ in range(len(oct_faces))]

    for fi in range(n_frames):
        t = (fi / (n_frames - 1)) * 2.0 * math.pi
        ax = 0.42 + 0.25 * math.sin(t)
        ay = t
        az = 0.22 * math.cos(t)
        for vi, v in enumerate(verts_3d):
            v_frames[vi].append(rot_proj(v, ax, ay, az))

        oct_pts = [rot_proj(v, -ax, -t, 0.15) for v in oct_verts]
        for idx, (a, b, ci) in enumerate(oct_faces):
            pa, pb, pc = oct_pts[a], oct_pts[b], oct_pts[ci]
            ux, uy, uz = pb[2][0] - pa[2][0], pb[2][1] - pa[2][1], pb[2][2] - pa[2][2]
            vx, vy, vz = pc[2][0] - pa[2][0], pc[2][1] - pa[2][1], pc[2][2] - pa[2][2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            dot = (nx * -0.35 + ny * -0.45 + nz * 0.82) / nl
            op = max(0.08, min(0.36, 0.12 + 0.24 * dot))
            pts_str = f"{pa[0]:.1f},{pa[1]:.1f} {pb[0]:.1f},{pb[1]:.1f} {pc[0]:.1f},{pc[1]:.1f}"
            oct_face_frames[idx].append((pts_str, op))

    oct_svg = []
    for idx, frames in enumerate(oct_face_frames):
        pts_vals = ";".join(f[0] for f in frames)
        op_vals = ";".join(f"{f[1]:.2f}" for f in frames)
        fill = c["crystal"] if idx % 2 == 0 else c["chem"]
        oct_svg.append(
            f'<polygon points="{frames[0][0]}" fill="{fill}" fill-opacity="{frames[0][1]:.2f}" '
            f'stroke="{c["crystal"]}" stroke-opacity="0.38" stroke-width="0.7">'
            f'<animate attributeName="points" values="{pts_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="fill-opacity" values="{op_vals}" dur="20s" repeatCount="indefinite"/>'
            f"</polygon>"
        )

    edge_svg = []
    for ei, (i, j) in enumerate(edges):
        x1_vals = ";".join(f"{v_frames[i][fi][0]:.1f}" for fi in range(n_frames))
        y1_vals = ";".join(f"{v_frames[i][fi][1]:.1f}" for fi in range(n_frames))
        x2_vals = ";".join(f"{v_frames[j][fi][0]:.1f}" for fi in range(n_frames))
        y2_vals = ";".join(f"{v_frames[j][fi][1]:.1f}" for fi in range(n_frames))
        op_vals = ";".join(
            f"{max(0.18, min(0.78, 0.44 + 0.20 * (v_frames[i][fi][2][2] + v_frames[j][fi][2][2]))):.2f}"
            for fi in range(n_frames)
        )
        stroke = c["chem"] if ei % 3 != 0 else c["crystal"]
        edge_svg.append(
            f'<line x1="{v_frames[i][0][0]:.1f}" y1="{v_frames[i][0][1]:.1f}" '
            f'x2="{v_frames[j][0][0]:.1f}" y2="{v_frames[j][0][1]:.1f}" '
            f'stroke="{stroke}" stroke-opacity="0.45" stroke-width="1.15" stroke-linecap="round">'
            f'<animate attributeName="x1" values="{x1_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="y1" values="{y1_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="x2" values="{x2_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="y2" values="{y2_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="{op_vals}" dur="20s" repeatCount="indefinite"/>'
            f"</line>"
        )

    atom_svg = []
    for vi in range(len(verts_3d)):
        cx_vals = ";".join(f"{v_frames[vi][fi][0]:.1f}" for fi in range(n_frames))
        cy_vals = ";".join(f"{v_frames[vi][fi][1]:.1f}" for fi in range(n_frames))
        r_vals = ";".join(
            f"{max(2.0, min(4.2, 3.0 + 0.9 * v_frames[vi][fi][2][2])):.1f}"
            for fi in range(n_frames)
        )
        col = c["crystal"] if vi % 4 == 0 else c["chem"]
        atom_svg.append(
            f'<circle cx="{v_frames[vi][0][0]:.1f}" cy="{v_frames[vi][0][1]:.1f}" r="3.0" '
            f'fill="{col}" stroke="{c["void"]}" stroke-width="0.8">'
            f'<animate attributeName="cx" values="{cx_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{cy_vals}" dur="20s" repeatCount="indefinite"/>'
            f'<animate attributeName="r" values="{r_vals}" dur="20s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 340" width="960" height="340" role="img" aria-label="Atharva Upendra Wani periodic wordmark and 3D molecular crystal lattice">
  <defs>
    <linearGradient id="bbTileGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c["chem_tile_top"]}"/>
      <stop offset="100%" stop-color="{c["chem_tile_bot"]}"/>
    </linearGradient>
  </defs>

  <!-- Subtle molecular orbital tracks -->
  <ellipse cx="{cx0}" cy="{cy0}" rx="146" ry="44" transform="rotate(-14 {cx0} {cy0})" fill="none" stroke="{c["line"]}" stroke-opacity="0.7" stroke-width="0.8"/>
  <ellipse cx="{cx0}" cy="{cy0}" rx="134" ry="48" transform="rotate(19 {cx0} {cy0})" fill="none" stroke="{c["line"]}" stroke-opacity="0.45" stroke-width="0.8" stroke-dasharray="3 4"/>

  <!-- Inner 3D crystal & outer 20-atom dodecahedral cage -->
  {"".join(oct_svg)}
  {"".join(edge_svg)}
  {"".join(atom_svg)}

  <text x="{cx0}" y="316" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}" text-anchor="middle">C₂₀ crystal lattice · 91.02% routing yield</text>

  <!-- Right side: Breaking Bad Periodic Name Lockup (no enclosing cards) -->
  <text x="394" y="52" font-family="{FONT_MONO}" font-size="11" fill="{c["ochre"]}">Superlab Batch 04 · Pune, India</text>

  <!-- Line 1: [85 At] harva Upendra -->
  <rect x="394" y="66" width="54" height="54" rx="4" fill="url(#bbTileGrad)" stroke="{c["chem_tile_border"]}" stroke-width="1.1"/>
  <text x="399" y="77" font-family="{FONT_MONO}" font-size="8.5" font-weight="600" fill="#e6efe2">85</text>
  <text x="444" y="77" font-family="{FONT_MONO}" font-size="7.2" fill="#cde0c5" text-anchor="end">210</text>
  <text x="421" y="106" font-family="{FONT_SANS}" font-size="27" font-weight="700" fill="#ffffff" text-anchor="middle">At</text>
  <text x="421" y="116" font-family="{FONT_MONO}" font-size="6.8" fill="#d7e6d1" text-anchor="middle">Astatine</text>

  <text x="454" y="107" font-family="{FONT_SANS}" font-size="34" font-weight="600" fill="{c["text_1"]}" letter-spacing="-0.4">harva Upendra</text>

  <!-- Line 2: [74 W] ani -->
  <rect x="446" y="128" width="54" height="54" rx="4" fill="url(#bbTileGrad)" stroke="{c["chem_tile_border"]}" stroke-width="1.1"/>
  <text x="451" y="139" font-family="{FONT_MONO}" font-size="8.5" font-weight="600" fill="#e6efe2">74</text>
  <text x="496" y="139" font-family="{FONT_MONO}" font-size="7.2" fill="#cde0c5" text-anchor="end">183.8</text>
  <text x="473" y="168" font-family="{FONT_SANS}" font-size="27" font-weight="700" fill="#ffffff" text-anchor="middle">W</text>
  <text x="473" y="178" font-family="{FONT_MONO}" font-size="6.8" fill="#d7e6d1" text-anchor="middle">Tungsten</text>

  <text x="506" y="169" font-family="{FONT_SANS}" font-size="34" font-weight="600" fill="{c["text_1"]}" letter-spacing="-0.4">ani</text>

  <!-- Subtitle & academic line -->
  <text x="394" y="210" font-family="{FONT_SANS}" font-size="14" fill="{c["text_2"]}">Lead Chemist &amp; AI Engineer · Agentic cooks, GeoAI vision, FastAPI</text>
  <text x="394" y="231" font-family="{FONT_SANS}" font-size="12" fill="{c["text_3"]}">B.Tech AI/ML (8.90 CGPA) · IIT Madras BS Data Science · Ex-Boatigo AI Intern</text>

  <line x1="394" y1="249" x2="932" y2="249" stroke="{c["line"]}" stroke-width="1"/>

  <!-- Unboxed metrics strip -->
  <text x="394" y="284" font-family="{FONT_MONO}" font-size="23" font-weight="600" fill="{c["text_1"]}">{total_contribs}</text>
  <text x="394" y="302" font-family="{FONT_SANS}" font-size="11.5" fill="{c["text_2"]}">Cooks logged (12m)</text>
  <text x="394" y="317" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}">{active_days} shifts · peak {peak_cnt}/d</text>

  <text x="540" y="284" font-family="{FONT_MONO}" font-size="23" font-weight="600" fill="{c["chem"]}">477</text>
  <text x="540" y="302" font-family="{FONT_SANS}" font-size="11.5" fill="{c["text_2"]}">Purity assays</text>
  <text x="540" y="317" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}">389 + 81 + 7 pytest</text>

  <text x="678" y="284" font-family="{FONT_MONO}" font-size="23" font-weight="600" fill="{c["crystal"]}">&lt;200 ms</text>
  <text x="678" y="302" font-family="{FONT_SANS}" font-size="11.5" fill="{c["text_2"]}">Reaction speed</text>
  <text x="678" y="317" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}">3.4 ms INT8 tile</text>

  <text x="828" y="284" font-family="{FONT_MONO}" font-size="23" font-weight="600" fill="{c["ochre"]}">{public_repos}/3</text>
  <text x="828" y="302" font-family="{FONT_SANS}" font-size="11.5" fill="{c["text_2"]}">Formulas / live</text>
  <text x="828" y="317" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}">3 live operations</text>
</svg>'''


# =============================================================================
# 2. 3D ISOMETRIC DESERT MESA & CRYSTAL CONTRIBUTION TERRAIN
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

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 390" width="960" height="390" role="img" aria-label="Isometric 3D terrain of {total} GitHub contributions across 371 days">
  <text x="16" y="26" font-family="{FONT_MONO}" font-size="11" fill="{c["text_3"]}">371-day cook yield (53 × 7 desert mesa) · github.com/users/atharva081106/contributions</text>

  <g>{"".join(prisms)}</g>
  {"".join(month_labels)}

  <circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{c["ochre"]}" stroke="{c["void"]}" stroke-width="0.9"/>
  <polyline points="{px:.1f},{py:.1f} {px-20:.1f},{py-22:.1f} {px-172:.1f},{py-22:.1f}" fill="none" stroke="{c["ochre"]}" stroke-opacity="0.75" stroke-width="1"/>
  <text x="{px-24:.1f}" y="{py-27:.1f}" font-family="{FONT_MONO}" font-size="10" fill="{c["ochre"]}" text-anchor="end">Peak batch {peak["date"]}: {peak["count"]}</text>

  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.8" fill="{c["crystal"]}"/>
  <polyline points="{sx:.1f},{sy:.1f} {sx-18:.1f},{sy-38:.1f} {sx-158:.1f},{sy-38:.1f}" fill="none" stroke="{c["crystal"]}" stroke-opacity="0.75" stroke-width="1"/>
  <text x="{sx-22:.1f}" y="{sy-43:.1f}" font-family="{FONT_MONO}" font-size="10" fill="{c["crystal"]}" text-anchor="end">Sep cook: {sep_total} batches</text>

  <line x1="16" y1="350" x2="944" y2="350" stroke="{c["line"]}" stroke-width="0.8"/>
  <text x="16" y="374" font-family="{FONT_MONO}" font-size="11" fill="{c["text_1"]}">Yield {total}</text>
  <text x="128" y="374" font-family="{FONT_MONO}" font-size="11" fill="{c["text_2"]}">Shifts {active_days}/371</text>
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
# 3. 3D GRADUATED LAB CYLINDERS + BENZENE-RING CAPABILITY GRAPH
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

    # 3D Translucent Graduated Chemistry Cylinders
    cylinders_svg = []
    max_pct = max((b[1] / total_bytes) for b in bars) or 0.35
    rx, ry = 17.5, 6.2
    glass_h = 172.0
    by = 266.0

    for idx, (label, b_val) in enumerate(bars):
        pct = (b_val / total_bytes) * 100.0
        liq_h = max(12.0, (b_val / total_bytes) / max_pct * 150.0)
        bx = 58.0 + idx * 69.0
        liq_col, liq_dark, liq_top = c["beaker_liquids"][idx]

        top_y = by - glass_h
        liq_y = by - liq_h

        # Glass cylinder back arc & base
        cylinders_svg.append(
            f'<ellipse cx="{bx:.1f}" cy="{by:.1f}" rx="{rx}" ry="{ry}" fill="none" stroke="{c["glass_stroke"]}" stroke-opacity="0.45" stroke-width="0.8"/>'
        )

        # Liquid body (cylinder section from liq_y to by)
        cylinders_svg.append(
            f'<path d="M {bx - rx:.1f},{liq_y:.1f} L {bx - rx:.1f},{by:.1f} '
            f'A {rx},{ry} 0 0,0 {bx + rx:.1f},{by:.1f} L {bx + rx:.1f},{liq_y:.1f} Z" '
            f'fill="{liq_col}" fill-opacity="0.72"/>'
        )
        # Subtle right-side liquid shading for 3D cylindrical volume
        cylinders_svg.append(
            f'<path d="M {bx + 2:.1f},{liq_y:.1f} L {bx + 2:.1f},{by + ry - 0.5:.1f} '
            f'A {rx},{ry} 0 0,0 {bx + rx:.1f},{by:.1f} L {bx + rx:.1f},{liq_y:.1f} Z" '
            f'fill="{liq_dark}" fill-opacity="0.48"/>'
        )
        # Liquid meniscus ellipse at top of fluid
        cylinders_svg.append(
            f'<ellipse cx="{bx:.1f}" cy="{liq_y:.1f}" rx="{rx}" ry="{ry}" fill="{liq_top}" fill-opacity="0.85" stroke="{liq_top}" stroke-width="0.6"/>'
        )

        # Translucent outer glass vessel walls + top ellipse rim
        cylinders_svg.append(
            f'<line x1="{bx - rx:.1f}" y1="{top_y:.1f}" x2="{bx - rx:.1f}" y2="{by:.1f}" stroke="{c["glass_stroke"]}" stroke-opacity="0.55" stroke-width="1"/>'
            f'<line x1="{bx + rx:.1f}" y1="{top_y:.1f}" x2="{bx + rx:.1f}" y2="{by:.1f}" stroke="{c["glass_stroke"]}" stroke-opacity="0.55" stroke-width="1"/>'
            f'<ellipse cx="{bx:.1f}" cy="{top_y:.1f}" rx="{rx}" ry="{ry}" fill="none" stroke="{c["glass_stroke"]}" stroke-opacity="0.65" stroke-width="1"/>'
        )

        # Glass graduation ticks along left wall
        for step in range(1, 5):
            ty = by - step * (glass_h / 5.0)
            tick_w = 5.5 if step % 2 == 0 else 3.5
            cylinders_svg.append(
                f'<line x1="{bx - rx:.1f}" y1="{ty:.1f}" x2="{bx - rx + tick_w:.1f}" y2="{ty:.1f}" stroke="{c["text_3"]}" stroke-opacity="0.55" stroke-width="0.7"/>'
            )

        size_str = f"{b_val/1e6:.2f}M" if b_val >= 1_000_000 else f"{b_val/1e3:.0f}K"
        cylinders_svg.append(
            f'<text x="{bx:.1f}" y="{top_y - 12:.1f}" font-family="{FONT_MONO}" font-size="10.5" fill="{liq_top}" text-anchor="middle">{pct:.1f}%</text>'
            f'<text x="{bx:.1f}" y="{by + 25:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="{c["text_1"]}" text-anchor="middle">{label}</text>'
            f'<text x="{bx:.1f}" y="{by + 39:.1f}" font-family="{FONT_MONO}" font-size="9" fill="{c["text_3"]}" text-anchor="middle">{size_str}B</text>'
        )

    # Right half: Benzene-ring aromatic geometry + smooth capability loop
    rcx, rcy = 720.0, 186.0
    radar_axes = [
        ("Agentic Cooks", 0.95, "LangGraph · HITL"),
        ("GeoAI & Optics", 0.93, "VLM · SAR · MediaPipe"),
        ("Distillation", 0.91, "Optuna · INT8 · SHA-256"),
        ("API Catalysis", 0.90, "<200ms · Guardrails"),
        ("Grounding RAG", 0.88, "Qdrant · Refusal"),
        ("Lab Interfaces", 0.86, "Next 15 · Scroll 3D"),
    ]

    # Outer aromatic hexagon + inner benzene ring circle
    hex_pts = []
    inner_bonds = []
    for k in range(6):
        ang = math.radians(-90 + k * 60)
        hex_pts.append(f"{rcx + 96 * math.cos(ang):.1f},{rcy + 78 * math.sin(ang):.1f}")
        if k % 2 == 0:
            ang2 = math.radians(-90 + (k + 1) * 60)
            p1x, p1y = rcx + 84 * math.cos(ang), rcy + 68 * math.sin(ang)
            p2x, p2y = rcx + 84 * math.cos(ang2), rcy + 68 * math.sin(ang2)
            inner_bonds.append(f'<line x1="{p1x:.1f}" y1="{p1y:.1f}" x2="{p2x:.1f}" y2="{p2y:.1f}" stroke="{c["chem"]}" stroke-opacity="0.35" stroke-width="1.1"/>')

    rings = [
        f'<polygon points="{" ".join(hex_pts)}" fill="none" stroke="{c["line"]}" stroke-width="1"/>',
        f'<ellipse cx="{rcx}" cy="{rcy}" rx="48" ry="39" fill="none" stroke="{c["line"]}" stroke-dasharray="3 3" stroke-width="0.9"/>',
    ] + inner_bonds

    axis_lines, data_pts, dots, labels = [], [], [], []
    for k, (title, score, sub) in enumerate(radar_axes):
        ang = math.radians(-90 + k * 60)
        ex, ey = rcx + 96 * math.cos(ang), rcy + 78 * math.sin(ang)
        axis_lines.append(
            f'<line x1="{rcx}" y1="{rcy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{c["line"]}" stroke-opacity="0.7" stroke-width="0.8"/>'
        )
        vx, vy = rcx + 96 * score * math.cos(ang), rcy + 78 * score * math.sin(ang)
        data_pts.append((vx, vy))
        col = c["crystal"] if k % 2 == 0 else c["chem"]
        dots.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="3.4" fill="{col}" stroke="{c["void"]}" stroke-width="0.9"/>')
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

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 330" width="960" height="330" role="img" aria-label="3D graduated cylinders and benzene molecular capability graph">
  <text x="16" y="24" font-family="{FONT_SANS}" font-size="15.5" font-weight="600" fill="{c["text_1"]}">{total_bytes/1e6:.2f} MB measured precursors</text>
  <text x="16" y="42" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">{orig_repos} public vessels · + 1.56 MB Py, 452 KB TSX in SatQuery-AI</text>

  {"".join(cylinders_svg)}

  <text x="506" y="24" font-family="{FONT_SANS}" font-size="15.5" font-weight="600" fill="{c["text_1"]}">Superlab synthesis ring</text>
  <text x="506" y="42" font-family="{FONT_MONO}" font-size="10" fill="{c["text_3"]}">Six verified reaction domains</text>

  {"".join(rings)}
  {"".join(axis_lines)}
  <path d="{smooth_d}" fill="{c["crystal"]}" fill-opacity="0.16" stroke="{c["crystal"]}" stroke-width="1.5"/>
  {"".join(dots)}
  {"".join(labels)}
</svg>'''


# =============================================================================
# 4. MOLECULAR SYNTHESIS GRAPH OF ALL 7 FEATURED SYSTEMS
# =============================================================================
def build_projects_topology_svg(snap: dict, theme: str) -> str:
    c = THEMES[theme]
    cx, cy = 480.0, 200.0

    # (x, y, r, sym, title, meta, is_live, align, dx, dy)
    nodes = [
        (348.0, 198.0, 15.0, "Sq", "SatQuery-AI", "69.04% CDVQA · 3.4ms INT8", True, "end", -22, -2),
        (612.0, 198.0, 15.0, "Nf", "neoforge", "0.8980 F1 · 389 assays", True, "start", 22, -2),
        (268.0, 102.0, 13.0, "Cp", "Coldpulse-Ops", "32,065 rows · reefer HITL", False, "end", -20, -2),
        (480.0, 78.0, 13.0, "Vr", "Voice-Enabled_RAG", "5-stage containment · Qdrant", False, "middle", 0, -36),
        (692.0, 102.0, 13.0, "Cc", "costomer-churn-predictor-", "80.2% RF · FastAPI · Gauge", False, "start", 20, -2),
        (286.0, 298.0, 13.5, "Ma", "me.atharva", "1,413 frames · Next.js 15", True, "end", -20, 4),
        (674.0, 298.0, 12.5, "Gs", "GestureStrike", "21-landmark CV · 4-state FSM", False, "start", 20, 4),
    ]

    bonds = []
    for nx, ny, _, _, _, _, is_live, *_ in nodes:
        mx = (cx + nx) * 0.5
        my = (cy + ny) * 0.5 - (24 if ny < cy else -24)
        stroke = c["chem"] if is_live else c["line"]
        if is_live:
            # Covalent double-bond look for live deployed nodes
            bonds.append(
                f'<path d="M {cx},{cy - 2:.1f} Q {mx:.1f},{my - 2:.1f} {nx:.1f},{ny - 2:.1f}" fill="none" stroke="{stroke}" stroke-opacity="0.55" stroke-width="1"/>'
                f'<path d="M {cx},{cy + 2:.1f} Q {mx:.1f},{my + 2:.1f} {nx:.1f},{ny + 2:.1f}" fill="none" stroke="{c["crystal"]}" stroke-opacity="0.45" stroke-width="1"/>'
            )
        else:
            bonds.append(
                f'<path d="M {cx},{cy} Q {mx:.1f},{my:.1f} {nx:.1f},{ny:.1f}" fill="none" stroke="{stroke}" stroke-opacity="0.85" stroke-width="1.15" stroke-dasharray="3 4"/>'
            )

    node_svg = []
    for nx, ny, r, sym, title, meta, is_live, align, dx, dy in nodes:
        ring_col = c["chem"] if is_live else c["crystal"]
        node_svg.append(
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{r + 4:.1f}" fill="none" stroke="{ring_col}" stroke-opacity="0.32" stroke-width="0.9"/>'
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{r:.1f}" fill="{c["void"]}" stroke="{ring_col}" stroke-width="1.5"/>'
            f'<text x="{nx:.1f}" y="{ny + 3.8:.1f}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{ring_col}" text-anchor="middle">{sym}</text>'
            f'<text x="{nx + dx:.1f}" y="{ny + dy:.1f}" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{c["text_1"]}" text-anchor="{align}">{esc(title)}</text>'
            f'<text x="{nx + dx:.1f}" y="{ny + dy + 15:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_2"]}" text-anchor="{align}">{esc(meta)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 368" width="960" height="368" role="img" aria-label="Molecular synthesis graph connecting seven repositories">
  <ellipse cx="{cx}" cy="{cy}" rx="175" ry="56" fill="none" stroke="{c["line"]}" stroke-opacity="0.75" stroke-width="0.85"/>
  <ellipse cx="{cx}" cy="{cy}" rx="320" ry="118" fill="none" stroke="{c["line"]}" stroke-opacity="0.6" stroke-width="0.85"/>
  <ellipse cx="{cx}" cy="{cy}" rx="415" ry="152" fill="none" stroke="{c["line_soft"]}" stroke-opacity="0.8" stroke-width="0.8" stroke-dasharray="3 5"/>

  {"".join(bonds)}

  <circle cx="{cx}" cy="{cy}" r="22" fill="{c["chem"]}" fill-opacity="0.12" stroke="{c["chem"]}" stroke-opacity="0.55" stroke-width="1"/>
  <text x="{cx}" y="{cy + 4}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{c["chem"]}" text-anchor="middle">AW</text>
  <text x="{cx}" y="{cy + 39}" font-family="{FONT_MONO}" font-size="9.5" fill="{c["text_3"]}" text-anchor="middle">7 active formulas</text>

  {"".join(node_svg)}
</svg>'''


# =============================================================================
# 5. NEW MEXICO DESERT MESA 3D CONTOUR WIREFRAME FOOTER
# =============================================================================
def build_footer_svg(theme: str) -> str:
    c = THEMES[theme]
    # 8 perspective 3D mesa + desert contour lines
    ridges = []
    for row in range(8):
        depth = row / 7.0
        base_y = 28.0 + depth * 68.0
        pts = []
        for col in range(61):
            u = col / 60.0
            x = 20.0 + u * 920.0
            # Flat-topped New Mexico mesa profile near center-left + desert dunes
            mesa = -14.0 * math.exp(-((u - 0.24) / 0.08) ** 4) * (0.4 + 0.6 * depth)
            mesa2 = -9.5 * math.exp(-((u - 0.78) / 0.06) ** 4) * (0.3 + 0.7 * depth)
            dune = (4.5 + 6.5 * depth) * math.sin(u * 2.8 * math.pi + depth * 1.1)
            y = base_y + mesa + mesa2 + dune
            pts.append(f"{x:.1f},{y:.1f}")
        col_stroke = c["ochre"] if row in (3, 4) else c["line"]
        op = 0.28 if row in (3, 4) else 0.55
        ridges.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col_stroke}" stroke-opacity="{op}" stroke-width="0.9"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 120" width="960" height="120" role="img" aria-label="3D desert mesa contour footer">
  {"".join(ridges)}
  <text x="480" y="54" font-family="{FONT_SANS}" font-size="13.5" font-weight="500" fill="{c["text_1"]}" text-anchor="middle">Atharva Upendra Wani · Cook clean, verify everything</text>
  <text x="480" y="75" font-family="{FONT_MONO}" font-size="10.5" fill="{c["chem"]}" text-anchor="middle">me-atharva.vercel.app  ·  atharva.upendra.wani@gmail.com  ·  Pune, India</text>
</svg>'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Breaking Bad themed 3D SVG assets.")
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


if __name__ == "__main__":
    main()
