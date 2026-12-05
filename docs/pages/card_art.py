"""Inline SVG illustrations for the computing labs and engineering case cards."""

from html import escape


def hero_topology():
    return """<svg class="hero-topology" viewBox="0 0 396 84" role="img"
      aria-label="知识闭环：从底层原理，经交互仿真，走向工程实战">
      <defs>
        <linearGradient id="hero-node-glass" x2="0" y2="1">
          <stop class="hero-glass-light"/><stop class="hero-glass-shade" offset="1"/>
        </linearGradient>
        <pattern id="hero-diagram-grid" width="12" height="12" patternUnits="userSpaceOnUse">
          <circle class="hero-diagram-dot" cx="2" cy="2" r=".9"/>
        </pattern>
        <clipPath id="hero-diagram-wires">
          <path d="M122 34h21v16h-21zM253 34h21v16h-21z"/>
        </clipPath>
      </defs>
      <path fill="url(#hero-diagram-grid)" d="M0 0h396v84H0z"/>
      <path class="hero-diagram-etch" d="M16 10h82l5 5h190l5-5h82M16 74h82l5-5h190l5 5h82"/>
      <path class="hero-diagram-wire" d="M122 42h20m-6-4 5 4-5 4M253 42h20m-6-4 5 4-5 4"/>
      <path class="hero-diagram-pulse" clip-path="url(#hero-diagram-wires)" pathLength="100" d="M122 42H274"/>
      <g>
        <rect class="hero-diagram-node" x="12" y="23" width="110" height="38" rx="8"/>
        <rect class="hero-diagram-node" x="143" y="23" width="110" height="38" rx="8"/>
        <rect class="hero-diagram-node" x="274" y="23" width="110" height="38" rx="8"/>
        <path class="hero-diagram-icon" d="M19 39l8-4 8 4-8 4zM19 44l8 4 8-4M19 49l8 4 8-4
          M150 47h4l3-9 4 12 3-8h4M282 38h15v12h-15zM286 43l3 3 5-5"/>
        <text x="79" y="47">底层原理</text>
        <text x="210" y="47">交互仿真</text>
        <text x="341" y="47">工程实战</text>
      </g>
    </svg>"""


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


