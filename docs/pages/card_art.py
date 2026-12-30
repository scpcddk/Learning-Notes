"""Inline SVG illustrations for the computing labs and engineering case cards."""

from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote

try:
    from PIL import Image
except ImportError:  # pragma: no cover - fallback when Pillow is absent
    Image = None

LAB_COVERS = Path(__file__).resolve().parent / "shared" / "lab-covers"


@lru_cache(maxsize=None)
def _lab_cover_dimensions(path):
    if Image is None:
        return 1344, 756
    with Image.open(path) as image:
        return image.size


def box(x, y, width, height, style="plate", radius=12):
    return (f'<rect class="art-{style}" x="{x}" y="{y}" width="{width}" '
            f'height="{height}" rx="{radius}"/>')


def trace(d, style="trace"):
    return f'<path class="art-{style}" d="{d}"/>'


def signal(d, style="signal"):
    return trace(d, style) + f'<path class="art-pulse art-pulse-{style}" d="{d}" pathLength="100"/>'


def dot(x, y, radius=3, style="pin"):
    return f'<circle class="art-{style}" cx="{x}" cy="{y}" r="{radius}"/>'


def label(x, y, text, style="label"):
    return f'<text class="art-{style}" x="{x}" y="{y}">{escape(str(text))}</text>'


def _lab_motherboard_backdrop(key):
    gold = f"cover-{key}-gold"
    well = f"cover-{key}-well"
    fingers_top = "".join(
        f'<rect x="{188 + i * 11}" y="0" width="5" height="5" rx="1" fill="url(#{gold})" opacity=".72"/>'
        for i in range(24)
    )
    fingers_bot = "".join(
        f'<rect x="{188 + i * 11}" y="395" width="5" height="5" rx="1" fill="url(#{gold})" opacity=".72"/>'
        for i in range(24)
    )
    ticks_l = "".join(
        f'<line x1="4" y1="{96 + i * 12}" x2="{10 if i % 4 == 0 else 7}" y2="{96 + i * 12}" '
        f'class="art-pcb-tick{" art-pcb-tick-major" if i % 4 == 0 else ""}"/>'
        for i in range(18)
    )
    ticks_r = "".join(
        f'<line x1="636" y1="{96 + i * 12}" x2="{630 if i % 4 == 0 else 633}" y2="{96 + i * 12}" '
        f'class="art-pcb-tick{" art-pcb-tick-major" if i % 4 == 0 else ""}"/>'
        for i in range(18)
    )
    fiducials = "".join(
        f'<g class="art-pcb-fiducial">'
        f'<circle cx="{cx}" cy="{cy}" r="5.2" class="art-pcb-fid-outer"/>'
        f'<circle cx="{cx}" cy="{cy}" r="2.4" class="art-pcb-fid-inner"/>'
        f'<circle cx="{cx}" cy="{cy}" r="1" class="art-pcb-fid-dot"/>'
        f'<path d="M{cx - 8} {cy}h2m12 0h2M{cx} {cy - 8}v2m0 12v2" class="art-pcb-fid-cross"/>'
        f'</g>'
        for cx, cy in ((15, 16), (625, 16), (15, 384), (625, 384))
    )
    defs = (
        f'<linearGradient id="{gold}" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#f2da9a"/><stop offset="100%" stop-color="#a88442"/></linearGradient>'
        f'<radialGradient id="{well}" cx="50%" cy="50%" r="58%">'
        '<stop offset="0%" stop-color="#0a1c16" stop-opacity=".56"/>'
        '<stop offset="76%" stop-color="#0a1c16" stop-opacity=".24"/>'
        '<stop offset="100%" stop-color="#0a1c16" stop-opacity="0"/></radialGradient>'
    )
    backdrop = (
        '<g class="art-backdrop">'
        # Compact perimeter 45-degree multi-lane differential PCB buses
        '<path class="art-pcb-trace" d="M0 32h24l16 16h20 M0 42h19l16 16h16 M34 0v14l14 14h34"/>'
        '<path class="art-pcb-trace" d="M640 32h-24l-16 16h-20 M640 42h-19l-16 16h-16 M606 0v14l-14 14h-34"/>'
        '<path class="art-pcb-trace" d="M0 368h26l14-14h28 M0 358h21l14-14h20"/>'
        '<path class="art-pcb-trace" d="M640 368h-26l-14-14h-28 M640 358h-21l-14-14h-20"/>'
        # Hover-activated differential bus pulses
        '<path class="art-bg-pulse" d="M0 32h24l16 16h20" pathLength="100"/>'
        '<path class="art-bg-pulse art-bg-pulse-gold" d="M640 42h-19l-16 16h-16" pathLength="100"/>'
        '<path class="art-bg-pulse art-bg-pulse-gold" d="M0 358h21l14-14h20" pathLength="100"/>'
        '<path class="art-bg-pulse" d="M640 368h-26l-14-14h-28" pathLength="100"/>'
        # Terminal plated vias tucked near corners
        '<g class="art-pcb-via">'
        '<circle cx="60" cy="48" r="2.2"/><circle cx="51" cy="58" r="2.2"/><circle cx="82" cy="28" r="2.2"/>'
        '<circle cx="580" cy="48" r="2.2"/><circle cx="589" cy="58" r="2.2"/><circle cx="558" cy="28" r="2.2"/>'
        '<circle cx="68" cy="354" r="2.2"/><circle cx="55" cy="344" r="2.2"/>'
        '<circle cx="572" cy="354" r="2.2"/><circle cx="585" cy="344" r="2.2"/>'
        '</g>'
        # Slim edge SMD footprints
        '<g class="art-pcb-smd">'
        '<rect x="7" y="142" width="7" height="18" rx="1.2"/><rect x="7" y="170" width="7" height="18" rx="1.2"/><rect x="7" y="198" width="7" height="18" rx="1.2"/>'
        '<rect x="626" y="142" width="7" height="18" rx="1.2"/><rect x="626" y="170" width="7" height="18" rx="1.2"/><rect x="626" y="198" width="7" height="18" rx="1.2"/>'
        '</g>'
        f'{fingers_top}{fingers_bot}'
        '<rect class="art-pcb-frame" x="4" y="6" width="632" height="388" rx="8"/>'
        f'<rect class="art-pcb-well" x="16" y="16" width="608" height="368" rx="6" fill="url(#{well})"/>'
        f'{ticks_l}{ticks_r}'
        # Bottom micro logic analyzer CLK rail
        '<path class="art-pcb-clk" d="M138 390h16v-5h14v5h14v-5h14v5h22v-5h14v5h14v-5h14v5h28v-5h14v5h14v-5h14v5h14v-5h14v5h26v-5h14v5h14v-5h14v5h22"/>'
        '<text class="art-pcb-clk-label" x="114" y="391">CLK</text>'
        f'{fiducials}'
        '</g>'
    )
    return defs, backdrop


def cover(key, content, height=400, variant="lab"):
    glass = f"cover-{key}-glass"
    extra_defs, backdrop = _lab_motherboard_backdrop(key) if variant == "lab" else ("", "")
    return (f'<svg class="card-illustration art-{variant}-cover" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {height}"'
            f' aria-hidden="true" focusable="false" style="--art-glass:url(#{glass})">'
            f'<defs><linearGradient id="{glass}" x2=".9" y2="1">'
            f'<stop class="art-glass-light"/><stop class="art-glass-shade" offset="1"/></linearGradient>{extra_defs}</defs>'
            f'{backdrop}<g class="art-schematic">{content}</g></svg>')


def pipeline():
    art = [trace("M53 189H585", "trunk"), trace("M59 244H580", "bus")]
    names = (("IF", "IMEM", "IF/ID"), ("ID", "REG", "ID/EX"), ("EX", "ALU", "EX/MEM"),
             ("MEM", "DMEM", "MEM/WB"), ("WB", "MUX", ""))
    art.extend((signal("M53 189H65", "data"), dot(53, 189, 4, "active-pin"),
                signal("M571 189H585", "data"), dot(585, 189, 4, "active-pin")))
    for index, (stage, device, register) in enumerate(names):
        x = 66 + 107 * index
        art.extend((label(x + 39, 91, stage), box(x, 111, 78, 113, "plate", 9),
                    trace(f"M{x+10} 120h21m26 95h11", "inlay"), dot(x, 189), dot(x + 78, 189)))
        if device == "ALU":
            art.append(trace(f"M{x+15} 137L{x+65} 150V196L{x+15} 210V185L{x+27} 174L{x+15} 163z", "match"))
        else:
            art.append(box(x + 13, 137, 52, 69, "chip", 5))
            art.extend(trace(f"M{x+20} {y}H{x+58} M{x+9} {y}h4 M{x+65} {y}h4", "engrave") for y in (148, 159, 194))
        art.append(label(x + 39, 180, device, "small"))
        if register:
            rail = x + 84
            art.extend((signal(f"M{x+78} 189h29", "data"), label(rail + 7, 105, register, "micro"),
                        box(rail, 118, 15, 138, "rail", 3), dot(rail + 7, 189, 4, "active-pin")))
            art.extend(trace(f"M{rail+3} {y}H{rail+12}", "engrave") for y in (130, 151, 170, 210, 230))
    art.extend((signal("M479 189V282l-20 20H305l-23-23v-60"),
                trace("M274 229L282 216L290 229", "signal"), dot(479, 189, 4, "gold"),
                box(313, 321, 135, 28, "legend", 5), label(381, 340, "FORWARD", "small")))
    return "".join(art)


def cache():
    art = [box(65, 92, 116, 187), label(123, 116, "ADDRESS")]
    for index, field in enumerate(("TAG", "INDEX", "OFFSET")):
        y = 129 + index * 44
        art.extend((box(80, y, 86, 34, "chip", 5), label(123, y + 22, field, "small")))
    art.extend((signal("M181 188H201V95H218", "data"), trace("M181 145H197V287H415V258", "bus"),
                box(218, 73, 179, 201), label(307, 102, "CACHE SET"),
                label(244, 127, "WAY", "small"), label(291, 127, "V", "small"), label(351, 127, "TAG", "small")))
    for way in range(4):
        y = 137 + way * 31
        art.extend((box(231, y, 154, 25, "chip", 4), label(249, y + 17, f"W{way}", "small"),
                    dot(289, y + 12, 3, "gold" if way == 1 else "pin"),
                    trace(f"M310 {y+12}h52", "engrave"),
                    signal(f"M385 {y+12}H426", "data") if way == 1 else trace(f"M385 {y+12}H426"),
                    dot(443, y + 12, 17, "match" if way == 1 else "comparator"),
                    label(443, y + 17, "=", "small"), trace(f"M460 {y+12}H495")))
    art.extend((trace("M495 149V242M495 180H506V157H517"), box(517, 141, 61, 32, "plate", 5),
                label(548, 162, "OUT", "small"), signal("M460 180H506V157H517", "data"),
                box(426, 294, 151, 37), label(501, 318, "MAIN MEMORY", "small"),
                trace("M515 294V267H488V180", "bus"), signal("M426 312H372V274")))
    return "".join(art)


def cmos():
    # NAND2: the p-channel devices are parallel, and the n-channel devices are in series.
    art = [
        label(320, 52, "CMOS NAND2 / LOGIC & COMPLEMENT"),
        trace("M58 66H582", "engrave"),
        # Left Panel: Input Drivers + Truth Table
        box(52, 86, 114, 104, "plate", 8),
        label(109, 107, "INPUTS", "small"),
        box(66, 118, 86, 26, "region", 4), label(109, 135, "A = 1", "small"),
        box(66, 152, 86, 26, "match", 4), label(109, 169, "B = 1", "small"),
        box(52, 206, 114, 106, "plate", 8),
        label(109, 226, "NAND2 TABLE", "micro"),
        trace("M64 236H154", "engrave"),
        label(109, 252, "0 0 → 1", "micro"),
        label(109, 268, "0 1 → 1", "micro"),
        label(109, 284, "1 0 → 1", "micro"),
        box(66, 290, 86, 16, "match", 3), label(109, 302, "1 1 → 0", "micro"),
        # Center: Authentic CMOS NAND2 Pull-Up / Pull-Down Network
        trace("M214 84H422M252 84V114M384 84V114M252 154V192H384V154"),
        trace("M318 192H448M318 192V212M318 248V264M318 300V316"),
        trace("M298 316H338M305 322H331M312 328H324"),
        label(318, 78, "VDD", "micro"),
        dot(318, 192, 5, "gold"),
        label(200, 106, "PUN", "micro"), label(200, 244, "PDN", "micro"),
    ]
    for x, top, gate, p_channel in ((252, 114, "A", True), (384, 114, "B", True),
                                    (318, 210, "A", False), (318, 262, "B", False)):
        y = top + 5
        art.append(box(x - 54, y - 5, 76, 36, "plate", 6))
        art.append(trace(f"M{x} {y-4}v10h-12v14h12v14 M{x-12} {y+6}v14 M{x-21} {y+3}v20", "transistor"))
        if p_channel:
            art.append(dot(x - 26, y + 13, 3.8, "comparator"))
        art.append(trace(f"M{x-49} {y+13}H{x-30 if p_channel else x-21}", "transistor"))
        art.append(label(x - 40, y + 7, gate, "micro"))
    art.extend((
        signal("M166 131h32", "data"),
        signal("M214 84H384V114", "signal"),
        signal("M384 154V192H468", "data"),
        dot(468, 192, 4.5, "active-pin"),
        # Right Panel: Output Waveform + 4-bit 2's Complement Register
        box(468, 86, 120, 106, "region", 8),
        label(528, 108, "OUTPUT · Y", "small"),
        box(482, 120, 92, 34, "chip", 5),
        signal("M490 144h18v-16h24v16h34", "data"),
        label(528, 176, "CHARGE / DISCHARGE", "micro"),
        box(468, 206, 120, 106, "plate", 8),
        label(528, 226, "2'S COMPLEMENT", "micro"),
    ))
    for i, b in enumerate(("1", "0", "1", "1")):
        art.extend((box(478 + i * 26, 238, 22, 30, "match" if i == 0 else "chip", 4),
                    label(489 + i * 26, 258, b, "small")))
    art.extend((
        box(482, 278, 92, 22, "plate-alert", 4), label(528, 293, "OF = 0 · CARRY", "micro"),
        trace("M58 336H582", "engrave"),
        box(100, 346, 440, 26, "legend", 6),
        dot(118, 359, 4, "legend-ok"),
        label(330, 364, "CMOS 上拉下拉 · 寄存器 · 补码溢出", "caption"),
    ))
    return "".join(art)


