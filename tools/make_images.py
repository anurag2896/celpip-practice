"""Generates the original practice pictures in web/images/ (released under CC0).

Run:  python3 tools/make_images.py
"""
from pathlib import Path
import math

OUT = Path(__file__).resolve().parent.parent / "web" / "images"
OUT.mkdir(parents=True, exist_ok=True)
SKIN = ["#f1c7a5", "#c68e63", "#8d5a3b", "#e8b48f", "#5c3a24"]


def svg(body, bg="#bfe3f7"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" width="800" height="500" '
            f'font-family="Helvetica, Arial, sans-serif">\n<rect width="800" height="500" fill="{bg}"/>\n{body}\n</svg>\n')


def limb(x1, y1, length, angle_deg, color, w=7):
    a = math.radians(angle_deg)
    x2, y2 = x1 + length * math.sin(a), y1 + length * math.cos(a)
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>', (x2, y2)


def person(x, y, shirt="#3b7dd8", pants="#33415c", skin=SKIN[0], s=1.0, arms=(20, -20), legs=(8, -8),
           hair="#3a2a1a", sitting=False, extra=""):
    """Simple figure; (x, y) = point between the feet. Angles: 0 = straight down, 180 = straight up."""
    h = 110 * s
    hip_y = y - (0 if sitting else 46 * s)
    sh_y = y - h + 30 * s if not sitting else y - 70 * s
    head_y = sh_y - 16 * s
    parts = []
    if sitting:
        l1, _ = limb(x - 6 * s, hip_y - 4 * s, 30 * s, 90, pants, 9 * s)
        l2, (kx, ky) = limb(x + 6 * s, hip_y - 4 * s, 30 * s, 90, pants, 9 * s)
        l3, _ = limb(kx, ky, 28 * s, 0, pants, 8 * s)
        l4, _ = limb(kx - 12 * s, ky, 28 * s, 0, pants, 8 * s)
        parts += [l1, l2, l3, l4]
    else:
        for ang, dx in zip(legs, (-6, 6)):
            l, _ = limb(x + dx * s, hip_y, 46 * s, ang, pants, 9 * s)
            parts.append(l)
    parts.append(f'<rect x="{x - 14 * s:.1f}" y="{sh_y:.1f}" width="{28 * s:.1f}" height="{hip_y - sh_y + 4 * s:.1f}" rx="{8 * s:.1f}" fill="{shirt}"/>')
    for ang, dx in zip(arms, (-12, 12)):
        l, _ = limb(x + dx * s, sh_y + 6 * s, 36 * s, ang, skin, 6 * s)
        parts.append(l)
    parts.append(f'<circle cx="{x:.1f}" cy="{head_y:.1f}" r="{13 * s:.1f}" fill="{skin}"/>')
    parts.append(f'<path d="M{x - 13 * s:.1f},{head_y - 2 * s:.1f} a{13 * s:.1f},{13 * s:.1f} 0 0 1 {26 * s:.1f},0 z" fill="{hair}"/>')
    return "<g>" + "".join(parts) + extra + "</g>"


def tree(x, y, s=1.0):
    return (f'<rect x="{x - 10 * s}" y="{y - 120 * s}" width="{20 * s}" height="{120 * s}" fill="#7a4e2a"/>'
            f'<circle cx="{x}" cy="{y - 150 * s}" r="{70 * s}" fill="#3f8f3a"/>'
            f'<circle cx="{x - 50 * s}" cy="{y - 120 * s}" r="{45 * s}" fill="#4aa043"/>'
            f'<circle cx="{x + 50 * s}" cy="{y - 125 * s}" r="{48 * s}" fill="#378233"/>')


def cloud(x, y, c="#8a93a0", s=1.0):
    return "".join(f'<ellipse cx="{x + dx * s}" cy="{y + dy * s}" rx="{rx * s}" ry="{ry * s}" fill="{c}"/>'
                   for dx, dy, rx, ry in [(0, 0, 60, 30), (45, -15, 50, 32), (90, 5, 55, 28), (40, 15, 70, 25)])


def tag(x, y, text, w=90):
    return (f'<g><rect x="{x}" y="{y}" width="{w}" height="30" rx="5" fill="#fff8d6" stroke="#b8962e" stroke-width="2"/>'
            f'<text x="{x + w / 2}" y="{y + 21}" text-anchor="middle" font-size="16" font-weight="bold" fill="#5a4410">{text}</text></g>')


