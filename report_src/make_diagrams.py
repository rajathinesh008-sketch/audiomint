"""Generate clean diagrams for the AudioMind project report."""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Polygon, Circle, Ellipse
import qrcode

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#1F3864"
BLUE = "#2E5C8A"
LIGHT_BLUE = "#DCE6F1"
PALE_BLUE = "#EEF3F9"
ORANGE = "#C55A11"
LIGHT_ORANGE = "#FBE5D6"
GREEN = "#548235"
LIGHT_GREEN = "#E2EFDA"
PURPLE = "#7030A0"
LIGHT_PURPLE = "#E9DFF3"
GRAY = "#595959"
MID_GRAY = "#7F7F7F"
LIGHT_GRAY = "#F2F2F2"
WHITE = "#FFFFFF"
DARK = "#262626"


def canvas(w, h, xlim=(0, 100), ylim=(0, 100)):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    return fig, ax


def card(ax, x, y, w, h, title, body=None, accent=NAVY, fill=LIGHT_BLUE,
         title_size=10.5, body_size=8.3, title_color=NAVY, align="center",
         border=NAVY, shadow=True, z=2):
    if shadow:
        sh = FancyBboxPatch((x + 0.45, y - 0.45), w, h,
                            boxstyle="round,pad=0.20,rounding_size=1.0",
                            linewidth=0, facecolor="#D9D9D9", zorder=z - 1)
        ax.add_patch(sh)
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle="round,pad=0.20,rounding_size=1.0",
                       linewidth=1.1, edgecolor=border, facecolor=fill, zorder=z)
    ax.add_patch(p)
    ax.plot([x + 1.2, x + w - 1.2], [y + h - 1.0, y + h - 1.0],
            color=accent, lw=3.0, solid_capstyle="round", zorder=z + 1)
    if body:
        if align == "center":
            ax.text(x + w / 2, y + h - 3.5, title, ha="center", va="center",
                    fontsize=title_size, fontweight="bold", color=title_color, zorder=z + 2)
            ax.text(x + w / 2, y + h - 6.0, body, ha="center", va="top",
                    fontsize=body_size, color=DARK, linespacing=1.35, zorder=z + 2)
        else:
            ax.text(x + 1.8, y + h - 3.5, title, ha="left", va="center",
                    fontsize=title_size, fontweight="bold", color=title_color, zorder=z + 2)
            ax.text(x + 1.8, y + h - 6.0, body, ha="left", va="top",
                    fontsize=body_size, color=DARK, linespacing=1.35, zorder=z + 2)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=z + 2)


def chip(ax, x, y, w, h, text, fill=WHITE, edge=NAVY, size=8.2, bold=False,
         color=DARK, z=4):
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle="round,pad=0.12,rounding_size=0.8",
                       linewidth=0.9, edgecolor=edge, facecolor=fill, zorder=z)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=size, color=color, fontweight="bold" if bold else "normal", zorder=z + 1)


def arrow(ax, x1, y1, x2, y2, color=GRAY, lw=1.5, style="-|>", rad=0.0, ls="-", z=5):
    p = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=13,
                        linewidth=lw, color=color,
                        connectionstyle=f"arc3,rad={rad}", linestyle=ls, zorder=z)
    ax.add_patch(p)


def band(ax, x, y, w, h, fill=LIGHT_GRAY, edge="#D9D9D9", lw=1.0, z=0):
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle="round,pad=0.20,rounding_size=1.2",
                       linewidth=lw, edgecolor=edge, facecolor=fill, zorder=z)
    ax.add_patch(p)


def note(ax, x, y, text, size=7.8, color=MID_GRAY, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=color, style="italic")


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white", pad_inches=0.12)
    plt.close(fig)
    print("wrote", path)