def karnaugh():
    art = [box(151, 51, 339, 298), label(174, 79, "AB/CD", "small")]
    gray = (0, 1, 3, 2)
    for idx, code in enumerate(gray):
        art.extend((label(231 + idx * 62, 80, f"{code:02b}", "small"),
                    label(172, 117 + idx * 56, f"{code:02b}", "small")))
    for row, a in enumerate(gray):
        for col, b in enumerate(gray):
            x, y = 201 + 62 * col, 92 + 56 * row
            corner = row in (0, 3) and col in (0, 3)
            center = row in (1, 2) and col in (1, 2)
            art.extend((box(x, y, 60, 54, "region" if corner or center else "chip", 4),
                        label(x + 30, y + 19, f"m{a * 4 + b}", "small"),
                        label(x + 30, y + 40, int(corner or center))))
            if corner:
                art.append(box(x + 3, y + 3, 54, 48, "corner-loop", 10))
    art.extend((box(205 + 62, 96 + 56, 112, 100, "inner-loop", 16),
                signal("M193 131H118V309H193"), signal("M457 131H522V309H457"),
                dot(118, 198, 4, "gold"), dot(522, 198, 4, "gold")))
    return "".join(art)


def clock_fsm():
    art = [box(74, 61, 493, 162)]
    for x in (151, 205, 259, 313, 367, 421, 475, 529):
        art.append(trace(f"M{x} 75V211", "bus"))
    for y, name in ((101, "CLK"), (149, "D"), (195, "Q")):
        art.append(label(102, y, name, "small"))
    art.append(box(302, 74, 22, 137, "sample-band", 3))
    art.extend((
        signal("M128 108H151V87H178V108H205V87H232V108H259V87H286V108H313V87H340V108H367V87H394V108H421V87H448V108H475V87H502V108H539", "data"),
        trace("M128 158H177V138H277V158H344V138H418V158H539"),
        trace("M128 204H205V184H313V204H367V184H421V204H539"),
        trace("M313 73V211", "signal"), dot(313, 204, 4, "gold"),
        dot(230, 285, 32, "comparator"), dot(412, 285, 32, "match"),
        label(230, 291, "S0"), label(412, 291, "S1"),
        signal("M259 272Q321 221 383 272"), trace("M372 269L383 272L379 260", "signal"),
        trace("M382 300Q321 343 260 300"), trace("M271 301L260 300L263 311"),
        label(321, 236, "X=1", "small"), label(321, 338, "X=0", "small")))
    return "".join(art)


def prefix_tree():
    xs = [96 + 64 * i for i in range(8)]
    art = []
    for index, x in enumerate(xs):
        art.extend((box(x - 21, 77, 42, 35, "chip", 5), label(x, 99, f"G{7-index}", "small")))
    for level in range(1, 4):
        reach, y = 2 ** (level - 1), 104 + 55 * level
        for i, x in enumerate(xs):
            prev = 112 if level == 1 else y - 55
            art.append(trace(f"M{x} {prev}V{y}", "bus" if i >= 8 - reach else "trace"))
            if i + reach < 8:
                d = f"M{xs[i+reach]} {prev}L{x} {y}"
                art.append(signal(d, "data") if level == 3 else trace(d))
            art.append(dot(x, y, 7 if i + reach < 8 else 3.5, "match" if i + reach < 8 else "comparator"))
    art.append(signal("M564 326H96"))
    art.append(label(558, 351, "C₀", "small"))
    for i, x in enumerate(xs):
        art.extend((trace(f"M{x} 269V326", "bus"), dot(x, 305, 6, "comparator"),
                    label(x - 15, 298, f"C{8-i}", "small")))
    return "".join(art)


def mips():
    art = [
        label(320, 52, "MIPS 32-BIT / ENCODING & BRANCH"),
        trace("M58 66H582", "engrave"),
    ]
    for y, name, fields in (
        (82, "R", (("op", 6), ("rs", 5), ("rt", 5), ("rd", 5), ("shamt", 5), ("funct", 6))),
        (146, "I", (("op", 6), ("rs", 5), ("rt", 5), ("immediate", 16))),
    ):
        x, high = 82, 31
        art.append(label(62, y + 26, name, "small"))
        for field, bits in fields:
            w = bits * 15
            art.extend((
                box(x, y, w - 3, 48, "match" if field == "immediate" else "region" if field in {"op", "funct"} else "chip", 6),
                label(x + w / 2, y + 23, field, "small"),
                label(x + w / 2, y + 40, f"{high}:{high - bits + 1}", "micro"),
            ))
            x, high = x + w, high - bits
    art.extend((
        # Wiring from fields down to Register File & Branch Adder
        signal("M210 194v26h-62v10", "data"),
        signal("M442 194v26h-104v10", "signal"),
        dot(210, 194, 3.5, "active-pin"), dot(442, 194, 3.5, "gold"),
        # Bottom-Left: Register File Bank
        box(58, 230, 162, 86, "plate", 8),
        label(139, 250, "REG FILE ($0..$31)", "micro"),
        box(70, 260, 42, 42, "region", 4), label(91, 285, "$rs", "small"),
        box(118, 260, 42, 42, "region", 4), label(139, 285, "$rt", "small"),
        box(166, 260, 42, 42, "match", 4), label(187, 285, "$rd", "small"),
        # Bottom-Center: Branch Target Address Adder
        box(242, 230, 168, 86, "region", 8),
        label(326, 250, "BRANCH TARGET", "micro"),
        box(256, 260, 62, 24, "chip", 4), label(287, 276, "PC + 4", "micro"),
        label(328, 276, "+", "small"),
        box(340, 260, 56, 24, "match", 4), label(368, 276, "imm<<2", "micro"),
        label(326, 304, "TARGET → 0x0040001C", "micro"),
        # Bottom-Right: Big/Little Endian Byte Strip
        box(432, 230, 150, 86, "plate", 8),
        label(507, 250, "MEMORY BYTES", "micro"),
    ))
    for i, hx in enumerate(("78", "56", "34", "12")):
        art.extend((box(444 + i * 32, 260, 28, 28, "chip", 4), label(458 + i * 32, 278, hx, "micro")))
    art.extend((
        label(507, 304, "LITTLE ENDIAN · +0..+3", "micro"),
        trace("M58 334H582", "engrave"),
        box(100, 344, 440, 26, "legend", 6),
        dot(118, 357, 4, "legend-ok"),
        label(330, 362, "R/I 编码 · 寄存器堆 · 分支寻址 · 大小端", "caption"),
    ))
    return "".join(art)


def stream_recovery():
    art = [
        label(320, 62, "SSE / TRANSACTION RECOVERY"),
        trace("M60 76H580", "engrave"),
        box(60, 106, 114, 118, "plate", 9),
        box(218, 106, 174, 118, "plate", 9),
        box(476, 106, 105, 118, "plate", 9),
        label(117, 129, "SSE WIRE"),
        trace("M77 148h13l9-11 12 23 10-14h34", "data"),
        trace("M77 171h75m-75 11h58", "engrave"),
        box(75, 192, 84, 20, "chip", 4), label(117, 206, "data: delta", "micro"),
        label(305, 129, "CLIENT BUFFER"),
        label(528, 129, "HISTORY"),
        signal("M174 155H192l13 11h13", "data"),
        dot(174, 155), dot(218, 166),
        trace("M229 185H380", "engrave"),
        label(305, 209, "DONE  ·  STOP  ·  TEXT", "small"),
        signal("M392 161H432L449 143H476", "data"),
        signal("M432 161V257l20 19H476", "fault"),
        dot(432, 161, 5, "gold"),
        label(435, 125, "PASS", "micro"),
        label(434, 305, "ROLLBACK", "fault-note"),
        box(476, 248, 105, 56, "plate-alert", 7),
        trace("M508 260h25m-22 4 2 13h15l2-13m-18 0h17m-14-4 2-3h7l2 3", "fault"),
        label(528, 293, "DISCARD", "small"),
        signal("M117 224V275H181", "fault"),
        box(181, 254, 149, 70, "plate-alert", 8),
        label(255, 275, "429 · RETRY-AFTER", "small"),
        trace("M200 293H311", "engrave"), trace("M200 293H267", "signal"), dot(267, 293, 3.5, "gold"),
        label(255, 312, "BACKOFF", "micro"),
        signal("M181 306H94Q73 306 73 286V226", "signal"),
        trace("M68 234l5-8 5 8", "signal"),
        trace("M62 346H578", "engrave"),
        label(321, 364, "接收分片 · 提交门禁 · 事务回滚", "node"),
    ]
    for index in range(4):
        x = 229 + 39 * index
        art.extend((box(x, 143, 35, 30, "match" if index < 2 else "chip", 4),
                    label(x + 17.5, 162, f"{index + 1:02}", "small")))
        y = 142 + 14 * index
        art.append(box(490, y, 76, 9, "region" if index < 2 else "chip", 2))
    art.append(label(528, 217, "2 SAVED", "micro"))
    return "".join(art)


def mysql_concurrency():
    return "".join((
        label(320, 62, "INNODB / MVCC & LOCKS"),
        trace("M60 76H580", "engrave"),
        box(63, 91, 213, 94, "plate", 9),
        label(170, 116, "CLUSTERED ROW"),
        box(79, 128, 95, 32, "region", 5), label(126, 149, "balance 90", "small"),
        box(181, 128, 79, 32, "chip", 5), label(220, 149, "trx 102", "small"),
        label(170, 175, "RR · VERSION BLOCKED", "fault-note"),
        box(63, 226, 213, 72, "match", 8),
        label(170, 250, "UNDO U1 · HIT"),
        label(170, 277, "balance 80 / trx 101", "small"),
        box(63, 325, 213, 36, "chip", 6),
        label(170, 348, "UNDO U2 · 50 / trx 100", "small"),
        signal("M170 185V226", "signal"),
        trace("M165 218l5 8 5-8", "signal"),
        label(213, 208, "roll_ptr", "micro"),
        trace("M170 298V325", "bus"),
        box(351, 91, 227, 131, "plate", 9),
        label(465, 116, "READ VIEW · RR"),
        box(370, 135, 106, 18, "region", 3), box(476, 135, 84, 18, "plate-alert", 3),
        trace("M373 162H558m-184-3v6m58-6v6m64-6v6m61-6v6", "trace"),
        label(374, 183, "100", "small"), label(432, 183, "101", "small"),
        label(496, 183, "102", "fault-note"), label(557, 183, "103", "small"),
        dot(496, 144, 4, "fault-pin"),
        label(465, 205, "RC 重新取样 → 90", "node"),
        signal("M351 143H276", "data"),
        dot(307, 143, 9, "fault-pin"),
        trace("M304 140l6 6m0-6-6 6", "fault"),
        box(351, 241, 227, 120, "plate", 9),
        label(465, 265, "WAIT-FOR GRAPH"),
        box(372, 282, 47, 43, "region", 6), label(395, 309, "A"),
        box(509, 282, 48, 43, "region", 6), label(533, 309, "B"),
        signal("M419 293H509m-8-5 8 5-8 5", "signal"),
        signal("M509 315H419m8-5-8 5 8 5", "fault"),
        label(464, 346, "1213 · DEADLOCK", "fault-note"),
    ))


def nginx_troubleshooting():
    return "".join((
        label(320, 62, "NGINX / UPSTREAM TRACE"),
        trace("M59 76H581", "engrave"),
        box(55, 109, 102, 127, "plate", 8),
        box(179, 109, 145, 127, "plate", 8),
        box(352, 109, 107, 127, "plate", 8),
        box(485, 109, 102, 127, "plate", 8),
        label(106, 132, "CLIENT", "small"),
        box(68, 143, 76, 44, "chip", 5), trace("M68 154H144", "trace"),
        dot(74, 150, 1.6), dot(80, 150, 1.6), dot(86, 150, 1.6),
        label(106, 174, "GET /api", "small"),
        box(69, 201, 74, 22, "plate-alert", 5), label(106, 216, "502", "fault-note"),
        label(251, 132, "NGINX"),
        box(191, 144, 121, 24, "region", 4), label(251, 160, "proxy_pass", "small"),
        box(191, 178, 58, 39, "chip", 4),
        box(254, 178, 58, 39, "plate-alert", 4),
        label(219, 191, "DISK", "micro"), label(282, 191, "WORKER", "micro"),
        label(219, 208, "v2", "small"), label(282, 208, "v1", "fault-note"),
        trace("M343 91H468V248H343Z", "bus"),
        label(405, 132, "BRIDGE", "small"),
        trace("M405 140V223", "bus"),
        box(361, 151, 34, 29, "chip", 5), box(416, 151, 34, 29, "chip", 5),
        trace("M365 165h10l4 5h7m34-5h10l4 5h8", "data"),
        label(405, 202, "Docker", "small"),
        label(405, 221, "netns | host", "micro"),
        label(536, 132, "SPRING BOOT", "small"),
        box(495, 144, 82, 35, "region", 5), label(536, 165, "TCP :8080", "small"),
        box(495, 186, 82, 37, "chip", 5),
        trace("M506 195h51m-51 9h51m-51 9h51", "trace"),
        dot(569, 195, 2.5, "active-pin"),
        signal("M157 157H179M324 157H344l8 9M459 166l10-9h16", "data"),
        dot(157, 157), dot(324, 157), dot(459, 166),
        signal("M324 208h10v43q0 19-19 19h-57q-16 0-16-16v-18", "fault"),
        trace("M237 244l5-8 5 8", "fault"), dot(242, 236, 4, "fault-pin"),
        label(287, 290, "127.0.0.1 · LOOPBACK", "fault-note"),
        signal("M536 236v66q0 13-13 13H216q-12 0-12-12V236", "data"),
        trace("M199 244l5-8 5 8", "data"),
        signal("M189 236v22q0 12-12 12h-59q-12 0-12-12V236", "data"),
        trace("M101 244l5-8 5 8", "data"),
        label(122, 294, "HTTP 200 / 502", "small"),
        label(381, 347, "UPSTREAM RESPONSE", "small"),
    ))