# ------------------------------------------------------------------ Task 3/4 scenes
def scene_park():
    b = []
    b.append('<rect y="300" width="800" height="200" fill="#8fcf6b"/>')
    b.append('<circle cx="120" cy="70" r="38" fill="#ffd95a"/>')
    b.append(cloud(560, 60, "#6f7885", 1.2) + cloud(690, 110, "#5d6672", 1.0))
    b.append('<path d="M0,330 C200,310 420,350 800,320" stroke="#e8d9b0" stroke-width="26" fill="none"/>')
    b.append(tree(150, 310, 1.1))
    # kite tangled in branches + string to boy
    b.append('<polygon points="190,120 215,150 190,185 165,150" fill="#ffd21f" stroke="#c49a00" stroke-width="2"/>')
    b.append('<path d="M190,185 q-8,20 6,30 q-10,14 4,24" stroke="#c49a00" stroke-width="2" fill="none"/>')
    b.append('<path d="M190,185 C260,240 300,300 330,360" stroke="#555" stroke-width="1.5" fill="none"/>')
    # picnic blanket and family
    b.append('<polygon points="40,430 230,430 260,480 10,480" fill="#d93a3a"/>')
    b.append('<path d="M70,430 L50,480 M110,430 L100,480 M150,430 L150,480 M190,430 L200,480 M230,430 L250,480 M25,455 L255,455" stroke="#fff" stroke-width="5" opacity=".7"/>')
    b.append(person(70, 455, shirt="#2f6fb5", skin=SKIN[1], sitting=True, arms=(120, 60), hair="#1d1d1d"))
    b.append('<rect x="92" y="398" width="10" height="20" fill="#9fd4ff" stroke="#3a6" stroke-width="1"/><rect x="100" y="420" width="10" height="14" fill="#ffa63c"/>')
    b.append(person(220, 455, shirt="#9b4fb0", skin=SKIN[0], sitting=True, arms=(40, -60), hair="#a0522d"))
    b.append('<rect x="160" y="440" width="40" height="22" fill="#c98f4a"/><rect x="170" y="432" width="22" height="10" fill="#f4e2b8"/>')
    b.append(person(140, 470, shirt="#ff8fb1", skin=SKIN[0], s=0.6, sitting=True, arms=(150, 30), hair="#e0b050"))
    b.append('<circle cx="160" cy="440" r="7" fill="#ff6fa0"/><rect x="154" y="444" width="12" height="7" fill="#d8a066"/>')
    # boy holding kite string
    b.append(person(335, 395, shirt="#22a35a", skin=SKIN[2], s=0.75, arms=(160, 150), hair="#111"))
    # dog, ball, pond with ducks
    b.append('<ellipse cx="470" cy="455" rx="85" ry="28" fill="#5aa9d8"/>')
    b.append('<g fill="#fff"><ellipse cx="450" cy="452" rx="12" ry="7"/><circle cx="460" cy="445" r="5"/></g>'
             '<g fill="#fff"><ellipse cx="500" cy="460" rx="12" ry="7"/><circle cx="510" cy="453" r="5"/></g>'
             '<path d="M464,445 l6,2 l-6,2 z M514,453 l6,2 l-6,2 z" fill="#f2a20c"/>')
    b.append('<g><ellipse cx="410" cy="395" rx="30" ry="14" fill="#8b5a2b"/><circle cx="440" cy="385" r="11" fill="#8b5a2b"/>'
             '<path d="M380,392 l-14,-10" stroke="#8b5a2b" stroke-width="5"/><path d="M392,405 l-6,14 M428,405 l6,14 M400,406 l0,14 M420,406 l2,14" stroke="#6d4520" stroke-width="5"/>'
             '<circle cx="444" cy="382" r="2" fill="#000"/></g>')
    b.append('<circle cx="455" cy="425" r="9" fill="#2e6fe0"/>')
    # bench with old man reading newspaper
    b.append('<rect x="560" y="345" width="130" height="10" fill="#8b5a2b"/><rect x="560" y="320" width="130" height="8" fill="#8b5a2b"/>'
             '<rect x="568" y="355" width="6" height="30" fill="#555"/><rect x="676" y="355" width="6" height="30" fill="#555"/>')
    b.append(person(615, 385, shirt="#7d6b5d", skin=SKIN[3], sitting=True, arms=(150, 150), hair="#ddd"))
    b.append('<rect x="588" y="290" width="54" height="40" fill="#f3f3f3" stroke="#999"/><path d="M594,300 h42 M594,308 h42 M594,316 h30" stroke="#999"/>')
    # ice cream cart + children in line
    b.append('<rect x="700" y="380" width="80" height="55" fill="#fff" stroke="#c33" stroke-width="3"/><circle cx="715" cy="440" r="10" fill="#333"/><circle cx="765" cy="440" r="10" fill="#333"/>'
             '<line x1="740" y1="380" x2="740" y2="320" stroke="#666" stroke-width="4"/>'
             '<path d="M690,325 Q740,285 790,325 Z" fill="#ff5a5a"/><path d="M706,325 Q740,295 740,295 M740,295 L756,325" stroke="#fff" stroke-width="7"/>'
             '<text x="740" y="413" font-size="13" text-anchor="middle" fill="#c33" font-weight="bold">ICE CREAM</text>')
    b.append(person(655, 455, shirt="#ffb02e", skin=SKIN[4], s=0.6, arms=(30, -30)))
    b.append(person(620, 458, shirt="#47c1c9", skin=SKIN[0], s=0.55, arms=(20, -20), hair="#c58b2e"))
    # jogger with earphones and bottle
    b.append(person(520, 330, shirt="#ff6b3d", pants="#222", skin=SKIN[1], s=0.8, arms=(60, -50), legs=(40, -30), hair="#2b1b0f"))
    b.append('<rect x="550" y="282" width="7" height="14" rx="2" fill="#7fd4ff"/><path d="M510,265 q10,-14 20,0" stroke="#fff" stroke-width="3" fill="none"/>')
    return svg("\n".join(b))


