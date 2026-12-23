"""Inline SVG illustrations for the computing labs and engineering case cards."""

from html import escape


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
        label(320, 361, "MySQL Read View 作答样本", "review-heading"),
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
    art = [label(320, 61, "INNODB / B+ TREE"),
           trace("M320 127v40H140v37m180-37v37m0-37h180v37", "bus"),
           signal("M320 127v77", "data"), box(202, 79, 236, 48, "chip"),
           label(320, 109, "03    |    05", "node")]
    for i, x in enumerate((140, 320, 500)):
        art.extend((box(x-80, 204, 160, 83, "region" if i == 1 else "plate"),
                    label(x, 232, "LEAF 0" + str(i+1), "small"),
                    label(x, 265, f"{2*i+1:02}  |  {2*i+2:02}", "node")))
        if i < 2:
            art.append(trace(f"M{x+80} 246h20l-6-6m6 6-6 6", "bus"))
    art.extend((signal("M320 287v34", "data"), box(214, 321, 212, 40, "chip"),
                label(320, 347, "PRIMARY / id=3", "small")))
    return "".join(art)


def java_thread_pool():
    art = [label(320, 58, "JAVA / THREAD POOL"),
           box(64, 142, 105, 76), label(116, 187, "submit", "node"),
           box(208, 100, 157, 164, "region"), label(286, 130, "FIFO"),
           signal("M169 180h39M365 180h34V117h40", "data"),
           trace("M399 180v65h40M399 181h40", "bus"),
           signal("M116 218v112h92", "fault"), box(208, 308, 157, 45, "plate-alert"),
           label(286, 337, "REJECT", "fault-note")]
    for i in range(3):
        art.extend((box(228, 144+37*i, 118, 29, "chip", 4),
                    label(287, 164+37*i, f"TASK 0{i+4}", "small"),
                    box(439, 91+64*i, 136, 52, "plate"),
                    dot(458, 117+64*i, 4, "active-pin"),
                    label(517, 123+64*i, f"WORKER {i+1}", "small")))
    return "".join(art)


def tcp_transport():
    art = [label(320, 56, "TCP / THREE-WAY HANDSHAKE")]
    for x, title in ((125, "CLIENT"), (515, "SERVER")):
        art.extend((box(x - 66, 80, 132, 46, "chip"), label(x, 109, title),
                    trace(f"M{x} 126V330", "bus"), dot(x, 330, 5, "active-pin")))
    for i, text in enumerate(("SYN   Seq 100", "SYN + ACK   Ack 101", "ACK   Ack 501")):
        x, end, direction = (515, 125, 1) if i == 1 else (125, 515, -1)
        y = 157 + i * 64
        art.extend((signal(f"M{x} {y}L{end} {y+32}", "data"),
                    trace(f"M{end+direction*12} {y+24}L{end} {y+32}l{direction*12} 6", "trunk"),
                    label(320, y + 1, text, "node")))
    art.append(label(320, 351, "ESTABLISHED"))
    return "".join(art)


def heat_station_dataflow():
    art = [label(320, 56, "EDGE-CLOUD / 4 PIPELINES"),
           box(58, 126, 124, 140, "plate"), label(120, 160, "JETSON", "node"),
           box(74, 178, 92, 30, "chip", 4), label(120, 198, "PLC / CAM", "small"),
           box(74, 218, 92, 30, "chip", 4), label(120, 238, "MQTT+RTMP", "small"),
           signal("M182 162h54V128h30", "data"), signal("M182 232h54V268h30", "data"),
           box(266, 94, 128, 70, "region"), label(330, 124, "EMQX", "node"), label(330, 146, "1883 MQTT", "small"),
           box(266, 234, 128, 70, "region"), label(330, 264, "SRS", "node"), label(330, 286, "RTMP -> HLS", "small"),
           signal("M394 128h48v42h24", "data"), signal("M394 268h48v-42h24", "data"),
           box(466, 118, 118, 162, "plate"), label(525, 152, "CLOUD", "node"),
           box(482, 170, 86, 28, "chip", 4), label(525, 189, "MySQL", "small"),
           box(482, 206, 86, 28, "chip", 4), label(525, 225, "MinIO", "small"),
           box(482, 242, 86, 28, "chip", 4), label(525, 261, "Nginx", "small"),
           dot(182, 162, 4, "active-pin"), dot(182, 232, 4, "gold"), dot(466, 170, 4, "active-pin")]
    return "".join(art)