# ---------------------------------------------------------------------------
# Figure 1.1 - Overview of AudioMind
# ---------------------------------------------------------------------------
def fig_1_1():
    fig, ax = canvas(7.6, 10.4)
    card(ax, 8, 88, 84, 9, "Audio Input",
         "File upload   •   Microphone recording", accent=ORANGE, fill=LIGHT_ORANGE,
         border=ORANGE, title_color=ORANGE)
    card(ax, 8, 75, 84, 9, "Preprocessing & Acoustic Analysis",
         "Decode: FFmpeg → soundfile → librosa → pydub\nNormalise to WAV  •  BPM, harmonic ratio, spectral centroid, frequency bands, energy",
         body_size=7.6)
    card(ax, 8, 42.5, 84, 27.5, "Nine-Stage AI Pipeline", None)
    ax.text(50, 66.2, "Nine-Stage AI Pipeline", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=NAVY, zorder=6)
    stages = [
        "1  Preprocessing", "2  Whisper ASR", "3  Speaker analysis",
        "4  AST sound events", "5  Music analysis", "6  Demucs separation",
        "7  Gemini context", "8  Risk assessment", "9  Notification",
    ]
    xs = [7.0, 37.0, 67.0]
    ys = [56.0, 50.0, 44.0]
    for i, s in enumerate(stages):
        chip(ax, xs[i % 3], ys[i // 3], 26.0, 5.2, s, size=7.8)
    card(ax, 8, 29, 84, 9, "Context & Emergency Risk Assessment",
         "Gemini scene understanding  •  Multi-signal score 0–100\nPEACEFUL 0–20  •  INFO 21–40  •  WARNING 41–70  •  CRITICAL 71–100",
         accent=GREEN, fill=LIGHT_GREEN, border=GREEN, title_color=GREEN, body_size=7.5)
    card(ax, 8, 16, 84, 9, "Analysis Report & History",
         "Transcript, speakers, events, music, sources, evidence\nStored for review and export", body_size=7.8)
    card(ax, 8, 3, 84, 9, "Notification Dispatch",
         "Email (SMTP/Gmail)  •  SMS (Twilio)  •  Voice (Twilio)\nSimulation or live mode",
         accent=ORANGE, fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, body_size=7.7)
    for y1, y2 in [(88, 84.2), (75, 70.2), (42.5, 38.2), (29, 25.2), (16, 12.2)]:
        arrow(ax, 50, y1, 50, y2, lw=1.7)
    note(ax, 50, 0.6, "One recording, one integrated analysis and safety workflow")
    save(fig, "figure_1_1.png")


# ---------------------------------------------------------------------------
# Figure 2.1 - Fragmented workflow versus AudioMind
# ---------------------------------------------------------------------------
def fig_2_1():
    fig, ax = canvas(11.2, 5.9)
    band(ax, 1, 2, 47, 96, fill="#F7F7F7", edge="#D0D0D0")
    band(ax, 52, 2, 47, 96, fill=PALE_BLUE, edge="#B4C6E7")
    ax.text(24.5, 94, "Conventional fragmented workflow", ha="center", va="center",
            fontsize=11, fontweight="bold", color=GRAY)
    ax.text(75.5, 94, "AudioMind integrated workflow", ha="center", va="center",
            fontsize=11, fontweight="bold", color=NAVY)
    tools = ["STT", "Speaker", "Events", "Music", "Separation"]
    xs = [3.0, 12.2, 21.4, 30.6, 39.8]
    for x, t in zip(xs, tools):
        chip(ax, x, 78, 8.4, 8, t, size=7.0, edge=GRAY, fill=WHITE)
    card(ax, 6, 59, 37, 9, "Manual correlation by the user", None,
         accent=GRAY, fill="#EDEDED", border=GRAY, title_color=GRAY, title_size=8.8)
    card(ax, 6, 46, 37, 8.5, "Fragmented outputs, limited context", None,
         accent=GRAY, fill="#EDEDED", border=GRAY, title_color=GRAY, title_size=8.8)
    card(ax, 6, 33, 37, 8.5, "Opaque or rule-based alert", None,
         accent=GRAY, fill="#EDEDED", border=GRAY, title_color=GRAY, title_size=8.8)
    card(ax, 6, 20, 37, 8.5, "Delayed response, no unified audit trail", None,
         accent=GRAY, fill="#EDEDED", border=GRAY, title_color=GRAY, title_size=8.4)
    for x in xs:
        arrow(ax, x + 4.2, 78, 24.5, 68.4, color="#A6A6A6", lw=1.0, rad=0.0)
    arrow(ax, 24.5, 59, 24.5, 54.8, color=GRAY)
    arrow(ax, 24.5, 46, 24.5, 41.8, color=GRAY)
    arrow(ax, 24.5, 33, 24.5, 28.8, color=GRAY)
    steps = [
        ("Audio upload / microphone recording", 78, 8),
        ("Nine-stage AI pipeline", 64, 9),
        ("Gemini context + multi-signal risk", 50, 9),
        ("Unified report with evidence", 36, 9),
        ("Email / SMS / voice notification", 22, 8),
        ("Stored history and export", 9, 8),
    ]
    for text, y, h in steps:
        card(ax, 56, y, 40, h, text, None, title_size=8.8)
    for y1, y2 in [(78, 73.4), (64, 59.4), (50, 45.4), (36, 31.4), (22, 17.4)]:
        arrow(ax, 76, y1, 76, y2)
    ax.plot([50, 50], [4, 96], color="#BFBFBF", lw=1.0, ls=(0, (4, 4)))
    save(fig, "figure_2_1.png")


# ---------------------------------------------------------------------------
# Figure 3.1 - Stakeholder map
# ---------------------------------------------------------------------------
def fig_3_1():
    fig, ax = canvas(9.4, 6.9)
    e = Ellipse((50, 50), 30, 14, facecolor=NAVY, edgecolor=NAVY, lw=1.2, zorder=4)
    ax.add_patch(e)
    ax.text(50, 52.2, "AudioMind", ha="center", va="center", fontsize=13,
            fontweight="bold", color="white", zorder=5)
    ax.text(50, 47.8, "audio intelligence & safety", ha="center", va="center",
            fontsize=8.2, color="#DCE6F1", zorder=5)
    boxes = [
        (4, 76, 27, 10, "End users", "Review and understand recordings"),
        (36.5, 84, 27, 9, "Safety & security operators", "Monitor alerts and incidents"),
        (69, 76, 27, 10, "Healthcare & caregivers", "Audio monitoring support"),
        (71, 22, 27, 10, "Researchers & developers", "Model integration and analysis"),
        (36.5, 7, 27, 9, "Incident reviewers", "Audit evidence and history"),
        (2, 22, 27, 10, "Emergency contacts", "Receive configured notifications"),
    ]
    for x, y, w, h, t, b in boxes:
        card(ax, x, y, w, h, t, b, title_size=8.8, body_size=7.2)
    lines = [
        ((18, 76), (40, 56)), ((50, 84), (50, 57)), ((82, 76), (61, 56)),
        ((84, 32), (61, 45)), ((50, 16), (50, 43)), ((16, 32), (40, 45)),
    ]
    for p1, p2 in lines:
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#A6A6A6", lw=1.2,
                ls=(0, (3, 3)), zorder=1)
    note(ax, 50, 2.2, "Composite stakeholder view based on intended applications; it is not derived from primary interviews.")
    save(fig, "figure_3_1.png")


# ---------------------------------------------------------------------------
# Figure 4.1 - Final concept map
# ---------------------------------------------------------------------------
def fig_4_1():
    fig, ax = canvas(11.2, 5.7)
    ax.text(14.5, 95, "USER NEEDS", ha="center", fontsize=9.5, fontweight="bold", color=GRAY)
    ax.text(50, 95, "AUDIOMIND CAPABILITIES", ha="center", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.text(85.5, 95, "OUTCOMES", ha="center", fontsize=9.5, fontweight="bold", color=GREEN)
    left = [("One unified view", "Speech, sound, music and sources"), ("Trustworthy output", "Evidence and reasoning"),
            ("Fast situational awareness", "Progress and clear risk levels"), ("Safety and escalation", "Configured alerts when needed")]
    right = [("Contextual report", "Scene-level understanding"), ("Explainable risk", "Factors, evidence and response"),
             ("Multi-channel alert", "Email, SMS and voice"), ("Searchable history", "Review and export")]
    ys = [69, 52, 35, 18]
    for (t, b), y in zip(left, ys):
        card(ax, 2, y, 25, 12, t, b, title_size=8.6, body_size=6.9)
    for (t, b), y in zip(right, ys):
        card(ax, 73, y, 25, 12, t, b, title_size=8.6, body_size=6.9,
             accent=GREEN, fill=LIGHT_GREEN, border=GREEN, title_color=GREEN)
    card(ax, 33, 12, 34, 77, "AudioMind", None, fill=PALE_BLUE)
    caps = [("ANALYZE", "Speech, speakers, events, music, sources"), ("UNDERSTAND", "Gemini scene interpretation"),
            ("ASSESS", "Multi-signal risk score and severity"), ("ALERT", "Simulation or live notification")]
    for (t, b), y in zip(caps, [65, 49, 33, 17]):
        chip(ax, 35.5, y, 29, 12, "", fill=WHITE, edge=NAVY)
        ax.text(50, y + 8.0, t, ha="center", va="center", fontsize=8.4, fontweight="bold", color=NAVY, zorder=6)
        ax.text(50, y + 4.2, b, ha="center", va="center", fontsize=6.7, color=DARK, zorder=6)
    for y in ys:
        arrow(ax, 27, y + 6, 32.6, y + 6, color=GRAY, lw=1.2)
        arrow(ax, 67.4, y + 6, 72.6, y + 6, color=GREEN, lw=1.2)
    note(ax, 50, 4.5, "The selected concept links analysis, understanding, assessment and action in a single workflow.")
    save(fig, "figure_4_1.png")


# ---------------------------------------------------------------------------
# Figure 6.1 - Technology stack layers
# ---------------------------------------------------------------------------
def fig_6_1():
    fig, ax = canvas(10.9, 6.7)
    layers = [
        (80, 16, "PRESENTATION", "React 19  •  Vite 8  •  lucide-react  •  Vanilla CSS", LIGHT_BLUE, NAVY),
        (59, 16, "APPLICATION", "FastAPI  •  Uvicorn  •  Pydantic  •  python-dotenv", LIGHT_GREEN, GREEN),
        (32, 21, "INTELLIGENCE", "Whisper  •  AST  •  Demucs  •  Gemini 2.0 Flash  •  librosa  •  scikit-learn", LIGHT_PURPLE, PURPLE),
        (8, 18, "DATA & DELIVERY", "SQLite / aiosqlite  •  SMTP/Gmail  •  Twilio SMS  •  Twilio Voice", LIGHT_ORANGE, ORANGE),
    ]
    for y, h, label, tech, fill, accent in layers:
        band(ax, 2, y, 96, h, fill=fill, edge=accent, lw=1.0)
        ax.text(4, y + h / 2, label, ha="left", va="center", fontsize=8.8,
                fontweight="bold", color=accent, rotation=0)
        ax.text(23, y + h / 2, tech, ha="left", va="center", fontsize=8.6, color=DARK)
    for y1, y2, lab in [(80, 75, "HTTP / JSON"), (59, 53, "service calls"), (32, 26, "persistence / dispatch")]:
        mid = (y1 + y2) / 2
        arrow(ax, 50, y1, 50, mid, style="-|>", lw=1.1, color=GRAY)
        arrow(ax, 50, y2, 50, mid, style="-|>", lw=1.1, color=GRAY)
        ax.text(52, mid, lab, ha="left", va="center", fontsize=6.8, color=MID_GRAY)
    note(ax, 50, 3.2, "Each layer depends only on the layer below it; API credentials remain on the server.")
    save(fig, "figure_6_1.png")


# ---------------------------------------------------------------------------
# Figure 7.1 - Overall system architecture
# ---------------------------------------------------------------------------
def fig_7_1():
    fig, ax = canvas(11.3, 7.9)
    # Client
    band(ax, 3, 82, 94, 13, fill=LIGHT_ORANGE, edge=ORANGE)
    ax.text(5, 92.5, "CLIENT LAYER — React 19 + Vite 8", fontsize=8.6, fontweight="bold", color=ORANGE)
    for x, t in [(5, "Upload / record"), (23, "Progress"), (41, "Report"), (59, "History"), (77, "Settings")]:
        chip(ax, x, 84, 16, 5.5, t, edge=ORANGE, size=7.4)
    # Backend
    band(ax, 3, 55, 94, 21, fill=PALE_BLUE, edge=NAVY)
    ax.text(5, 73.5, "APPLICATION LAYER — FastAPI + Uvicorn (approximately 31 route handlers)", fontsize=8.4, fontweight="bold", color=NAVY)
    backend = [("Auth & sessions", 5), ("Audio API", 36), ("Job manager", 67),
               ("Pipeline orchestrator", 5), ("Report & history", 36), ("Notification service", 67)]
    for i, (t, x) in enumerate(backend):
        chip(ax, x, 64.5 - (i // 3) * 8, 28, 6, t, edge=NAVY, size=7.4)
    # Bottom columns
    band(ax, 3, 9, 39, 40, fill=LIGHT_PURPLE, edge=PURPLE)
    ax.text(5, 46.5, "INTELLIGENCE LAYER", fontsize=8.2, fontweight="bold", color=PURPLE)
    ai = [("Whisper ASR", 5, 36), ("AST events", 24, 36), ("Demucs", 5, 27),
          ("Gemini 2.0 Flash", 24, 27), ("librosa + scikit-learn", 5, 18)]
    for t, x, y in ai:
        w = 17 if x != 5 or y != 18 else 36
        chip(ax, x, y, w, 6, t, edge=PURPLE, size=7.0)
    band(ax, 45, 9, 25, 40, fill=LIGHT_GREEN, edge=GREEN)
    ax.text(47, 46.5, "DATA LAYER", fontsize=8.2, fontweight="bold", color=GREEN)
    for t, y in [("SQLite", 36), ("audio_intelligence.db", 28), ("/uploads", 20), ("/separated", 12)]:
        chip(ax, 47, y, 21, 5.5, t, edge=GREEN, size=7.2)
    band(ax, 73, 9, 24, 40, fill=LIGHT_ORANGE, edge=ORANGE)
    ax.text(75, 46.5, "EXTERNAL SERVICES", fontsize=8.2, fontweight="bold", color=ORANGE)
    for t, y in [("SMTP / Gmail", 35), ("Twilio SMS", 26), ("Twilio Voice", 17)]:
        chip(ax, 75, y, 20, 6, t, edge=ORANGE, size=7.2)
    # Arrows
    arrow(ax, 50, 82, 50, 76.4, style="<|-|>", lw=1.6)
    ax.text(51.5, 79.2, "REST / JSON", fontsize=7.0, color=GRAY)
    arrow(ax, 22, 55, 22, 49.4, style="<|-|>", lw=1.4)
    ax.text(23.5, 52.0, "model calls", fontsize=6.8, color=GRAY)
    arrow(ax, 57, 55, 57, 49.4, style="<|-|>", lw=1.4)
    ax.text(58.5, 52.0, "SQL", fontsize=6.8, color=GRAY)
    arrow(ax, 85, 55, 85, 49.4, style="<|-|>", lw=1.4)
    ax.text(86.5, 52.0, "HTTPS", fontsize=6.8, color=GRAY)
    note(ax, 50, 5.2, "Audio files are stored on the server; analysis results and emergency events are persisted in SQLite.")
    save(fig, "figure_7_1.png")


# ---------------------------------------------------------------------------
# Figure 7.2 - Data flow diagram
# ---------------------------------------------------------------------------
def fig_7_2():
    fig, ax = canvas(10.9, 7.3)
    card(ax, 2, 40, 16, 15, "User", "browser\nsession", accent=ORANGE,
         fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, title_size=10)
    circ = Circle((39, 52), 14, facecolor=LIGHT_BLUE, edgecolor=NAVY, lw=1.3, zorder=3)
    ax.add_patch(circ)
    ax.text(39, 54.5, "AudioMind", ha="center", va="center", fontsize=10.5,
            fontweight="bold", color=NAVY, zorder=4)
    ax.text(39, 49.5, "analysis, risk\nand reporting", ha="center", va="center",
            fontsize=7.2, color=DARK, zorder=4)
    stores = [
        ("D1  users / sessions", 80), ("D2  audio records", 70), ("D3  jobs", 60),
        ("D4  analysis results", 50), ("D5  emergency events", 40), ("D6  user settings", 30),
    ]
    for t, y in stores:
        p = Rectangle((68, y - 3.5), 29, 7, facecolor=LIGHT_GREEN, edgecolor=GREEN, lw=1.1, zorder=3)
        ax.add_patch(p)
        ax.plot([72, 72], [y - 3.5, y + 3.5], color=GREEN, lw=1.0, zorder=4)
        ax.text(70, y, "D", ha="center", va="center", fontsize=7, color=GREEN, zorder=5)
        ax.text(73.5, y, t, ha="left", va="center", fontsize=7.6, color=DARK, zorder=5)
    card(ax, 30, 8, 30, 8, "Notification providers", "SMTP / Twilio", accent=ORANGE,
         fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, title_size=8.2, body_size=7.0)
    # User <-> process
    arrow(ax, 18, 49, 24.8, 52, style="<|-|>", lw=1.4)
    ax.text(21.2, 53.2, "audio,\ncredentials", ha="center", fontsize=6.7, color=GRAY)
    ax.text(21.2, 46.2, "progress,\nreports", ha="center", fontsize=6.7, color=GRAY)
    # process -> data bus
    ax.plot([53, 60], [52, 52], color=GRAY, lw=1.6, zorder=2)
    ax.plot([60, 60], [30, 80], color=GRAY, lw=1.6, zorder=2)
    arrow(ax, 60, 52, 67.6, 52, lw=1.4)
    for _, y in stores:
        if y != 50:
            arrow(ax, 60, y, 67.6, y, lw=1.0)
    # provider (below the process, away from the data bus)
    arrow(ax, 39, 38, 39, 16.4, color=ORANGE, lw=1.3)
    ax.text(40.3, 27.0, "alerts", fontsize=7.0, color=ORANGE)
    ax.plot([55, 55], [16, 30], color=ORANGE, lw=0.9, ls=(0, (3, 3)))
    ax.plot([55, 45], [30, 30], color=ORANGE, lw=0.9, ls=(0, (3, 3)))
    arrow(ax, 45, 30, 45, 38, color=ORANGE, lw=0.9, ls=(0, (3, 3)))
    ax.text(56, 26, "delivery\nstatus", fontsize=6.2, color=ORANGE, ha="left", va="center",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.9))
    # legend
    ax.add_patch(Rectangle((64, 3.0), 2.4, 1.4, facecolor=LIGHT_ORANGE, edgecolor=ORANGE, lw=0.8))
    ax.text(67, 3.7, "external entity", fontsize=6.6, color=GRAY, va="center")
    ax.add_patch(Circle((80, 3.7), 1.2, facecolor=LIGHT_BLUE, edgecolor=NAVY, lw=0.8))
    ax.text(82, 3.7, "process", fontsize=6.6, color=GRAY, va="center")
    ax.add_patch(Rectangle((89, 3.0), 2.4, 1.4, facecolor=LIGHT_GREEN, edgecolor=GREEN, lw=0.8))
    ax.text(92, 3.7, "data store", fontsize=6.6, color=GRAY, va="center")
    save(fig, "figure_7_2.png")


# ---------------------------------------------------------------------------
# Figure 7.3 - Nine-stage AI pipeline
# ---------------------------------------------------------------------------
def fig_7_3():
    fig, ax = canvas(11.3, 7.7)
    bands = [
        (66, 27, "PERCEPTION", NAVY, LIGHT_BLUE),
        (36, 25, "UNDERSTANDING", PURPLE, LIGHT_PURPLE),
        (6, 25, "DECISION & ACTION", GREEN, LIGHT_GREEN),
    ]
    for y, h, label, color, fill in bands:
        band(ax, 2, y, 96, h, fill=fill, edge=color, lw=0.9)
        ax.text(4, y + h - 2.0, label, ha="left", va="center", fontsize=8.0,
                fontweight="bold", color=color)
    stage_data = [
        (1, 10, 70, 20, 17, "Preprocessing", "Decode, normalise,\nacoustic features", NAVY, LIGHT_BLUE),
        (2, 33, 70, 20, 17, "Whisper ASR", "Transcript and\nhallucination filtering", NAVY, LIGHT_BLUE),
        (3, 56, 70, 20, 17, "Speaker analysis", "MFCC, clustering,\nsilhouette", NAVY, LIGHT_BLUE),
        (4, 79, 70, 19, 17, "AST events", "AudioSet, 527 classes,\nsliding window", NAVY, LIGHT_BLUE),
        (5, 10, 40, 27, 15, "Music analysis", "HPSS, BPM, chroma, key,\ngenre heuristics", PURPLE, LIGHT_PURPLE),
        (6, 38, 40, 27, 15, "Source separation", "HT-Demucs, 2 or 4 stems:\nvocals, drums, bass, other", PURPLE, LIGHT_PURPLE),
        (7, 66, 40, 27, 15, "Gemini context", "Scene description, sound\ninterpretation, summary", PURPLE, LIGHT_PURPLE),
        (8, 10, 10, 40, 15, "Emergency risk", "Multi-signal score 0–100,\nseverity, evidence, reasoning", GREEN, LIGHT_GREEN),
        (9, 55, 10, 40, 15, "Notification", "Email, SMS, voice;\nsimulation or live mode", GREEN, LIGHT_GREEN),
    ]
    for num, x, y, w, h, title, body, color, fill in stage_data:
        card(ax, x, y, w, h, title, body, accent=color, fill=fill, border=color,
             title_color=color, title_size=8.0, body_size=6.6)
        ax.add_patch(Circle((x + 2.2, y + h - 2.2), 1.4, facecolor=color, edgecolor="white", lw=0.8, zorder=6))
        ax.text(x + 2.2, y + h - 2.2, str(num), ha="center", va="center",
                fontsize=6.8, color="white", fontweight="bold", zorder=7)
    # within-band arrows
    for x1, x2, y in [(30, 32.6, 78.5), (53, 55.6, 78.5), (76, 78.6, 78.5),
                      (37, 37.6, 47.5), (65, 65.6, 47.5)]:
        arrow(ax, x1, y, x2, y, lw=1.0)
    arrow(ax, 50, 66, 50, 61.4, lw=1.4)
    arrow(ax, 50, 36, 50, 31.4, lw=1.4)
    note(ax, 50, 2.6, "Stages 1–9 execute in order; each stage consumes the outputs of preceding stages and contributes to the final report.")
    save(fig, "figure_7_3.png")


# ---------------------------------------------------------------------------
# Figure 7.4 - Frontend / backend sequence
# ---------------------------------------------------------------------------
def fig_7_4():
    fig, ax = canvas(11.4, 7.9)
    lifelines = [("User", 8), ("React UI", 24), ("FastAPI", 42), ("AI pipeline", 60), ("SQLite", 77), ("Notify", 92)]
    for name, x in lifelines:
        card(ax, x - 5.25, 91, 10.5, 6, name, None, title_size=8.0, shadow=False)
        ax.plot([x, x], [4, 91], color="#A6A6A6", lw=0.9, ls=(0, (4, 4)), zorder=1)
    # activation bars
    bars = [(24, 9, 83), (42, 12, 78), (60, 33, 44), (77, 25, 72), (92, 14, 22)]
    for x, y1, y2 in bars:
        ax.add_patch(Rectangle((x - 0.7, y1), 1.4, y2 - y1, facecolor=LIGHT_BLUE,
                               edgecolor="#B4C6E7", lw=0.6, zorder=2))
    msgs = [
        (8, 24, 84, "credentials"),
        (24, 42, 79, "authenticate"),
        (42, 77, 74, "validate / create session"),
        (77, 42, 69, "session token"),
        (8, 24, 64, "upload / record"),
        (24, 42, 59, "audio + session"),
        (42, 77, 54, "create record + job"),
        (42, 24, 49, "job accepted"),
        (24, 42, 44, "poll status"),
        (42, 60, 39, "run nine stages"),
        (60, 42, 34, "analysis + risk"),
        (42, 77, 29, "save results"),
        (42, 24, 24, "report"),
        (42, 92, 19, "dispatch if required"),
        (92, 42, 14, "delivery status"),
        (24, 8, 9, "display report"),
    ]
    for x1, x2, y, label in msgs:
        color = ORANGE if x2 == 92 else GRAY
        arrow(ax, x1, y, x2, y, color=color, lw=1.1)
        mid = (x1 + x2) / 2
        ax.text(mid, y + 1.1, label, ha="center", va="bottom", fontsize=6.5, color=color,
                bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85))
    note(ax, 50, 1.5, "The UI polls job status while the backend executes the pipeline; notification is conditional on the risk assessment.")
    save(fig, "figure_7_4.png")


# ---------------------------------------------------------------------------
# Figure 7.5 - Emergency detection workflow
# ---------------------------------------------------------------------------
def fig_7_5():
    fig, ax = canvas(10.9, 7.7)
    signals = [("AST labels", 4), ("Transcript cues", 22), ("Acoustic energy", 40), ("Gemini assessment", 58), ("Music context", 76)]
    for t, x in signals:
        chip(ax, x, 88, 17, 6, t, edge=NAVY, size=7.1)
        arrow(ax, x + 8.5, 88, 50, 82.4, color="#A6A6A6", lw=0.9)
    card(ax, 30, 74, 40, 8, "Signal normalisation and evidence extraction", None, title_size=8.2)
    card(ax, 30, 61, 40, 8, "Multi-signal risk scoring (0–100)", None, title_size=8.4)
    card(ax, 30, 48, 40, 8, "Severity mapping", None, title_size=8.6,
         accent=GREEN, fill=LIGHT_GREEN, border=GREEN, title_color=GREEN)
    card(ax, 3, 44, 24, 14, "Explainability outputs", "Risk factors\nSupporting evidence\nReasoning\nRecommended response",
         title_size=7.8, body_size=6.6)
    arrow(ax, 30, 63, 27.2, 58, color=GRAY, lw=1.1, rad=0.0)
    sev = [("PEACEFUL", "0–20", 57, LIGHT_GREEN, GREEN), ("INFO", "21–40", 51, LIGHT_BLUE, NAVY),
           ("WARNING", "41–70", 45, LIGHT_ORANGE, ORANGE), ("CRITICAL", "71–100", 39, "#F4CCCC", "#C00000")]
    for name, rng, y, fill, color in sev:
        chip(ax, 73, y, 24, 5, f"{name}  {rng}", fill=fill, edge=color, size=7.2, color=color, bold=True)
    ax.plot([70, 71.5], [52, 52], color=GRAY, lw=1.0)
    ax.plot([71.5, 71.5], [39, 59.5], color=GRAY, lw=1.0)
    for y in [41.5, 47.5, 53.5, 59.5]:
        ax.plot([71.5, 73], [y, y], color=GRAY, lw=0.8)
    arrow(ax, 50, 48, 50, 42.4, lw=1.2)
    # decision diamond
    diamond = Polygon([(50, 42), (62, 34), (50, 26), (38, 34)], closed=True,
                      facecolor=LIGHT_ORANGE, edgecolor=ORANGE, lw=1.2, zorder=4)
    ax.add_patch(diamond)
    ax.text(50, 34, "Notification\nrequired?", ha="center", va="center", fontsize=7.8,
            fontweight="bold", color=ORANGE, zorder=5)
    # yes / no
    arrow(ax, 62, 34, 68, 34, color=GREEN, lw=1.3)
    ax.text(65, 35.2, "yes", ha="center", fontsize=6.8, color=GREEN)
    card(ax, 68, 25, 29, 9, "Select category\nand channel", None, accent=GREEN, fill=LIGHT_GREEN,
         border=GREEN, title_color=GREEN, title_size=7.6)
    arrow(ax, 82.5, 25, 82.5, 20.4, color=GREEN, lw=1.2)
    card(ax, 68, 12, 29, 8, "Dispatch (live)\nor log (simulation)", None, accent=GREEN, fill=LIGHT_GREEN,
         border=GREEN, title_color=GREEN, title_size=7.6)
    arrow(ax, 38, 34, 27, 34, color=GRAY, lw=1.2)
    ax.text(33, 35.2, "no", ha="center", fontsize=6.8, color=GRAY)
    card(ax, 3, 28, 24, 9, "Report only", None, title_size=8.0)
    note(ax, 50, 5.0, "The score is a decision-support signal, not a substitute for emergency services or human judgement.")
    save(fig, "figure_7_5.png")


# ---------------------------------------------------------------------------
# Figure 7.6 - Notification workflow
# ---------------------------------------------------------------------------
def fig_7_6():
    fig, ax = canvas(10.7, 6.7)
    card(ax, 30, 86, 40, 8, "Emergency event created", None, accent=ORANGE,
         fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, title_size=8.8)
    diamond = Polygon([(50, 82), (64, 71), (50, 60), (36, 71)], closed=True,
                      facecolor=PALE_BLUE, edgecolor=NAVY, lw=1.2, zorder=4)
    ax.add_patch(diamond)
    ax.text(50, 71, "Notification\nmode?", ha="center", va="center", fontsize=8.0,
            fontweight="bold", color=NAVY, zorder=5)
    arrow(ax, 50, 86, 50, 82.4, lw=1.2)
    card(ax, 3, 48, 33, 10, "SIMULATION", "Log the action; do not contact providers",
         accent=GRAY, fill="#EDEDED", border=GRAY, title_color=GRAY, title_size=8.2, body_size=7.0)
    card(ax, 64, 48, 33, 10, "LIVE", "Send through configured providers",
         accent=ORANGE, fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, title_size=8.2, body_size=7.0)
    arrow(ax, 36, 71, 25, 58.4, color=GRAY, lw=1.2, rad=0.0)
    arrow(ax, 64, 71, 75, 58.4, color=ORANGE, lw=1.2, rad=0.0)
    ax.text(30, 65.5, "simulation", ha="center", fontsize=6.8, color=GRAY)
    ax.text(70, 65.5, "live", ha="center", fontsize=6.8, color=ORANGE)
    for x, t in [(64, "Email"), (75.5, "SMS"), (87, "Voice")]:
        chip(ax, x, 34, 10.5, 6, t, edge=ORANGE, size=7.0)
    arrow(ax, 80.5, 48, 80.5, 40.4, color=ORANGE, lw=1.1)
    card(ax, 64, 21, 33, 8, "Provider dispatch", "SMTP / Gmail, Twilio", accent=ORANGE,
         fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, title_size=7.8, body_size=6.8)
    arrow(ax, 80.5, 34, 80.5, 29.4, color=ORANGE, lw=1.1)
    card(ax, 30, 7, 40, 9, "Update notification status and event log", None,
         accent=GREEN, fill=LIGHT_GREEN, border=GREEN, title_color=GREEN, title_size=8.0)
    arrow(ax, 19.5, 48, 19.5, 12, color=GRAY, lw=1.0, rad=0.0)
    ax.plot([19.5, 29.6], [12, 12], color=GRAY, lw=1.0)
    arrow(ax, 80.5, 21, 80.5, 12, color=ORANGE, lw=1.1)
    ax.plot([80.5, 70.4], [12, 12], color=ORANGE, lw=1.1)
    note(ax, 50, 2.6, "Live mode requires configured SMTP and Twilio credentials; simulation mode is the safe default for testing.")
    save(fig, "figure_7_6.png")


# ---------------------------------------------------------------------------
# Figure 8.1 - Logical entity-relationship diagram
# ---------------------------------------------------------------------------
def fig_8_1():
    fig, ax = canvas(10.9, 7.7)
    ents = [
        ("sessions", "session identity,\nexpiry and status", 4, 80, 22, 10, LIGHT_BLUE, NAVY),
        ("users", "identity, credentials,\nprofile", 4, 58, 22, 14, LIGHT_BLUE, NAVY),
        ("user_settings", "notification preferences,\nmode and configuration", 4, 38, 22, 10, LIGHT_GREEN, GREEN),
        ("audio_records", "audio metadata,\nsource and storage path", 38, 66, 26, 14, LIGHT_ORANGE, ORANGE),
        ("jobs", "status, progress,\ntimestamps and errors", 38, 44, 26, 12, LIGHT_ORANGE, ORANGE),
        ("analysis_results", "transcript, speakers,\nevents, music, sources, context", 38, 22, 26, 14, LIGHT_PURPLE, PURPLE),
        ("emergency_events", "score, severity, factors,\nevidence and notification status", 74, 34, 22, 14, "#F4CCCC", "#C00000"),
    ]
    for title, body, x, y, w, h, fill, color in ents:
        card(ax, x, y, w, h, title, body, accent=color, fill=fill, border=color,
             title_color=color, title_size=8.6, body_size=6.6)
    # relationships
    ax.plot([15, 15], [80, 72], color=GRAY, lw=1.2)
    ax.text(16, 76, "1 : N", fontsize=6.8, color=GRAY)
    ax.plot([26, 38], [65, 73], color=GRAY, lw=1.2)
    ax.text(31.5, 70.2, "1 : N", fontsize=6.8, color=GRAY)
    ax.plot([15, 15], [58, 48], color=GRAY, lw=1.2)
    ax.text(16, 53, "1 : 1", fontsize=6.8, color=GRAY)
    ax.plot([51, 51], [66, 56], color=GRAY, lw=1.2)
    ax.text(52, 61, "1 : N", fontsize=6.8, color=GRAY)
    ax.plot([51, 51], [44, 36], color=GRAY, lw=1.2)
    ax.text(52, 40, "1 : 1", fontsize=6.8, color=GRAY)
    ax.plot([64, 74], [29, 41], color=GRAY, lw=1.2)
    ax.text(68.5, 36.5, "1 : N", fontsize=6.8, color=GRAY)
    note(ax, 50, 5.0, "Logical relationships derived from the seven documented tables; exact column names and constraints are not asserted.")
    ax.text(4, 16, "1 : N = one-to-many     1 : 1 = one-to-one", fontsize=7.0, color=GRAY)
    save(fig, "figure_8_1.png")


# ---------------------------------------------------------------------------
# Figure 10.1 - End-to-end implementation workflow
# ---------------------------------------------------------------------------
def fig_10_1():
    fig, ax = canvas(11.4, 6.3)
    phases = [
        ("1  AUTHENTICATE", ["UI: login / register", "API: auth and session", "DB: users, sessions"]),
        ("2  INPUT", ["UI: upload / record", "API: audio endpoint", "Store: /uploads"]),
        ("3  CREATE JOB", ["UI: progress view", "API: job manager", "DB: jobs"]),
        ("4  ANALYSE", ["API: orchestrator", "AI: Whisper, AST, Demucs", "DB: analysis_results"]),
        ("5  ASSESS", ["API: risk service", "AI: Gemini + signals", "DB: emergency_events"]),
        ("6  REPORT & NOTIFY", ["UI: report / history", "API: export", "Notify: email / SMS / voice"]),
    ]
    xs = [2, 18.5, 35, 51.5, 68, 84.5]
    for (title, lines), x in zip(phases, xs):
        card(ax, x, 34, 15, 46, "", None, title_size=7.8)
        ax.text(x + 7.5, 76.0, title, ha="center", va="center", fontsize=7.8,
                fontweight="bold", color=NAVY, zorder=6)
        for i, line in enumerate(lines):
            ax.text(x + 1.2, 67 - i * 9, line, ha="left", va="center", fontsize=6.4, color=DARK)
        if x < 84:
            arrow(ax, x + 15.2, 57, x + 16.3, 57, lw=1.1)
    # top and bottom bands
    card(ax, 2, 86, 97.5, 8, "User request", "authentication  →  audio input  →  job creation  →  analysis  →  risk  →  report and notification",
         accent=ORANGE, fill=LIGHT_ORANGE, border=ORANGE, title_color=ORANGE, title_size=7.8, body_size=6.8)
    card(ax, 2, 8, 97.5, 10, "SQLite history and audit trail",
         "users  •  sessions  •  audio_records  •  jobs  •  analysis_results  •  emergency_events  •  user_settings",
         accent=GREEN, fill=LIGHT_GREEN, border=GREEN, title_color=GREEN, title_size=7.8, body_size=6.6)
    arrow(ax, 9.5, 86, 9.5, 80.4, lw=1.2)
    arrow(ax, 50.75, 34, 50.75, 18.4, lw=1.2)
    save(fig, "figure_10_1.png")


# ---------------------------------------------------------------------------
# Figure 14.1 - QR code for the documented backend API
# ---------------------------------------------------------------------------
def fig_14_1():
    url = "https://final-project-s35o.onrender.com/api"
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=10, border=3)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=NAVY, back_color="white").convert("RGB")
    path = os.path.join(OUT, "figure_14_1.png")
    img.save(path)
    print("wrote", path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        for name in sys.argv[1:]:
            globals()[name]()
    else:
        fig_1_1()
        fig_2_1()
        fig_3_1()
        fig_4_1()
        fig_6_1()
        fig_7_1()
        fig_7_2()
        fig_7_3()
        fig_7_4()
        fig_7_5()
        fig_7_6()
        fig_8_1()
        fig_10_1()
        fig_14_1()