def scene_moving():
    b = ['<rect y="360" width="800" height="140" fill="#7cc25a"/>', '<rect y="430" width="800" height="70" fill="#666"/>',
         '<path d="M0,465 h800" stroke="#fff" stroke-width="4" stroke-dasharray="30 25"/>']
    # house
    b.append('<rect x="250" y="150" width="260" height="210" fill="#e9d7b5" stroke="#9c8259" stroke-width="3"/>'
             '<polygon points="235,155 380,60 525,155" fill="#a3473a"/>'
             '<rect x="280" y="180" width="60" height="50" fill="#9fd4ff" stroke="#fff" stroke-width="4"/><rect x="420" y="180" width="60" height="50" fill="#9fd4ff" stroke="#fff" stroke-width="4"/>'
             '<rect x="350" y="270" width="60" height="90" fill="#4a2e1a"/>'
             '<rect x="350" y="360" width="60" height="10" fill="#bbb"/><rect x="340" y="370" width="80" height="10" fill="#aaa"/>')
    # sofa stuck in door, two men
    b.append('<rect x="320" y="285" width="130" height="45" rx="10" fill="#3d8c56"/><rect x="315" y="275" width="20" height="60" rx="6" fill="#2f7044"/>')
    b.append(person(455, 372, shirt="#2a5db0", skin=SKIN[1], arms=(150, 140), legs=(15, -10)))
    b.append(person(305, 372, shirt="#d14b3d", skin=SKIN[3], arms=(-150, -140), legs=(10, -15), hair="#555"))
    # boy with cat on steps
    b.append(person(380, 392, shirt="#f2c12e", skin=SKIN[0], s=0.55, sitting=True, arms=(80, -80), hair="#a0522d"))
    b.append('<ellipse cx="381" cy="352" rx="14" ry="9" fill="#555"/><circle cx="394" cy="345" r="7" fill="#555"/><path d="M390,339 l2,-6 l3,6 M396,339 l3,-6 l2,6" fill="#555" stroke="#555"/>')
    # moving truck with ticket
    b.append('<rect x="560" y="300" width="190" height="130" fill="#fff" stroke="#999" stroke-width="3"/>'
             '<rect x="740" y="340" width="60" height="90" fill="#eee" stroke="#999" stroke-width="3"/><rect x="750" y="350" width="40" height="30" fill="#9fd4ff"/>'
             '<rect x="756" y="356" width="16" height="10" fill="#ff6a3d"/>'
             '<rect x="545" y="300" width="15" height="130" fill="#ddd" stroke="#999"/>'
             '<circle cx="600" cy="435" r="22" fill="#222"/><circle cx="760" cy="435" r="22" fill="#222"/>'
             '<rect x="570" y="320" width="60" height="40" fill="#c9a26b"/><rect x="640" y="330" width="50" height="30" fill="#b88f55"/>'
             '<text x="660" y="400" font-size="18" text-anchor="middle" fill="#2a5db0" font-weight="bold">EASY MOVERS</text>')
    # woman with clipboard pointing
    b.append(person(520, 400, shirt="#7a4fb0", skin=SKIN[2], arms=(10, -110), hair="#111"))
    b.append('<rect x="496" y="345" width="18" height="24" fill="#c49a6c" stroke="#7a5a30"/>')
    # stack of boxes, top one tilting
    for i in range(5):
        b.append(f'<rect x="{110 + (i % 2) * 4}" y="{400 - i * 34}" width="70" height="34" fill="#c9a26b" stroke="#8a6a3c" stroke-width="2"/>')
    b.append('<rect x="125" y="200" width="70" height="34" fill="#c9a26b" stroke="#8a6a3c" stroke-width="2" transform="rotate(22 160 217)"/>')
    # SOLD sign
    b.append('<rect x="40" y="300" width="6" height="90" fill="#555"/><rect x="20" y="290" width="70" height="40" fill="#fff" stroke="#c0392b" stroke-width="3"/>'
             '<text x="55" y="318" font-size="20" text-anchor="middle" fill="#c0392b" font-weight="bold">SOLD</text>')
    # neighbour with drinks tray (from the left)
    b.append(person(220, 425, shirt="#ff8fb1", skin=SKIN[4], arms=(100, -100), legs=(20, -15), hair="#333"))
    b.append('<rect x="180" y="345" width="80" height="6" fill="#aaa"/><rect x="190" y="327" width="10" height="18" fill="#ffd35a" opacity=".85"/>'
             '<rect x="210" y="327" width="10" height="18" fill="#ff9a3c" opacity=".85"/><rect x="230" y="327" width="10" height="18" fill="#ffd35a" opacity=".85"/>')
    b.append('<rect x="560" y="80" width="0" height="0"/>' + cloud(600, 80, "#fff"))
    return svg("\n".join(b))


