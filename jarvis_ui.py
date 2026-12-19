import tkinter as tk
import math
import random
import time


# ============================================================
# JARVIS FUTURISTIC HUD
# ============================================================

WIDTH = 1200
HEIGHT = 700

root = tk.Tk()
root.title("J.A.R.V.I.S")
root.geometry(f"{WIDTH}x{HEIGHT}")
root.configure(bg="#02050a")
root.resizable(False, False)

canvas = tk.Canvas(
    root,
    width=WIDTH,
    height=HEIGHT,
    bg="#02050a",
    highlightthickness=0
)

canvas.pack()


# ============================================================
# CENTER
# ============================================================

CX = WIDTH // 2
CY = 330


# ============================================================
# BACKGROUND GRID
# ============================================================

for x in range(0, WIDTH, 60):
    canvas.create_line(
        x, 80,
        x, HEIGHT - 55,
        fill="#06141c"
    )

for y in range(80, HEIGHT - 55, 55):
    canvas.create_line(
        0, y,
        WIDTH, y,
        fill="#06141c"
    )


# ============================================================
# TOP HEADER
# ============================================================

canvas.create_text(
    40, 35,
    text="J.A.R.V.I.S",
    fill="#00eaff",
    font=("Segoe UI", 25, "bold"),
    anchor="w"
)

canvas.create_text(
    40, 65,
    text="PERSONAL ARTIFICIAL INTELLIGENCE SYSTEM",
    fill="#41636d",
    font=("Segoe UI", 9),
    anchor="w"
)

canvas.create_text(
    WIDTH - 40, 40,
    text="● SYSTEM ONLINE",
    fill="#00ff88",
    font=("Segoe UI", 12, "bold"),
    anchor="e"
)


# ============================================================
# SIDE PANELS
# ============================================================

canvas.create_text(
    40, 145,
    text="SYSTEM",
    fill="#00eaff",
    font=("Segoe UI", 11, "bold"),
    anchor="w"
)

system_items = [
    "VOICE CORE       ONLINE",
    "AI BRAIN         ONLINE",
    "AUDIO            READY",
    "VISION           OFFLINE"
]

for i, text in enumerate(system_items):
    canvas.create_text(
        40,
        178 + i * 27,
        text=text,
        fill="#58747d",
        font=("Consolas", 10),
        anchor="w"
    )


canvas.create_text(
    WIDTH - 40, 145,
    text="MODULES",
    fill="#00eaff",
    font=("Segoe UI", 11, "bold"),
    anchor="e"
)

module_items = [
    "WEB SEARCH       READY",
    "MEMORY           READY",
    "CAMERA           OFF",
    "COMPUTER         READY"
]

for i, text in enumerate(module_items):
    canvas.create_text(
        WIDTH - 40,
        178 + i * 27,
        text=text,
        fill="#58747d",
        font=("Consolas", 10),
        anchor="e"
    )


# ============================================================
# PARTICLES
# ============================================================

particles = []

for _ in range(320):

    angle = random.uniform(0, math.pi * 2)
    radius = random.uniform(90, 330)

    x = CX + math.cos(angle) * radius
    y = CY + math.sin(angle) * radius * 0.62

    size = random.choice([1, 1, 1, 2])

    particle = canvas.create_oval(
        x,
        y,
        x + size,
        y + size,
        fill=random.choice([
            "#0088a0",
            "#00aeca",
            "#00dfff",
            "#176c7c"
        ]),
        outline=""
    )

    particles.append({
        "id": particle,
        "angle": angle,
        "radius": radius,
        "speed": random.uniform(
            0.0015,
            0.006
        ),
        "size": size
    })


# ============================================================
# ENERGY RINGS
# ============================================================

rings = []

ring_sizes = [
    255,
    225,
    195,
    168,
    142,
    118,
    96
]

for radius in ring_sizes:

    ring = canvas.create_oval(
        CX - radius,
        CY - radius * 0.63,
        CX + radius,
        CY + radius * 0.63,
        outline="#00758b",
        width=1
    )

    rings.append({
        "id": ring,
        "radius": radius
    })


# ============================================================
# CENTER CORE
# ============================================================

outer_core = canvas.create_oval(
    CX - 78,
    CY - 78,
    CX + 78,
    CY + 78,
    outline="#00dfff",
    width=3
)

