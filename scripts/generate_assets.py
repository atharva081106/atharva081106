#!/usr/bin/env python3
"""
Deterministic 3D Mathematical SVG Generator for atharva081106 GitHub Profile README.

Generates 5 self-contained, GitHub-Camo-safe animated 3D SVGs:
  1. assets/hero-3d-neural-core.svg   (4D->3D rotating Tesseract + inner 3D Octahedron + live telemetry HUD)
  2. assets/contrib-3d-skyline.svg    (True 3D isometric voxel cityscape of all 371 GitHub days)
  3. assets/stack-3d-prisms.svg       (3D isometric language monoliths + rotating radar capability sphere)
  4. assets/projects-3d-topology.svg  (3-tier 3D isometric constellation of all 7 featured systems)
  5. assets/footer-3d-horizon.svg     (3D perspective vanishing-point horizon grid)

Optionally refreshes `data/telemetry_snapshot.json` from live GitHub endpoints when
--fetch is passed (used by `.github/workflows/telemetry.yml`).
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

BG_DEEP = "#07090f"
BG_CARD = "#0b101b"
BG_PANEL = "#0e1525"
BORDER_SUBTLE = "#1a2742"
BORDER_CYAN = "#22d3ee"
CYAN = "#22d3ee"
EMERALD = "#10b981"
AMBER = "#f59e0b"
CRIMSON = "#f43f5e"
BLUE = "#3b82f6"
TEXT_PRIMARY = "#f8fafc"
TEXT_SECONDARY = "#94a3b8"
TEXT_MUTED = "#64748b"

FONT_SANS = "Inter, 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif"
FONT_MONO = "ui-monospace, 'Cascadia Mono', 'SFMono-Regular', Consolas, monospace"


def esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def fetch_live_snapshot(existing: dict) -> dict:
    username = existing.get("username", "atharva081106")
    headers = {"User-Agent": "atharva081106-telemetry-bot"}
    token = os.environ.get("GITHUB_TOKEN")

    # 1. Fetch public contribution calendar from github.com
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

    # 2. Optionally refresh GitHub REST stats if token or quota available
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
# 1. HERO 4D->3D ROTATING TESSERACT + INNER OCTAHEDRON + TELEMETRY HUD
# =============================================================================
def build_hero_svg(snap: dict) -> str:
    contribs = snap["contributions"]
    total_contribs = contribs["total_last_year"]
    active_days = contribs["active_days"]
    peak_cnt = contribs["peak_day"]["count"]
    public_repos = snap.get("public_repos", 18)

    # 4D Tesseract vertices: (+-1, +-1, +-1, +-1)
    verts_4d = []
    for i in range(16):
        verts_4d.append(
            (
                1.0 if (i & 1) else -1.0,
                1.0 if (i & 2) else -1.0,
                1.0 if (i & 4) else -1.0,
                1.0 if (i & 8) else -1.0,
            )
        )

    # 32 edges of hypercube (differ in exactly 1 bit)
    edges_4d = []
    for i in range(16):
        for bit in (1, 2, 4, 8):
            j = i ^ bit
            if i < j:
                edges_4d.append((i, j, bit == 8))  # inner-outer w-struts flagged

    # Inner 3D Octahedron (6 vertices, 8 triangular faces)
    oct_verts = [
        (0.0, -1.05, 0.0),
        (1.05, 0.0, 0.0),
        (0.0, 0.0, 1.05),
        (-1.05, 0.0, 0.0),
        (0.0, 0.0, -1.05),
        (0.0, 1.05, 0.0),
    ]
    oct_faces = [
        (0, 1, 2),
        (0, 2, 3),
        (0, 3, 4),
        (0, 4, 1),
        (5, 2, 1),
        (5, 3, 2),
        (5, 4, 3),
        (5, 1, 4),
    ]

    cx0, cy0 = 198.0, 198.0
    n_frames = 49  # includes final frame == frame 0 for seamless loop

    def project_4d_point(v4, a_xw, a_yz, a_xz):
        x, y, z, w = v4
        # XW plane rotation (true 4D folding!)
        c, s = math.cos(a_xw), math.sin(a_xw)
        x, w = x * c - w * s, x * s + w * c
        # YZ rotation
        c, s = math.cos(a_yz), math.sin(a_yz)
        y, z = y * c - z * s, y * s + z * c
        # XZ rotation
        c, s = math.cos(a_xz), math.sin(a_xz)
        x, z = x * c - z * s, x * s + z * c
        # Stereographic 4D -> 3D projection
        w_dist = 2.65
        scale3 = 2.05 / (w_dist - w)
        x3, y3, z3 = x * scale3, y * scale3, z * scale3
        # 3D -> 2D perspective projection
        cam_dist = 4.35
        scale2 = 178.0 / (cam_dist - z3)
        return cx0 + x3 * scale2, cy0 + y3 * scale2, z3

    def rotate_3d_point(v3, ax, ay):
        x, y, z = v3
        c, s = math.cos(ay), math.sin(ay)
        x, z = x * c - z * s, x * s + z * c
        c, s = math.cos(ax), math.sin(ax)
        y, z = y * c - z * s, y * s + z * c
        cam_dist = 4.35
        scale2 = 178.0 / (cam_dist - z)
        return cx0 + x * scale2, cy0 + y * scale2, (x, y, z)

    # Precompute 49 frames
    v_frames = [[] for _ in range(16)]
    for fi in range(n_frames):
        t = (fi / (n_frames - 1)) * 2.0 * math.pi
        for vi, v4 in enumerate(verts_4d):
            v_frames[vi].append(project_4d_point(v4, t, 0.42 + 0.35 * math.sin(t), t * 0.5))

    oct_face_frames = [[] for _ in range(len(oct_faces))]
    sat1_frames = []
    sat2_frames = []
    for fi in range(n_frames):
        t = (fi / (n_frames - 1)) * 2.0 * math.pi
        pts_3d = [rotate_3d_point(v, 0.45 + 0.3 * math.cos(t), -t) for v in oct_verts]
        for idx, (a, b, c_idx) in enumerate(oct_faces):
            pa, pb, pc = pts_3d[a], pts_3d[b], pts_3d[c_idx]
            # Face normal for dynamic lighting
            ux, uy, uz = pb[2][0] - pa[2][0], pb[2][1] - pa[2][1], pb[2][2] - pa[2][2]
            vx, vy, vz = pc[2][0] - pa[2][0], pc[2][1] - pa[2][1], pc[2][2] - pa[2][2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            norm_len = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            # Light from front-top-left
            dot = (nx * -0.35 + ny * -0.45 + nz * 0.82) / norm_len
            op = max(0.06, min(0.46, 0.14 + 0.32 * dot))
            pts_str = f"{pa[0]:.1f},{pa[1]:.1f} {pb[0]:.1f},{pb[1]:.1f} {pc[0]:.1f},{pc[1]:.1f}"
            oct_face_frames[idx].append((pts_str, op))

        # Orbiting 3D satellites along tilted elliptical paths
        s1x = cx0 + 154 * math.cos(t)
        s1y = cy0 + 46 * math.sin(t) - 24 * math.cos(t)
        s2x = cx0 + 136 * math.cos(-t + 1.2)
        s2y = cy0 + 52 * math.sin(-t + 1.2) + 28 * math.cos(-t + 1.2)
        sat1_frames.append((s1x, s1y))
        sat2_frames.append((s2x, s2y))

    # Build SMIL elements for octahedron faces
    oct_svg = []
    for idx, frames in enumerate(oct_face_frames):
        pts_vals = ";".join(f[0] for f in frames)
        op_vals = ";".join(f"{f[1]:.2f}" for f in frames)
        fill = CRIMSON if idx % 2 == 0 else CYAN
        oct_svg.append(
            f'<polygon points="{frames[0][0]}" fill="{fill}" fill-opacity="{frames[0][1]:.2f}" '
            f'stroke="#f8fafc" stroke-opacity="0.42" stroke-width="0.9">'
            f'<animate attributeName="points" values="{pts_vals}" dur="14s" repeatCount="indefinite"/>'
            f'<animate attributeName="fill-opacity" values="{op_vals}" dur="14s" repeatCount="indefinite"/>'
            f"</polygon>"
        )

    # Build SMIL elements for 32 tesseract edges
    edge_svg = []
    for i, j, is_w in edges_4d:
        x1_vals = ";".join(f"{v_frames[i][fi][0]:.1f}" for fi in range(n_frames))
        y1_vals = ";".join(f"{v_frames[i][fi][1]:.1f}" for fi in range(n_frames))
        x2_vals = ";".join(f"{v_frames[j][fi][0]:.1f}" for fi in range(n_frames))
        y2_vals = ";".join(f"{v_frames[j][fi][1]:.1f}" for fi in range(n_frames))
        stroke = "#38bdf8" if is_w else ("#22d3ee" if (i & 8) else "#818cf8")
        opacity = "0.52" if is_w else ("0.88" if (i & 8) else "0.45")
        width = "1.1" if is_w else ("1.55" if (i & 8) else "1.05")
        edge_svg.append(
            f'<line x1="{v_frames[i][0][0]:.1f}" y1="{v_frames[i][0][1]:.1f}" '
            f'x2="{v_frames[j][0][0]:.1f}" y2="{v_frames[j][0][1]:.1f}" '
            f'stroke="{stroke}" stroke-opacity="{opacity}" stroke-width="{width}" stroke-linecap="round">'
            f'<animate attributeName="x1" values="{x1_vals}" dur="14s" repeatCount="indefinite"/>'
            f'<animate attributeName="y1" values="{y1_vals}" dur="14s" repeatCount="indefinite"/>'
            f'<animate attributeName="x2" values="{x2_vals}" dur="14s" repeatCount="indefinite"/>'
            f'<animate attributeName="y2" values="{y2_vals}" dur="14s" repeatCount="indefinite"/>'
            f"</line>"
        )

    # Build SMIL elements for 16 tesseract vertices
    node_svg = []
    for vi in range(16):
        cx_vals = ";".join(f"{v_frames[vi][fi][0]:.1f}" for fi in range(n_frames))
        cy_vals = ";".join(f"{v_frames[vi][fi][1]:.1f}" for fi in range(n_frames))
        r_vals = ";".join(
            f"{max(1.8, min(4.3, 2.8 + 0.85 * v_frames[vi][fi][2])):.1f}"
            for fi in range(n_frames)
        )
        col = "#22d3ee" if (vi & 8) else "#f43f5e"
        node_svg.append(
            f'<circle cx="{v_frames[vi][0][0]:.1f}" cy="{v_frames[vi][0][1]:.1f}" r="3.0" '
            f'fill="{col}" stroke="#07090f" stroke-width="0.9">'
            f'<animate attributeName="cx" values="{cx_vals}" dur="14s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{cy_vals}" dur="14s" repeatCount="indefinite"/>'
            f'<animate attributeName="r" values="{r_vals}" dur="14s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    s1x_vals = ";".join(f"{p[0]:.1f}" for p in sat1_frames)
    s1y_vals = ";".join(f"{p[1]:.1f}" for p in sat1_frames)
    s2x_vals = ";".join(f"{p[0]:.1f}" for p in sat2_frames)
    s2y_vals = ";".join(f"{p[1]:.1f}" for p in sat2_frames)

    # Subtle background blueprint grid lines
    grid_lines = []
    for gx in range(0, 961, 40):
        grid_lines.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="390" stroke="#111c33" stroke-width="0.6"/>')
    for gy in range(0, 391, 40):
        grid_lines.append(f'<line x1="0" y1="{gy}" x2="960" y2="{gy}" stroke="#111c33" stroke-width="0.6"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 390" width="960" height="390" role="img" aria-label="Atharva Upendra Wani 3D Neural Tesseract and Verified Engineering Telemetry">
  <defs>
    <linearGradient id="heroBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060810"/>
      <stop offset="55%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#080c17"/>
    </linearGradient>
    <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#f43f5e" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#07090f" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="scanSweep" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0"/>
      <stop offset="50%" stop-color="#22d3ee" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#22d3ee" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="accentRule" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#22d3ee"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#f43f5e"/>
    </linearGradient>
    <clipPath id="hudClip">
      <rect x="12" y="12" width="936" height="366" rx="16"/>
    </clipPath>
  </defs>

  <rect width="960" height="390" rx="18" fill="#05070d"/>
  <g clip-path="url(#hudClip)">
    <rect x="12" y="12" width="936" height="366" fill="url(#heroBg)"/>
    {"".join(grid_lines)}

    <!-- Core holographic glow behind 4D tesseract -->
    <circle cx="{cx0}" cy="{cy0}" r="165" fill="url(#coreGlow)"/>

    <!-- Orbital tilted ellipses -->
    <ellipse cx="{cx0}" cy="{cy0}" rx="156" ry="48" transform="rotate(-9 {cx0} {cy0})" fill="none" stroke="#1e3a5f" stroke-width="1" stroke-dasharray="4 4"/>
    <ellipse cx="{cx0}" cy="{cy0}" rx="139" ry="54" transform="rotate(11 {cx0} {cy0})" fill="none" stroke="#3b1d36" stroke-width="1" stroke-dasharray="3 5"/>

    <!-- Inner 3D shaded octahedron -->
    {"".join(oct_svg)}

    <!-- 4D->3D->2D rotating tesseract edges and vertices -->
    {"".join(edge_svg)}
    {"".join(node_svg)}

    <!-- Orbiting satellites -->
    <circle cx="{sat1_frames[0][0]:.1f}" cy="{sat1_frames[0][1]:.1f}" r="4.2" fill="{AMBER}">
      <animate attributeName="cx" values="{s1x_vals}" dur="14s" repeatCount="indefinite"/>
      <animate attributeName="cy" values="{s1y_vals}" dur="14s" repeatCount="indefinite"/>
    </circle>
    <circle cx="{sat2_frames[0][0]:.1f}" cy="{sat2_frames[0][1]:.1f}" r="3.6" fill="{EMERALD}">
      <animate attributeName="cx" values="{s2x_vals}" dur="14s" repeatCount="indefinite"/>
      <animate attributeName="cy" values="{s2y_vals}" dur="14s" repeatCount="indefinite"/>
    </circle>

    <!-- Left stage metadata footer -->
    <text x="34" y="348" font-family="{FONT_MONO}" font-size="10.5" fill="{TEXT_MUTED}" letter-spacing="1.2">4D TESSERACT // REAL-TIME SMIL PROJECTION</text>
    <text x="34" y="364" font-family="{FONT_MONO}" font-size="10" fill="{CYAN}" opacity="0.85">VERTEX-LOCK: 16 NODES · 32 STRUTS · ZERO-JS</text>

    <!-- Animated vertical telemetry scan beam -->
    <rect x="-120" y="12" width="120" height="366" fill="url(#scanSweep)">
      <animate attributeName="x" values="-120;960" dur="8s" repeatCount="indefinite"/>
    </rect>
  </g>

  <!-- Outer neon chamfer frame -->
  <rect x="12" y="12" width="936" height="366" rx="16" fill="none" stroke="#1e293b" stroke-width="1.2"/>
  <path d="M12,44 L12,24 Q12,12 24,12 L52,12" fill="none" stroke="{CYAN}" stroke-width="2.2"/>
  <path d="M908,12 L936,12 Q948,12 948,24 L948,44" fill="none" stroke="{CYAN}" stroke-width="2.2"/>
  <path d="M12,346 L12,366 Q12,378 24,378 L52,378" fill="none" stroke="{CRIMSON}" stroke-width="2.2"/>
  <path d="M908,378 L936,378 Q948,378 948,366 L948,346" fill="none" stroke="{CRIMSON}" stroke-width="2.2"/>

  <!-- RIGHT PANEL: IDENTITY & PROOF TELEMETRY HUD -->
  <rect x="406" y="30" width="520" height="330" rx="12" fill="#090e1a" fill-opacity="0.86" stroke="#1e2d4a" stroke-width="1"/>

  <!-- Status Pill -->
  <rect x="424" y="46" width="466" height="24" rx="12" fill="#0f172a" stroke="#1e3a5f" stroke-width="1"/>
  <circle cx="439" cy="58" r="4" fill="{EMERALD}">
    <animate attributeName="opacity" values="1;0.25;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <text x="451" y="61.5" font-family="{FONT_MONO}" font-size="10.2" fill="{EMERALD}" letter-spacing="0.7">VERIFIED TELEMETRY // PUNE, IN // SHIPPING AGENTIC AI</text>

  <!-- Main Name & Role -->
  <text x="424" y="106" font-family="{FONT_SANS}" font-size="30" font-weight="800" fill="{TEXT_PRIMARY}" letter-spacing="0.8">ATHARVA UPENDRA WANI</text>
  <text x="424" y="130" font-family="{FONT_MONO}" font-size="12.5" font-weight="600" fill="{CYAN}" letter-spacing="0.6">AI / ML ENGINEER · AGENTIC SYSTEMS · MULTIMODAL GEOAI</text>
  <text x="424" y="151" font-family="{FONT_SANS}" font-size="12" fill="{TEXT_SECONDARY}">B.Tech AI/ML (8.90 CGPA) × IIT Madras BS Data Science · Ex-Boatigo AI Intern</text>

  <!-- Accent divider -->
  <rect x="424" y="166" width="484" height="2" rx="1" fill="url(#accentRule)" opacity="0.85"/>

  <!-- 2x2 Proof Stat Cards -->
  <!-- Card 1 -->
  <rect x="424" y="182" width="236" height="74" rx="9" fill="#0d1526" stroke="#1d3557" stroke-width="1"/>
  <text x="438" y="212" font-family="{FONT_MONO}" font-size="23" font-weight="800" fill="{CYAN}">{total_contribs}</text>
  <text x="438" y="230" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{TEXT_PRIMARY}" letter-spacing="0.8">CONTRIBUTIONS (12M)</text>
  <text x="438" y="245" font-family="{FONT_MONO}" font-size="9.2" fill="{TEXT_MUTED}">{active_days} active days · {peak_cnt} peak/day</text>

  <!-- Card 2 -->
  <rect x="672" y="182" width="238" height="74" rx="9" fill="#0d1526" stroke="#164e3f" stroke-width="1"/>
  <text x="686" y="212" font-family="{FONT_MONO}" font-size="23" font-weight="800" fill="{EMERALD}">477</text>
  <text x="686" y="230" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{TEXT_PRIMARY}" letter-spacing="0.8">AUDITED PYTEST CASES</text>
  <text x="686" y="245" font-family="{FONT_MONO}" font-size="9" fill="{TEXT_MUTED}">389 NeoForge · 81 SatQuery · 7 Ops</text>

  <!-- Card 3 -->
  <rect x="424" y="268" width="236" height="74" rx="9" fill="#0d1526" stroke="#4c3312" stroke-width="1"/>
  <text x="438" y="298" font-family="{FONT_MONO}" font-size="23" font-weight="800" fill="{AMBER}">&lt;200ms</text>
  <text x="438" y="316" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{TEXT_PRIMARY}" letter-spacing="0.8">PROD FASTAPI &amp; ONNX</text>
  <text x="438" y="331" font-family="{FONT_MONO}" font-size="9.2" fill="{TEXT_MUTED}">Boatigo &lt;200ms · SatQuery 3.4ms</text>

  <!-- Card 4 -->
  <rect x="672" y="268" width="238" height="74" rx="9" fill="#0d1526" stroke="#4c1d31" stroke-width="1"/>
  <text x="686" y="298" font-family="{FONT_MONO}" font-size="23" font-weight="800" fill="{CRIMSON}">{public_repos} / 3</text>
  <text x="686" y="316" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{TEXT_PRIMARY}" letter-spacing="0.8">PUBLIC REPOS / LIVE APPS</text>
  <text x="686" y="331" font-family="{FONT_MONO}" font-size="9.2" fill="{TEXT_MUTED}">me.atharva · SatQuery · NeoForge</text>
</svg>'''


# =============================================================================
# 2. TRUE 3D ISOMETRIC CONTRIBUTION SKYLINE (371 DAYS, BACK-TO-FRONT PAINTER)
# =============================================================================
def build_contrib_skyline_svg(snap: dict) -> str:
    contribs = snap["contributions"]
    daily = contribs["daily"]
    total = contribs["total_last_year"]
    active_days = contribs["active_days"]
    best_streak = contribs["best_streak"]
    peak = contribs["peak_day"]
    monthly = contribs["monthly"]

    # Map days onto 53 weeks x 7 days matrix
    # GitHub contributions starts on a Sunday (week 0, day 0)
    grid = []
    for idx, item in enumerate(daily):
        w = idx // 7
        d = idx % 7
        grid.append((w, d, item["date"], item["count"]))

    max_w = max((g[0] for g in grid), default=52)

    # Isometric tile dimensions chosen to span ~830px cleanly in 960x435
    dx = 7.4   # half-width step along week axis
    dy = 4.25  # half-height step
    # Anchor origin so entire 53x7 diamond + 140px peak tower stays inside viewBox
    # Center of grid: w=26, d=3
    # Let iso(w, d) = (ox + (w - d) * dx_w + ..., ...)
    # Standard iso: x = ox + (w - d) * 7.6, y = oy + (w + d) * 4.2
    # Wait: 53 weeks makes (w-d) range [-6..52] (width ~58*7.6=440) and (w+d) range [0..58] (height ~243).
    # Better! Tilt angle slightly wider horizontally (like a sleek 3D terrace!) so it fills 960px wide:
    # x = ox + w * 13.8 - d * 11.5
    # y = oy + w * 2.1 + d * 13.2
    ox = 112.0
    oy = 158.0
    wx, wy = 13.8, 1.9
    ux, uy = -11.0, 11.4

    def iso_pt(w: float, d: float, h: float = 0.0) -> tuple[float, float]:
        x = ox + w * wx + d * ux
        y = oy + w * wy + d * uy - h
        return x, y

    def prism_height(cnt: int) -> float:
        if cnt <= 0:
            return 0.0
        return 6.0 + 10.6 * (cnt ** 0.56)

    def prism_colors(cnt: int) -> tuple[str, str, str, str]:
        # returns (top, left, right, stroke)
        if cnt <= 0:
            return "#0c1424", "#090f1c", "#0e172a", "#17253e"
        if cnt <= 3:
            return "#10b981", "#047857", "#065f46", "#34d399"
        if cnt <= 11:
            return "#22d3ee", "#0891b2", "#0e7490", "#67e8f9"
        if cnt <= 29:
            return "#fbbf24", "#d97706", "#b45309", "#fde68a"
        return "#fb7185", "#e11d48", "#9f1239", "#fda4af"

    # Sort back-to-front by depth (w + d) or strictly by (d, w) for tilted iso:
    # Since both wy > 0 and uy > 0, painter's order is ascending (w*wy + d*uy), i.e., ascending d then w!
    grid_sorted = sorted(grid, key=lambda g: (g[1], g[0]))

    prisms = []
    peak_top_xy = None
    nov26_top_xy = None
    sep_anchor_xy = None

    pad = 0.14  # small gap between prisms for crisp 3D separation
    for w, d, dt, cnt in grid_sorted:
        h = prism_height(cnt)
        top_c, left_c, right_c, stroke_c = prism_colors(cnt)

        # Base footprint corners (counter-clockwise: back, right, front, left)
        p_back = iso_pt(w + pad, d + pad, h)
        p_right = iso_pt(w + 1 - pad, d + pad, h)
        p_front = iso_pt(w + 1 - pad, d + 1 - pad, h)
        p_left = iso_pt(w + pad, d + 1 - pad, h)

        if h <= 0.1:
            pts = f"{p_back[0]:.1f},{p_back[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {p_front[0]:.1f},{p_front[1]:.1f} {p_left[0]:.1f},{p_left[1]:.1f}"
            prisms.append(
                f'<polygon points="{pts}" fill="{top_c}" stroke="{stroke_c}" stroke-width="0.45"/>'
            )
            continue

        b_right = iso_pt(w + 1 - pad, d + pad, 0)
        b_front = iso_pt(w + 1 - pad, d + 1 - pad, 0)
        b_left = iso_pt(w + pad, d + 1 - pad, 0)

        # Left-facing wall (p_left -> p_front -> b_front -> b_left)
        left_pts = f"{p_left[0]:.1f},{p_left[1]:.1f} {p_front[0]:.1f},{p_front[1]:.1f} {b_front[0]:.1f},{b_front[1]:.1f} {b_left[0]:.1f},{b_left[1]:.1f}"
        # Right-facing wall (p_front -> p_right -> b_right -> b_front)
        right_pts = f"{p_front[0]:.1f},{p_front[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {b_right[0]:.1f},{b_right[1]:.1f} {b_front[0]:.1f},{b_front[1]:.1f}"
        # Top cap
        top_pts = f"{p_back[0]:.1f},{p_back[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {p_front[0]:.1f},{p_front[1]:.1f} {p_left[0]:.1f},{p_left[1]:.1f}"

        prisms.append(
            f'<polygon points="{left_pts}" fill="{left_c}" stroke="#060911" stroke-width="0.4"/>'
            f'<polygon points="{right_pts}" fill="{right_c}" stroke="#060911" stroke-width="0.4"/>'
            f'<polygon points="{top_pts}" fill="{top_c}" stroke="{stroke_c}" stroke-width="0.65"/>'
        )

        cx_top = (p_back[0] + p_front[0]) * 0.5
        cy_top = (p_back[1] + p_front[1]) * 0.5
        if dt == peak["date"]:
            peak_top_xy = (cx_top, cy_top)
        if dt == "2026-11-26":
            nov26_top_xy = (cx_top, cy_top)
        if dt.startswith("2026-09") and cnt >= 25 and sep_anchor_xy is None:
            sep_anchor_xy = (cx_top, cy_top, dt, cnt)

    # Fallback anchors if dates shift in future auto-runs
    if not peak_top_xy:
        peak_top_xy = iso_pt(max_w - 2, 0, 100)
    if not sep_anchor_xy:
        sep_anchor_xy = (*iso_pt(42, 3, 70), "2026-09", monthly.get("2026-09", 0))

    # Animated laser scan slice sweeping along w = 0 -> max_w
    scan_frames = []
    for step in range(25):
        sw = (step / 24.0) * max_w
        sp0 = iso_pt(sw, -0.4, 0)
        sp1 = iso_pt(sw, 7.2, 0)
        sp2 = iso_pt(sw, 7.2, 130)
        sp3 = iso_pt(sw, -0.4, 130)
        scan_frames.append(
            f"{sp0[0]:.1f},{sp0[1]:.1f} {sp1[0]:.1f},{sp1[1]:.1f} {sp2[0]:.1f},{sp2[1]:.1f} {sp3[0]:.1f},{sp3[1]:.1f}"
        )

    # Month axis labels along front edge (d = 7.45)
    month_labels = []
    seen_m = set()
    for w, d, dt, _ in grid:
        if d == 6:
            ym = dt[:7]
            if ym not in seen_m and int(dt[8:10]) <= 10:
                seen_m.add(ym)
                mx, my = iso_pt(w + 0.4, 7.75, 0)
                lbl = datetime.strptime(ym, "%Y-%m").strftime("%b").upper()
                month_labels.append(
                    f'<text x="{mx:.1f}" y="{my:.1f}" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}" text-anchor="middle">{lbl}</text>'
                )

    sep_total = monthly.get("2026-09", max(monthly.values()) if monthly else 0)
    nov_total = monthly.get("2026-11", 0)

    px, py = peak_top_xy
    sx, sy = sep_anchor_xy[0], sep_anchor_xy[1]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 450" width="960" height="450" role="img" aria-label="3D Isometric GitHub Contribution Skyline showing {total} contributions across 371 days">
  <defs>
    <linearGradient id="skyBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#060810"/>
      <stop offset="100%" stop-color="#0b1120"/>
    </linearGradient>
    <linearGradient id="laserGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0"/>
      <stop offset="65%" stop-color="#22d3ee" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#22d3ee" stop-opacity="0.32"/>
    </linearGradient>
  </defs>

  <rect width="960" height="450" rx="18" fill="#05070d"/>
  <rect x="12" y="12" width="936" height="426" rx="16" fill="url(#skyBg)" stroke="#1e293b" stroke-width="1.2"/>

  <!-- Header -->
  <text x="34" y="44" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{CYAN}" letter-spacing="1.2">01 // GITHUB TELEMETRY (371 DAYS · 53×7 ISOMETRIC VOXELS)</text>
  <text x="34" y="70" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="{TEXT_PRIMARY}">3D Commit &amp; Activity Skyline</text>
  <text x="926" y="44" font-family="{FONT_MONO}" font-size="10" fill="{EMERALD}" text-anchor="end">SOURCE: github.com/users/atharva081106/contributions</text>

  <!-- Subtle floor bounding diamond -->
  <polygon points="{iso_pt(0,0)[0]:.1f},{iso_pt(0,0)[1]:.1f} {iso_pt(max_w+1,0)[0]:.1f},{iso_pt(max_w+1,0)[1]:.1f} {iso_pt(max_w+1,7)[0]:.1f},{iso_pt(max_w+1,7)[1]:.1f} {iso_pt(0,7)[0]:.1f},{iso_pt(0,7)[1]:.1f}" fill="#070b14" stroke="#182640" stroke-width="1"/>

  <!-- 3D Isometric Voxels -->
  <g>
    {"".join(prisms)}
  </g>

  <!-- Animated Laser Scan Plane -->
  <polygon points="{scan_frames[0]}" fill="url(#laserGrad)" stroke="#22d3ee" stroke-opacity="0.45" stroke-width="0.9">
    <animate attributeName="points" values="{";".join(scan_frames)}" dur="11s" repeatCount="indefinite"/>
  </polygon>

  <!-- Month Labels -->
  {"".join(month_labels)}

  <!-- Peak Day Callout Beacon -->
  <circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="#fb7185" stroke="#fff" stroke-width="1.2">
    <animate attributeName="r" values="4;7;4" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="1;0.55;1" dur="2.4s" repeatCount="indefinite"/>
  </circle>
  <polyline points="{px:.1f},{py:.1f} {px-22:.1f},{py-24:.1f} {px-185:.1f},{py-24:.1f}" fill="none" stroke="{CRIMSON}" stroke-width="1.2"/>
  <rect x="{px-212:.1f}" y="{py-44:.1f}" width="186" height="22" rx="5" fill="#180b14" stroke="{CRIMSON}" stroke-width="1"/>
  <text x="{px-119:.1f}" y="{py-29.5:.1f}" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="#fda4af" text-anchor="middle">PEAK {peak["date"]}: {peak["count"]} CONTRIBS</text>

  <!-- September Surge Callout -->
  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="3.5" fill="{AMBER}"/>
  <polyline points="{sx:.1f},{sy:.1f} {sx-22:.1f},{sy-42:.1f} {sx-175:.1f},{sy-42:.1f}" fill="none" stroke="{AMBER}" stroke-width="1.1"/>
  <rect x="{sx-198:.1f}" y="{sy-62:.1f}" width="174" height="22" rx="5" fill="#171107" stroke="{AMBER}" stroke-width="1"/>
  <text x="{sx-111:.1f}" y="{sy-47.5:.1f}" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="#fde68a" text-anchor="middle">SEP '26 SURGE: {sep_total} CONTRIBS</text>

  <!-- Bottom Verified Metrics Bar -->
  <rect x="30" y="384" width="900" height="40" rx="9" fill="#0d1526" stroke="#1e2d4a" stroke-width="1"/>
  <text x="50" y="408.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{CYAN}">12M TOTAL: {total}</text>
  <text x="215" y="408.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{EMERALD}">ACTIVE DAYS: {active_days}/371</text>
  <text x="415" y="408.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{AMBER}">BEST STREAK: {best_streak}D</text>
  <text x="580" y="408.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{CRIMSON}">NOV '26: {nov_total}</text>

  <!-- Legend swatches -->
  <rect x="748" y="398" width="11" height="11" rx="2" fill="#0c1424" stroke="#223354"/>
  <rect x="765" y="398" width="11" height="11" rx="2" fill="#10b981"/>
  <rect x="782" y="398" width="11" height="11" rx="2" fill="#22d3ee"/>
  <rect x="799" y="398" width="11" height="11" rx="2" fill="#fbbf24"/>
  <rect x="816" y="398" width="11" height="11" rx="2" fill="#fb7185"/>
  <text x="836" y="408" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">0 → 93/DAY</text>
</svg>'''


# =============================================================================
# 3. 3D ISOMETRIC LANGUAGE PRISMS + ROTATING HOLOGRAPHIC CAPABILITY RADAR
# =============================================================================
def build_stack_prisms_svg(snap: dict) -> str:
    langs = snap["languages_public_bytes"]
    total_bytes = sum(langs.values()) or 1

    # Group into 6 crisp monolith categories
    py_b = langs.get("Python", 0)
    nb_b = langs.get("Jupyter Notebook", 0)
    ts_b = langs.get("TypeScript", 0)
    js_b = langs.get("JavaScript", 0)
    web_b = langs.get("CSS", 0) + langs.get("HTML", 0)
    ops_b = total_bytes - (py_b + nb_b + ts_b + js_b + web_b)

    bars = [
        ("Python", py_b, "#22d3ee", "#0891b2", "#0e7490"),
        ("Jupyter", nb_b, "#fbbf24", "#d97706", "#b45309"),
        ("TypeScript", ts_b, "#60a5fa", "#2563eb", "#1d4ed8"),
        ("JavaScript", js_b, "#a78bfa", "#7c3aed", "#5b21b6"),
        ("HTML/CSS", web_b, "#fb7185", "#e11d48", "#9f1239"),
        ("SQL/Ops", ops_b, "#34d399", "#059669", "#047857"),
    ]

    # Left panel: 3D Isometric pillar chart centered around x=60..450, base y=286
    pillars_svg = []
    max_pct = max((b[1] / total_bytes) for b in bars) or 0.35
    for idx, (label, b_val, top_c, left_c, right_c) in enumerate(bars):
        pct = (b_val / total_bytes) * 100.0
        h = max(14.0, (b_val / total_bytes) / max_pct * 165.0)
        bx = 76.0 + idx * 62.0
        by = 282.0
        w = 21.0
        d = 10.5
        # Isometric diamond top centered at (bx, by - h)
        # Front point (bx, by + d - h), Right (bx + w, by - h), Back (bx, by - d - h), Left (bx - w, by - h)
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
        pillars_svg.append(
            f'<polygon points="{left_pts}" fill="{left_c}" stroke="#060911" stroke-width="0.6"/>'
            f'<polygon points="{right_pts}" fill="{right_c}" stroke="#060911" stroke-width="0.6"/>'
            f'<polygon points="{top_pts}" fill="{top_c}" stroke="#f8fafc" stroke-opacity="0.45" stroke-width="0.7"/>'
            f'<text x="{bx:.1f}" y="{t_top[1] - 10:.1f}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{top_c}" text-anchor="middle">{pct:.1f}%</text>'
            f'<text x="{bx:.1f}" y="{by + 27:.1f}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{TEXT_PRIMARY}" text-anchor="middle">{label}</text>'
            f'<text x="{bx:.1f}" y="{by + 40:.1f}" font-family="{FONT_MONO}" font-size="8.5" fill="{TEXT_MUTED}" text-anchor="middle">{size_str}B</text>'
        )

    # Right panel: Hexagonal 3D Radar Capability Matrix
    rcx, rcy = 716.0, 198.0
    radar_axes = [
        ("AGENTIC AI", 0.96, "LangGraph · HITL", CYAN),
        ("MULTIMODAL CV", 0.94, "VLM · SAR · MediaPipe", CRIMSON),
        ("MLOPS & ONNX", 0.92, "Optuna · INT8 · SHA256", EMERALD),
        ("FASTAPI & SQL", 0.90, "<200ms · Guardrails", AMBER),
        ("RAG & VECTORS", 0.89, "Qdrant · Grounding", BLUE),
        ("3D WEB / NEXT", 0.87, "Next 15 · Scroll 3D", "#a78bfa"),
    ]

    ring_polys = []
    for scale in (0.28, 0.52, 0.76, 1.0):
        pts = []
        for k in range(6):
            ang = math.radians(-90 + k * 60)
            rx = rcx + 98.0 * scale * math.cos(ang)
            ry = rcy + 80.0 * scale * math.sin(ang)  # slight perspective squash
            pts.append(f"{rx:.1f},{ry:.1f}")
        ring_polys.append(
            f'<polygon points="{" ".join(pts)}" fill="none" stroke="#1e3252" stroke-width="{1.1 if scale == 1.0 else 0.75}" stroke-dasharray="{"" if scale == 1.0 else "3 3"}"/>'
        )

    axis_lines = []
    data_pts = []
    vertex_dots = []
    label_nodes = []
    for k, (title, score, sub, col) in enumerate(radar_axes):
        ang = math.radians(-90 + k * 60)
        ex = rcx + 98.0 * math.cos(ang)
        ey = rcy + 80.0 * math.sin(ang)
        axis_lines.append(
            f'<line x1="{rcx}" y1="{rcy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#1c2f4d" stroke-width="0.9"/>'
        )
        vx = rcx + 98.0 * score * math.cos(ang)
        vy = rcy + 80.0 * score * math.sin(ang)
        data_pts.append(f"{vx:.1f},{vy:.1f}")
        vertex_dots.append(
            f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="4.2" fill="{col}" stroke="#07090f" stroke-width="1.2"/>'
        )
        # Labels placed cleanly around perimeter
        if k == 0:
            lx, ly, anchor = rcx, rcy - 98, "middle"
        elif k == 1:
            lx, ly, anchor = rcx + 112, rcy - 44, "start"
        elif k == 2:
            lx, ly, anchor = rcx + 112, rcy + 46, "start"
        elif k == 3:
            lx, ly, anchor = rcx, rcy + 101, "middle"
        elif k == 4:
            lx, ly, anchor = rcx - 112, rcy + 46, "end"
        else:
            lx, ly, anchor = rcx - 112, rcy - 44, "end"

        label_nodes.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{col}" text-anchor="{anchor}">{esc(title)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 13:.1f}" font-family="{FONT_MONO}" font-size="8.5" fill="{TEXT_MUTED}" text-anchor="{anchor}">{esc(sub)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 375" width="960" height="375" role="img" aria-label="3D Isometric Language Byte Distribution and Engineering Capability Matrix">
  <defs>
    <linearGradient id="radarFill" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.34"/>
      <stop offset="55%" stop-color="#10b981" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#f43f5e" stop-opacity="0.30"/>
    </linearGradient>
    <linearGradient id="sweepBeam" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="#22d3ee" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <rect width="960" height="375" rx="18" fill="#05070d"/>

  <!-- LEFT PANEL: 3D LANGUAGE PRISMS -->
  <rect x="12" y="12" width="460" height="351" rx="15" fill="{BG_CARD}" stroke="{BORDER_SUBTLE}" stroke-width="1.2"/>
  <text x="32" y="40" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{CYAN}" letter-spacing="1.2">02A // CODEBASE LANGUAGE FOOTPRINT (3D PRISMS)</text>
  <text x="32" y="63" font-family="{FONT_SANS}" font-size="18" font-weight="800" fill="{TEXT_PRIMARY}">{total_bytes/1e6:.2f} MB Verified Public Source</text>
  <text x="32" y="81" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">15 original public repos · + SatQuery-AI private: 1.56 MB Py + 452 KB TSX</text>

  <!-- Floor stage shadow -->
  <polygon points="42,286 436,286 416,304 26,304" fill="#070c18" stroke="#162238" stroke-width="0.8"/>
  {"".join(pillars_svg)}

  <!-- RIGHT PANEL: CAPABILITY RADAR -->
  <rect x="488" y="12" width="460" height="351" rx="15" fill="{BG_CARD}" stroke="{BORDER_SUBTLE}" stroke-width="1.2"/>
  <text x="508" y="40" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{EMERALD}" letter-spacing="1.2">02B // HOLOGRAPHIC ENGINEERING RADAR</text>
  <text x="508" y="63" font-family="{FONT_SANS}" font-size="18" font-weight="800" fill="{TEXT_PRIMARY}">Verified System Capabilities</text>
  <text x="508" y="81" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}">Evidence-grounded across 7 shipped production &amp; ML architectures</text>

  {"".join(ring_polys)}
  {"".join(axis_lines)}

  <!-- Sweeping radar wedge -->
  <g transform="translate({rcx},{rcy})">
    <path d="M0,0 L0,-78 A96,78 0 0,1 68,-54 Z" fill="url(#sweepBeam)" opacity="0.28">
      <animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="9s" repeatCount="indefinite"/>
    </path>
  </g>

  <!-- Radar polygon + nodes -->
  <polygon points="{" ".join(data_pts)}" fill="url(#radarFill)" stroke="{CYAN}" stroke-width="1.8">
    <animate attributeName="stroke-opacity" values="0.95;0.55;0.95" dur="3.5s" repeatCount="indefinite"/>
  </polygon>
  {"".join(vertex_dots)}
  {"".join(label_nodes)}
</svg>'''


# =============================================================================
# 4. 3D ISOMETRIC THREE-TIER CONSTELLATION TOPOLOGY OF ALL 7 PROJECTS
# =============================================================================
def build_projects_topology_svg(snap: dict) -> str:
    # Three tilted isometric glass strata with animated optical-fiber links
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 460" width="960" height="460" role="img" aria-label="3D Isometric Architecture Constellation connecting all 7 featured repositories">
  <defs>
    <linearGradient id="plane3" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1e1b4b" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#3b0764" stop-opacity="0.48"/>
    </linearGradient>
    <linearGradient id="plane2" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#082f49" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#064e3b" stop-opacity="0.52"/>
    </linearGradient>
    <linearGradient id="plane1" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0f172a" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#2a0a18" stop-opacity="0.68"/>
    </linearGradient>
    <path id="busLeft" d="M235,342 C235,280 205,275 205,222 C205,175 270,155 270,114"/>
    <path id="busMid" d="M480,342 C480,285 480,265 480,222 C480,170 480,155 480,114"/>
    <path id="busRight" d="M725,342 C725,280 755,275 755,222 C755,175 690,155 690,114"/>
  </defs>

  <rect width="960" height="460" rx="18" fill="#05070d"/>
  <rect x="12" y="12" width="936" height="436" rx="16" fill="{BG_CARD}" stroke="{BORDER_SUBTLE}" stroke-width="1.2"/>

  <!-- Header -->
  <text x="34" y="42" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{CYAN}" letter-spacing="1.3">03 // 3D SYSTEMS ARCHITECTURE TOPOLOGY (7 FEATURED REPOSITORIES)</text>
  <text x="34" y="66" font-family="{FONT_SANS}" font-size="21" font-weight="800" fill="{TEXT_PRIMARY}">Three-Tier Engineering Stack &amp; Optical Telemetry Bus</text>

  <!-- Animated Vertical Signal Buses -->
  <use href="#busLeft" fill="none" stroke="{CYAN}" stroke-opacity="0.28" stroke-width="1.6" stroke-dasharray="4 4"/>
  <use href="#busMid" fill="none" stroke="{EMERALD}" stroke-opacity="0.28" stroke-width="1.6" stroke-dasharray="4 4"/>
  <use href="#busRight" fill="none" stroke="{CRIMSON}" stroke-opacity="0.28" stroke-width="1.6" stroke-dasharray="4 4"/>

  <circle r="4" fill="{CYAN}">
    <animateMotion dur="3.4s" repeatCount="indefinite"><mpath href="#busLeft"/></animateMotion>
  </circle>
  <circle r="4" fill="{EMERALD}">
    <animateMotion dur="2.9s" repeatCount="indefinite"><mpath href="#busMid"/></animateMotion>
  </circle>
  <circle r="4" fill="{CRIMSON}">
    <animateMotion dur="3.8s" repeatCount="indefinite"><mpath href="#busRight"/></animateMotion>
  </circle>

  <!-- LAYER 03 (TOP PLANE): INTERFACES, 3D WEB & VISION -->
  <polygon points="86,84 874,84 918,176 42,176" fill="url(#plane3)" stroke="#7c3aed" stroke-opacity="0.7" stroke-width="1.2"/>
  <text x="102" y="101" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#c4b5fd" letter-spacing="1">TIER 03 // 3D INTERACTIVE &amp; EDGE INTERFACES</text>

  <!-- Node: me.atharva -->
  <rect x="136" y="110" width="308" height="58" rx="8" fill="#0b1022" stroke="#a78bfa" stroke-width="1.3"/>
  <circle cx="153" cy="128" r="4" fill="{EMERALD}"/>
  <text x="165" y="131.5" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" fill="{TEXT_PRIMARY}">me.atharva</text>
  <text x="432" y="131.5" font-family="{FONT_MONO}" font-size="9" fill="{EMERALD}" text-anchor="end">LIVE 200</text>
  <text x="150" y="150" font-family="{FONT_MONO}" font-size="9.2" fill="{TEXT_SECONDARY}">1,413 Frames · 2000vh Scroll 3D · Next 15</text>

  <!-- Node: GestureStrike -->
  <rect x="516" y="110" width="308" height="58" rx="8" fill="#0b1022" stroke="#38bdf8" stroke-width="1.3"/>
  <circle cx="533" cy="128" r="4" fill="{CYAN}"/>
  <text x="545" y="131.5" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" fill="{TEXT_PRIMARY}">GestureStrike</text>
  <text x="812" y="131.5" font-family="{FONT_MONO}" font-size="9" fill="{CYAN}" text-anchor="end">PURE CV</text>
  <text x="530" y="150" font-family="{FONT_MONO}" font-size="9.2" fill="{TEXT_SECONDARY}">21-Landmark Hand CV · 4-State FSM · 300-Pool</text>

  <!-- LAYER 02 (MIDDLE PLANE): AGENTIC & RAG ORCHESTRATION -->
  <polygon points="74,200 886,200 928,296 32,296" fill="url(#plane2)" stroke="{CYAN}" stroke-opacity="0.65" stroke-width="1.2"/>
  <text x="90" y="218" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#67e8f9" letter-spacing="1">TIER 02 // AGENTIC ORCHESTRATION, RAG &amp; API INTELLIGENCE</text>

  <!-- Node: Coldpulse-Ops -->
  <rect x="54" y="228" width="270" height="58" rx="8" fill="#091521" stroke="{EMERALD}" stroke-width="1.3"/>
  <text x="68" y="248" font-family="{FONT_MONO}" font-size="12" font-weight="800" fill="{TEXT_PRIMARY}">Coldpulse-Ops</text>
  <text x="312" y="248" font-family="{FONT_MONO}" font-size="9" fill="{EMERALD}" text-anchor="end">7 TESTS</text>
  <text x="68" y="266" font-family="{FONT_MONO}" font-size="9.1" fill="{TEXT_SECONDARY}">32,065 Rows · LangGraph HITL · SQL Guard</text>

  <!-- Node: Voice-Enabled_RAG -->
  <rect x="345" y="228" width="270" height="58" rx="8" fill="#091521" stroke="{CYAN}" stroke-width="1.3"/>
  <text x="359" y="248" font-family="{FONT_MONO}" font-size="12" font-weight="800" fill="{TEXT_PRIMARY}">Voice-Enabled_RAG</text>
  <text x="603" y="248" font-family="{FONT_MONO}" font-size="9" fill="{CYAN}" text-anchor="end">17 COMMITS</text>
  <text x="359" y="266" font-family="{FONT_MONO}" font-size="9.1" fill="{TEXT_SECONDARY}">5-Stage LangGraph · Qdrant · Grounding</text>

  <!-- Node: costomer-churn-predictor- -->
  <rect x="636" y="228" width="270" height="58" rx="8" fill="#091521" stroke="{AMBER}" stroke-width="1.3"/>
  <text x="650" y="248" font-family="{FONT_MONO}" font-size="12" font-weight="800" fill="{TEXT_PRIMARY}">ChurnLens AI</text>
  <text x="894" y="248" font-family="{FONT_MONO}" font-size="9" fill="{AMBER}" text-anchor="end">RENDER</text>
  <text x="650" y="266" font-family="{FONT_MONO}" font-size="9.1" fill="{TEXT_SECONDARY}">80.2% RF Acc · FastAPI · SVG Risk Gauge</text>

  <!-- LAYER 01 (BASE PLANE): DETERMINISTIC ML & GEOAI ENGINES -->
  <polygon points="62,324 898,324 938,424 22,424" fill="url(#plane1)" stroke="{CRIMSON}" stroke-opacity="0.72" stroke-width="1.2"/>
  <text x="78" y="343" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#fda4af" letter-spacing="1">TIER 01 // DETERMINISTIC ML EXPERIMENTATION &amp; MULTIMODAL GEOAI CORES</text>

  <!-- Node: SatQuery-AI -->
  <rect x="78" y="354" width="388" height="60" rx="9" fill="#130b16" stroke="{CRIMSON}" stroke-width="1.5"/>
  <circle cx="96" cy="374" r="4.5" fill="{EMERALD}"/>
  <text x="108" y="378" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="{TEXT_PRIMARY}">SatQuery-AI (ISRO SAC PS26167)</text>
  <text x="452" y="378" font-family="{FONT_MONO}" font-size="9" fill="{CRIMSON}" text-anchor="end">210 COMMITS · LIVE</text>
  <text x="94" y="399" font-family="{FONT_MONO}" font-size="9.3" fill="{TEXT_SECONDARY}">69.04% CDVQA · 91.02% Routing · 3.4ms ONNX · 81 Tests</text>

  <!-- Node: neoforge -->
  <rect x="494" y="354" width="388" height="60" rx="9" fill="#0b1522" stroke="{CYAN}" stroke-width="1.5"/>
  <circle cx="512" cy="374" r="4.5" fill="{EMERALD}"/>
  <text x="524" y="378" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="{TEXT_PRIMARY}">neoforge (NeuroForge ML)</text>
  <text x="868" y="378" font-family="{FONT_MONO}" font-size="9" fill="{CYAN}" text-anchor="end">389 TESTS · LIVE</text>
  <text x="510" y="399" font-family="{FONT_MONO}" font-size="9.3" fill="{TEXT_SECONDARY}">0.8980 F1 · 6.87ms p95 · SHA-256 Registry · Workers</text>

  <!-- Footer tag -->
  <text x="480" y="441" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_MUTED}" text-anchor="middle">CLICK ANY REPOSITORY DOSSIER BELOW TO EXPAND ARCHITECTURE, BENCHMARKS &amp; AUDIT PROOF</text>
</svg>'''


# =============================================================================
# 5. 3D PERSPECTIVE HORIZON FOOTER
# =============================================================================
def build_footer_svg() -> str:
    # Vanishing point (480, 32) -> bottom horizon y=145
    vx, vy = 480.0, 26.0
    bottom_y = 144.0
    rad_lines = []
    for k in range(-12, 13):
        bx = 480.0 + k * 54.0
        rad_lines.append(
            f'<line x1="{vx}" y1="{vy}" x2="{bx:.1f}" y2="{bottom_y}" stroke="#164e63" stroke-opacity="0.55" stroke-width="0.9"/>'
        )

    # Perspective horizontal bars with SMIL approaching depth animation
    h_bars = []
    for slot in range(6):
        t0 = slot / 6.0
        vals = []
        op_vals = []
        for fi in range(25):
            phase = (t0 + fi / 24.0) % 1.0
            # quadratic depth perspective: y moves slowly near horizon, faster near foreground
            y = vy + (bottom_y - vy) * (phase ** 2.15)
            op = 0.08 + 0.65 * phase
            vals.append(f"{y:.1f}")
            op_vals.append(f"{op:.2f}")
        y_str = ";".join(vals)
        op_str = ";".join(op_vals)
        h_bars.append(
            f'<line x1="12" y1="{vals[0]}" x2="948" y2="{vals[0]}" stroke="{CYAN}" stroke-width="0.9" stroke-opacity="0.4">'
            f'<animate attributeName="y1" values="{y_str}" dur="5s" repeatCount="indefinite"/>'
            f'<animate attributeName="y2" values="{y_str}" dur="5s" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="{op_str}" dur="5s" repeatCount="indefinite"/>'
            f"</line>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 156" width="960" height="156" role="img" aria-label="3D Perspective Horizon Signal Footer">
  <defs>
    <linearGradient id="horizonGlow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#05070d"/>
      <stop offset="35%" stop-color="#0b1528"/>
      <stop offset="100%" stop-color="#060810"/>
    </linearGradient>
    <radialGradient id="sunCore" cx="50%" cy="22%" r="45%">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.32"/>
      <stop offset="50%" stop-color="#f43f5e" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#060810" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="footClip">
      <rect x="12" y="10" width="936" height="136" rx="14"/>
    </clipPath>
  </defs>

  <rect width="960" height="156" rx="16" fill="#05070d"/>
  <g clip-path="url(#footClip)">
    <rect x="12" y="10" width="936" height="136" fill="url(#horizonGlow)"/>
    <rect x="12" y="10" width="936" height="136" fill="url(#sunCore)"/>
    {"".join(rad_lines)}
    {"".join(h_bars)}
    <rect x="12" y="10" width="936" height="58" fill="#060911" fill-opacity="0.82"/>
    <line x1="12" y1="68" x2="948" y2="68" stroke="{CYAN}" stroke-opacity="0.55" stroke-width="1.1"/>
  </g>
  <rect x="12" y="10" width="936" height="136" rx="14" fill="none" stroke="#1e293b" stroke-width="1.2"/>

  <text x="480" y="39" font-family="{FONT_SANS}" font-size="16" font-weight="800" fill="{TEXT_PRIMARY}" text-anchor="middle" letter-spacing="1.2">LET&apos;S ENGINEER SYSTEMS THAT MEASURE UP</text>
  <text x="480" y="59" font-family="{FONT_MONO}" font-size="10.5" fill="{CYAN}" text-anchor="middle">PORTFOLIO: me-atharva.vercel.app  ·  EMAIL: atharva.upendra.wani@gmail.com  ·  PUNE, IN</text>
  <rect x="208" y="113" width="544" height="22" rx="6" fill="#060911" fill-opacity="0.88" stroke="#164e63" stroke-width="0.9"/>
  <text x="480" y="127.5" font-family="{FONT_MONO}" font-size="9.5" fill="{TEXT_SECONDARY}" text-anchor="middle">SIGNAL LOCKED // ALL BENCHMARKS &amp; COMMIT METRICS TRACED TO VERIFIED ARTIFACTS</text>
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