def scene_market():
    b = ['<rect y="330" width="800" height="170" fill="#d9c7a3"/>']
    b.append('<path d="M0,40 Q200,80 400,40 Q600,80 800,40" stroke="#666" fill="none"/>')
    for i in range(16):
        x = 25 + i * 50
        col = ["#e74c3c", "#f1c40f", "#3498db", "#2ecc71"][i % 4]
        b.append(f'<polygon points="{x - 12},{52 + 8 * math.sin(i)} {x + 12},{52 + 8 * math.sin(i)} {x},{78 + 8 * math.sin(i)}" fill="{col}"/>')
    # fruit stall (left)
    b.append('<rect x="20" y="150" width="230" height="20" fill="#c0392b"/><path d="M20,150 h230" stroke="#fff" stroke-width="6" stroke-dasharray="23 23"/>'
             '<rect x="30" y="170" width="8" height="160" fill="#7a4e2a"/><rect x="232" y="170" width="8" height="160" fill="#7a4e2a"/>'
             '<rect x="30" y="270" width="210" height="60" fill="#a0703c"/>')
    for i in range(9):
        b.append(f'<circle cx="{50 + i * 11}" cy="263" r="7" fill="#d62828"/>')
    for i in range(8):
        b.append(f'<circle cx="{160 + i * 9}" cy="265" r="5" fill="#3a1d6e"/>')
    b.append(person(110, 268, shirt="#2e8b57", skin=SKIN[1], arms=(40, -120), hair="#222"))
    b.append('<rect x="134" y="210" width="34" height="6" fill="#999"/><rect x="148" y="216" width="6" height="18" fill="#999"/><rect x="140" y="190" width="24" height="20" fill="#e8d6a8"/>')
    # woman with stroller
    b.append(person(250, 420, shirt="#e67e22", skin=SKIN[0], arms=(-60, 20), hair="#a0522d"))
    b.append('<path d="M270,360 h40 l-8,40 h-32 z" fill="#4a69bd"/><circle cx="278" cy="425" r="9" fill="#222"/><circle cx="305" cy="425" r="9" fill="#222"/><path d="M265,350 l10,10" stroke="#222" stroke-width="4"/>')
    # guitarist with case and dancing kids (centre)
    b.append(person(420, 330, shirt="#34495e", skin=SKIN[2], sitting=True, arms=(70, -60), hair="#111"))
    b.append('<ellipse cx="428" cy="290" rx="20" ry="14" fill="#c58b2e"/><rect x="430" y="270" width="45" height="6" fill="#7a4e2a" transform="rotate(-25 430 273)"/>')
    b.append('<path d="M380,350 h90 v18 h-90 z" fill="#222"/><path d="M386,353 h78 v12 h-78 z" fill="#8b0000"/><circle cx="410" cy="359" r="4" fill="#ffd700"/><circle cx="430" cy="360" r="4" fill="#ffd700"/>')
    b.append(person(500, 420, shirt="#ff6fa0", skin=SKIN[3], s=0.6, arms=(170, -150), legs=(25, -10), hair="#e0b050"))
    b.append(person(345, 425, shirt="#1abc9c", skin=SKIN[4], s=0.6, arms=(150, -170), legs=(5, -30)))
    # bakery stall with line (right)
    b.append('<rect x="560" y="150" width="220" height="20" fill="#2980b9"/><path d="M560,150 h220" stroke="#fff" stroke-width="6" stroke-dasharray="22 22"/>'
             '<rect x="570" y="170" width="8" height="160" fill="#7a4e2a"/><rect x="762" y="170" width="8" height="160" fill="#7a4e2a"/>'
             '<rect x="570" y="270" width="200" height="60" fill="#a0703c"/>'
             '<ellipse cx="610" cy="262" rx="24" ry="9" fill="#d9a05b"/><ellipse cx="660" cy="262" rx="24" ry="9" fill="#c98b45"/>'
             '<circle cx="720" cy="262" r="14" fill="#9b3d3d"/><circle cx="720" cy="262" r="10" fill="#c45a3a"/>'
             '<text x="670" y="198" font-size="18" text-anchor="middle" fill="#fff" font-weight="bold">BAKERY</text>')
    b.append(person(690, 268, shirt="#fff", skin=SKIN[0], arms=(30, -30), hair="#555"))
    # man at front searching pockets
    b.append(person(610, 440, shirt="#8e44ad", skin=SKIN[1], arms=(-5, 5), hair="#3a2a1a"))
    b.append('<text x="645" y="345" font-size="22" fill="#c0392b" font-weight="bold">?</text>')
    for k, (dx, sh) in enumerate([(650, "#16a085"), (690, "#f39c12"), (730, "#c0392b")]):
        b.append(person(dx, 445 + k * 3, shirt=sh, skin=SKIN[(k + 2) % 5], s=0.95, arms=(20, -20), hair="#222"))
    # teenager on bicycle and split bag of oranges
    b.append('<circle cx="430" cy="470" r="22" fill="none" stroke="#222" stroke-width="5"/><circle cx="510" cy="470" r="22" fill="none" stroke="#222" stroke-width="5"/>'
             '<path d="M430,470 L465,440 L510,470 M465,440 L495,440 M455,428 h16 M497,430 l-5,12" stroke="#d35400" stroke-width="5" fill="none"/>')
    b.append(person(465, 445, shirt="#27ae60", skin=SKIN[3], s=0.75, arms=(130, 120), legs=(20, -30), hair="#111"))
    b.append('<path d="M300,470 l22,-6 l8,18 l-24,6 z" fill="#c8a165"/>')
    for x, y in [(338, 478), (352, 470), (366, 482), (382, 474), (396, 486)]:
        b.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#f39c12"/>')
    return svg("\n".join(b), bg="#cfe9fb")


