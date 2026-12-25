#!/usr/bin/env python3
"""README görsellerini üretir (assets/*.svg).

Metinler eğriye çevrilir, böylece GitHub'da her cihazda aynı görünür.
Bir metni değiştirmek için aşağıdaki PROJECTS / STACK / LINKS listelerini düzenle:

    pip install fonttools
    python scripts/build_assets.py
"""
import re
import urllib.request
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
CACHE = ROOT / ".cache"

FONTS = {
    "syne": "https://raw.githubusercontent.com/google/fonts/main/ofl/syne/Syne%5Bwght%5D.ttf",
    "outfit": "https://raw.githubusercontent.com/google/fonts/main/ofl/outfit/Outfit%5Bwght%5D.ttf",
}
DEVICON = "https://raw.githubusercontent.com/devicons/devicon/master/icons/{0}/{0}-original.svg"

# Renkler portfolyo sitesinden (css/style.css)
THEMES = {
    "dark": dict(bg="#0c0c12", edge="#23232f", text="#e8e8ed", muted="#9c9cb2",
                 accent="#00e5b0", line="#34344a", node="#15151f"),
    "light": dict(bg="#f6f9f8", edge="#d5dfdc", text="#0e1614", muted="#53615d",
                  accent="#007d61", line="#bccbc6", node="#ffffff"),
}

PROJECTS = [
    ("campusconnect", "CampusConnect", ["Kampüs için sosyal ağ. API geçidi arkasında", "ayrı ayrı çalışan mikroservisler ve canlı sohbet."],
     "Spring Cloud · Consul · Node.js · React"),
    ("dearfuture", "Dear Future", ["Geleceğe mektup yaz, seçtiğin tarihte ulaşsın.", "API, web, yönetim paneli ve mobil uygulama."],
     "Spring Boot · Redis · React · Flutter"),
    ("bincard", "BinCard", ["Şehir içi ulaşım için dijital kart: bakiye", "yükleme, otobüs takibi ve bildirimler."],
     "Spring Boot · PostgreSQL · Redis · iyzico"),
    ("snapmind", "SnapMind", ["Ekran görüntülerini okuyup eyleme çevirir.", "Tamamen cihazda, internet izni bile yok."],
     "Kotlin · Jetpack Compose · ML Kit · Room"),
    ("altyazi-kocu", "Altyazı Koçu", ["Dizi izlerken dil öğreten Chrome eklentisi:", "çift altyazı, kelime kartları, yerel AI çevirisi."],
     "JavaScript · Chrome Extension · Ollama"),
    ("ratelimiter", "Rate Limiter", ["Birden çok sunucuda ortak sayaçla çalışan,", "IP, yol ve metoda göre istek sınırlayıcı."],
     "Java 21 · Spring Boot · Redis"),
]

STACK = [
    ("backend", "Backend", [("java", "Java"), ("spring", "Spring Boot"), ("nodejs", "Node.js"), ("typescript", "TypeScript")]),
    ("data", "Veri", [("postgresql", "PostgreSQL"), ("redis", "Redis"), ("hibernate", "Hibernate"), ("prisma", "Prisma")]),
    ("mobile", "Mobil", [("kotlin", "Kotlin"), ("android", "Android"), ("jetpackcompose", "Compose"), ("flutter", "Flutter")]),
    ("web", "Web ve araçlar", [("react", "React"), ("vitejs", "Vite"), ("docker", "Docker"), ("git", "Git")]),
]

LINKS = [("site", "Portfolyo"), ("linkedin", "LinkedIn"), ("email", "E-posta")]

