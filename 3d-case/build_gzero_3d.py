from build123d import *
import os

# ==============================================================================
# G-ZERO by Guntura — Parametric 3D Perfboard (70x90 mm) Assembly & Enclosure
# Rev 2: Upgraded for 2x nRF24L01+ PA+LNA (SMA external antennas), full-size
#        ESP32-S3-DevKitC-1 (27.9x69mm), 2x CC1101 (15x28mm), TP4056 USB-C
#        charger, and side power slide switch.
# ==============================================================================

OUT_DIR = "/home/gunturaa/Documents/HIZMOS-BLE-Remote/3d-case"
os.makedirs(OUT_DIR, exist_ok=True)

# Parametric Dimensions (mm)
PCB_W, PCB_L, PCB_T = 70.0, 90.0, 1.6
HOLE_X, HOLE_Y = 31.5, 41.5
HOLE_R = 1.6

WALL = 2.2
CASE_W = 86.0     # X in [-43.0, +43.0], inner cavity [-40.8, +40.8]
CASE_L = 100.0    # Y in [-50.0, +50.0], inner cavity [-47.8, +47.8]
CASE_R = 6.0

# 4x Outer Case Clamping Bosses (completely outside 70x90mm perfboard!)
BOSS_X, BOSS_Y = 38.0, 42.5
BOSS_R = 2.7

BOT_Z_FLOOR = -25.7
BOT_Z_CAVITY = -23.5
SPLIT_Z = 0.0
TOP_Z_CEIL = 9.6
TOP_Z_OUT = 11.8

BTN_POS = [
    ("BTN_UP",     -12.0, -10.0),
    ("BTN_DOWN",   -12.0, -36.0),
    ("BTN_LEFT",   -25.0, -23.0),
    ("BTN_RIGHT",    1.0, -23.0),
    ("BTN_SELECT", -12.0, -23.0),
    ("BTN_BACK",    21.0, -31.0),
]

def colored(shape, label, rgba):
    shape.label = label
    shape.color = Color(*rgba)
    return shape