def docker_storage():
    art = [label(320, 56, "DOCKER / OVERLAYFS & VOLUMES"),
           box(72, 92, 138, 56, "region"), label(141, 125, "web1 RW", "node"),
           box(242, 92, 138, 56, "plate"), label(311, 125, "web2 RW", "node"),
           signal("M141 214V148", "data"), trace("M311 214V148", "bus"),
           label(196, 188, "COPY-UP", "small"),
           box(72, 214, 308, 48, "chip", 6), label(226, 243, "APP.JAR LAYER (RO)", "small"),
           box(72, 272, 308, 48, "chip", 6), label(226, 301, "JRE ALPINE BASE (RO)", "small"),
           signal("M380 120h76", "data"),
           box(456, 92, 124, 228, "region"), label(518, 134, "VOLUME", "node"),
           box(474, 156, 88, 34, "chip", 4), label(518, 178, "mysql-data", "small"),
           box(474, 206, 88, 34, "chip", 4), label(518, 228, "bind :ro", "small"),
           box(474, 256, 88, 34, "chip", 4), label(518, 278, "PERSIST", "small"),
           dot(141, 214, 4, "gold"), dot(456, 120, 4, "active-pin")]
    return "".join(art)


def student_course_transactions():
    art = [label(320, 56, "COURSE TX / LOCK & ROLLBACK"),
           box(64, 108, 136, 70, "plate"), label(132, 138, "TX A · PAUSE", "small"), label(132, 162, "X-LOCK", "node"),
           box(64, 224, 136, 70, "region"), label(132, 254, "TX B · INSERT", "small"), label(132, 278, "WAIT -> 400", "small"),
           signal("M200 143h56", "data"), signal("M200 259h56v-76", "fault"),
           box(256, 98, 164, 104, "chip", 8), label(338, 132, "major #101", "node"),
           label(338, 164, "FOR UPDATE", "small"), dot(338, 186, 4, "gold"),
           box(256, 224, 164, 78, "plate-alert"), label(338, 256, "UNDO ROLLBACK", "fault-note"),
           label(338, 282, "FK ERR -> 0 ROW", "small"),
           signal("M338 224v-22", "fault"),
           box(460, 128, 120, 140, "region"), label(520, 172, "DB CHECK", "node"),
           label(520, 206, "student = 1", "small"), label(520, 236, "audit = 0", "small"),
           signal("M420 150h40", "data")]
    return "".join(art)


def spring_boot_heartbeat_events():
    art = [label(320, 56, "SPRING BOOT / HEARTBEAT & ALARM"),
           box(58, 102, 136, 66, "region"), label(126, 132, "HEARTBEAT", "node"), label(126, 154, "EDGE-001", "small"),
           box(58, 212, 136, 66, "plate"), label(126, 242, "SCHEDULER", "node"), label(126, 264, "A9 / B10", "small"),
           signal("M194 135h58v45h22", "data"), signal("M194 245h58v-45h22", "fault"),
           box(274, 118, 142, 146, "chip", 8), label(345, 160, "SERVICE", "node"),
           label(345, 192, "IDEMPOTENT", "small"), label(345, 222, "createAlarm", "small"),
           signal("M416 156h50", "data"), signal("M416 226h50", "fault"),
           box(466, 112, 118, 72, "region"), label(525, 144, "DEVICE", "node"), label(525, 166, "ONLINE", "small"),
           box(466, 206, 118, 78, "plate-alert"), label(525, 238, "ALARM", "fault-note"), label(525, 262, "NO DUP ✓", "small")]
    return "".join(art)