# Kart simgeleri, 56x56 alan. {a}=vurgu {l}=çizgi {n}=dolgu
GLYPHS = {
    "campusconnect": '<path d="M28 28 10 12M28 28 46 12M28 28 8 38M28 28 48 38M28 28V50" stroke="{l}"/>'
                     '<g fill="{n}" stroke="{l}"><circle cx="10" cy="12" r="5"/><circle cx="46" cy="12" r="5"/><circle cx="8" cy="38" r="5"/><circle cx="48" cy="38" r="5"/><circle cx="28" cy="50" r="5"/></g>'
                     '<circle cx="28" cy="28" r="8" fill="{a}" stroke="none"/>',
    "dearfuture": '<rect x="4" y="12" width="48" height="34" rx="5" fill="{n}" stroke="{l}"/><path d="m6 16 22 17 22-17" stroke="{l}"/>'
                  '<circle cx="45" cy="43" r="10" fill="{n}" stroke="{a}"/><path d="M45 37v6l4 3" stroke="{a}"/>',
    "bincard": '<rect x="3" y="16" width="38" height="28" rx="5" fill="{n}" stroke="{l}"/><path d="M3 25h38M9 37h10" stroke="{l}"/>'
               '<path d="M45 22q5 8 0 16M50 17q8 13 0 26" stroke="{a}"/>',
    "snapmind": '<path d="M15 14h26M15 22h18M15 38h22" stroke="{l}"/><path d="M4 14V8a4 4 0 0 1 4-4h6M42 4h6a4 4 0 0 1 4 4v6M52 42v6a4 4 0 0 1-4 4h-6M14 52H8a4 4 0 0 1-4-4v-6" stroke="{l}"/>'
                '<path d="M4 30h48" stroke="{a}"/>',
    "altyazi-kocu": '<rect x="3" y="7" width="50" height="42" rx="6" fill="{n}" stroke="{l}"/><path d="m24 15 9 6-9 6z" stroke="{l}"/>'
                    '<path d="M12 35h32" stroke="{l}"/><path d="M17 42h22" stroke="{a}"/>',
    "ratelimiter": '<path d="M6 40a22 22 0 0 1 44 0" stroke="{l}"/><path d="M39 21a22 22 0 0 1 11 19" stroke="{a}"/><path d="M28 40 38 27" stroke="{a}"/><circle cx="28" cy="40" r="4" fill="{a}" stroke="none"/>',
}
LINK_GLYPHS = {
    "site": '<circle cx="9" cy="9" r="8"/><path d="M1 9h16M9 1q-7 8 0 16M9 1q7 8 0 16"/>',
    "linkedin": '<rect x="1" y="1" width="16" height="16" rx="3.5"/><path d="M5.2 8v5M5.2 5v.1M8.6 13V8M8.6 10.4q0-2.3 2.1-2.3t2.1 2.3V13"/>',
    "email": '<rect x="1" y="3" width="16" height="12" rx="2.5"/><path d="m2 5 7 5.4L16 5"/>',
}


def fetch(url, name):
    CACHE.mkdir(exist_ok=True)
    path = CACHE / name
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(url).read())
    return path


_fonts = {}


def font(name, weight):
    if (name, weight) not in _fonts:
        f = instantiateVariableFont(TTFont(fetch(FONTS[name], name + ".ttf")), {"wght": weight})
        kern = {}
        for lk in f["GPOS"].table.LookupList.Lookup if "GPOS" in f else []:
            for st in lk.SubTable:
                st = getattr(st, "ExtSubTable", st)
                if st.LookupType == 2:
                    kern.setdefault("subs", []).append(st)
        _fonts[name, weight] = (f, f.getGlyphSet(), f.getBestCmap(), kern.get("subs", []))
    return _fonts[name, weight]


def kerning(subs, a, b):
    for st in subs:
        if a not in st.Coverage.glyphs:
            continue
        if st.Format == 1:
            for r in st.PairSet[st.Coverage.glyphs.index(a)].PairValueRecord:
                if r.SecondGlyph == b:
                    return getattr(r.Value1, "XAdvance", 0) or 0
        else:
            rec = st.Class1Record[st.ClassDef1.classDefs.get(a, 0)].Class2Record[st.ClassDef2.classDefs.get(b, 0)]
            return getattr(rec.Value1, "XAdvance", 0) or 0
    return 0