def scene_winter():
    b = ['<rect y="340" width="800" height="160" fill="#f4f8fb"/>', '<rect y="400" width="800" height="100" fill="#9aa3ad"/>',
         '<path d="M0,450 h800" stroke="#eee" stroke-width="4" stroke-dasharray="30 25"/>']
    # buildings
    b.append('<rect x="0" y="120" width="200" height="220" fill="#8a6f5c"/><rect x="530" y="100" width="270" height="240" fill="#6d7f99"/>'
             '<rect x="560" y="230" width="200" height="110" fill="#e7f1fb" stroke="#334" stroke-width="3"/>'
             '<text x="660" y="275" font-size="24" text-anchor="middle" fill="#c0392b" font-weight="bold">WINTER SALE</text>'
             '<text x="660" y="305" font-size="22" text-anchor="middle" fill="#c0392b" font-weight="bold">50% OFF</text>')
    for r in range(2):
        for c in range(4):
            b.append(f'<rect x="{20 + c * 45}" y="{140 + r * 60}" width="28" height="36" fill="#ffe9a8"/>')
    # snowplough in background road
    b.append('<rect x="330" y="300" width="80" height="40" fill="#f39c12"/><rect x="380" y="282" width="30" height="22" fill="#f39c12"/><rect x="385" y="286" width="20" height="12" fill="#9fd4ff"/>'
             '<polygon points="320,345 330,300 330,345" fill="#555"/><circle cx="350" cy="342" r="8" fill="#222"/><circle cx="395" cy="342" r="8" fill="#222"/>')
    # bus arriving (left) + stop with people
    b.append('<rect x="10" y="330" width="210" height="95" rx="10" fill="#2e86de"/>'
             + "".join(f'<rect x="{25 + i * 45}" y="345" width="35" height="30" fill="#d6ecff"/>' for i in range(4))
             + '<circle cx="50" cy="428" r="15" fill="#222"/><circle cx="180" cy="428" r="15" fill="#222"/><text x="115" y="410" font-size="16" text-anchor="middle" fill="#fff" font-weight="bold">22 DOWNTOWN</text>')
    b.append('<rect x="240" y="300" width="6" height="100" fill="#444"/><rect x="226" y="290" width="34" height="24" fill="#2e86de"/><text x="243" y="307" font-size="11" text-anchor="middle" fill="#fff">BUS</text>')
    b.append(person(270, 405, shirt="#c0392b", pants="#222", skin=SKIN[0], arms=(150, -20), hair="#5a3a1a"))
    b.append('<rect x="284" y="300" width="9" height="15" rx="2" fill="#222"/>')
    b.append(person(300, 405, shirt="#16a085", pants="#222", skin=SKIN[2], arms=(10, -10), hair="#111"))
    b.append(person(330, 408, shirt="#8e44ad", pants="#222", skin=SKIN[3], arms=(15, -15), hair="#ccc"))
    # man running to stop with flying scarf
    b.append(person(400, 410, shirt="#2c3e50", pants="#555", skin=SKIN[1], arms=(-60, 70), legs=(-40, 35), hair="#111"))
    b.append('<path d="M402,320 q25,-4 40,-14 q-6,10 6,14" stroke="#e74c3c" stroke-width="6" fill="none"/>')
    # man slipping on ice with coffee
    b.append('<ellipse cx="510" cy="420" rx="45" ry="8" fill="#bfe6ff"/>')
    b.append('<g transform="rotate(-30 505 410)">' + person(505, 410, shirt="#d35400", pants="#333", skin=SKIN[4], arms=(160, -130), legs=(-60, 10), hair="#222") + '</g>')
    b.append('<rect x="535" y="320" width="12" height="16" fill="#fff" stroke="#7a4e2a" stroke-width="2"/><path d="M541,316 q-4,-8 2,-14 M546,314 q-4,-8 2,-12" stroke="#8a5a2b" fill="none"/>'
             '<circle cx="552" cy="342" r="3" fill="#7a4e2a"/><circle cx="558" cy="350" r="2" fill="#7a4e2a"/>')
    # kids with headless snowman; man shovelling
    b.append('<circle cx="640" cy="440" r="32" fill="#fff" stroke="#ccd" stroke-width="2"/><circle cx="640" cy="392" r="22" fill="#fff" stroke="#ccd" stroke-width="2"/>'
             '')
    b.append(person(600, 470, shirt="#e84393", pants="#333", skin=SKIN[0], s=0.6, arms=(100, -40), hair="#e0b050"))
    b.append(person(690, 470, shirt="#0984e3", pants="#333", skin=SKIN[2], s=0.6, arms=(50, -100), hair="#111"))
    b.append('<circle cx="706" cy="430" r="14" fill="#fff" stroke="#ccd"/>')
    b.append(person(760, 400, shirt="#27ae60", pants="#333", skin=SKIN[3], arms=(30, 40), hair="#555"))
    b.append('<path d="M745,350 L725,395" stroke="#7a4e2a" stroke-width="5"/><rect x="708" y="392" width="26" height="12" fill="#888" transform="rotate(-20 721 398)"/>')
    # falling snow
    import random
    rnd = random.Random(4)
    b.append("".join(f'<circle cx="{rnd.randint(0, 800)}" cy="{rnd.randint(0, 480)}" r="{rnd.choice([2, 2.5, 3])}" fill="#fff" opacity=".9"/>' for _ in range(140)))
    return svg("\n".join(b), bg="#b9c7d6")