def mybatis_performance():
    art = [label(320, 56, "MYBATIS / N+1 VS JOIN & BATCH"),
           box(64, 108, 136, 168, "plate"), label(132, 152, "MYBATIS", "node"),
           label(132, 186, "Mapper", "small"), label(132, 216, "Executor", "small"),
           signal("M200 132h240", "fault"), signal("M200 154h240", "fault"), signal("M200 176h240", "fault"),
           label(320, 124, "N+1: 81 SQL", "fault-note"),
           signal("M200 242h240", "data"),
           label(320, 232, "JOIN / IN: 1-2 SQL", "small"),
           box(440, 108, 136, 168, "region"), label(508, 152, "MYSQL", "node"),
           box(458, 174, 100, 32, "chip", 4), label(508, 195, "student", "small"),
           box(458, 220, 100, 32, "chip", 4), label(508, 241, "clazz", "small"),
           dot(200, 242, 4, "active-pin"), dot(440, 242, 4, "active-pin")]
    return "".join(art)


def mqtt_pubsub():
    art = [label(320, 56, "EMQX / MQTT PUB-SUB ROUTING"),
           box(58, 124, 122, 134, "plate"), label(119, 166, "JETSON", "node"), label(119, 198, "PUB :1883", "small"),
           signal("M180 191h58", "data"),
           box(238, 98, 164, 186, "region"), label(320, 140, "EMQX BROKER", "node"),
           box(258, 160, 124, 30, "chip", 4), label(320, 180, "station/+/data", "small"),
           box(258, 200, 124, 30, "chip", 4), label(320, 220, "station/#", "small"),
           signal("M402 152h58", "data"), signal("M402 224h58", "data"),
           box(460, 118, 122, 68, "plate"), label(521, 158, "SUB · API", "small"),
           box(460, 198, 122, 68, "plate"), label(521, 238, "SUB · ALARM", "small")]
    return "".join(art)


def cloud_migration():
    art = [label(320, 56, "CAMPUS -> ALIYUN ECS MIGRATION"),
           box(58, 108, 146, 178, "plate"), label(131, 146, "CAMPUS", "node"), label(131, 174, "192.0.2.10", "small"),
           box(76, 196, 110, 28, "chip", 4), label(131, 215, "MySQL + API", "small"),
           box(76, 234, 110, 28, "chip", 4), label(131, 253, "EMQX + SRS", "small"),
           signal("M204 176h232", "data"), signal("M204 222h232", "data"),
           box(262, 136, 116, 30, "legend", 5), label(320, 156, "SCP / LOAD", "small"),
           box(436, 108, 146, 178, "region"), label(509, 146, "ALIYUN ECS", "node"), label(509, 174, "198.51.100.20", "small"),
           box(454, 196, 110, 28, "chip", 4), label(509, 215, "SG 80/1883", "small"),
           box(454, 234, 110, 28, "chip", 4), label(509, 253, "6/6 VERIFIED", "small")]
    return "".join(art)


def algo_dp_combination_permutation():
    art = [label(320, 56, "DP / COMBINATION VS PERMUTATION")]
    for i in range(4):
        x = 76 + i * 124
        art.extend((box(x, 128, 106, 62, "region" if i == 3 else "plate"),
                    label(x + 53, 152, f"dp[{i}]", "small"),
                    label(x + 53, 178, str([1, 1, 2, 2][i]), "node"),
                    box(x, 242, 106, 62, "region" if i == 3 else "plate"),
                    label(x + 53, 266, f"dp[{i}]", "small"),
                    label(x + 53, 292, str([1, 1, 2, 3][i]), "node")))
    art.extend((signal("M253 128Q377 78 501 128", "data"),
                signal("M253 242Q377 196 501 242", "fault"),
                label(320, 110, "COMB = 2 (1+2)", "small"),
                label(320, 226, "PERM = 3 (1+2, 2+1)", "fault-note")))
    return "".join(art)