def text(s, x, y, size, fill, name="outfit", weight=400, anchor="start"):
    f, glyphs, cmap, subs = font(name, weight)
    k = size / f["head"].unitsPerEm
    names = [cmap[ord(c)] for c in s]
    xs, pos = [], 0
    for i, g in enumerate(names):
        if i:
            pos += kerning(subs, names[i - 1], g)
        xs.append(pos)
        pos += glyphs[g].width
    x -= {"start": 0, "middle": pos * k / 2, "end": pos * k}[anchor]
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for g, gx in zip(names, xs):
        glyphs[g].draw(TransformPen(pen, (k, 0, 0, -k, x + gx * k, y)))
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


def width(s, size, name="outfit", weight=400):
    f, glyphs, cmap, _ = font(name, weight)
    return sum(glyphs[cmap[ord(c)]].width for c in s) * size / f["head"].unitsPerEm


def svg(w, h, title, body, style=""):
    style = f"<style>{style}</style>" if style else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{style}{body}</svg>\n')


def panel(w, h, t, r=16):
    # 6px boşluk, yan yana gelen kartların arasını açar
    return f'<rect x="6.5" y="6.5" width="{w-13}" height="{h-13}" rx="{r}" fill="{t["bg"]}" stroke="{t["edge"]}"/>'