def review_planner():
    art = [
        label(122, 72, "同一轮作答", "review-heading"),
        label(342, 72, "结算路径", "review-heading"),
        label(534, 72, "下次复习", "review-heading"),
        trace("M62 88H578", "engrave"),
        box(62, 163, 120, 90, "plate", 12),
        trace("M107 176h30v22h-30zM113 183h18m-18 7h12", "review-source-icon"),
        label(122, 230, "AI 判错", "review-label"),
        trace("M182 208H208", "trunk"),
    ]
    choices = ((128, "接受原判", 1, "fault"), (208, "回看后答对", 2, "signal"),
               (288, "人工改判", 3, "data"))
    for y, name, days, style in choices:
        art.extend((
            f'<g class="art-review-{style}">',
            signal(f"M208 208V{y}H247", style),
            box(247, y - 29, 190, 58, "review-path", 9),
            label(342, y + 9, name, "review-label"),
            signal(f"M437 {y}H484", style),
            trace(f"M473 {y - 5}l6 5-6 5", "review-arrow"),
            box(484, y - 29, 100, 58, "review-result", 9),
            label(523, y + 14, days, "review-days"),
            label(554, y + 10, "天", "review-unit"),
            "</g>",
        ))
    art.extend((
        dot(208, 208, 5, "pin"),
        trace("M62 337H578", "engrave"),
        label(320, 361, "原判留痕 · 回看巩固 · 人工改判", "review-heading"),
    ))
    return '<g class="art-review-diagram">' + "".join(art) + "</g>"


def docker_network():
    # The cover uses the simulator's three container colours and two bridge ports.
    art = ['''<g class="docker-mini" stroke="#102e22" stroke-width="2" stroke-linejoin="round">
      <defs>
        <linearGradient id="mini-rack" x2="0" y2="1">
          <stop stop-color="#51976d"/><stop offset="1" stop-color="#103725"/>
        </linearGradient>
        <g id="mini-jack">
          <rect x="-8" y="-6" width="16" height="12" fill="#e7ce92"/>
          <path d="M-5 -3H5V2H2V4H-2V2H-5Z" fill="#0a1e15" stroke="none"/>
        </g>
        <g id="mini-fan" fill="#0a2519" stroke="#a0c9a1">
          <circle r="21"/><circle r="16" stroke-width="1"/>
          <path class="rotor" stroke-width="5" d="M-15 0H15M0 -15V15M-11 -11L11 11M11 -11L-11 11"/>
          <circle r="4"/>
        </g>
        <g id="mini-logo" fill="currentColor" stroke="none">
          <path d="M-22 0H12Q10 -7 14 -10L18 -4L24 -5Q22 1 16 2Q10 13 -5 13Q-19 13 -22 0"/>
          <path d="M-19 -4H11M-13 -10H5M-1 -16H5" stroke="currentColor" stroke-width="5" stroke-dasharray="5 1"/>
        </g>
      </defs>
      <path d="M144 94H493M300 104V145M186 185V145H454V264M112 185V264M261 185V264"
            fill="none" stroke="#9bd6b0" stroke-width="6"/>
      <g transform="translate(43 56)">
        <rect x="72" y="12" width="36" height="61" rx="4" fill="url(#mini-rack)"/>
        <path d="M92 24h12m-12 6h12" stroke="#e2dda8"/>
        <path d="M38 58v10L8 72l-8 10h100l-12 -10 -36 -4V58Z" fill="#cccfad"/>
        <rect width="90" height="62" rx="5" fill="#e9e1b7"/>
        <rect x="5" y="5" width="80" height="52" rx="3" fill="#062a1e"/>
        <path d="M10 12H80" stroke="#539369" stroke-width="7"/>
        <path d="M15 24l10 8 -10 8" stroke="#71ffa0" stroke-width="4" fill="none"/>
        <path class="indicator" d="M30 40h15" stroke="#71ffa0" stroke-width="5"/>
        <path d="M13 76h72" stroke-dasharray="4 2" stroke-width="4"/>
      </g>
      <g transform="translate(205 63)">
        <path d="M0 0L22 -14H208L230 0Z" fill="#98c59c"/>
        <rect width="230" height="61" rx="4" fill="url(#mini-rack)" stroke="#a6ce9d"/>
        <use href="#mini-logo" x="35" y="32" color="#fff6ce"/>
        <text x="99" y="26">:8080</text>
        <use href="#mini-jack" x="75" y="41"/><use href="#mini-jack" x="95" y="41"/>
        <use href="#mini-jack" x="115" y="41"/>
        <use href="#mini-fan" x="154" y="31"/><use href="#mini-fan" x="202" y="31"/>
      </g>
      <g transform="translate(491 57)">
        <path d="M0 0H86V66H0Z" fill="#d98e40"/>
        <path d="M0 16H86M0 33H86M0 49H86M20 0v16M60 0v16M40 16v17M20 33v16M60 33v16M40 49v17" fill="none"/>
        <path d="M76 9Q90 19 105 20Q104 65 76 79Q48 65 47 20Q62 19 76 9Z" fill="#165539" stroke="#ffdb83" stroke-width="5"/>
        <path d="M63 41l10 11 17 -21" fill="none" stroke="#ffedb0" stroke-width="6"/>
      </g>''']
    for x, name in ((186, "br-app"), (454, "br-data")):
        art.append(f'''<g transform="translate({x} 164)">
          <path d="M-124 0l18 -10h212l18 10Z" fill="#a8d8b0"/>
          <rect x="-124" width="248" height="49" rx="5" fill="url(#mini-rack)" stroke="#b2d3a1"/>
          <text y="18">{name}</text>
          <circle class="indicator" cx="-111" cy="34" r="4" fill="#bcff71"/>
          <circle class="indicator" cx="111" cy="34" r="4" fill="#bcff71"/>''')
        art.extend(f'<use href="#mini-jack" x="{i*18.6}" y="34"/>' for i in range(-5, 6))
        art.append('</g>')
    for x, name, paint, roof, ink in (
        (112, "web", "#117147", "#83ce85", "#fff8d3"),
        (261, "api", "#95e1b4", "#cef7bc", "#103e2b"),
        (454, "db", "#eeb33d", "#ffe08d", "#352e19"),
    ):
        art.append(f'''<g transform="translate({x} 247)">
          <path d="M-67 16L22 0L67 13L-22 31Z" fill="{roof}"/>
          <path d="M-67 16L-22 31V105L-67 89Z" fill="{paint}"/>
          <path d="M-22 31L67 13V87L-22 105Z" fill="{paint}"/>
          <path d="M-65 37l41 14m-41 14l41 14M-45 24V96" fill="none"/>
          <path d="M-56 24v65m22 -58v65" stroke="#eee5b6" stroke-width="3"/>
          <path d="M-13 35v63m12 -65v62m12 -65v62m12 -65v62m12 -65v62m12 -65v62m12 -65v62"
                stroke="#0e3323" stroke-opacity=".23" stroke-width="5"/>
          <g transform="translate(23 54) skewY(-11)" color="{ink}">
            <use href="#mini-logo"/><text y="32" style="fill:currentColor;font-size:21px">{name}</text>
          </g></g>''')
    art.append('''<path d="M112 198V260M261 198V260M454 198V260M300 104V145" stroke="#9bd6b0" stroke-width="5"/>
        <path class="traffic" pathLength="100" d="M152 94H205V125H300V145H186V198H112V260"/>
        <path class="traffic peer" pathLength="100" d="M112 260V198H261V260"/>
        <circle class="socket" cx="112" cy="260" r="6"/>
        <circle class="socket" cx="261" cy="260" r="6"/>
      </g>''')
    return "".join(art)


def mysql_bplus_tree():
    art = [
        label(320, 52, "INNODB / B+ TREE & BACK-TABLE"),
        trace("M58 66H582", "engrave"),
        # Root Index Page
        box(188, 78, 264, 54, "region", 8),
        label(320, 96, "ROOT PAGE #03 · idx_score", "micro"),
        box(204, 102, 70, 22, "chip", 4), label(239, 117, "03", "small"),
        box(285, 102, 70, 22, "match", 4), label(320, 117, "07 ★", "small"),
        box(366, 102, 70, 22, "chip", 4), label(401, 117, "12", "small"),
        # Branch Pointers
        trace("M239 132v20H132v20", "bus"),
        signal("M320 132v40", "data"),
        trace("M401 132v20H508v20", "bus"),
        dot(320, 132, 4, "gold"),
    ]
    # 3 Doubly-Linked Leaf Pages
    leaves = (
        (132, "LEAF 01", "01 | 02 | 03", "chip", "plate"),
        (320, "LEAF 02 · HIT", "04 | 07 | 09", "match", "match"),
        (508, "LEAF 03 · SPLIT", "12 | 15 | 18", "plate-alert", "plate"),
    )
    for i, (x, title, keys, inner_st, outer_st) in enumerate(leaves):
        art.extend((
            box(x - 78, 172, 156, 78, outer_st, 8),
            label(x, 192, title, "micro"),
            box(x - 64, 200, 128, 24, inner_st, 4),
            label(x, 216, keys, "small"),
            label(x, 240, "pk: 101..109" if i == 1 else "ptr → next", "micro"),
        ))
        if i < 2:
            # Bidirectional sibling chain arrows
            art.extend((
                trace(f"M{x + 78} 206h32m-6-5 6 5-6 5", "data"),
                trace(f"M{x + 110} 218h-32m6-5-6 5 6 5", "bus"),
            ))
    # Bottom: Back-Table (回表) vs Covering Index (覆盖索引)
    art.extend((
        signal("M320 250v22h-120v10", "fault"),
        signal("M320 250v22h120v10", "data"),
        dot(320, 272, 4, "gold"),
        box(76, 282, 232, 42, "plate-alert", 6),
        label(192, 300, "PRIMARY KEY · 回表查找", "fault-note"),
        label(192, 316, "id=105 → 读取完整聚簇行", "micro"),
        box(332, 282, 232, 42, "region", 6),
        label(448, 300, "COVERING INDEX · 覆盖索引", "small"),
        label(448, 316, "Extra: Using index (0 回表)", "micro"),
        trace("M58 338H582", "engrave"),
        box(100, 348, 440, 26, "legend", 6),
        dot(118, 361, 4, "legend-ok"),
        label(330, 366, "双向叶子链表 · 页分裂 · 回表与覆盖索引", "caption"),
    ))
    return "".join(art)


def java_thread_pool():
    art = [
        label(320, 52, "JAVA / THREADPOOLEXECUTOR"),
        trace("M58 66H582", "engrave"),
        # Left: Task Submitter Burst Panel
        box(52, 92, 118, 146, "plate", 8),
        label(111, 114, "SUBMITTER", "small"),
        box(66, 126, 90, 26, "region", 4), label(111, 143, "execute()", "micro"),
        box(66, 160, 90, 26, "chip", 4), label(111, 177, "RATE: 12/s", "micro"),
        box(66, 194, 90, 30, "match", 4), label(111, 213, "CORE=2 MAX=4", "micro"),
        # Center Top: Bounded FIFO BlockingQueue (4 slots)
        signal("M170 148h34", "data"),
        box(204, 86, 174, 152, "region", 8),
        label(291, 108, "FIFO QUEUE (3/4)", "small"),
    ]
    for i in range(4):
        qy = 118 + i * 28
        art.extend((
            box(220, qy, 142, 22, "match" if i == 0 else "chip" if i < 3 else "plate", 4),
            label(291, qy + 15, f"TASK #{i + 5:02d}" if i < 3 else "FREE SLOT", "micro"),
        ))
    art.extend((
        # Center Bottom: Reject Policy Alert Gate
        signal("M111 238v50h93", "fault"),
        dot(111, 238, 4, "fault-pin"),
        box(204, 256, 174, 58, "plate-alert", 7),
        label(291, 277, "REJECTED HANDLER", "fault-note"),
        label(291, 298, "Abort · CallerRuns · Discard", "micro"),
        # Right: Core Workers (2) + Expansion Non-Core Workers (2)
        signal("M378 134h34V112h20", "data"),
        signal("M378 134h34v32h20", "data"),
        signal("M378 190h34v34h20", "signal"),
        trace("M412 224v58h20", "bus"),
        dot(412, 134, 4, "active-pin"), dot(412, 190, 4, "gold"),
    ))
    workers = (
        (86, "CORE-1", "RUN #01", "plate", "active-pin", 78),
        (144, "CORE-2", "RUN #02", "plate", "active-pin", 54),
        (202, "TEMP-3", "EXPAND #03", "match", "gold", 64),
        (260, "TEMP-4", "IDLE TTL", "chip", "pin", 22),
    )
    for wy, wname, wstat, wbox, wpin, pct in workers:
        art.extend((
            box(432, wy, 156, 48, wbox, 7),
            dot(448, wy + 18, 4, wpin),
            label(486, wy + 22, wname, "small"),
            label(552, wy + 22, wstat, "micro"),
            box(444, wy + 31, 132, 8, "chip", 4),
            box(444, wy + 31, pct, 8, "match" if wpin == "gold" else "region", 4),
        ))
    art.extend((
        trace("M58 332H582", "engrave"),
        box(122, 342, 396, 26, "legend", 6),
        dot(142, 355, 4, "legend-ok"),
        label(328, 360, "核心线程 · FIFO 队列 · 扩容回收 · 拒绝策略", "caption"),
    ))
    return "".join(art)


def tcp_transport():
    art = [
        label(320, 52, "TCP / HANDSHAKE · WINDOW · RETRANSMIT"),
        trace("M58 66H582", "engrave"),
        # Client & Server Endpoints with State Badges
        box(58, 78, 128, 52, "plate", 8), label(122, 100, "CLIENT", "node"), label(122, 118, "ESTAB · cwnd=4", "micro"),
        box(454, 78, 128, 52, "region", 8), label(518, 100, "SERVER", "node"), label(518, 118, "ESTAB · rwnd=6", "micro"),
        trace("M122 130V268", "bus"), trace("M518 130V268", "bus"),
        dot(122, 130, 4, "active-pin"), dot(518, 130, 4, "active-pin"),
        dot(122, 268, 4, "gold"), dot(518, 268, 4, "gold"),
        # 1. SYN
        signal("M122 144L518 164", "data"),
        trace("M506 158L518 164l-12 5", "data"),
        box(248, 138, 144, 20, "chip", 9), label(320, 152, "SYN · Seq=100", "micro"),
        # 2. SYN + ACK
        signal("M518 178L122 198", "data"),
        trace("M134 192L122 198l12 5", "data"),
        box(238, 174, 164, 20, "region", 9), label(320, 188, "SYN+ACK · Ack=101", "micro"),
        # 3. Packet Loss (Red X in mid-air!) + Fast Retransmit Arc
        signal("M122 214L308 228", "fault"),
        trace("M328 230L518 242", "bus"),
        dot(318, 229, 9, "fault-pin"),
        trace("M314 225l8 8m0-8-8 8", "fault"),
        label(224, 212, "SEQ 201 LOST", "fault-note"),
        signal("M122 246L518 262", "signal"),
        trace("M506 256L518 262l-12 5", "signal"),
        box(346, 240, 140, 20, "match", 9), label(416, 254, "FAST RETX · 201", "micro"),
        # Bottom Sliding Window Ribbon
        box(68, 282, 504, 42, "plate", 7),
        label(116, 307, "SLIDING", "micro"),
    ]
    win_cells = (("1", "region"), ("2", "region"), ("3", "match"), ("4", "plate-alert"), ("5", "match"), ("6", "chip"), ("7", "chip"))
    for i, (num, st) in enumerate(win_cells):
        wx = 166 + i * 56
        art.extend((box(wx, 290, 48, 26, st, 4), label(wx + 24, 307, f"#{num}", "micro")))
    art.extend((
        trace("M58 338H582", "engrave"),
        box(100, 348, 440, 26, "legend", 6),
        dot(118, 361, 4, "legend-ok"),
        label(330, 366, "三次握手 · 滑动窗口 · 快重传 · TIME_WAIT", "caption"),
    ))
    return "".join(art)