# ------------------------------------------------------------------ Task 8 unusual objects
def unusual_bike():
    b = ['<rect y="400" width="800" height="100" fill="#e8e2d6"/>', '<rect x="60" y="30" width="680" height="380" fill="#fff" opacity=".35" stroke="#888" stroke-width="6"/>']
    b.append('<circle cx="250" cy="340" r="70" fill="none" stroke="#222" stroke-width="10"/><circle cx="550" cy="340" r="70" fill="none" stroke="#222" stroke-width="10"/>'
             '<circle cx="250" cy="340" r="6" fill="#555"/><circle cx="550" cy="340" r="6" fill="#555"/>'
             '<path d="M250,340 L370,240 L500,240 L550,340 M370,240 L400,340 L500,240 M400,340 L250,340" stroke="#ff7a1a" stroke-width="12" fill="none" stroke-linejoin="round"/>'
             '<path d="M370,240 L360,205 M340,200 h45" stroke="#222" stroke-width="10" stroke-linecap="round"/>'
             '<path d="M500,240 L515,190 M500,185 l40,0" stroke="#222" stroke-width="8" stroke-linecap="round"/>')
    # canopy dome on pole
    b.append('<path d="M362,200 L362,90" stroke="#888" stroke-width="6"/><path d="M250,110 Q362,-10 475,110 Z" fill="#bde3ff" fill-opacity=".55" stroke="#5aa0d0" stroke-width="4"/>')
    # front basket with cup holder, mirrors
    b.append('<path d="M545,195 h80 l-10,55 h-60 z" fill="none" stroke="#666" stroke-width="4"/><path d="M555,205 l55,0 M552,220 l62,0 M550,235 l64,0 M570,195 l-2,55 M590,195 l-2,55" stroke="#999" stroke-width="2"/>'
             '<rect x="625" y="200" width="22" height="26" rx="4" fill="#444"/>'
             '<circle cx="495" cy="160" r="14" fill="#cfe8ff" stroke="#333" stroke-width="4"/><path d="M505,175 L515,185" stroke="#333" stroke-width="4"/>'
             '<circle cx="560" cy="160" r="14" fill="#cfe8ff" stroke="#333" stroke-width="4"/><path d="M550,175 L540,185" stroke="#333" stroke-width="4"/>')
    # rear rack with solar panel
    b.append('<path d="M250,340 L300,250 h-90" stroke="#555" stroke-width="5" fill="none"/>'
             '<rect x="190" y="225" width="110" height="24" fill="#1f3a6e" stroke="#9ab" stroke-width="2"/><path d="M217,225 v24 M245,225 v24 M272,225 v24" stroke="#9ab"/>')
    b.append(tag(520, 380, "$1,250", 100) + '<path d="M550,380 L540,360" stroke="#b8962e" stroke-width="2"/>')
    return svg("\n".join(b), bg="#f6efe2")