middle_core = canvas.create_oval(
    CX - 57,
    CY - 57,
    CX + 57,
    CY + 57,
    outline="#00aeca",
    width=2
)

inner_core = canvas.create_oval(
    CX - 38,
    CY - 38,
    CX + 38,
    CY + 38,
    fill="#00aeca",
    outline="#bfffff",
    width=2
)

core_light = canvas.create_oval(
    CX - 16,
    CY - 16,
    CX + 16,
    CY + 16,
    fill="#e8ffff",
    outline=""
)


# ============================================================
# WAVEFORM
# ============================================================

wave_lines = []

for i in range(3):

    # IMPORTANT:
    # create_line needs valid starting coordinates.
    line = canvas.create_line(
        CX - 190,
        CY,
        CX - 95,
        CY,
        CX,
        CY,
        CX + 95,
        CY,
        CX + 190,
        CY,
        fill="#00dfff",
        width=2,
        smooth=True
    )

    wave_lines.append(line)


# ============================================================
# STATUS
# ============================================================

status_text = canvas.create_text(
    CX,
    505,
    text="STATUS: LISTENING",
    fill="#00eaff",
    font=("Segoe UI", 18, "bold")
)

status_detail = canvas.create_text(
    CX,
    535,
    text="Voice interface active",
    fill="#55747e",
    font=("Segoe UI", 10)
)


# ============================================================
# BOTTOM BAR
# ============================================================

canvas.create_line(
    40,
    HEIGHT - 55,
    WIDTH - 40,
    HEIGHT - 55,
    fill="#0b2731"
)

canvas.create_text(
    40,
    HEIGHT - 30,
    text="JARVIS CORE v1.0",
    fill="#315663",
    font=("Consolas", 9),
    anchor="w"
)

canvas.create_text(
    WIDTH - 40,
    HEIGHT - 30,
    text="CAMERA: OFF",
    fill="#315663",
    font=("Consolas", 9),
    anchor="e"
)


# ============================================================
# ANIMATION
# ============================================================

start_time = time.time()


def animate():

    elapsed = time.time() - start_time


    # --------------------------------------------------------
    # PARTICLES
    # --------------------------------------------------------

    for p in particles:

        p["angle"] += p["speed"]

        x = (
            CX
            + math.cos(p["angle"])
            * p["radius"]
        )

        y = (
            CY
            + math.sin(p["angle"])
            * p["radius"]
            * 0.62
        )

        canvas.coords(
            p["id"],
            x,
            y,
            x + p["size"],
            y + p["size"]
        )


    # --------------------------------------------------------
    # CORE PULSE
    # --------------------------------------------------------

    pulse = (
        math.sin(elapsed * 3.2)
        + 1
    ) / 2

    outer = 72 + pulse * 12
    middle = 53 + pulse * 8
    inner = 35 + pulse * 5

    canvas.coords(
        outer_core,
        CX - outer,
        CY - outer,
        CX + outer,
        CY + outer
    )

    canvas.coords(
        middle_core,
        CX - middle,
        CY - middle,
        CX + middle,
        CY + middle
    )

    canvas.coords(
        inner_core,
        CX - inner,
        CY - inner,
        CX + inner,
        CY + inner
    )


    # --------------------------------------------------------
    # WAVEFORM
    # --------------------------------------------------------

    for wave_index, line in enumerate(wave_lines):

        points = []

        for x in range(
            CX - 190,
            CX + 191,
            6
        ):

            distance = abs(x - CX)

            envelope = max(
                0,
                1 - distance / 200
            )

            y = (
                CY
                + math.sin(
                    x * 0.055
                    + elapsed * 5
                    + wave_index * 1.5
                )
                * 38
                * envelope
            )

            points.extend([x, y])

        canvas.coords(
            line,
            *points
        )


    # --------------------------------------------------------
    # RINGS
    # --------------------------------------------------------

    for i, ring in enumerate(rings):

        radius = ring["radius"]

        movement = math.sin(
            elapsed * 1.4 + i * 0.7
        ) * 5

        canvas.coords(
            ring["id"],
            CX - radius - movement,
            CY - radius * 0.63 - movement,
            CX + radius + movement,
            CY + radius * 0.63 + movement
        )


    root.after(
        30,
        animate
    )


# ============================================================
# START
# ============================================================

animate()

root.mainloop()