def heat_station_dataflow():
    art = [
        label(320, 56, "EDGE-CLOUD / 4 PIPELINES"),
        trace("M58 70H582", "engrave"),
        # Left: PLC Dial Gauge + Industrial Camera inside Jetson Edge Box
        box(52, 92, 134, 212, "plate", 9),
        label(119, 114, "JETSON EDGE", "small"),
        # Analog pressure/temp dial
        dot(90, 152, 22, "comparator"),
        trace("M74 152a16 16 0 0 1 32 0", "data"),
        trace("M90 152l11-11", "signal"),
        dot(90, 152, 3, "gold"),
        label(90, 186, "55.2°C", "micro"),
        # Camera lens icon
        box(124, 134, 48, 36, "chip", 5),
        dot(148, 152, 10, "comparator"), dot(148, 152, 4, "active-pin"),
        label(148, 186, "CAM 25fps", "micro"),
        box(66, 206, 106, 32, "chip", 4), label(119, 226, "MQTT · 1883", "small"),
        box(66, 248, 106, 32, "chip", 4), label(119, 268, "RTMP · 1935", "small"),
        dot(186, 146, 3.5, "active-pin"), dot(186, 256, 3.5, "gold"),
        # Middle-Left: EMQX Rack (with fan) + SRS Rack (with video wave)
        signal("M186 146h28V130h24", "data"),
        signal("M186 256h28V264h24", "signal"),
        box(238, 92, 136, 92, "region", 8),
        label(290, 115, "EMQX", "node"),
        dot(350, 122, 15, "comparator"),
        trace("M350 111v22M339 122h22M342 114l16 16M358 114l-16 16", "engrave"),
        dot(350, 122, 3, "active-pin"),
        box(250, 142, 112, 30, "chip", 4), label(306, 161, "station/1/data", "micro"),
        box(238, 212, 136, 92, "region", 8),
        label(290, 235, "SRS 5", "node"),
        trace("M343 224l12 8-12 8z", "signal"),
        box(250, 260, 112, 32, "chip", 4),
        trace("M260 276h14l6-9 8 18 8-12 6 3h48", "data"),
        # Middle-Right to Cloud Stack (Spring Boot + 3D MySQL/MinIO + Monitor)
        signal("M374 138h30v36h22", "data"),
        signal("M374 258h30v-36h22", "signal"),
        signal("M374 282h52", "fault"),
        box(426, 92, 162, 212, "plate", 9),
        label(507, 114, "CLOUD PLATFORM", "small"),
        # Spring Boot API bar
        box(440, 126, 134, 34, "match", 5), label(507, 148, "SPRING :8080", "small"),
        # MySQL Cylinder + MinIO Bucket side-by-side
        box(440, 170, 62, 54, "chip", 5),
        trace("M454 184v20a17 5 0 0 0 34 0v-20M454 194a17 5 0 0 0 34 0", "data"),
        f'<ellipse class="art-data" cx="471" cy="184" rx="17" ry="5"/>',
        label(471, 218, "MySQL", "micro"),
        box(512, 170, 62, 54, "chip", 5),
        trace("M528 182h30l-4 22h-22zM534 182a9 6 0 0 1 18 0", "signal"),
        label(543, 218, "MinIO", "micro"),
        # Live Monitor screen with sparkline
        box(440, 234, 134, 58, "chip", 5),
        trace("M452 270l16-8 14 5 18-16 16 7 18-12 24-4", "data"),
        dot(558, 242, 3, "active-pin"),
        label(507, 285, "NGINX · HLS + ALARM", "micro"),
        # Bottom legend bar
        trace("M58 326H582", "engrave"),
        box(134, 338, 372, 28, "legend", 6),
        dot(154, 352, 4, "legend-ok"),
        label(328, 357, "遥测 · 视频 · 录像 · 告警 四链路隔离", "caption"),
    ]
    return "".join(art)


def docker_storage():
    # Matches docker_network's 3D isometric container + rack hardware language!
    art = ['''<g class="docker-mini" stroke="#102e22" stroke-width="2" stroke-linejoin="round">
      <defs>
        <linearGradient id="st-slab" x2="0" y2="1"><stop stop-color="#3c7356"/><stop offset="1" stop-color="#143726"/></linearGradient>
        <linearGradient id="st-gold" x2="1" y2="0"><stop stop-color="#c98d29"/><stop offset=".38" stop-color="#f7d586"/><stop offset=".8" stop-color="#a8701b"/><stop offset="1" stop-color="#6c450d"/></linearGradient>
      </defs>
      <!-- Thick conduit cables -->
      <path d="M138 158V226M296 158V226M352 122H466" fill="none" stroke="#9bd6b0" stroke-width="6"/>
      <path class="traffic" pathLength="100" d="M138 226V158"/>
      <path class="traffic peer" pathLength="100" d="M352 122H466"/>
      <!-- 3D LowerDir Read-Only Image Slabs -->
      <g transform="translate(56 226)">
        <path d="M0 14L20 0H310L330 14Z" fill="#89bc98"/>
        <rect y="14" width="330" height="44" rx="4" fill="url(#st-slab)" stroke="#9bd6b0"/>
        <text x="165" y="40" style="fill:#fff6d6;font-size:13px">RO LAYER · app.jar (42 MB)</text>
      </g>
      <g transform="translate(56 294)">
        <path d="M0 14L20 0H310L330 14Z" fill="#6f9e7f"/>
        <rect y="14" width="330" height="44" rx="4" fill="url(#st-slab)" stroke="#7eb392"/>
        <text x="165" y="40" style="fill:#d9f0df;font-size:13px">BASE LAYER · jre-alpine (146 MB)</text>
      </g>''']
    # Two 3D Isometric Corrugated Containers (web1 + web2)
    for x, name, paint, roof, ink, sub in (
        (138, "web1", "#117147", "#83ce85", "#fff8d3", "RW"),
        (296, "web2", "#95e1b4", "#cef7bc", "#103e2b", "RO"),
    ):
        art.append(f'''<g transform="translate({x} 58)">
          <path d="M-64 16L20 0L64 12L-20 29Z" fill="{roof}"/>
          <path d="M-64 16L-20 29V96L-64 82Z" fill="{paint}"/>
          <path d="M-20 29L64 12V79L-20 96Z" fill="{paint}"/>
          <path d="M-54 24v56m20 -50v56" stroke="#eee5b6" stroke-width="2.5"/>
          <path d="M-10 34v54m12 -56v54m12 -56v54m12 -56v54m12 -56v54" stroke="#0e3323" stroke-opacity=".24" stroke-width="4.5"/>
          <g transform="translate(22 54) skewY(-11)" color="{ink}">
            <text y="6" style="fill:currentColor;font-size:19px">{name}</text>
            <text y="23" style="fill:currentColor;font-size:11px">{sub}</text>
          </g>
        </g>''')
    # Right: 3D Golden Persistent Volume Cylinder
    art.append('''<g transform="translate(466 84)">
        <path d="M0 20C0 4 122 4 122 20V236C122 254 0 254 0 236Z" fill="url(#st-gold)" stroke="#2f2108"/>
        <ellipse cx="61" cy="20" rx="61" ry="16" fill="#ffe6a3" stroke="#2f2108"/>
        <path d="M0 86C0 102 122 102 122 86M0 154C0 170 122 170 122 154" fill="none" stroke="#fff3c4" stroke-opacity=".55" stroke-width="1.6"/>
        <rect x="12" y="108" width="98" height="32" rx="4" fill="#102e22" stroke="#ffe6a3"/>
        <text x="61" y="128" style="fill:#ffe6a3;font-size:12px">VOLUME</text>
        <rect x="12" y="176" width="98" height="32" rx="4" fill="#102e22" stroke="#ffe6a3"/>
        <text x="61" y="196" style="fill:#7effad;font-size:11px">mysql-data</text>
      </g>
      <!-- Copy-Up badge -->
      <rect x="148" y="178" width="96" height="24" rx="5" fill="#102e22" stroke="#f7d586"/>
      <text x="196" y="194" style="fill:#ffe6a3;font-size:11px">COPY-UP ▲</text>
      <circle class="socket" cx="138" cy="226" r="5.5"/>
      <circle class="socket" cx="466" cy="122" r="5.5"/>
    </g>''')
    return "".join(art)


def student_course_transactions():
    # Matches mysql_concurrency's dense InnoDB multi-panel schematic craft!
    return "".join((
        label(320, 56, "COURSE SYSTEM / LOCK & ROLLBACK"),
        trace("M58 70H582", "engrave"),
        # Left Column: Dual Concurrent Sessions (A: Pause Major, B: Insert Student)
        box(56, 86, 178, 92, "plate", 8),
        label(145, 108, "TX A · PAUSE MAJOR", "small"),
        box(70, 118, 150, 24, "region", 4), label(145, 134, "UPDATE major=PAUSED", "micro"),
        box(70, 148, 150, 20, "chip", 4), label(145, 162, "HOLD X-LOCK (#101)", "micro"),
        box(56, 198, 178, 106, "plate-alert", 8),
        label(145, 220, "TX B · ADD STUDENT", "fault-note"),
        box(70, 230, 150, 24, "chip", 4), label(145, 246, "SELECT ... FOR UPDATE", "micro"),
        box(70, 260, 150, 32, "plate-alert", 4), label(145, 280, "BLOCKED → HTTP 400", "fault-note"),
        # Center Column: InnoDB Clustered Row + Audit FK Rollback Loop
        signal("M234 132h40", "data"),
        signal("M234 242h20v-78h20", "fault"),
        dot(254, 164, 4, "gold"),
        box(274, 86, 152, 108, "match", 8),
        label(350, 109, "INNODB FOLIO", "small"),
        # Padlock glyph
        trace("M343 130v-6a7 7 0 0 1 14 0v6", "signal"),
        box(340, 130, 20, 16, "chip", 3),
        label(350, 162, "major #101", "node"),
        label(350, 181, "ROW LOCK · MAJ-01", "micro"),
        box(274, 214, 152, 90, "plate-alert", 8),
        label(350, 236, "AUDIT FK ROLLBACK", "fault-note"),
        trace("M314 258a14 14 0 1 1 6 12M314 248v10h10", "fault"),
        label(366, 268, "UNDO", "small"),
        label(350, 293, "STU-07 · 0 AUDIT ROW", "micro"),
        signal("M350 214v-20", "fault"),
        # Right Column: Verified DB Snapshot
        signal("M426 140h34", "data"),
        signal("M426 258h34", "fault"),
        box(460, 86, 126, 218, "plate", 9),
        label(523, 110, "MYSQL CHECK", "small"),
        box(474, 124, 98, 42, "region", 5), label(523, 142, "student", "micro"), label(523, 159, "+0 ROW", "small"),
        box(474, 178, 98, 42, "region", 5), label(523, 196, "audit_log", "micro"), label(523, 213, "0 ROW", "small"),
        box(474, 232, 98, 56, "chip", 5), label(523, 254, "CRS-02", "micro"), label(523, 275, "FROZEN", "small"),
        trace("M58 326H582", "engrave"),
        box(122, 338, 396, 28, "legend", 6),
        dot(142, 352, 4, "legend-ok"),
        label(328, 357, "并发停招行锁 · 外键审计回滚 · 草稿冻结", "caption"),
    ))


def spring_boot_heartbeat_events():
    return "".join((
        label(320, 56, "SPRING BOOT / ECG & ALARM REGRESSION"),
        trace("M58 70H582", "engrave"),
        # Left Top: Edge Device with LIVE ECG Oscilloscope
        box(52, 88, 160, 96, "plate", 8),
        label(132, 108, "EDGE-LAB-001", "small"),
        box(64, 116, 136, 42, "chip", 5),
        signal("M72 138h18l7-14 8 26 8-16 6 4h20l7-14 8 26 8-16 6 4h22", "data"),
        label(132, 174, "HEARTBEAT · 10s TTL", "micro"),
        # Left Bottom: Clockwork Scheduler with Twin Gears
        box(52, 202, 160, 102, "plate", 8),
        label(132, 222, "SCHEDULER", "small"),
        dot(96, 260, 18, "comparator"), dot(96, 260, 5, "gold"),
        trace("M96 238v6m0 32v6M74 260h6m32 0h6", "signal"),
        dot(132, 248, 11, "match"), dot(132, 248, 3, "active-pin"),
        label(172, 266, "SCAN", "micro"),
        label(132, 293, "A9 REPEAT TEST", "fault-note"),
        # Center: JWT Shield + Policy Switchboard (A9 / B10)
        signal("M212 136h38", "data"),
        signal("M212 252h38", "fault"),
        box(250, 88, 152, 216, "region", 9),
        label(326, 110, "SERVICE POLICY", "small"),
        # Shield icon
        trace("M326 120l22 7v18c0 14-10 22-22 27-12-5-22-13-22-27v-18z", "data"),
        label(326, 148, "JWT", "micro"),
        # Toggle Switch A9
        box(264, 184, 124, 46, "chip", 5),
        label(306, 203, "A9 判重", "micro"),
        box(346, 194, 32, 16, "match", 8), dot(370, 202, 5, "active-pin"),
        label(326, 222, "IDEMPOTENT ON", "micro"),
        # Toggle Switch B10
        box(264, 242, 124, 46, "plate-alert", 5),
        label(306, 261, "B10 参数", "micro"),
        box(346, 252, 32, 16, "plate-alert", 8), dot(354, 260, 5, "fault-pin"),
        label(326, 280, "createAlarm=false", "micro"),
        # Right: H2 Cylinders with Visual Alarm Pile Bars
        signal("M402 142h44", "data"),
        signal("M402 246h44", "fault"),
        box(446, 88, 142, 86, "plate", 8),
        label(517, 110, "H2 · DEVICE", "small"),
        box(460, 122, 114, 38, "chip", 4), label(517, 146, "STATUS: ONLINE", "small"),
        box(446, 190, 142, 114, "plate-alert", 8),
        label(517, 212, "H2 · ALARM STACK", "fault-note"),
        # Physical alarm bar stack (4 bars showing A9 bug vs 1 bar fixed)
        box(462, 232, 22, 46, "plate-alert", 3),
        box(492, 244, 22, 34, "plate-alert", 3),
        box(522, 254, 22, 24, "plate-alert", 3),
        box(552, 226, 22, 52, "match", 3),
        label(517, 294, "DUP ×4  →  FIXED ×1", "micro"),
        trace("M58 326H582", "engrave"),
        box(134, 338, 372, 28, "legend", 6),
        dot(154, 352, 4, "legend-ok"),
        label(328, 357, "心跳超时 · 定时扫描幂等 · 事件告警回归", "caption"),
    ))