def unusual_sofa():
    b = ['<rect y="390" width="800" height="110" fill="#c9a27c"/>', '<rect x="0" y="0" width="800" height="390" fill="#efe9df"/>']
    b.append('<rect x="190" y="160" width="420" height="90" rx="18" fill="#8d939c"/>'   # back
             '<rect x="190" y="245" width="420" height="80" rx="10" fill="#a2a8b0"/>'
             '<path d="M330,245 v80 M470,245 v80" stroke="#7d838b" stroke-width="3"/>'
             '<rect x="200" y="325" width="400" height="40" fill="#7d838b"/><rect x="230" y="333" width="340" height="26" rx="4" fill="#bfa68a" stroke="#6d5a44"/>'
             '<path d="M380,346 h40" stroke="#6d5a44" stroke-width="4"/>'
             '<path d="M240,333 q20,-10 40,0 q20,-10 40,0" stroke="#d24b4b" stroke-width="6" fill="none"/>')
    # fridge armrest (left)
    b.append('<rect x="100" y="200" width="95" height="165" rx="8" fill="#f8f8f8" stroke="#999" stroke-width="3"/>'
             '<rect x="178" y="230" width="6" height="50" rx="3" fill="#999"/><text x="147" y="320" font-size="12" text-anchor="middle" fill="#777">COLD</text>')
    # bookshelf armrest (right)
    b.append('<rect x="605" y="200" width="95" height="165" fill="#8a5a33"/><rect x="613" y="210" width="79" height="66" fill="#5e3a1e"/><rect x="613" y="286" width="79" height="66" fill="#5e3a1e"/>')
    cols = ["#c0392b", "#2980b9", "#27ae60", "#f1c40f", "#8e44ad", "#e67e22"]
    for i in range(6):
        b.append(f'<rect x="{616 + i * 12}" y="{220 + (i % 2) * 6}" width="10" height="{56 - (i % 2) * 6}" fill="{cols[i]}"/>')
        b.append(f'<rect x="{616 + i * 12}" y="{298 + (i % 3) * 4}" width="10" height="{54 - (i % 3) * 4}" fill="{cols[(i + 3) % 6]}"/>')
    # fold-down table with lamp on back
    b.append('<rect x="350" y="150" width="100" height="12" fill="#6d4c33"/><path d="M400,150 v-45" stroke="#333" stroke-width="4"/>'
             '<path d="M375,105 h50 l-10,-30 h-30 z" fill="#ffe08a" stroke="#c9a23a" stroke-width="2"/>')
    # charging cables from middle seat
    b.append('<path d="M395,250 q-10,30 -40,40 q-20,6 -15,25" stroke="#222" stroke-width="3" fill="none"/><rect x="332" y="312" width="12" height="8" fill="#222"/>'
             '<path d="M405,250 q15,25 45,32 q20,6 18,30" stroke="#fff" stroke-width="3" fill="none"/><rect x="462" y="308" width="12" height="8" fill="#ddd" stroke="#999"/>')
    b.append('<rect x="560" y="40" width="220" height="60" fill="#fff" stroke="#333" stroke-width="2"/>'
             '<text x="670" y="66" font-size="18" text-anchor="middle" font-weight="bold">Space Saver Sofa</text><text x="670" y="90" font-size="18" text-anchor="middle" fill="#c0392b" font-weight="bold">$2,899</text>')
    return svg("\n".join(b), bg="#efe9df")