def cover(key, content, height=400, variant="lab"):
    background, board, glow, glass, grid = (f"cover-{key}-{part}" for part in ("stone", "board", "glow", "glass", "grid"))
    bottom = height - 18
    face = f"M36 18H604L622 36V{bottom-18}L604 {bottom}H36L18 {bottom-18}V36Z"
    edge = (f"M42 28H131M509 28H598L612 42V55M612 {bottom-55}V{bottom-24}L598 {bottom-10}H568"
            f"M70 {bottom-10}H42L28 {bottom-24}V{bottom-51}")
    pads = "".join(
        dot(x, y, 4, "via") + dot(x, y, 1.4, "via-hole")
        for x, y in ((34, 38), (606, 38), (34, bottom - 20), (606, bottom - 20))
    )
    side_traces = "".join(
        trace(f"M{x} 58V{y-12}l{bend} 12v{bottom-y-20}", "etch")
        + dot(x, 58, 2.6, "via") + dot(x + bend, bottom - 20, 2.6, "via")
        for x, y, bend in ((36, height * .51, 12), (44, height * .40, 13),
                           (604, height * .47, -12), (596, height * .61, -13))
    )
    return (f'<svg class="card-illustration art-{variant}-cover" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {height}"'
            f' aria-hidden="true" focusable="false" style="--art-glass:url(#{glass});--art-board:url(#{board})">'
            f'<defs><linearGradient id="{background}" x2="1" y2="1" gradientUnits="objectBoundingBox">'
            '<stop class="art-stone-light"/><stop class="art-stone-shade" offset="1"/></linearGradient>'
            f'<linearGradient id="{board}" x2="1" y2="1" gradientUnits="objectBoundingBox">'
            '<stop class="art-board-light"/><stop class="art-board-shade" offset="1"/></linearGradient>'
            f'<radialGradient id="{glow}" cx=".36" cy=".16" r=".86" gradientUnits="objectBoundingBox">'
            '<stop class="art-glow-start"/><stop class="art-glow-end" offset="1"/></radialGradient>'
            f'<linearGradient id="{glass}" x2=".9" y2="1" gradientUnits="objectBoundingBox">'
            '<stop class="art-glass-light"/><stop class="art-glass-shade" offset="1"/></linearGradient>'
            f'<pattern id="{grid}" width="24" height="24" patternUnits="userSpaceOnUse">'
            '<path class="art-grid-line" d="M0 24V0H24"/><circle class="art-grid-dot" r="1.4"/></pattern></defs>'
            f'<path fill="url(#{background})" d="M0 0H640V{height}H0z"/>'
            f'{trace(face, "frame")}<path fill="url(#{glow})" d="{face}"/>'
            f'<path fill="url(#{grid})" d="{face}"/>'
            f'{trace(edge, "edge")}{side_traces}{pads}'
            f'<g class="art-schematic">{content}</g></svg>')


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
    art = [trace("M203 80H440M245 80V115M395 80V115M245 157V198H395V157"),
           trace("M320 198H500M320 198V216M320 253V269M320 306V328"),
           trace("M300 328H340M307 335H333M314 342H326"),
           label(320, 67, "VDD"), label(509, 203, "Y"), dot(320, 198, 5, "gold"),
           label(151, 125, "PUN", "small"), label(151, 257, "PDN", "small")]
    for x, top, gate, p_channel in ((245, 115, "A", True), (395, 115, "B", True),
                                    (320, 213, "A", False), (320, 266, "B", False)):
        y = top + 6
        art.append(box(x - 57, y - 6, 82, 39, "plate", 7))
        art.append(trace(f"M{x} {y-5}v11h-13v15h13v15 M{x-13} {y+6}v15 M{x-23} {y+3}v21", "transistor"))
        if p_channel:
            art.append(dot(x - 28, y + 13, 4, "comparator"))
        art.append(trace(f"M{x-53} {y+13}H{x-32 if p_channel else x-23}", "transistor"))
        art.append(label(x - 43, y + 7, gate, "small"))
    art.extend((signal("M203 80H395V115"), signal("M395 157V198H500"),
                dot(500, 198, 5, "active-pin"), trace("M191 139H171V127", "bus"), trace("M260 233H172V260", "bus")))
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
    art = [label(320, 75, "MIPS · 32 BIT")]
    for y, name, fields in (
        (112, "R", (("op", 6), ("rs", 5), ("rt", 5), ("rd", 5), ("shamt", 5), ("funct", 6))),
        (205, "I", (("op", 6), ("rs", 5), ("rt", 5), ("immediate", 16))),
    ):
        x, high = 78, 31
        art.append(label(58, y + 28, name, "small"))
        for field, bits in fields:
            w = bits * 15
            art.extend((box(x, y, w - 3, 53, "region" if field in {"op", "funct", "immediate"} else "chip", 7),
                        label(x+w/2, y+27, field),
                        label(x+w/2, y+45, f"{high}:{high-bits+1}", "small")))
            x, high = x + w, high - bits
    art.extend((signal("M438 258V293H317", "data"), trace("M327 286L317 293L327 300", "data"),
                box(206, 276, 110, 45), label(261, 305, "PC + 4", "small")))
    return "".join(art)


def stream_recovery():
    art = [
        signal("M151 166H184l21 17h35", "data"),
        signal("M388 183H419l21-17h34", "data"),
        signal("M316 223v42h35v21", "fault"),
        signal("M268 310H99V202", "signal"),
        box(61, 121, 90, 81, "plate", 9),
        box(240, 121, 148, 102, "plate", 9),
        box(474, 121, 106, 81, "plate", 9),
        box(268, 286, 143, 47, "plate-alert", 7),
        label(106, 182, "SSE"),
        label(314, 201, "UI BUFFER"),
        label(527, 182, "HISTORY"),
        label(339, 316, "429 · RETRY"),
        label(321, 72, "SSE / TRANSACTION"),
        trace("M80 146h10l7-10 11 19 8-11h16", "data"),
        trace("M263 147h102M263 160h71M263 173h85", "etch"),
        trace("M500 143h51m-51 10h51m-51 10h40", "data"),
    ]
    return "".join(art)


def mysql_concurrency():
    art = [
        label(320, 67, "INNODB / MVCC"),
        box(76, 111, 228, 69, "plate", 9),
        box(76, 236, 228, 69, "plate", 9),
        box(395, 111, 168, 87, "plate", 9),
        box(395, 236, 168, 69, "plate", 9),
        label(190, 139, "CLUSTERED ROW"),
        label(190, 164, "90 / trx 102", "small"),
        label(190, 264, "UNDO U1"),
        label(190, 289, "80 / trx 101", "small"),
        label(479, 146, "READ VIEW"),
        label(479, 172, "RR / RC", "small"),
        label(479, 264, "LOCK GRAPH"),
        label(479, 289, "A → B", "small"),
        signal("M395 145H304", "data"),
        signal("M190 180V236"),
        trace("M181 226L190 236L199 226", "signal"),
    ]
    return "".join(art)