# ------------------------------------------------------------------------------
# 1. PERFBOARD 70x90x1.6 mm (Green FR-4 with 4x M3 corner holes)
# ------------------------------------------------------------------------------
with BuildPart() as bp_pcb:
    Box(PCB_W, PCB_L, PCB_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations([(sx * HOLE_X, sy * HOLE_Y, 0) for sx in (-1, 1) for sy in (-1, 1)]):
        Cylinder(radius=HOLE_R, height=PCB_T + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
perfboard = colored(bp_pcb.part, "Perfboard_70x90_FR4", (0.12, 0.48, 0.24, 1.0))

# ------------------------------------------------------------------------------
# 2. OLED 1.3" SH1106 I2C (Front Upper Center: 35.4 x 33.5 mm)
# ------------------------------------------------------------------------------
OLED_X, OLED_Y = 0.0, 19.0
with BuildPart() as bp_oled_hdr:
    with Locations((OLED_X, OLED_Y + 14.5, PCB_T)):
        Box(11.0, 2.54, 4.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
oled_hdr = colored(bp_oled_hdr.part, "OLED_4Pin_Header", (0.12, 0.12, 0.14, 1.0))

with BuildPart() as bp_oled_pcb:
    with Locations((OLED_X, OLED_Y, PCB_T + 4.4)):
        Box(35.4, 33.5, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
oled_pcb = colored(bp_oled_pcb.part, "OLED_1.3_SH1106_PCB", (0.08, 0.25, 0.58, 1.0))

with BuildPart() as bp_oled_glass:
    with Locations((OLED_X, OLED_Y + 1.5, PCB_T + 6.0)):
        Box(34.5, 23.0, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
oled_glass = colored(bp_oled_glass.part, "OLED_1.3_Glass", (0.04, 0.05, 0.07, 1.0))

with BuildPart() as bp_oled_active:
    with Locations((OLED_X, OLED_Y + 2.0, PCB_T + 7.6)):
        Box(29.4, 14.7, 0.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
oled_active = colored(bp_oled_active.part, "OLED_Active_Area", (1.0, 0.51, 0.0, 1.0))

# ------------------------------------------------------------------------------
# 3. 2x CC1101 Sub-GHz SMA Modules (15.0 x 28.0 mm + Gold SMA + 433MHz Antenna)
# ------------------------------------------------------------------------------
CC_X_ABS = 27.0
CC_SMA_Z = 4.9
cc_parts = []
for idx, cx in enumerate((-CC_X_ABS, CC_X_ABS), start=1):
    cy = 31.0  # PCB Y in [+17.0, +45.0] -> exact 28.0 mm length flush to top edge!
    with BuildPart() as bp_ch:
        with Locations((cx, cy - 11.5, PCB_T)):
            Box(11.0, 2.5, 2.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cc_parts.append(colored(bp_ch.part, f"CC1101_{idx}_Header", (0.12, 0.12, 0.14, 1.0)))

    with BuildPart() as bp_cp:
        with Locations((cx, cy, PCB_T + 2.6)):
            Box(15.0, 28.0, 1.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cc_parts.append(colored(bp_cp.part, f"CC1101_{idx}_PCB", (0.10, 0.55, 0.28, 1.0)))

    with BuildPart() as bp_cic:
        with Locations((cx, cy - 1.5, PCB_T + 4.0)):
            Box(6.0, 6.0, 1.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((cx, cy + 6.5, PCB_T + 4.0)):
            Box(3.5, 2.8, 1.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cc_parts.append(colored(bp_cic.part, f"CC1101_{idx}_IC", (0.15, 0.16, 0.18, 1.0)))

    # Gold SMA Female Bulkhead passing cleanly through top-case +Y wall (Y = 45.0 .. 54.5)
    with BuildPart() as bp_csma:
        with Locations((cx, 45.0, CC_SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cylinder(radius=3.15, height=9.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cc_parts.append(colored(bp_csma.part, f"CC1101_{idx}_SMA_Connector", (0.86, 0.68, 0.18, 1.0)))

    # Orange ID collar ring (distinguishes 433MHz Sub-GHz antennas from 2.4GHz nRF24)
    with BuildPart() as bp_cring:
        with Locations((cx, 54.5, CC_SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cylinder(radius=4.5, height=4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cc_parts.append(colored(bp_cring.part, f"CC1101_{idx}_Band_Collar", (1.0, 0.51, 0.0, 1.0)))

    # External 433MHz SMA Antenna (Y = 58.5 .. 118.5)
    with BuildPart() as bp_cant:
        with Locations((cx, 58.5, CC_SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cylinder(radius=4.3, height=9.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((cx, 67.5, CC_SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cone(bottom_radius=3.9, top_radius=2.8, height=51.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cc_parts.append(colored(bp_cant.part, f"CC1101_{idx}_433MHz_Antenna", (0.20, 0.22, 0.26, 1.0)))

# ------------------------------------------------------------------------------
# 4. IR TX LED + IR Receiver VS1838B (Front Top Center)
# ------------------------------------------------------------------------------
with BuildPart() as bp_ir_tx:
    with Locations((-5.5, 40.5, PCB_T)):
        Box(4.0, 3.0, 3.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((-5.5, 40.5, PCB_T + 3.5)):
        with Locations(Rot(-90, 0, 0)):
            Cylinder(radius=2.5, height=4.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
ir_tx = colored(bp_ir_tx.part, "IR_TX_LED_5mm", (0.78, 0.88, 0.98, 1.0))

with BuildPart() as bp_ir_rx:
    with Locations((5.5, 41.5, PCB_T)):
        Box(6.8, 5.5, 6.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
ir_rx = colored(bp_ir_rx.part, "IR_RX_VS1838B", (0.18, 0.20, 0.24, 1.0))

# ------------------------------------------------------------------------------
# 5. MicroSD Mini 3.3V SPI Module (Front Right-Mid, 19 x 18 mm)
# ------------------------------------------------------------------------------
SD_X, SD_Y = 25.0, -9.5
with BuildPart() as bp_sd_pcb:
    with Locations((SD_X, SD_Y, PCB_T)):
        Box(19.0, 18.0, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
sd_pcb = colored(bp_sd_pcb.part, "MicroSD_Mini_PCB", (0.10, 0.28, 0.62, 1.0))

with BuildPart() as bp_sd_cage:
    with Locations((SD_X + 2.0, SD_Y, PCB_T + 1.6)):
        Box(15.0, 14.5, 2.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
sd_cage = colored(bp_sd_cage.part, "MicroSD_Metal_Slot", (0.76, 0.78, 0.81, 1.0))

# ------------------------------------------------------------------------------
# 6. 6x Tactile Switches + 3D-Printed Keycaps (Front Lower)
# ------------------------------------------------------------------------------
btn_bodies = []
btn_caps = []
for name, bx, by in BTN_POS:
    with BuildPart() as bp_sw:
        with Locations((bx, by, PCB_T)):
            Box(6.0, 6.0, 4.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
    btn_bodies.append(colored(bp_sw.part, f"{name}_Switch", (0.20, 0.22, 0.25, 1.0)))

    with BuildPart() as bp_cap:
        with Locations((bx, by, PCB_T + 4.3)):
            Cylinder(radius=5.6, height=1.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((bx, by, PCB_T + 6.1)):
            Cylinder(radius=4.3, height=5.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
            fillet(bp_cap.edges().sort_by(Axis.Z)[-1], radius=0.8)
        # Tactile surface detail on top of each keycap (Z = 13.5 mm)
        cap_top_z = PCB_T + 11.9
        if name == "BTN_SELECT":
            with Locations((bx, by, cap_top_z - 0.5)):
                Cylinder(radius=1.6, height=0.7, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        elif name == "BTN_BACK":
            with Locations((bx, by, cap_top_z - 0.5)):
                Box(3.4, 1.1, 0.7, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        else:
            rot_map = {"BTN_UP": 0, "BTN_LEFT": 90, "BTN_DOWN": 180, "BTN_RIGHT": -90}
            with BuildSketch(Plane.XY.offset(cap_top_z - 0.5)) as sk_tri:
                with Locations((bx, by)):
                    with Locations(Rot(0, 0, rot_map[name])):
                        RegularPolygon(radius=2.1, side_count=3, rotation=90)
            extrude(amount=0.7, mode=Mode.SUBTRACT)
    cap_color = (1.0, 0.51, 0.0, 1.0) if name == "BTN_SELECT" else (0.26, 0.30, 0.36, 1.0)
    btn_caps.append(colored(bp_cap.part, f"{name}_Cap", cap_color))

# ------------------------------------------------------------------------------
# 7. ESP32-S3-DevKitC-1 N16R8 Full Size (27.9 x 69.0 mm, Rear Center)
# ------------------------------------------------------------------------------
ESP_X, ESP_Y = 0.0, -10.0  # Y in [-44.5, +24.5], USB-C flush at bottom edge
with BuildPart() as bp_esp_hdr:
    for sx in (-1, 1):
        with Locations((ESP_X + sx * 12.7, ESP_Y, 0.0)):
            Box(2.54, 58.0, 8.5, align=(Align.CENTER, Align.CENTER, Align.MAX))
esp_hdr = colored(bp_esp_hdr.part, "ESP32S3_Female_Headers", (0.12, 0.12, 0.14, 1.0))

with BuildPart() as bp_esp_pcb:
    with Locations((ESP_X, ESP_Y, -8.5)):
        Box(27.9, 69.0, 1.6, align=(Align.CENTER, Align.CENTER, Align.MAX))
esp_pcb = colored(bp_esp_pcb.part, "ESP32S3_DevKitC1_PCB", (0.09, 0.10, 0.12, 1.0))

with BuildPart() as bp_esp_shield:
    with Locations((ESP_X, ESP_Y + 17.0, -10.1)):
        Box(18.0, 25.5, 3.1, align=(Align.CENTER, Align.CENTER, Align.MAX))
esp_shield = colored(bp_esp_shield.part, "ESP32S3_WROOM_Shield", (0.78, 0.80, 0.83, 1.0))

with BuildPart() as bp_esp_usbc:
    for ux in (-5.8, 5.8):
        with Locations((ESP_X + ux, ESP_Y - 31.0, -10.1)):
            Box(9.0, 7.2, 3.2, align=(Align.CENTER, Align.CENTER, Align.MAX))
esp_usbc = colored(bp_esp_usbc.part, "ESP32S3_Dual_USBC", (0.72, 0.74, 0.78, 1.0))

# ------------------------------------------------------------------------------
# 8. 2x nRF24L01+ PA+LNA (15.5 x 41.0 mm + Shield + Gold SMA + External Antenna)
# ------------------------------------------------------------------------------
NRF_X_ABS = 23.5
SMA_Z = -9.3
nrf_parts = []
for idx, nx in enumerate((-NRF_X_ABS, NRF_X_ABS), start=1):
    ny = 24.5  # PCB Y in [+4.0, +45.0] -> exact 41.0 mm length!
    with BuildPart() as bp_nh:
        with Locations((nx, ny - 16.0, 0.0)):
            Box(10.5, 5.1, 8.5, align=(Align.CENTER, Align.CENTER, Align.MAX))
    nrf_parts.append(colored(bp_nh.part, f"nRF24_PALNA_{idx}_Header", (0.12, 0.12, 0.14, 1.0)))

    with BuildPart() as bp_np:
        with Locations((nx, ny, -8.5)):
            Box(15.5, 41.0, 1.6, align=(Align.CENTER, Align.CENTER, Align.MAX))
    nrf_parts.append(colored(bp_np.part, f"nRF24_PALNA_{idx}_PCB", (0.07, 0.08, 0.10, 1.0)))

    # Metal PA+LNA RF Shield Can
    with BuildPart() as bp_ns:
        with Locations((nx, ny + 4.0, -10.1)):
            Box(12.0, 18.0, 2.6, align=(Align.CENTER, Align.CENTER, Align.MAX))
    nrf_parts.append(colored(bp_ns.part, f"nRF24_PALNA_{idx}_RF_Shield", (0.76, 0.79, 0.82, 1.0)))

    # Gold SMA Female Threaded Bulkhead extending through top case wall (Y = 45.0 .. 54.5)
    with BuildPart() as bp_sma:
        with Locations((nx, 45.0, SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cylinder(radius=3.15, height=9.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    nrf_parts.append(colored(bp_sma.part, f"nRF24_PALNA_{idx}_SMA_Connector", (0.86, 0.68, 0.18, 1.0)))

    # External 2.4GHz SMA Rubber-Ducky Antenna (Y = 54.5 .. 108.5)
    with BuildPart() as bp_ext:
        with Locations((nx, 54.5, SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cylinder(radius=4.6, height=11.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((nx, 65.5, SMA_Z)):
            with Locations(Rot(-90, 0, 0)):
                Cone(bottom_radius=4.2, top_radius=3.1, height=43.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    nrf_parts.append(colored(bp_ext.part, f"nRF24_PALNA_{idx}_Ext_Antenna", (0.14, 0.15, 0.18, 1.0)))

# ------------------------------------------------------------------------------
# 9. LiPo Battery 1500mAh (50 x 34 x 6.5 mm on lower floor)
# ------------------------------------------------------------------------------
with BuildPart() as bp_bat:
    with Locations((3.0, -2.0, BOT_Z_CAVITY)):
        Box(50.0, 34.0, 6.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    fillet(bp_bat.edges().filter_by(Axis.Z), radius=1.5)
lipo_bat = colored(bp_bat.part, "LiPo_Battery_1500mAh", (0.78, 0.81, 0.85, 1.0))

with BuildPart() as bp_bat_tape:
    with Locations((3.0, 15.0, BOT_Z_CAVITY + 0.5)):
        Box(44.0, 2.0, 5.5, align=(Align.CENTER, Align.MIN, Align.MIN))
lipo_tape = colored(bp_bat_tape.part, "LiPo_BMS_Kapton", (0.85, 0.62, 0.08, 1.0))

# ------------------------------------------------------------------------------
# 10. TP4056 USB-C LiPo Charger Module (26 x 17 mm, Bottom-Left Floor)
# ------------------------------------------------------------------------------
TP_X, TP_Y = -27.5, -31.0  # X in [-40.5, -14.5], Y in [-39.5, -22.5]
with BuildPart() as bp_tp_pcb:
    with Locations((TP_X, TP_Y, BOT_Z_CAVITY)):
        Box(26.0, 17.0, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
tp_pcb = colored(bp_tp_pcb.part, "TP4056_Charger_PCB", (0.08, 0.28, 0.62, 1.0))

with BuildPart() as bp_tp_usb:
    with Locations((-40.5, TP_Y, BOT_Z_CAVITY + 1.6)):
        Box(7.2, 9.0, 3.2, align=(Align.MIN, Align.CENTER, Align.MIN))
tp_usb = colored(bp_tp_usb.part, "TP4056_USBC_Port", (0.74, 0.76, 0.80, 1.0))

# ------------------------------------------------------------------------------
# 11. Side Power Slide Switch SS12D00G3 (Left Wall, Y = -10.0)
# ------------------------------------------------------------------------------
SW_Y = -10.0
with BuildPart() as bp_pwr:
    with Locations((-40.6, SW_Y, BOT_Z_CAVITY)):
        Box(4.8, 9.0, 5.2, align=(Align.MIN, Align.CENTER, Align.MIN))
    with Locations((-40.6, SW_Y, BOT_Z_CAVITY + 2.6)):
        Box(3.8, 3.2, 2.6, align=(Align.MAX, Align.CENTER, Align.CENTER))
pwr_switch = colored(bp_pwr.part, "Power_Slide_Switch", (0.92, 0.22, 0.16, 1.0))

# ------------------------------------------------------------------------------
# 12. BOTTOM ENCLOSURE SHELL (86 x 100 mm, Z = -25.7 .. 0.0)
# ------------------------------------------------------------------------------
with BuildPart() as bp_bot:
    with BuildSketch(Plane.XY.offset(BOT_Z_FLOOR)):
        RectangleRounded(CASE_W, CASE_L, CASE_R)
    extrude(amount=SPLIT_Z - BOT_Z_FLOOR)
    fillet(bp_bot.edges().sort_by(Axis.Z)[0:4], radius=1.5)

    with BuildSketch(Plane.XY.offset(BOT_Z_CAVITY)):
        RectangleRounded(CASE_W - 2 * WALL, CASE_L - 2 * WALL, CASE_R - WALL)
    extrude(amount=SPLIT_Z - BOT_Z_CAVITY + 0.5, mode=Mode.SUBTRACT)

    # 4x Outer Corner M3 Case Screw Bosses (outside perfboard!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            with Locations((sx * BOSS_X, sy * BOSS_Y, BOT_Z_CAVITY)):
                Cylinder(radius=BOSS_R, height=SPLIT_Z - BOT_Z_CAVITY, align=(Align.CENTER, Align.CENTER, Align.MIN))
                Cylinder(radius=1.55, height=SPLIT_Z - BOT_Z_CAVITY + 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

    # Integrated Perfboard Support Shelves on Left/Right Inner Walls (clear of modules!)
    for sx in (-1, 1):
        for sy_shelf in (-2.0, 26.0):
            with Locations((sx * 36.8, sy_shelf, BOT_Z_CAVITY)):
                Box(7.8, 7.0, SPLIT_Z - BOT_Z_CAVITY, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # Bottom perfboard corner support pillars at (+31.5, -41.5) and (-31.5, -42.5)
        with Locations((sx * 32.0, -43.5, BOT_Z_CAVITY)):
            Box(5.5, 5.5, SPLIT_Z - BOT_Z_CAVITY, align=(Align.CENTER, Align.CENTER, Align.MIN))

    # Dual USB-C cutout on bottom (-Y) wall matched to real ESP32-S3-N16R8.stl (27.0mm port span -> 30.0mm cutout)
    with Locations((0.0, -CASE_L / 2.0, -11.3)):
        Box(30.0, WALL * 3.0, 5.6, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # 2x SMA Bulkhead Bores (7.2 mm dia) on top (+Y) wall for nRF24 PA+LNA!
    for sx in (-1, 1):
        with Locations((sx * NRF_X_ABS, CASE_L / 2.0, SMA_Z)):
            with Locations(Rot(90, 0, 0)):
                Cylinder(radius=3.6, height=WALL * 3.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # Left-side (-X) TP4056 USB-C Charger Cutout
    with Locations((-CASE_W / 2.0, TP_Y, BOT_Z_CAVITY + 3.2)):
        Box(WALL * 3.0, 10.6, 4.8, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # Left-side (-X) Power Slide Switch Slot
    with Locations((-CASE_W / 2.0, SW_Y, BOT_Z_CAVITY + 2.6)):
        Box(WALL * 3.0, 8.0, 3.8, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # --- TACTICAL STYLING & ENGRAVINGS ON BOTTOM CASE ---
    # Side finger grip grooves on left & right walls (-X / +X)
    for sx in (-1, 1):
        for gy in (-38.0, -33.0, -28.0, -23.0, -18.0, 10.0, 15.0, 20.0, 25.0):
            if sx == -1 and gy < -6.0:
                continue  # keep left charger & switch area clean
            with Locations((sx * (CASE_W / 2.0), gy, -12.5)):
                Box(1.2, 2.2, 16.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # Rear recessed tactical frame & cooling ribs (on outer bottom face Z = BOT_Z_FLOOR, mirrored X so readable from back!)
    rear_plane = Plane.XY.offset(BOT_Z_FLOOR).rotated((0, 180, 0))
    # Outer decorative tactical frame border groove (0.5 mm deep)
    with BuildSketch(rear_plane):
        RectangleRounded(66.0, 78.0, 4.5)
        RectangleRounded(63.2, 75.2, 3.2, mode=Mode.SUBTRACT)
    extrude(amount=-0.5, mode=Mode.SUBTRACT)

    # 5x Tactical horizontal cooling louver grooves (upper rear)
    for ry in (22.0, 26.0, 30.0):
        with BuildSketch(rear_plane):
            with Locations((0.0, ry)):
                RectangleRounded(46.0, 1.8, 0.8)
        extrude(amount=-0.6, mode=Mode.SUBTRACT)

    # Bold rear branding text: G-ZERO / ESP32-S3 RF / BY GUNTURA (0.6 mm crisp deboss)
    with BuildSketch(rear_plane):
        with Locations((0.0, 6.0)):
            Text("G-ZERO", font_size=11.5, font_style=FontStyle.BOLD)
        with Locations((0.0, -5.5)):
            Text("ESP32-S3  RF", font_size=4.6, font_style=FontStyle.BOLD)
        with Locations((0.0, -16.5)):
            Text("BY GUNTURA", font_size=5.0, font_style=FontStyle.BOLD)
        # Port & antenna markings on rear face (note: rear_plane flips X -> left side is +X in rear_plane!)
        with Locations((0.0, -43.0)):
            Text("USB-C", font_size=3.6, font_style=FontStyle.BOLD)
        with Locations((31.5, -31.0)):
            Text("CHG", font_size=3.4, font_style=FontStyle.BOLD)
        with Locations((31.5, -10.0)):
            Text("PWR", font_size=3.4, font_style=FontStyle.BOLD)
        with Locations((-23.5, 43.0)):
            Text("2.4G", font_size=3.4, font_style=FontStyle.BOLD)
        with Locations((23.5, 43.0)):
            Text("2.4G", font_size=3.4, font_style=FontStyle.BOLD)
    extrude(amount=-0.6, mode=Mode.SUBTRACT)

bottom_case = colored(bp_bot.part, "GZERO_Bottom_Case", (0.15, 0.17, 0.21, 1.0))

# ------------------------------------------------------------------------------
# 13. TOP ENCLOSURE SHELL (86 x 100 mm, Z = 0.0 .. +11.8)
# ------------------------------------------------------------------------------
with BuildPart() as bp_top:
    with BuildSketch(Plane.XY.offset(SPLIT_Z)):
        RectangleRounded(CASE_W, CASE_L, CASE_R)
    extrude(amount=TOP_Z_OUT - SPLIT_Z)

    with BuildSketch(Plane.XY.offset(SPLIT_Z)):
        RectangleRounded(CASE_W - 2 * WALL, CASE_L - 2 * WALL, CASE_R - WALL)
    extrude(amount=TOP_Z_CEIL - SPLIT_Z, mode=Mode.SUBTRACT)

    # 4x Outer Corner M3 Screw Bosses (mating flush with bottom case at Z=0.0!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            with Locations((sx * BOSS_X, sy * BOSS_Y, SPLIT_Z)):
                Cylinder(radius=BOSS_R, height=TOP_Z_CEIL - SPLIT_Z, align=(Align.CENTER, Align.CENTER, Align.MIN))
                Cylinder(radius=1.65, height=TOP_Z_OUT - SPLIT_Z + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

    # Top Perfboard Hold-Down Tabs clamping perfboard corners at Z = 1.6 .. 9.6 (clear of MicroSD!)
    for sx in (-1, 1):
        with Locations((sx * 32.0, -43.5, PCB_T)):
            Box(5.5, 5.5, TOP_Z_CEIL - PCB_T, align=(Align.CENTER, Align.CENTER, Align.MIN))

    # Precision OLED Active Screen Window
    with Locations((OLED_X, OLED_Y + 2.0, TOP_Z_CEIL - 0.5)):
        Box(31.2, 17.0, WALL + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

    # 6x Button Bore Cutouts
    for _, bx, by in BTN_POS:
        with Locations((bx, by, TOP_Z_CEIL - 0.5)):
            Cylinder(radius=5.0, height=WALL + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

    # Top IR TX/RX Window Cutout (+Y wall, centered between both SMA antenna pairs)
    with Locations((0.0, CASE_L / 2.0, 5.2)):
        Box(20.0, WALL * 3.0, 6.8, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # 2x SMA Bulkhead Bores (7.2 mm dia) on top (+Y) wall for CC1101 433MHz antennas!
    for sx in (-1, 1):
        with Locations((sx * CC_X_ABS, CASE_L / 2.0, CC_SMA_Z)):
            with Locations(Rot(90, 0, 0)):
                Cylinder(radius=3.6, height=WALL * 3.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    # Right Side MicroSD Slot Cutout (+X wall)
    with Locations((CASE_W / 2.0, SD_Y, 4.0)):
        Box(WALL * 3.0, 16.0, 4.5, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    chamfer(bp_top.edges().sort_by(Axis.Z)[-4:], length=1.2)

    # --- TACTICAL STYLING & ENGRAVINGS ON TOP CASE (FRONT FACE Z = TOP_Z_OUT) ---
    front_plane = Plane.XY.offset(TOP_Z_OUT)

    # Recessed visor bezel ring around OLED window (0.5 mm deep)
    with BuildSketch(front_plane):
        with Locations((OLED_X, OLED_Y + 2.0)):
            RectangleRounded(38.0, 23.0, 3.0)
            RectangleRounded(35.8, 20.8, 2.0, mode=Mode.SUBTRACT)
    extrude(amount=-0.5, mode=Mode.SUBTRACT)

    # Recessed circular thumb guide ring around 5-way D-Pad (centered at -12, -23)
    with BuildSketch(front_plane):
        with Locations((-12.0, -23.0)):
            Circle(radius=21.2)
            Circle(radius=19.8, mode=Mode.SUBTRACT)
    extrude(amount=-0.5, mode=Mode.SUBTRACT)

    # Subtle ring around dedicated BACK button (+21, -31)
    with BuildSketch(front_plane):
        with Locations((21.0, -31.0)):
            Circle(radius=8.4)
            Circle(radius=7.2, mode=Mode.SUBTRACT)
    extrude(amount=-0.5, mode=Mode.SUBTRACT)

    # Decorative front accent lines flanking OLED bezel
    for sx in (-1, 1):
        for ay in (15.0, 21.0, 27.0):
            with BuildSketch(front_plane):
                with Locations((sx * 29.0, ay)):
                    RectangleRounded(9.5, 1.6, 0.7)
            extrude(amount=-0.5, mode=Mode.SUBTRACT)

    # Crisp debossed front branding & functional port/antenna labels (0.55 mm deep)
    with BuildSketch(front_plane):
        with Locations((0.0, 38.5)):
            Text("G-ZERO", font_size=6.2, font_style=FontStyle.BOLD)
        with Locations((0.0, 5.2)):
            Text("by Guntura", font_size=3.8, font_style=FontStyle.BOLD)
        with Locations((0.0, 45.2)):
            Text("IR", font_size=3.2, font_style=FontStyle.BOLD)
        with Locations((-27.0, 44.5)):
            Text("433", font_size=3.2, font_style=FontStyle.BOLD)
        with Locations((27.0, 44.5)):
            Text("433", font_size=3.2, font_style=FontStyle.BOLD)
        with Locations((34.5, -9.5)):
            Text("SD", font_size=3.2, font_style=FontStyle.BOLD)
        with Locations((21.0, -42.5)):
            Text("BACK", font_size=3.2, font_style=FontStyle.BOLD)
    extrude(amount=-0.55, mode=Mode.SUBTRACT)

    # Matching side grip grooves along Top Case left/right edges
    for sx in (-1, 1):
        for gy in (10.0, 15.0, 20.0, 25.0):
            with Locations((sx * (CASE_W / 2.0), gy, 5.8)):
                Box(1.2, 2.2, 6.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

top_case = colored(bp_top.part, "GZERO_Top_Case", (0.19, 0.22, 0.27, 1.0))

# Export individual 3D-printable STL files
export_stl(bottom_case, os.path.join(OUT_DIR, "gzero_bottom_case.stl"))
export_stl(top_case, os.path.join(OUT_DIR, "gzero_top_case.stl"))
export_stl(Compound(children=btn_caps), os.path.join(OUT_DIR, "gzero_button_caps.stl"))

# Export Exploded Visual Assembly Guide STEP
exploded_children = [
    bottom_case.moved(Location((0, 0, -28))),
    lipo_bat.moved(Location((0, 0, -26))),
    lipo_tape.moved(Location((0, 0, -26))),
    tp_pcb.moved(Location((0, 0, -26))),
    tp_usb.moved(Location((0, 0, -26))),
    pwr_switch.moved(Location((0, 0, -26))),
    esp_hdr, esp_pcb, esp_shield, esp_usbc,
    *nrf_parts,
    perfboard,
    oled_hdr, oled_pcb, oled_glass, oled_active,
    *cc_parts,
    ir_tx, ir_rx,
    sd_pcb, sd_cage,
    *btn_bodies,
    *[c.moved(Location((0, 0, 14))) for c in btn_caps],
    top_case.moved(Location((0, 0, 28))),
]
exploded_asm = Compound(label="GZERO_PALNA_Exploded_Guide", children=exploded_children)
export_step(exploded_asm, os.path.join(OUT_DIR, "gzero_exploded_guide.step"))

# Assembled closed model for interference audit
all_children = [
    bottom_case,
    lipo_bat, lipo_tape,
    tp_pcb, tp_usb, pwr_switch,
    esp_hdr, esp_pcb, esp_shield, esp_usbc,
    *nrf_parts,
    perfboard,
    oled_hdr, oled_pcb, oled_glass, oled_active,
    *cc_parts,
    ir_tx, ir_rx,
    sd_pcb, sd_cage,
    *btn_bodies,
    *btn_caps,
    top_case,
]
result = Compound(label="GZERO_PALNA_Full_Assembly", children=all_children)