def mybatis_performance():
    art = [
        label(320, 56, "MYBATIS / N+1 STORM VS JOIN & BATCH"),
        trace("M58 70H582", "engrave"),
        # Left: Java Service Code Terminal
        box(52, 92, 134, 212, "plate", 8),
        label(119, 114, "JAVA MAPPER", "small"),
        box(64, 126, 110, 62, "chip", 5),
        trace("M74 140h72M74 152h54M74 164h84M74 176h46", "engrave"),
        label(119, 178, "for(s : list)", "micro"),
        box(64, 200, 110, 44, "plate-alert", 5), label(119, 226, "N+1: 81 RTT", "fault-note"),
        box(64, 254, 110, 38, "match", 5), label(119, 277, "JOIN: 1 RTT", "small"),
        # Center Top: 5-lane Red N+1 SQL Storm
        signal("M186 106H454", "fault"),
        signal("M186 122H454", "fault"),
        signal("M186 138H454", "fault"),
        box(246, 108, 148, 28, "plate-alert", 5), label(320, 126, "81 SQL · 280 ms", "fault-note"),
        # Center Middle: HikariCP 8-Slot Connection Pool Matrix
        box(224, 158, 192, 92, "region", 8),
        label(320, 178, "HIKARICP · 8 SLOTS", "small"),
    ]
    for i in range(8):
        cx = 240 + (i % 4) * 42
        cy = 188 + (i // 4) * 28
        art.append(box(cx, cy, 34, 20, "match" if i < 2 else "plate-alert" if i < 5 else "chip", 3))
    art.extend((
        # Center Bottom: Single Clean Emerald JOIN / Batch Highway
        signal("M186 278H454", "data"),
        dot(186, 278, 4, "active-pin"), dot(454, 278, 4, "active-pin"),
        box(246, 264, 148, 28, "match", 5), label(320, 282, "1 SQL · 12 ms ✓", "small"),
        # Right: 3D MySQL Cylinder + Disk Page Matrix
        box(454, 92, 134, 212, "plate", 9),
        trace("M478 124v26a43 10 0 0 0 86 0v-26M478 137a43 10 0 0 0 86 0", "data"),
        '<ellipse class="art-data" cx="521" cy="124" rx="43" ry="10"/>',
        label(521, 174, "MYSQL INNODB", "small"),
    ))
    for i in range(9):
        px = 472 + (i % 3) * 34
        py = 190 + (i // 3) * 30
        art.append(box(px, py, 28, 22, "match" if i == 4 else "plate-alert" if i < 3 else "chip", 3))
    art.extend((
        trace("M58 326H582", "engrave"),
        box(126, 338, 388, 28, "legend", 6),
        dot(146, 352, 4, "legend-ok"),
        label(328, 357, "N+1 排查 · 批量写入 · 深分页游标 · 连接池", "caption"),
    ))
    return "".join(art)


def mqtt_pubsub():
    return "".join((
        label(320, 56, "EMQX / MQTT ROUTING & LISTENERS"),
        trace("M58 70H582", "engrave"),
        # Left: Dual Publishers (TCP 1883 + Web WSS 8084)
        box(52, 92, 134, 94, "plate", 8),
        label(119, 114, "JETSON PUB", "small"),
        box(66, 124, 106, 24, "region", 4), label(119, 140, "mqtt://:1883", "micro"),
        box(66, 154, 106, 22, "chip", 4), label(119, 169, "CONNACK 0x00", "micro"),
        box(52, 206, 134, 96, "plate-alert", 8),
        label(119, 228, "WEB CLIENT", "fault-note"),
        box(66, 238, 106, 24, "chip", 4), label(119, 254, "wss://:8084/mqtt", "micro"),
        box(66, 268, 106, 22, "plate-alert", 4), label(119, 283, "HTTP 400 PATH", "fault-note"),
        # Center: 3D EMQX Broker with Fan + 3 Listener Bays + Wildcard Tree
        signal("M186 136h44", "data"),
        signal("M230 156h-44", "signal"),
        label(208, 174, "PUBACK", "micro"),
        signal("M186 254h44", "fault"),
        dot(208, 254, 6, "fault-pin"),
        box(230, 88, 184, 218, "region", 9),
        label(298, 112, "EMQX 5", "node"),
        dot(386, 116, 16, "comparator"),
        trace("M386 104v24M374 116h24M378 108l16 16M394 108l-16 16", "engrave"),
        dot(386, 116, 3.5, "active-pin"),
        # 3 Listener Bays
        box(242, 140, 50, 34, "match", 4), label(267, 161, "1883", "micro"),
        box(297, 140, 50, 34, "plate-alert", 4), label(322, 161, "8083", "micro"),
        box(352, 140, 50, 34, "match", 4), label(377, 161, "8084", "micro"),
        # Wildcard router box
        box(242, 188, 160, 44, "chip", 5), label(322, 206, "TOPIC ROUTER", "micro"), label(322, 223, "station/+/data", "small"),
        box(242, 242, 160, 46, "chip", 5), label(322, 260, "WILDCARD #", "micro"), label(322, 277, "station/# → FANOUT", "micro"),
        # Right: 3 Subscribers
        signal("M414 148h26v-26h18", "data"),
        signal("M414 202h44", "data"),
        trace("M414 256h26v16h18", "bus"),
        box(458, 92, 130, 58, "plate", 7), dot(574, 106, 3.5, "active-pin"), label(523, 118, "SPRING API", "small"), label(523, 137, "station/+/data", "micro"),
        box(458, 168, 130, 58, "plate", 7), dot(574, 182, 3.5, "active-pin"), label(523, 194, "ALARM AUDIT", "small"), label(523, 213, "station/#", "micro"),
        box(458, 244, 130, 58, "chip", 7), dot(574, 258, 3.5, "pin"), label(523, 270, "TEST MQTTX", "small"), label(523, 289, "test/hello", "micro"),
        trace("M58 326H582", "engrave"),
        box(126, 338, 388, 28, "legend", 6),
        dot(146, 352, 4, "legend-ok"),
        label(328, 357, "发布订阅 · 通配符路由 · QoS 1 · 连接排障", "caption"),
    ))


def cloud_migration():
    return "".join((
        label(320, 56, "CAMPUS → ALIYUN ECS MIGRATION"),
        trace("M58 70H582", "engrave"),
        # Left 3D Rack: Campus Server
        box(52, 92, 152, 214, "plate", 9),
        label(128, 114, "CAMPUS LAB", "small"),
        label(128, 130, "192.0.2.10", "micro"),
        box(64, 142, 60, 44, "chip", 5), label(94, 168, "MySQL", "micro"),
        box(132, 142, 60, 44, "chip", 5), label(162, 168, "EMQX", "micro"),
        box(64, 196, 60, 44, "chip", 5), label(94, 222, "MinIO", "micro"),
        box(132, 196, 60, 44, "chip", 5), label(162, 222, "SRS", "micro"),
        box(64, 250, 128, 42, "chip", 5), label(128, 275, "Spring + Nginx", "micro"),
        # Center: SCP Conduit + Aliyun Security Group Breakers + Swap Toggle
        signal("M204 124H436", "data"),
        box(264, 108, 112, 30, "match", 6), label(320, 128, "SCP 1.6GB", "small"),
        box(242, 154, 156, 152, "plate", 8),
        label(320, 175, "ALIYUN SG GATE", "micro"),
        # 4 Breakers (80, 1883, 1935 ON, 9001 OFF)
        box(254, 186, 62, 26, "match", 4), label(285, 203, ":80 ON", "micro"),
        box(324, 186, 62, 26, "match", 4), label(355, 203, ":1883", "micro"),
        box(254, 220, 62, 26, "match", 4), label(285, 237, ":1935", "micro"),
        box(324, 220, 62, 26, "plate-alert", 4), label(355, 237, ":9001 ✕", "micro"),
        box(254, 258, 132, 34, "region", 5), label(320, 279, "2G SWAP + 内网IP", "micro"),
        # Right 3D Rack: Aliyun ECS with internal dependency bus
        box(436, 92, 152, 214, "region", 9),
        label(512, 114, "ALIYUN ECS", "small"),
        label(512, 130, "198.51.100.20", "micro"),
        box(448, 142, 60, 44, "match", 5), label(478, 168, "MySQL", "micro"),
        box(516, 142, 60, 44, "match", 5), label(546, 168, "EMQX", "micro"),
        box(448, 196, 60, 44, "match", 5), label(478, 222, "MinIO", "micro"),
        box(516, 196, 60, 44, "match", 5), label(546, 222, "SRS", "micro"),
        box(448, 250, 60, 42, "match", 5), label(478, 275, "API", "micro"),
        box(516, 250, 60, 42, "match", 5), label(546, 275, "Nginx", "micro"),
        signal("M478 186v64M508 271h8", "data"),
        trace("M58 326H582", "engrave"),
        box(104, 338, 432, 28, "legend", 6),
        dot(124, 352, 4, "legend-ok"),
        label(332, 357, "3D 机柜拖拽 · 依赖总线 · 安全组 · 6/6 验收", "caption"),
    ))


def algo_dp_combination_permutation():
    art = [
        label(320, 52, "DP / COMBINATION VS PERMUTATION"),
        trace("M58 66H582", "engrave"),
        # Top Track: Combination (outer item, inner capacity)
        label(152, 86, "COMB · 外物品/内容量", "micro"),
    ]
    comb_vals = (1, 1, 2, 2)
    perm_vals = (1, 1, 2, 3)
    for i in range(4):
        x = 76 + i * 124
        # Top track cell + mini coin bars
        art.extend((
            box(x, 114, 108, 76, "match" if i == 3 else "plate", 7),
            label(x + 22, 130, f"dp[{i}]", "micro"),
            label(x + 54, 158, str(comb_vals[i]), "node"),
        ))
        if i >= 1:
            art.append(box(x + 24, 170, 22, 8, "region", 3))
        if i >= 2:
            art.append(box(x + 52, 170, 32, 8, "match", 3))
        # Bottom track cell + mini coin bars
        art.extend((
            box(x, 238, 108, 76, "plate-alert" if i == 3 else "plate", 7),
            label(x + 22, 254, f"dp[{i}]", "micro"),
            label(x + 54, 282, str(perm_vals[i]), "node"),
        ))
        if i >= 1:
            art.append(box(x + 18, 294, 20, 8, "region", 3))
        if i >= 2:
            art.append(box(x + 42, 294, 26, 8, "match", 3))
        if i == 3:
            art.append(box(x + 72, 294, 20, 8, "plate-alert", 3))
    art.extend((
        # Clean transfer arcs with zero label overlap!
        signal("M254 114Q378 72 502 114", "data"),
        dot(254, 114, 4, "active-pin"), dot(502, 114, 4, "active-pin"),
        box(340, 80, 76, 20, "chip", 10), label(378, 94, "+dp[1]=1", "micro"),
        # Center Divergence Divider Badge
        trace("M58 210H234M406 210H582", "bus"),
        box(234, 197, 172, 26, "match", 12),
        label(320, 214, "分岔：COMB 2 vs PERM 3", "micro"),
        # Bottom track transfer arc
        signal("M254 238Q378 214 502 238", "fault"),
        dot(254, 238, 4, "gold"), dot(502, 238, 4, "fault-pin"),
        trace("M58 330H582", "engrave"),
        box(134, 342, 372, 26, "legend", 6),
        dot(154, 355, 4, "legend-ok"),
        label(328, 360, "交换内外层循环 · 1+2 与 2+1 计序对照", "caption"),
    ))
    return "".join(art)


def algo_kmp_matching():
    art = [
        label(320, 52, "KMP / OPTICAL SCANNER & NEXTVAL"),
        trace("M58 66H582", "engrave"),
        # Vertical Optical Alignment Beam on i=5 / j=4
        box(378, 82, 64, 178, "sample-band", 10),
        trace("M410 144v46", "fault"),
        dot(410, 167, 12, "fault-pin"),
        label(410, 172, "≠", "small"),
        # Matched Prefix Emerald Bracket P[0..3]
        trace("M142 184v-10h230v10", "data"),
        label(257, 169, "MATCHED PREFIX (4)", "micro"),
    ]
    for i, ch in enumerate("ABABAABC"):
        x = 74 + i * 62
        art.extend((
            box(x, 90, 54, 54, "plate-alert" if i == 5 else "region" if 1 <= i <= 4 else "plate", 7),
            label(x + 27, 104, str(i), "micro"),
            label(x + 27, 130, ch, "node"),
        ))
    for i, (ch, nv) in enumerate(zip("ABAAB", (-1, 0, -1, 1, 0))):
        x = 136 + i * 62
        art.extend((
            box(x, 192, 54, 62, "plate-alert" if i == 4 else "match" if i < 4 else "chip", 7),
            label(x + 27, 224, ch, "node"),
            label(x + 27, 246, f"nv:{nv}", "micro"),
        ))
    art.extend((
        # Parabolic Jump Arc + Ghost Preview
        signal("M411 254Q318 308 225 254", "signal"),
        dot(411, 254, 4, "fault-pin"), dot(225, 254, 4, "gold"),
        box(254, 286, 128, 22, "match", 10),
        label(318, 301, "j: 4 → nv[4]=0", "micro"),
        # Bottom KMP vs BF comparison bar
        trace("M58 326H582", "engrave"),
        box(76, 338, 194, 26, "region", 5), label(173, 355, "KMP: 6 CMP", "micro"),
        box(282, 338, 282, 26, "plate-alert", 5), label(423, 355, "BF 朴素暴力: 22 CMP", "micro"),
    ))
    return "".join(art)


def algo_floyd_shortest_path():
    art = [
        label(320, 52, "FLOYD / RADAR GRAPH & MATRIX"),
        trace("M58 66H582", "engrave"),
        # Left: Optical Radar Compass Rings
        dot(176, 200, 96, "comparator"),
        dot(176, 200, 54, "comparator"),
        trace("M76 200H276M176 100V300", "engrave"),
        # Base edges + offset curved relay arcs (never cutting weight pills!)
        trace("M112 134H240V266H112Z", "bus"),
        signal("M112 134Q176 106 240 134", "data"),
        signal("M240 134Q268 200 240 266", "signal"),
        signal("M112 134Q154 226 240 266", "fault"),
        # Weight pills ON TOP of lines
        box(159, 100, 34, 20, "chip", 9), label(176, 114, "1", "micro"),
        box(246, 190, 34, 20, "chip", 9), label(263, 204, "1", "micro"),
        box(144, 204, 58, 22, "match", 10), label(173, 219, "∞ → 2", "micro"),
    ]
    # 4 Radar Nodes (with dashed beacon around hub k=2)
    art.append(dot(240, 134, 28, "comparator"))
    for idx, (x, y, st) in enumerate(((112, 134, "active-pin"), (240, 134, "gold"), (240, 266, "active-pin"), (112, 266, "comparator")), 1):
        art.extend((dot(x, y, 20, st), label(x, y + 6, str(idx), "node")))
    art.append(label(240, 96, "HUB k=2", "micro"))
    # Right: Illuminated 4x4 Distance Matrix Console
    art.extend((
        box(316, 86, 272, 224, "plate", 9),
        label(452, 108, "DIST[i][j] · k = 2", "small"),
    ))
    mat = (("0", "1", "2", "1"), ("1", "0", "1", "2"), ("2", "1", "0", "1"), ("1", "2", "1", "0"))
    for r in range(4):
        for c in range(4):
            cx, cy = 330 + c * 62, 120 + r * 44
            is_upd = (r == 0 and c == 2)
            is_k = (r == 1 or c == 1)
            style = "match" if is_upd else "region" if is_k else "chip"
            art.extend((box(cx, cy, 54, 36, style, 5), label(cx + 27, cy + 23, mat[r][c], "small")))
    art.extend((
        trace("M58 326H582", "engrave"),
        box(134, 338, 372, 28, "legend", 6),
        dot(154, 352, 4, "legend-ok"),
        label(328, 357, "路径还原：1 —1→ 2 —1→ 3 · 最短 = 2", "caption"),
    ))
    return "".join(art)


def agent_four_group_experiment():
    art = [
        label(320, 52, "AGENT BENCHMARK V2 / 4-GROUP LED"),
        trace("M58 66H582", "engrave"),
        # 5-Phase Lifecycle Bar at Top
        trace("M92 84H548", "bus"),
    ]
    for i, ph in enumerate(("INIT", "PLAN", "EDIT", "TEST", "AUDIT")):
        px = 92 + i * 114
        art.extend((dot(px, 84, 5, "gold" if i == 3 else "active-pin"), label(px, 100, ph, "micro")))
    # 4 Agent Tracks with 10-LED Test Matrix Dots + Score Plates
    groups = (
        ("CODEX", "23/23", False, None),
        ("PI", "22/23", True, 7),
        ("DSH", "WIN32 5", True, -1),
        ("TRAE", "23/23", False, None),
    )
    for row, (name, score, alert, fail_col) in enumerate(groups):
        y = 114 + row * 52
        art.extend((
            box(56, y, 108, 42, "plate", 6), label(110, y + 26, name, "small"),
            box(176, y, 294, 42, "region" if not alert else "plate-alert", 6),
        ))
        for k in range(10):
            dx = 198 + k * 27
            if fail_col == -1:
                st = "gold" if k < 6 else "fault-pin"
            elif fail_col == k:
                st = "fault-pin"
            else:
                st = "active-pin"
            art.append(dot(dx, y + 21, 5.5, st))
        art.extend((
            box(482, y, 102, 42, "plate-alert" if alert else "match", 6),
            label(533, y + 26, score, "fault-note" if alert else "small"),
        ))
    art.extend((
        trace("M58 328H582", "engrave"),
        box(118, 340, 404, 28, "legend", 6),
        dot(138, 354, 4, "legend-fault"),
        label(328, 359, "PI 异常契约失败 · DSH 沙箱阻断 · 能力解耦", "caption"),
    ))
    return "".join(art)



def review_mips():
    art = [
        label(320, 52, "SINGLE-CYCLE MIPS / +NEW OP EXTENSION"),
        trace("M58 66H582", "engrave"),
        # Main 5-stage single-cycle datapath backbone
        trace("M62 152H578", "trunk"),
        signal("M62 152H78", "data"), dot(62, 152, 3.5, "active-pin"),
        signal("M564 152H578", "data"), dot(578, 152, 3.5, "active-pin"),
    ]
    stages = (("PC/IF", "IMEM", 78), ("ID", "REGS", 176), ("EX", "ALU", 274),
              ("MEM", "DMEM", 372), ("WB", "MUX", 470))
    for index, (stage, device, x) in enumerate(stages):
        art.extend((
            box(x, 108, 76, 86, "plate", 8),
            label(x + 38, 100, stage, "micro"),
            dot(x, 152, 2.8), dot(x + 76, 152, 2.8),
        ))
        if device == "ALU":
            art.append(trace(f"M{x+16} 122L{x+60} 133V170L{x+16} 182V161L{x+27} 152L{x+16} 143z", "match"))
        else:
            art.append(box(x + 13, 124, 50, 54, "chip", 5))
        art.append(label(x + 38, 157, device, "small"))
        if index < 4:
            art.append(signal(f"M{x+76} 152h22", "data"))
    # Red incremental extension hardware & bypass (NEW OP)
    art.extend((
        box(210, 74, 108, 22, "plate-alert", 5),
        label(264, 89, "+EXT MUX / JAL", "fault-note"),
        signal("M214 108V85h-4", "fault"),
        signal("M318 85h190v23", "fault"),
        dot(318, 85, 3.5, "fault-pin"), dot(508, 108, 3.5, "fault-pin"),
        # Lower-left: Two-level decoder truth table
        box(58, 212, 266, 108, "plate", 8),
        label(191, 232, "2-LEVEL DECODER · TRUTH TABLE", "micro"),
        trace("M70 242H312", "engrave"),
        box(70, 250, 56, 26, "region", 4), label(98, 267, "RegDst", "micro"),
        box(132, 250, 56, 26, "region", 4), label(160, 267, "ALUSrc", "micro"),
        box(194, 250, 56, 26, "chip", 4), label(222, 267, "MemWr", "micro"),
        box(256, 250, 56, 26, "plate-alert", 4), label(284, 267, "Ext=1", "micro"),
        box(70, 284, 118, 24, "chip", 4), label(129, 300, "ALUOp → 010", "micro"),
        box(194, 284, 118, 24, "match", 4), label(253, 300, "NEW OP OK", "micro"),
        # Lower-right: Critical path latency alignment
        box(342, 212, 240, 108, "plate", 8),
        label(462, 232, "CRITICAL PATH · TIMING", "micro"),
        trace("M354 242H570", "engrave"),
        box(356, 252, 42, 22, "region", 4), label(377, 267, "IF", "micro"),
        box(402, 252, 36, 22, "region", 4), label(420, 267, "ID", "micro"),
        box(442, 252, 46, 22, "match", 4), label(465, 267, "ALU", "micro"),
        box(492, 252, 46, 22, "plate-alert", 4), label(515, 267, "MEM", "micro"),
        box(542, 252, 26, 22, "chip", 4), label(555, 267, "WB", "micro"),
        signal("M356 292H568", "signal"),
        label(462, 310, "T_clk = 800 ps · +EXT ALIGN", "micro"),
        # Bottom legend
        trace("M58 334H582", "engrave"),
        box(94, 344, 452, 26, "legend", 6),
        dot(112, 357, 4, "legend-fault"),
        label(328, 362, "单周期数据通路 · 红色增量硬件 · 两级译码 · 关键路径", "caption"),
    ))
    return "".join(art)


def review_wave():
    art = [
        label(320, 52, "LOGIC DESIGN / WAVEFORM · FSM · K-MAP"),
        trace("M58 66H582", "engrave"),
        # Top panel: Latch vs DFF timing waveform comparison
        box(58, 78, 524, 122, "plate", 8),
        label(84, 106, "CLK", "micro"), label(84, 134, "D", "micro"),
        label(84, 162, "LATCH", "micro"), label(84, 190, "DFF", "micro"),
    ]
    for x in (160, 220, 280, 340, 400, 460, 520):
        art.append(trace(f"M{x} 88V194", "bus"))
    art.extend((
        box(274, 86, 14, 110, "sample-band", 3),
        box(394, 86, 14, 110, "sample-band", 3),
        # CLK square wave
        signal("M116 108h44v-16h30v16h30v-16h30v16h30v-16h30v16h30v-16h30v16h30v-16h30v16h30v-16h30v16h30v-16h30v16h36", "data"),
        # D input wave
        trace("M116 138h68v-16h74v16h66v-16h104v16h136", "trace"),
        # Latch level-sensitive wave
        trace("M116 166h68v-16h74v16h66v-16h104v16h136", "signal"),
        # DFF rising-edge triggered wave
        signal("M116 194h104v-16h60v16h120v-16h60v16h104", "data"),
        dot(220, 178, 3.8, "gold"), dot(280, 194, 3.8, "gold"), dot(400, 178, 3.8, "gold"),
        label(552, 102, "EDGE", "fault-note"),
        # Lower-left: Moore / Mealy FSM state diagram
        box(58, 212, 260, 108, "plate", 8),
        label(188, 232, "FSM · MOORE / MEALY", "micro"),
        trace("M70 242H306", "engrave"),
        dot(114, 280, 22, "comparator"), label(114, 285, "S0", "small"),
        dot(190, 280, 22, "match"), label(190, 285, "S1", "small"),
        dot(266, 280, 22, "comparator"), label(266, 285, "S2", "small"),
        signal("M134 268Q152 248 170 268", "signal"),
        signal("M210 268Q228 248 246 268", "data"),
        trace("M252 296Q190 318 128 296", "trace"),
        label(152, 254, "1/0", "micro"), label(228, 254, "1/1", "micro"),
        # Lower-right: Mini K-Map + 4:1 MUX
        box(334, 212, 248, 108, "plate", 8),
        label(458, 232, "K-MAP & 4:1 MUX", "micro"),
        trace("M346 242H570", "engrave"),
    ))
    kvals = ((1, 1, 0, 1), (0, 1, 1, 0))
    for r, row in enumerate(kvals):
        for c, val in enumerate(row):
            cx, cy = 350 + c * 32, 252 + r * 28
            art.extend((
                box(cx, cy, 28, 24, "region" if val else "chip", 3),
                label(cx + 14, cy + 16, str(val), "micro"),
            ))
    art.extend((
        '<rect class="art-corner-loop" x="380" y="250" width="32" height="56" rx="7"/>',
        signal("M482 280h24", "data"),
        # Trapezoid 4:1 MUX symbol
        trace("M508 250L546 260V298L508 308Z", "match"),
        label(526, 283, "MUX", "micro"),
        signal("M546 279h22", "signal"), dot(568, 279, 3.5, "active-pin"),
        # Bottom legend
        trace("M58 334H582", "engrave"),
        box(94, 344, 452, 26, "legend", 6),
        dot(112, 357, 4, "legend-ok"),
        label(328, 362, "锁存器与 DFF 波形 · Moore/Mealy 状态机 · 卡诺图与 MUX", "caption"),
    ))
    return "".join(art)


def review_exam():
    art = [
        label(320, 52, "COA FINAL EXAM / 100 PTS · RADAR · REVIEW"),
        trace("M58 66H582", "engrave"),
        # Left panel: 4-paper auto-grading exam sheet
        box(58, 78, 240, 242, "plate", 8),
        label(178, 98, "MOCK PAPER 01–04 · AUTO", "micro"),
        trace("M70 108H286", "engrave"),
    ]
    rows = (
        ("Q1 选择题 · 数字逻辑", "region", "✓", "micro"),
        ("Q2 填空题 · 补码浮点", "region", "✓", "micro"),
        ("Q3 大题 · MIPS 通路", "plate-alert", "✕", "fault-note"),
        ("Q4 综合 · Cache 映射", "match", "✓", "micro"),
    )
    for idx, (text, style, mark, mstyle) in enumerate(rows):
        y = 118 + idx * 38
        art.extend((
            box(70, y, 174, 28, style, 5),
            label(157, y + 18, text, "micro"),
            box(252, y, 34, 28, style, 5),
            label(269, y + 18, mark, mstyle),
        ))
    art.extend((
        box(70, 276, 216, 32, "match", 6),
        label(178, 297, "SCORE  92 / 100  PTS", "small"),
        # Upper-right: 5-axis chapter mastery radar chart
        box(314, 78, 268, 146, "plate", 8),
        label(448, 98, "CHAPTER MASTERY RADAR", "micro"),
        trace("M326 108H570", "engrave"),
        # Outer & inner pentagons centered at (448, 166)
        trace("M448 118L494 151L476 205L420 205L402 151Z", "bus"),
        trace("M448 142L471 158L462 185L434 185L425 158Z", "engrave"),
        trace("M448 166V118M448 166L494 151M448 166L476 205M448 166L420 205M448 166L402 151", "engrave"),
        # Mastery data polygon
        '<polygon class="art-region" points="448,124 486,154 468,196 429,192 408,153" fill-opacity=".65"/>',
        signal("M448 124L486 154L468 196L429 192L408 153Z", "data"),
        dot(448, 124, 3.5, "active-pin"), dot(486, 154, 3.5, "active-pin"),
        dot(468, 196, 3.5, "gold"), dot(429, 192, 3.5, "fault-pin"), dot(408, 153, 3.5, "active-pin"),
        label(448, 114, "LOGIC", "micro"), label(518, 154, "MIPS", "micro"),
        label(500, 212, "CPU", "micro"), label(394, 212, "CACHE", "micro"), label(376, 154, "I/O", "micro"),
        # Lower-right: Wrong-question retest & Markdown export loop
        box(314, 236, 268, 84, "plate", 8),
        label(448, 255, "WRONG BOOK · RETEST PIPELINE", "micro"),
        box(326, 268, 70, 36, "plate-alert", 5), label(361, 290, "错题本", "micro"),
        box(414, 268, 68, 36, "region", 5), label(448, 290, "重练", "micro"),
        box(500, 268, 70, 36, "match", 5), label(535, 290, ".MD 导出", "micro"),
        signal("M396 286h18", "fault"), signal("M482 286h18", "data"),
        # Bottom legend
        trace("M58 334H582", "engrave"),
        box(94, 344, 452, 26, "legend", 6),
        dot(112, 357, 4, "legend-ok"),
        label(328, 362, "4 套全真模考 · 章节雷达图 · 错题本重练 · MD 导出", "caption"),
    ))
    return "".join(art)


def review_pencil():
    art = [
        label(320, 52, "A4 SKETCH BOOK / RECALL & CHECK MODE"),
        trace("M58 66H582", "engrave"),
        # Left A4 sheet: Blank Recall Mode (dashed skeletons)
        box(58, 78, 246, 242, "plate", 8),
        box(72, 90, 92, 22, "chip", 4), label(118, 105, "A4 · 默写模式", "micro"),
        dot(286, 100, 3.5, "pin"), dot(286, 114, 3.5, "pin"),
        trace("M72 120H290", "engrave"),
        # Dashed datapath boxes to fill in
        '<rect class="art-bus" x="76" y="134" width="54" height="44" rx="5"/>',
        label(103, 160, "PC ?", "micro"),
        '<rect class="art-bus" x="150" y="134" width="58" height="44" rx="5"/>',
        label(179, 160, "ALU ?", "micro"),
        '<rect class="art-bus" x="228" y="134" width="58" height="44" rx="5"/>',
        label(257, 160, "REG ?", "micro"),
        trace("M130 156h20M208 156h20", "bus"),
        # Dashed waveform grid to sketch
        trace("M76 212H286M76 244H286M76 276H286", "bus"),
        label(181, 204, "SKETCH TIMING & FSM", "micro"),
        box(76, 290, 210, 18, "chip", 4), label(181, 303, "BLANK WORKSHEET · 6 PAGES", "micro"),
        # Center dual-mode toggle signal
        signal("M304 198H336", "signal"),
        dot(320, 198, 11, "match"), label(320, 202, "⇄", "small"),
        # Right A4 sheet: Check / Answer Mode (completed solid schematics)
        box(336, 78, 246, 242, "plate", 8),
        box(350, 90, 92, 22, "match", 4), label(396, 105, "A4 · 核对模式", "micro"),
        box(504, 90, 64, 22, "region", 4), label(536, 105, "PRINT ✓", "micro"),
        trace("M350 120H568", "engrave"),
        # Completed datapath with ALU + control signal
        box(354, 134, 54, 44, "region", 5), label(381, 160, "PC", "small"),
        trace("M428 134L480 144V168L428 178V163L439 156L428 149z", "match"),
        label(456, 160, "ALU", "micro"),
        box(506, 134, 58, 44, "region", 5), label(535, 160, "REG", "small"),
        signal("M408 156h20", "data"), signal("M480 156h26", "data"),
        signal("M535 178v16H381v-16", "signal"),
        # Completed waveform & FSM answer
        signal("M356 236h26v-16h26v16h26v-16h26v16h26v-16h26v16h44", "data"),
        dot(382, 220, 3, "gold"), dot(434, 220, 3, "gold"), dot(486, 220, 3, "gold"),
        box(354, 254, 210, 24, "region", 4), label(459, 270, "CTRL: RegWr=1 · ALUSrc=0", "micro"),
        box(354, 290, 210, 18, "match", 4), label(459, 303, "ANSWER KEY · VERIFIED ✓", "micro"),
        # Bottom legend
        trace("M58 334H582", "engrave"),
        box(94, 344, 452, 26, "legend", 6),
        dot(112, 357, 4, "legend-ok"),
        label(328, 362, "6 页 A4 默写册 · 数据通路/波形/FSM · 默写/核对双模式", "caption"),
    ]
    return "".join(art)


LAB_ART = {
    "tcp_reliable_transport": tcp_transport,
    "mysql_bplus_tree": mysql_bplus_tree,
    "java_thread_pool": java_thread_pool,
    "docker_network": docker_network,
    "heat_station_dataflow": heat_station_dataflow,
    "docker_storage": docker_storage,
    "student_course_transactions": student_course_transactions,
    "spring_boot_heartbeat_events": spring_boot_heartbeat_events,
    "mybatis_performance": mybatis_performance,
    "mqtt_pubsub": mqtt_pubsub,
    "cloud_migration": cloud_migration,
    "algo_dp_combination_permutation": algo_dp_combination_permutation,
    "algo_kmp_matching": algo_kmp_matching,
    "algo_floyd_shortest_path": algo_floyd_shortest_path,
    "agent_four_group_experiment": agent_four_group_experiment,
    1: cmos, 2: karnaugh, 3: clock_fsm, 5: prefix_tree, 6: mips, 7: pipeline, 8: cache,
    9: review_mips, 10: review_wave, 11: review_exam, 12: review_pencil,
    "llm_stream_recovery": stream_recovery,
    "review_planner_simulation": review_planner,
    "mysql_mvcc_concurrency": mysql_concurrency,
    "nginx_502_troubleshooting": nginx_troubleshooting,
}


def lab_art(key, *, base="shared"):
    cover_file = LAB_COVERS / f"{key}.webp"
    if cover_file.is_file():
        width, height = _lab_cover_dimensions(cover_file)
        src = f"{base.rstrip('/')}/lab-covers/{quote(str(key))}.webp"
        return (f'<img class="lab-cover-img" src="{escape(src, quote=True)}"'
                f' width="{width}" height="{height}" alt="" loading="lazy" decoding="async">')
    illustration = LAB_ART.get(key)
    return cover(f"lab-{key}", illustration()) if illustration else ""


CASE_ICONS = {
    "Client": "M-17-12h34v22h-34zM-11-6l5 5-5 5M0 4h10M-8 16H8",
    "JAR": "M-16-8L0-16 16-8V10L0 18-16 10ZM-16-8L0 0 16-8M0 0V18M-8-12L8-4",
    "JSON 码点": "M-4-13H-8L-11-10V-4L-16 0-11 4V10L-8 13H-4M4-13H8L11-10V-4L16 0 11 4V10L8 13H4",
    "Swagger": "M-17-12h34v24h-34zM-17-5H17M-10-9h3m3 0h3M-11 1l-3 3 3 3M11 1l3 3-3 3M3-1l-6 10",
    "Spring Boot": "M-17 5h7l6-13 8 20 7-12h6M-17-12v24h34",
    "SSE Stream": "M-19-9h8l4 4h7m-19 6H3l6-6h10M13-9l6 4-6 4M-19 11h25l5-5h8",
    "AI 判分": "M-15-12h30v24h-30zM-9-5h18M-9 2h11M-9 8h7",
    "人工改判": "M-14-12h28v24h-28zM-8 0l6 6L8-5",
    "复习排期": "M-15-10h30v23h-30zM-15-3h30M-8-14v8m16-8v8M-8 4h4m4 0h4m4 0h3",
    "校园网": "M-7-14H7v10H-7zM0-4v6m-12 0h24m-12 0v4M-12 2v4m24-4v4M-17 6h10v8h-10zM-5 6H5v8H-5zM7 6h10v8H7z",
    "阿里云 ECS": "M-11 12a7 7 0 0 1-2-14 11 11 0 0 1 21-3 8.5 8.5 0 0 1 3 17ZM-8 4H8m-4-3 4 3-4 3",
    "上线验收": "M-7-12h-6v27h26v-27H7M-7-15H7v6H-7zM-7 2l4 4L7-4M-7 10H7",
    "Seed SQL": "M-13-16h17l9 9v23h-26zM4-16v9h9M-8 0H8M-8 6H8M-8 12h8",
    "Rollback": "M-13-4a14 14 0 1 1 4 15M-13-13v9h9",
    "Nginx 502": "M-15-12h30v24h-30zM-8 6V-6l16 12V-6M-20-5h5m-5 10h5M15-5h5m-5 10h5",
    "Nginx": "M-15-12h30v24h-30zM-8 6V-6l16 12V-6M-20-5h5m-5 10h5M15-5h5m-5 10h5",
    "Docker": "M-18 0h36l-4 8-7 5H-9l-7-6zM-12 0v-6h6v6m0 0v-6h6v6m0 0v-6h6v6m-6-6v-6h6v6m12 6v-6l4 2",
    "MQTTX": "M-17-12h34v24h-34zM-11 5v-10l6 6 6-6v10m4-9h7m-4 0v9",
    "WebSocket": "M-16-6H16M10-12l6 6-6 6M16 8H-16m6-6l-6 6 6 6",
    "EMQX": "M0-12L14 9H-14ZM0-12V0M-14 9L0 0 14 9",
    "Jetson": "M-10-10h20v20h-20zM-4-4h8v8h-8zM-15-5h5m-5 10h5M10-5h5m-5 10h5M-5-15v5m10-5v5M-5 10v5m10-5v5",
    "云端平台": "M-11 10a7 7 0 0 1-2-13 10 10 0 0 1 20-2 7.5 7.5 0 0 1 2 15ZM-6 3h12M0-2v8",
    "PLC / RTU": "M-14 8a14 14 0 1 1 28 0ZM0 8l7-9M-9 2h3m12 0h3",
    "业务订阅": "M-16-10h32v20h-32zM-16-10L0 2 16-10M-8 10h16",
    "MinIO": "M-12-8h24l-3 20h-18zM-7-8a7 6 0 0 1 14 0M-7 1h14",
    "边缘截图": "M-15-8h8l3-4h8l3 4h8v18h-30zM-5 1a5 5 0 1 0 10 0a5 5 0 1 0-10 0",
    "S3 持久化": "M-14-11h28v7h-28zM-14-2h28v7h-28zM-14 7h28v7h-28zM8-7h2M8 2h2M8 11h2",
    "摄像头": "M-16-9h21v18h-21zM5-3l11-6v18L5 3M-10 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0",
    "SRS": "M-6-10l16 10-16 10zM-14-7a12 12 0 0 0 0 14M-19-11a18 18 0 0 0 0 22",
    "HLS 播放": "M-16-11h32v16h-32zM-4-7l9 4-9 4zM-16 10h9m4 0h8m4 0h7",
    "systemd": "M0-6a6 6 0 1 0 0 12a6 6 0 1 0 0-12M0-14v4M0 10v4M-14 0h4M10 0h4M-10-10l3 3M7 7l3 3M10-10l-3 3M-7 7l-3 3",
    "Vue 3": "M-16-11L0 14 16-11h-6L0 4-10-11ZM-7-11L0 0 7-11",
    "v-model": "M-15-5H15M9-10l6 5-6 5M15 6H-15m6-5-6 5 6 5",
    "组件状态": "M-6-13h12v8H-6zM-16 5h11v8h-11zM5 5h11v8H5zM0-5v5m-10 0h20v5m-20-5v5",
    "表单输入": "M-17-9h34v18h-34zM-11-4v8M-6 0h16",
    "数据校验": "M0-14l13 4v10c0 8-5 12-13 15-8-3-13-7-13-15v-10zM-5 1l4 4 7-8",
    "API 请求": "M-16-10h22v20h-22zM-11-3h12M-11 3h8M6 0h11m-4-4 4 4-4 4",
    "GitHub Pages": "M0-13a13 13 0 1 0 0 26a13 13 0 1 0 0-26M-13 0h26M0-13c5 4 5 22 0 26M0-13c-5 4-5 22 0 26",
    "多路后端": "M-16 0h12M-4 0l10-10h10M-4 0h20M-4 0l10 10h10M13-13l3 3-3 3M13-3l3 3-3 3M13 7l3 3-3 3",
    "选课规则": "M-14-12h28v24h-28zM-9-6h18M-9 0h18M-9 6h11M6 4l3 3 5-5",
    "权限模型": "M-10-2h20v14h-20zM-6-2v-5a6 6 0 0 1 12 0v5M0 3v4",
    "成绩管理": "M-16 11h32M-12 11V1h6v10M-3 11V-7h6v18M6 11V-12h6v23",
    "SQL 查询": "M-3-2a9 9 0 1 0 0-.1zM4 4l10 10M-8-2h6",
    "执行计划": "M-6-13h12v7H-6zM-16 6h10v7h-10zM6 6h10v7H6zM0-6v6M-11 6V0h22v6",
    "Mapper": "M-8-7l-7 7 7 7M8-7l7 7-7 7M3-10l-6 20",
    "MyBatis": "M-16-10h32v6h-32zM-16 0h32v6h-32zM-16 10h20v4h-20zM10 10l6 2-6 2",
    "Wrapper": "M-15-11h30L4 1v10l-8 3V1z",
    "乐观锁": "M-10-1h20v13h-20zM-6-1v-5a6 6 0 0 1 12 0v5M-4 5l3 3 5-5",
    "N+1 查询": "M-14-6h22l-4-4m4 4-4 4M14 6H-8l4-4m-4 4 4 4M-15 0h30",
    "JOIN / IN": "M-5 0a9 9 0 1 0 0 .1zM5 0a9 9 0 1 0 0 .1z",
    "索引扫描": "M-5-13h10v6H-5zM-16-1h9v6h-9zM7-1h9v6H7zM-16 9h32M0-7v6m-11 0V-4h22v3",
    "动态 SQL": "M0-13L13 0 0 13-13 0ZM-5 0h10M0-5v10",
    "分层边界": "M-16-11h32v6h-32zM-16-3h32v6h-32zM-16 5h32v6h-32z",
    "事务控制": "M-12 0a12 12 0 0 1 22-6m2 0v-6m0 6h-6M12 0a12 12 0 0 1-22 6m-2 0v6m0-6h6",
    "对象链接": "M-3 3l6-6M-9 1l-3 3a5 5 0 0 0 7 7l3-3M9-1l3-3a5 5 0 0 0-7-7l-3 3",
    "依赖排查": "M-14-10h10v8h-10zM4-10h10v8H4zM-5 4h10v8H-5zM-4-6h8M0-6v10",
    "API 契约": "M-13-13h18l8 8v18h-26zM5-13v8h8M-7 0h14M-7 6h10",
    "日志追踪": "M-15-10h18M-15-3h14M-15 4h10M6 3a6 6 0 1 0 0-.1zM10 8l6 6",
    "任务拆解": "M-15-11h12v22h-12zM3-11h12v10H3zM3 3h12v8H3zM-11-5h4m-4 5h4",
    "Agent": "M0-13L12-6v12L0 13-12 6V-6zM0-5a5 5 0 1 0 0 10a5 5 0 1 0 0-10",
    "四组对照": "M-14-12h11v10h-11zM3-12h11v10H3zM-14 2h11v10h-11zM3 2h11v10H3z",
    "23 项评测": "M-14-12h28v24h-28zM-9-4l3 3 5-5M-9 5l3 3 5-5M4-3h5M4 6h5",
    "主干会话": "M-15-11h30v17h-18l-7 6v-6h-5zM-9-4h18M-9 1h12",
    "会话分支": "M-8-12v24M-8 0c0-6 16-4 16-10M-8 10a3 3 0 1 0 0 .1M-8-10a3 3 0 1 0 0 .1M8-10a3 3 0 1 0 0 .1",
    "证据决策": "M0-13v25M-12-6h24M-12-6l-4 9h8zM12-6l-4 9h8zM-7 12h14",
    "WSL2": "M-17-12h34v24h-34zM-11-4l5 4-5 4M-1 4h10",
    "CLI 工具": "M-16-11h32v22h-32zM-10-3l5 4-5 4M-1 5h8M-16-5h32",
    "环境联调": "M-15 0h9M6 0h9M-6-6v12M6-6v12M-6-3h12M-6 3h12",
    "Linux": "M-15-12h30v24h-30zM-9-3l4 3-4 3M-1 3h8M-15-6h30",
    "APT / RPM": "M0-14L14-7V7L0 14-14 7V-7ZM-14-7L0 0 14-7M0 0V14",
    "Windows": "M-13-11h11v9h-11zM2-11h11v9H2zM-13 2h11v9h-11zM2 2h11v9H2z",
    "系统服务": "M-14-10h28v8h-28zM-14 2h28v8h-28zM8-6h2M8 6h2M-8-6h8M-8 6h8",
    "Ubuntu": "M0-10a10 10 0 1 0 0 20a10 10 0 1 0 0-20M0-13a3 3 0 1 0 0 .1M-11 6a3 3 0 1 0 0 .1M11 6a3 3 0 1 0 0 .1",
    "容器运行": "M-15-10h30v20h-30zM-4-5l10 5-10 5z",
    "GHCR": "M-15-11h30v7h-30zM-15-2h30v7h-30zM-15 7h30v5h-30zM-9-7h8M-9 2h12",
    "版本回退": "M-12-3a12 12 0 1 1 3 13M-12-11v8h8M0-4v6l5 3",
    "RTMP 推流": "M-16 6h7l4-10 5 16 4-8h6M10-8l6 4-6 4",
    "WebRTC": "M-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0M-12-7a11 11 0 0 0 0 14M12-7a11 11 0 0 1 0 14",
    "隔离恢复": "M-13-12h26v24h-26zM-13-4h26M-5 4l4 4 7-7",
}


def case_icon(name, x, alert, y=82):
    style = "fault" if alert else "data"
    if name in {"MySQL", "H2"}:
        icon = (trace("M-15-8v17a15 5 0 0 0 30 0V-8M-15 0a15 5 0 0 0 30 0", style)
                + f'<ellipse class="art-{style}" cy="-8" rx="15" ry="5"/>')
    elif name == "Retry-After":
        icon = dot(0, 0, 14, "comparator") + trace("M0-8V1l6 4", style)
    else:
        icon = trace(CASE_ICONS.get(name, "M-14-8h28v16h-28zM-7 0H7"), style)
    return f'<g transform="translate({x} {y})">{icon}</g>'


def case_nginx_502():
    art = [
        # Left: Client
        box(72, 44, 104, 110, "plate", 8),
        label(124, 64, "CLIENT", "small"),
        box(84, 74, 80, 28, "chip", 5), label(124, 92, "GET /api", "micro"),
        box(84, 110, 80, 30, "plate-alert", 5), label(124, 129, "502 → 200", "fault-note"),
        # Center: Nginx Proxy (Disk v2 vs Worker v1 + Loopback trap)
        box(206, 44, 170, 110, "plate", 8),
        label(291, 64, "NGINX PROXY", "small"),
        box(218, 74, 68, 38, "region", 5), label(252, 88, "DISK", "micro"), label(252, 105, "v2", "small"),
        box(296, 74, 68, 38, "plate-alert", 5), label(330, 88, "WORKER", "micro"), label(330, 105, "v1", "fault-note"),
        box(218, 120, 146, 24, "plate-alert", 5), label(291, 136, "127.0.0.1 ✕ LOOPBACK", "micro"),
        # Right: Docker Bridge boundary + Spring Boot
        trace("M408 40H568V158H408Z", "bus"),
        label(488, 57, "DOCKER BRIDGE", "micro"),
        box(422, 68, 132, 46, "region", 6), label(488, 86, "SPRING BOOT", "small"), label(488, 104, "TCP :8080", "micro"),
        box(422, 122, 132, 24, "match", 5), label(488, 138, "RELOAD → 200", "micro"),
        # Forward + Fault + Recovered signals
        signal("M176 88H206", "data"),
        trace("M199 84l7 4-7 4", "data"),
        signal("M376 88H422", "fault"),
        dot(396, 88, 8, "fault-pin"),
        trace("M393 85l6 6m0-6-6 6", "fault"),
        signal("M422 134H376", "data"),
        trace("M383 130l-7 4 7 4", "data"),
        signal("M206 134H176", "data"),
        trace("M183 130l-7 4 7 4", "data"),
        # Bottom legend
        box(114, 176, 412, 34, "legend", 7),
        dot(134, 193, 4.5, "legend-fault"),
        label(328, 198, "分层定位 502 · 容器网桥与 Worker 重载", "caption"),
    ]
    return "".join(art)


def case_heartbeat_regression():
    art = [
        # Left: Heartbeat ECG Oscilloscope
        box(72, 42, 152, 118, "plate", 8),
        label(148, 62, "HEARTBEAT ECG", "small"),
        box(84, 72, 128, 46, "chip", 5),
        signal("M90 96h16l7-14 8 24 8-15 6 5h18l7-14 8 24 8-15 6 5h16", "data"),
        box(84, 126, 128, 22, "region", 4), label(148, 141, "TTL 10s · ONLINE", "micro"),
        # Center: A9 & B10 Regression Switches
        box(244, 42, 156, 54, "plate", 7),
        label(322, 60, "A9 定时扫描幂等", "micro"),
        box(254, 68, 56, 20, "plate-alert", 4), label(282, 82, "DUP ×4", "micro"),
        trace("M312 78h12m-4-3 4 3-4 3", "data"),
        box(328, 68, 62, 20, "match", 4), label(359, 82, "FIX ×1", "micro"),
        box(244, 106, 156, 54, "plate-alert", 7),
        label(322, 124, "B10 事件接口缺陷", "micro"),
        box(254, 132, 136, 20, "chip", 4), label(322, 146, "createAlarm=false", "micro"),
        # Right: H2 Alarm Stack Bar Chart
        box(420, 42, 148, 118, "plate", 8),
        label(494, 62, "H2 告警回归", "small"),
        box(436, 84, 22, 50, "plate-alert", 3),
        box(464, 96, 22, 38, "plate-alert", 3),
        box(492, 106, 22, 28, "plate-alert", 3),
        box(526, 78, 26, 56, "match", 3),
        trace("M430 134H558", "engrave"),
        label(494, 150, "BEFORE  |  AFTER", "micro"),
        # Connectors
        signal("M224 70H244", "data"),
        signal("M224 132H244", "fault"),
        signal("M400 70H420", "data"),
        signal("M400 132H420", "fault"),
        # Bottom legend
        box(114, 176, 412, 34, "legend", 7),
        dot(134, 193, 4.5, "legend-ok"),
        label(328, 198, "离线检测 · A9 重复告警 · B10 参数回归", "caption"),
    ]
    return "".join(art)


def case_course_transactions():
    art = [
        # Left: Dual-Session Concurrent Lock Timeline
        box(72, 42, 236, 118, "plate", 8),
        label(190, 61, "并发停招时序 · MAJ-01", "small"),
        label(94, 92, "TX A", "micro"),
        box(116, 75, 114, 24, "region", 4), label(173, 91, "X-LOCK #101", "micro"),
        box(238, 75, 58, 24, "match", 4), label(267, 91, "COMMIT", "micro"),
        trace("M234 68V148", "signal"),
        dot(234, 87, 3.5, "gold"),
        label(94, 134, "TX B", "micro"),
        box(144, 117, 86, 24, "chip", 4), label(187, 133, "WAIT LOCK", "micro"),
        box(238, 117, 58, 24, "plate-alert", 4), label(267, 133, "400 ✕", "fault-note"),
        # Center-Right: Audit FK Rollback
        box(326, 42, 118, 118, "plate-alert", 8),
        label(385, 62, "外键回滚", "small"),
        trace("M373 92a14 14 0 1 1 5 13M373 82v10h10", "fault"),
        label(385, 128, "STU-07", "fault-note"),
        label(385, 146, "UNDO ALL", "micro"),
        # Far-Right: Real MySQL Verification Counters
        box(462, 42, 106, 118, "plate", 8),
        label(515, 61, "实库验收", "small"),
        box(472, 70, 86, 36, "region", 5), label(515, 84, "student", "micro"), label(515, 100, "+0 ROW", "small"),
        box(472, 114, 86, 36, "region", 5), label(515, 128, "audit_log", "micro"), label(515, 144, "0 ROW", "small"),
        # Connectors
        signal("M308 100H326", "signal"),
        signal("M444 100H462", "data"),
        # Bottom legend
        box(114, 176, 412, 34, "legend", 7),
        dot(134, 193, 4.5, "legend-ok"),
        label(328, 198, "并发停招行锁 · 外键审计回滚 · 实库验证", "caption"),
    ]
    return "".join(art)


def case_llm_stream_recovery():
    art = [
        # Left Top: SSE Chunk Stream
        box(72, 42, 156, 76, "plate", 8),
        label(150, 61, "SSE CHUNKS", "small"),
        box(82, 72, 30, 34, "region", 4), label(97, 94, "01", "micro"),
        box(116, 72, 30, 34, "region", 4), label(131, 94, "02", "micro"),
        box(150, 72, 30, 34, "match", 4), label(165, 94, "03", "micro"),
        box(184, 72, 30, 34, "plate-alert", 4), label(199, 94, "✕", "fault-note"),
        # Left Bottom: 429 Retry-After Backoff
        box(72, 130, 156, 32, "plate-alert", 7),
        label(150, 150, "429 · Retry-After", "micro"),
        signal("M150 130V118", "signal"),
        trace("M146 123l4-5 4 5", "signal"),
        # Center: Commit Gate
        box(256, 56, 122, 90, "plate", 8),
        label(317, 77, "提交门禁", "small"),
        box(274, 88, 86, 26, "match", 5), label(317, 105, "DONE + TEXT", "micro"),
        label(317, 133, "完整性校验", "micro"),
        # Right Top: Clean History Commit
        box(412, 42, 156, 56, "region", 7),
        label(490, 61, "HISTORY · COMMIT", "micro"),
        box(426, 70, 128, 8, "match", 3),
        box(426, 82, 92, 8, "chip", 3),
        # Right Bottom: Rollback Discard
        box(412, 106, 156, 56, "plate-alert", 7),
        label(490, 127, "ROLLBACK · 丢弃", "fault-note"),
        label(490, 148, "0 DIRTY HISTORY", "micro"),
        # Signals
        signal("M228 84H256", "data"),
        trace("M249 80l7 4-7 4", "data"),
        signal("M256 128l-10 18H228", "fault"),
        signal("M378 80H412", "data"),
        trace("M405 76l7 4-7 4", "data"),
        signal("M378 122H412", "fault"),
        trace("M405 118l7 4-7 4", "fault"),
        # Bottom legend
        box(114, 176, 412, 34, "legend", 7),
        dot(134, 193, 4.5, "legend-ok"),
        label(328, 198, "SSE 断流回滚 · 零脏历史 · 429 退避重试", "caption"),
    ]
    return "".join(art)


CASE_CUSTOM_ART = {
    "nginx_502": case_nginx_502,
    "heartbeat_regression": case_heartbeat_regression,
    "course_transactions": case_course_transactions,
    "llm_stream_recovery": case_llm_stream_recovery,
}


def case_art(index, diagram):
    custom = CASE_CUSTOM_ART.get(diagram.get("kind"))
    if custom:
        return cover(f"case-{index}", custom(), height=248, variant="case")
    nodes = diagram["nodes"]
    fault = diagram.get("break")
    xs = (133, 320, 507)
    art = []
    for i, x in enumerate(xs[:-1]):
        start, end = x + 64, xs[i + 1] - 64
        art.append(trace(f"M{start} 91h12l9 9h{end-start-21}", "trunk"))
        if i == fault:
            mid = (start + end) / 2
            art.extend((signal(f"M{start} 91h12l8 8h{mid-start-31}", "fault"),
                        trace(f"M{mid+11} 100H{end}", "bus"), dot(mid, 100, 10, "fault-pin"),
                        trace(f"M{mid-3} 97l6 6m0-6l-6 6", "fault")))
        else:
            art.extend((signal(f"M{start} 91h12l9 9h{end-start-21}", "data"),
                        trace(f"M{end-8} 95l7 5-7 5", "data")))
    for i, (x, name) in enumerate(zip(xs, nodes)):
        alert = name == "Nginx 502" or diagram.get("alert") == i
        art.extend((trace(f"M{x-53} 49h106l11 11v65l-11 11h-106l-11-11v-65z", "plate-alert" if alert else "plate"),
                    trace(f"M{x-51} 59h19m64 67h19", "inlay"),
                    box(x - 24, 61, 48, 43, "chip", 6), case_icon(name, x, alert),
                    dot(x - 64, 100, 3, "pin"), dot(x + 64, 91, 3, "fault-pin" if alert else "active-pin"),
                    trace(f"M{x} 137v13l{10 if i == 0 else -10 if i == 2 else 0} 10", "bus"),
                    label(x, 123, name, "node")))
    art.extend((trace("M143 160H497", "bus"), dot(143, 160, 3, "via"), dot(497, 160, 3, "via"),
                box(114, 175, 412, 36, "legend", 7),
                dot(134, 193, 4.5, "legend-ok" if fault is None else "legend-fault"),
                label(328, 199, diagram["caption"], "caption")))
    return cover(f"case-{index}", "".join(art), height=248, variant="case")