def unusual_shoes():
    b = ['<rect y="380" width="800" height="120" fill="#dfe6ee"/>']

    def shoe(x):
        s = (f'<path d="M{x},360 L{x},190 Q{x},160 {x + 40},160 L{x + 120},160 Q{x + 140},160 {x + 140},190 L{x + 150},280 Q{x + 270},290 {x + 280},340 L{x + 280},360 Z" fill="#fafafa" stroke="#555" stroke-width="4"/>'
             f'<rect x="{x - 4}" y="355" width="290" height="20" rx="8" fill="#ddd" stroke="#555" stroke-width="3"/>'
             f'<path d="M{x},365 h284" stroke="#2f80ff" stroke-width="6" stroke-dasharray="10 6"/>'
             f'<circle cx="{x + 20}" cy="392" r="16" fill="#333"/><circle cx="{x + 60}" cy="392" r="16" fill="#333"/><circle cx="{x + 20}" cy="392" r="5" fill="#aaa"/><circle cx="{x + 60}" cy="392" r="5" fill="#aaa"/>'
             f'<rect x="{x + 20}" y="230" width="60" height="34" rx="4" fill="#111"/><text x="{x + 50}" y="253" font-size="15" text-anchor="middle" fill="#3f3" font-family="monospace">8,412</text>'
             f'<circle cx="{x + 150}" cy="245" r="24" fill="#bbb" stroke="#555" stroke-width="3"/><circle cx="{x + 150}" cy="245" r="10" fill="#666"/>'
             f'<rect x="{x + 95}" y="172" width="40" height="40" rx="6" fill="#e6e6e6" stroke="#777"/><path d="M{x + 100},180 h30" stroke="#333" stroke-width="2"/>')
        return s
    b.append(shoe(60) + shoe(430))
    b.append(tag(640, 40, "$340", 90))
    return svg("\n".join(b), bg="#f4f7fb")


def unusual_table():
    b = ['<rect y="0" width="800" height="500" fill="#f3ead8"/>']
    b.append('<ellipse cx="400" cy="300" rx="320" ry="140" fill="#a8743f" stroke="#6d4a26" stroke-width="5"/>'
             '<path d="M120,320 L120,470 M680,320 L680,470 M300,400 L300,490 M500,400 L500,490" stroke="#6d4a26" stroke-width="16"/>'
             '<circle cx="300" cy="490" r="10" fill="#333"/><circle cx="500" cy="490" r="10" fill="#333"/>')
    # glass centre with plants
    b.append('<ellipse cx="400" cy="300" rx="130" ry="58" fill="#cfeee0" stroke="#7aa" stroke-width="4"/>')
    for dx in (-80, -40, 0, 40, 80):
        b.append(f'<path d="M{400 + dx},325 q-8,-25 0,-40 q8,15 0,40" fill="#3a9a4a"/><path d="M{400 + dx},325 q14,-18 18,-30 q-14,8 -18,30" fill="#4bb35a"/>')
    # train track ring with toy train carrying bowls
    b.append('<ellipse cx="400" cy="300" rx="185" ry="85" fill="none" stroke="#555" stroke-width="12"/><ellipse cx="400" cy="300" rx="185" ry="85" fill="none" stroke="#c9b28a" stroke-width="12" stroke-dasharray="4 10"/>')
    b.append('<rect x="300" y="370" width="46" height="30" rx="4" fill="#c0392b"/><rect x="330" y="356" width="14" height="16" fill="#c0392b"/>'
             '<rect x="352" y="375" width="44" height="24" rx="3" fill="#2980b9"/><rect x="402" y="377" width="44" height="22" rx="3" fill="#27ae60"/>'
             '<path d="M356,375 q18,-16 36,0 z" fill="#fff"/><path d="M406,377 q18,-16 36,0 z" fill="#fff"/><circle cx="374" cy="368" r="4" fill="#e67e22"/><circle cx="424" cy="370" r="4" fill="#8e44ad"/>')
    # place settings: drawer + light
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        x, y = 400 + 270 * math.cos(a), 300 + 115 * math.sin(a)
        b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="18" fill="#fff" stroke="#bbb"/><circle cx="{x + 24:.0f}" cy="{y - 10:.0f}" r="5" fill="#ffe066" stroke="#c9a23a"/>')
    b.append('<rect x="370" y="430" width="60" height="14" fill="#8a5d30" stroke="#5a3d1e"/><rect x="394" y="434" width="12" height="5" fill="#ddd"/>')
    b.append(tag(660, 30, "$4,500", 110))
    return svg("\n".join(b), bg="#f3ead8")


FILES = {
    "scene-park.svg": scene_park, "scene-moving.svg": scene_moving, "scene-market.svg": scene_market,
    "scene-winter.svg": scene_winter, "unusual-bike.svg": unusual_bike, "unusual-sofa.svg": unusual_sofa,
    "unusual-shoes.svg": unusual_shoes, "unusual-table.svg": unusual_table,
}

if __name__ == "__main__":
    for name, fn in FILES.items():
        (OUT / name).write_text(fn())
        print("wrote", OUT / name)