def hero(t):
    w, h = 832, 320
    gx, gy = 500, 160
    services = ["auth", "user", "post", "chat", "event", "media"]
    b = [panel(w, h, t, 20)]
    b.append(text("Yusuf", 44, 128, 82, t["text"], "syne", 800))
    b.append(text("Akın", 44, 206, 82, t["accent"], "syne", 800))
    b.append(text("Backend ve mobil geliştirici", 47, 256, 22, t["muted"]))
    wires, pulses, nodes = [], [], []

    def wire(d, i, delay):
        wires.append(f'<path d="{d}" stroke="{t["line"]}"/>')
        pulses.append(f'<path class="p" pathLength="100" d="{d}" style="animation-delay:{delay:.2f}s"/>')

    wire(f"M436 {gy}H{gx-30}", 0, 0)
    for i, s in enumerate(services):
        y = 50 + i * 44
        d = f"M{gx+30} {gy}C{gx+75} {gy} {gx+65} {y} {gx+114} {y}"
        wire(d, i, 0.55 + (i * 5 % 6) * 0.5)
        nodes.append(f'<rect x="{gx+114}" y="{y-15}" width="74" height="30" rx="15" fill="{t["node"]}" stroke="{t["line"]}"/>')
        nodes.append(text(s, gx + 151, y + 5, 15, t["text"], weight=500, anchor="middle"))
        dy = 116 if i < 3 else 204
        d = f"M{gx+188} {y}C{gx+225} {y} {gx+215} {dy} {gx+250} {dy}"
        wire(d, i, 1.15 + (i * 5 % 6) * 0.5)
    for dy in (116, 204):
        x0, x1 = gx + 250, gx + 294
        nodes.append(f'<path d="M{x0} {dy-16}v32c0 9 44 9 44 0v-32" fill="{t["node"]}" stroke="{t["line"]}"/>'
                     f'<ellipse cx="{(x0+x1)/2}" cy="{dy-16}" rx="22" ry="7" fill="{t["node"]}" stroke="{t["line"]}"/>'
                     f'<path d="M{x0} {dy}c0 9 44 9 44 0" stroke="{t["line"]}" fill="none"/>')
    nodes.append(f'<rect x="{gx-30}" y="{gy-30}" width="60" height="60" rx="16" fill="{t["accent"]}"/>'
                 f'<path d="M{gx-13} {gy-7}h24m-7-7 7 7-7 7M{gx+13} {gy+9}h-24" stroke="{t["bg"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
    b.append(f'<g fill="none" stroke-width="1.5">{"".join(wires)}</g>'
             f'<g fill="none" stroke="{t["accent"]}" stroke-width="3" stroke-linecap="round">{"".join(pulses)}</g>'
             f'<g stroke-width="1.5">{"".join(nodes)}</g>')
    # Nabız hattı bir kez geçer, sonra döngü bitene kadar görünmez
    style = (".p{stroke-dasharray:7 200;stroke-dashoffset:8;opacity:0;animation:f 3.6s linear infinite}"
             "@keyframes f{0%{stroke-dashoffset:7;opacity:0}2%{opacity:1}19%{opacity:1}22%{stroke-dashoffset:-100;opacity:0}100%{stroke-dashoffset:-100;opacity:0}}"
             "@media(prefers-reduced-motion:reduce){.p{animation:none}}")
    return svg(w, h, "Yusuf Akın, backend ve mobil geliştirici", "".join(b), style)


def project(t, key, name, desc, tech):
    w, h = 416, 196
    g = GLYPHS[key].format(a=t["accent"], l=t["muted"], n=t["node"])
    b = panel(w, h, t)
    b += text(name, 30, 62, 27, t["text"], "syne", 700)
    b += f'<g transform="translate(332 26)" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{g}</g>'
    for i, line in enumerate(desc):
        b += text(line, 30, 106 + i * 23, 16.5, t["muted"])
    b += text(tech, 30, 167, 15, t["accent"], weight=500)
    return svg(w, h, f"{name}: {' '.join(desc)} {tech}", b)


def icon(slug, x, y, size):
    src = fetch(DEVICON.format(slug), slug + ".svg").read_text()
    src = re.sub(r"<\?xml.*?\?>|<!--.*?-->|<!DOCTYPE.*?>", "", src, flags=re.S).strip()
    p = slug + "-"
    src = re.sub(r'\bid="', f'id="{p}', src)
    src = re.sub(r"url\(#", f"url(#{p}", src)
    src = re.sub(r'href="#', f'href="#{p}', src)
    head, rest = re.match(r"<svg([^>]*)>(.*)", src, re.S).groups()
    box = re.search(r'viewBox="([^"]+)"', head).group(1)
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{box}">{rest}'


def stack(t, key, name, items):
    w, h = 416, 160
    b = panel(w, h, t) + text(name, 30, 44, 18, t["text"], "syne", 700)
    for i, (slug, label) in enumerate(items):
        cx = 66 + i * 95
        # Prisma logosu tek renk ve koyu, temaya göre boyanır
        ic = icon(slug, cx - 20, 64, 40)
        if slug == "prisma":
            ic = re.sub(r'fill="#[0-9a-fA-F]+"', "", ic).replace("<svg ", f'<svg fill="{t["text"]}" ', 1)
        b += ic + text(label, cx, 129, 14.5, t["muted"], anchor="middle")
    return svg(w, h, f"{name}: {', '.join(l for _, l in items)}", b)


def link(t, key, label):
    w, h = round(width(label, 16, weight=500)) + 78, 54
    b = panel(w, h, t, 14)
    b += f'<g transform="translate(24 18)" fill="none" stroke="{t["accent"]}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{LINK_GLYPHS[key]}</g>'
    b += text(label, 52, 32.5, 16, t["text"], weight=500)
    return svg(w, h, label, b)


def main():
    OUT.mkdir(exist_ok=True)
    for mode, t in THEMES.items():
        files = {"hero": hero(t)}
        files |= {f"project-{p[0]}": project(t, *p) for p in PROJECTS}
        files |= {f"stack-{s[0]}": stack(t, *s) for s in STACK}
        files |= {f"link-{l[0]}": link(t, *l) for l in LINKS}
        for name, content in files.items():
            (OUT / f"{name}-{mode}.svg").write_text(content, encoding="utf-8")
    print(f"{len(files) * 2} dosya yazıldı: {OUT}")


if __name__ == "__main__":
    main()