def nginx_troubleshooting():
    return "".join((
        label(320, 68, "NGINX / UPSTREAM"),
        trace("M315 95H449V255H315Z", "etch"),
        signal("M148 172H171M293 172H328M437 172H464", "data"),
        box(49, 129, 99, 86, "plate", 8),
        box(171, 129, 122, 86, "plate", 8),
        box(328, 129, 109, 86, "plate", 8),
        box(464, 129, 124, 86, "plate", 8),
        label(99, 157, "CLIENT"), label(99, 186, "GET", "small"),
        label(232, 157, "NGINX"), label(232, 186, "proxy_pass", "small"),
        label(382, 157, "BRIDGE"), label(382, 186, "Docker", "small"),
        label(526, 157, "SPRING BOOT"), label(526, 186, "TCP :8080", "small"),
        signal("M293 205H310V253H232V216", "fault"),
        trace("M225 225L232 216L239 225", "fault"),
        label(271, 276, "127.0.0.1", "small"),
        signal("M526 215V306H99V215", "data"),
        label(379, 328, "HTTP RESPONSE", "small"),
    ))


LAB_ART = {
    1: cmos, 2: karnaugh, 3: clock_fsm, 5: prefix_tree, 6: mips, 7: pipeline, 8: cache,
    "llm_stream_recovery": stream_recovery,
    "mysql_mvcc_concurrency": mysql_concurrency,
    "nginx_502_troubleshooting": nginx_troubleshooting,
}


def lab_art(key):
    illustration = LAB_ART.get(key)
    return cover(f"lab-{key}", illustration()) if illustration else ""


CASE_ICONS = {
    "Client": "M-17-12h34v22h-34zM-11-6l5 5-5 5M0 4h10M-8 16H8",
    "JAR": "M-16-8L0-16 16-8V10L0 18-16 10ZM-16-8L0 0 16-8M0 0V18M-8-12L8-4",
    "JSON 码点": "M-4-13H-8L-11-10V-4L-16 0-11 4V10L-8 13H-4M4-13H8L11-10V-4L16 0 11 4V10L8 13H4",
    "Swagger": "M-17-12h34v24h-34zM-17-5H17M-10-9h3m3 0h3M-11 1l-3 3 3 3M11 1l3 3-3 3M3-1l-6 10",
    "Spring Boot": "M-17 5h7l6-13 8 20 7-12h6M-17-12v24h34",
    "SSE Stream": "M-19-9h8l4 4h7m-19 6H3l6-6h10M13-9l6 4-6 4M-19 11h25l5-5h8",
    "Seed SQL": "M-13-16h17l9 9v23h-26zM4-16v9h9M-8 0H8M-8 6H8M-8 12h8",
    "Rollback": "M-13-4a14 14 0 1 1 4 15M-13-13v9h9",
    "Nginx 502": "M-15-12h30v24h-30zM-8 6V-6l16 12V-6M-20-5h5m-5 10h5M15-5h5m-5 10h5",
    "Docker": "M-18 0h36l-4 8-7 5H-9l-7-6zM-12 0v-6h6v6m0 0v-6h6v6m0 0v-6h6v6m-6-6v-6h6v6m12 6v-6l4 2",
    "MQTTX": "M-17-12h34v24h-34zM-11 5v-10l6 6 6-6v10m4-9h7m-4 0v9",
    "WebSocket": "M-16-6H16M10-12l6 6-6 6M16 8H-16m6-6l-6 6 6 6",
    "EMQX": "M0-12L14 9H-14ZM0-12V0M-14 9L0 0 14 9",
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


def case_art(index, diagram):
    nodes = diagram["nodes"]
    fault = diagram["break"]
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
        alert = name == "Nginx 502"
        art.extend((trace(f"M{x-53} 49h106l11 11v65l-11 11h-106l-11-11v-65z", "plate-alert" if alert else "plate"),
                    trace(f"M{x-51} 59h19m64 67h19", "inlay"),
                    box(x - 24, 61, 48, 43, "chip", 6), case_icon(name, x, alert),
                    dot(x - 64, 100, 3, "pin"), dot(x + 64, 91, 3, "fault-pin" if alert else "active-pin"),
                    trace(f"M{x} 137v13l{10 if i == 0 else -10 if i == 2 else 0} 10", "bus"),
                    label(x, 123, name, "node")))
    art.extend((trace("M143 160H497", "bus"), dot(143, 160, 3, "via"), dot(497, 160, 3, "via"),
                box(124, 175, 392, 36, "legend", 7),
                dot(147, 193, 4.5, "legend-ok" if fault is None else "legend-fault"),
                label(331, 199, diagram["caption"], "caption")))
    return cover(f"case-{index}", "".join(art), height=248, variant="case")