def algo_kmp_matching():
    art = [label(320, 56, "KMP / ZERO-BACKTRACK & NEXTVAL")]
    for i, ch in enumerate("ABABAABC"):
        x = 74 + i * 62
        art.extend((box(x, 102, 54, 54, "region" if i == 5 else "plate"),
                    label(x + 27, 136, ch, "node")))
    for i, ch in enumerate("ABAAB"):
        x = 136 + i * 62
        art.extend((box(x, 198, 54, 54, "plate-alert" if i == 4 else "chip"),
                    label(x + 27, 232, ch, "node")))
    art.extend((signal("M411 252Q318 324 225 252", "fault"),
                box(212, 308, 216, 30, "legend", 5),
                label(320, 328, "j -> nextval[j]", "small")))
    return "".join(art)


def algo_floyd_shortest_path():
    art = [label(320, 56, "FLOYD / GRAPH & DISTANCE MATRIX"),
           trace("M110 132L240 132L240 272L110 272Z", "bus"),
           signal("M110 132L240 132L240 272", "data"),
           signal("M110 132L240 272", "fault")]
    for idx, (x, y) in enumerate(((110, 132), (240, 132), (240, 272), (110, 272)), 1):
        art.extend((dot(x, y, 20, "gold" if idx == 2 else "active-pin"), label(x, y + 6, str(idx), "node")))
    art.append(box(322, 108, 250, 190, "region"))
    for r in range(3):
        for c in range(3):
            art.extend((box(340 + c * 74, 126 + r * 54, 62, 42, "plate-alert" if (r == 0 and c == 2) else "chip", 4),
                        label(371 + c * 74, 152 + r * 54, "0" if r == c else "2" if (r == 0 and c == 2) else "1", "small")))
    return "".join(art)


def agent_four_group_experiment():
    art = [label(320, 56, "AGENT BENCHMARK / 4-GROUP RUN")]
    for i, (name, score, alert) in enumerate((("CODEX", "100", False), ("PI", "96", True), ("DSH", "100*", True), ("TRAE", "100", False))):
        y = 92 + i * 64
        art.extend((box(64, y, 126, 46, "plate"), label(127, y + 29, name, "small"),
                    box(210, y, 270, 46, "region"),
                    signal(f"M222 {y+23}h{218 if not alert else 192}", "fault" if alert else "data"),
                    box(498, y, 78, 46, "plate-alert" if alert else "chip"),
                    label(537, y + 29, score, "fault-note" if alert else "node")))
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
    "llm_stream_recovery": stream_recovery,
    "review_planner_simulation": review_planner,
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
    "AI 判分": "M-15-12h30v24h-30zM-9-5h18M-9 2h11M-9 8h7",
    "人工改判": "M-14-12h28v24h-28zM-8 0l6 6L8-5",
    "复习排期": "M-15-10h30v23h-30zM-15-3h30M-8-14v8m16-8v8M-8 4h4m4 0h4m4 0h3",
    "校园网": "M-7-14H7v10H-7zM0-4v6m-12 0h24m-12 0v4M-12 2v4m24-4v4M-17 6h10v8h-10zM-5 6H5v8H-5zM7 6h10v8H7z",
    "阿里云 ECS": "M-11 12a7 7 0 0 1-2-14 11 11 0 0 1 21-3 8.5 8.5 0 0 1 3 17ZM-8 4H8m-4-3 4 3-4 3",
    "上线验收": "M-7-12h-6v27h26v-27H7M-7-15H7v6H-7zM-7 2l4 4L7-4M-7 10H7",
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
