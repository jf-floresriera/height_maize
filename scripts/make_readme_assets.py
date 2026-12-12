#!/usr/bin/env python
"""SVG animados para el README (docs/readme/): banner, indicadores, flujo y comparación por lote.

GitHub muestra las animaciones CSS de un SVG cuando se inserta como imagen.

    python scripts/make_readme_assets.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from maizeh.config import load_config  # noqa: E402

FONT = "font-family:'Segoe UI',Helvetica,Arial,sans-serif"
C1, C2 = "#A3E635", "#06B6D4"


def nf(v, d=2):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def banner():
    plants = ""
    for i, (x, h) in enumerate([(820, 150), (900, 175), (980, 160), (1060, 185), (1140, 165)]):
        plants += (f'<g class="pl" style="animation-delay:-{i * 0.7:.1f}s"><path d="M{x} 300 L{x} {300 - h}" stroke="#10B981" stroke-width="6" stroke-linecap="round"/>'
                   f'<path d="M{x} {300 - h * .55} q-30 -14 -46 4 M{x} {300 - h * .72} q30 -16 48 2" stroke="#A3E635" stroke-width="4" fill="none"/>'
                   f'<path d="M{x} {300 - h} l-8 -20 M{x} {300 - h} l0 -24 M{x} {300 - h} l8 -20" stroke="#FDE68A" stroke-width="3"/></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 320" width="1280" height="320">
<style>
.t{{{FONT};font-weight:800;fill:#EEF2F7}} .s{{{FONT};fill:#9AA7B8}}
.dr{{animation:bob 3.2s ease-in-out infinite}} @keyframes bob{{50%{{transform:translateY(-12px)}}}}
.ro{{transform-box:fill-box;transform-origin:center;animation:spin .2s linear infinite}} @keyframes spin{{50%{{transform:scaleX(.2)}}}}
.bm{{animation:beam 2.4s ease-in-out infinite}} @keyframes beam{{0%,100%{{opacity:.15}}50%{{opacity:.45}}}}
.pl{{transform-box:fill-box;transform-origin:50% 100%;animation:sway 4s ease-in-out infinite}} @keyframes sway{{0%,100%{{transform:rotate(-2.5deg)}}50%{{transform:rotate(2.5deg)}}}}
.fi{{animation:fade 1s ease both}} @keyframes fade{{from{{opacity:0}}}}
.sc{{animation:scan 3s ease-in-out infinite alternate}} @keyframes scan{{from{{transform:translateX(-70px)}}to{{transform:translateX(70px)}}}}
.ar{{stroke-dasharray:6 6;animation:flow 1s linear infinite}} @keyframes flow{{to{{stroke-dashoffset:-12}}}}
</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#111A2E"/><stop offset="1" stop-color="#1E1B3A"/></linearGradient>
<linearGradient id="g1" x1="0" x2="1"><stop offset="0" stop-color="#A3E635"/><stop offset=".5" stop-color="#10B981"/><stop offset="1" stop-color="#06B6D4"/></linearGradient>
<linearGradient id="bmg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A3E635" stop-opacity=".7"/><stop offset="1" stop-color="#A3E635" stop-opacity="0"/></linearGradient></defs>
<rect width="1280" height="320" rx="24" fill="url(#bg)"/>
<text class="t fi" x="56" y="112" font-size="54">Altura de maíz con dron</text>
<text class="t fi" x="56" y="168" font-size="30" fill="url(#g1)" style="fill:url(#g1);animation-delay:.3s">CHM = MDS (con maíz) − MDT (sin cultivo)</text>
<text class="s fi" x="56" y="218" font-size="22" style="animation-delay:.6s">DJI Mavic 3M RTK · OpenDroneMap · Python · El Cerrito, Valle del Cauca</text>
<text class="s fi" x="56" y="256" font-size="22" style="animation-delay:.9s">21 mapas · 30 diapositivas · validación del nivel cero</text>
<g class="sc"><path class="bm" d="M955 92 L870 300 L1090 300 L1005 92 Z" fill="url(#bmg)"/></g>
<g class="dr"><rect x="935" y="62" width="90" height="30" rx="12" fill="#E2E8F0"/><circle cx="980" cy="96" r="7" fill="#06B6D4"/>
<line x1="935" y1="70" x2="885" y2="52" stroke="#94A3B8" stroke-width="5"/><line x1="1025" y1="70" x2="1075" y2="52" stroke="#94A3B8" stroke-width="5"/>
<ellipse class="ro" cx="880" cy="50" rx="30" ry="5" fill="#CBD5E1"/><ellipse class="ro" cx="1080" cy="50" rx="30" ry="5" fill="#CBD5E1"/></g>
{plants}
<line x1="790" y1="302" x2="1180" y2="302" stroke="#B7895B" stroke-width="5"/>
<line class="ar" x1="1210" y1="120" x2="1210" y2="298" stroke="#F59E0B" stroke-width="4"/>
<text class="t" x="1200" y="210" font-size="18" text-anchor="end" style="fill:#F59E0B">altura</text>
</svg>"""


def kpis(S, L):
    l1, l2 = L["lotes"][0], L["lotes"][1]
    v2 = l2.get("validacion_cero_cm") or {}
    cards = [("Altura mediana", nf(S["chm_mediana_m"]), "m", C1, S["chm_mediana_m"] / 3.5),
             ("Plantas altas (P95)", nf(S["chm_p95_m"]), "m", "#10B981", S["chm_p95_m"] / 3.5),
             ("Error del cero · Lote 2", nf(v2.get("rmse", 0), 1), "cm RMSE", C2, 1 - v2.get("rmse", 0) / 10),
             ("Área de maíz medida", nf(L["total"]["area_cultivo_ha"]), "ha", "#F59E0B", L["total"]["area_cultivo_ha"] / 2),
             ("Mapas cartográficos", "21", "A3 1:2.000", "#EC4899", 1.0)]
    g = ""
    for i, (k, v, u, c, frac) in enumerate(cards):
        x = 10 + i * 254
        g += (f'<g class="cd" style="animation-delay:{i * .18:.2f}s"><rect x="{x}" y="10" width="240" height="150" rx="18" fill="#111A2E" stroke="rgba(255,255,255,.1)"/>'
              f'<text x="{x + 20}" y="44" font-size="16" class="s">{k}</text>'
              f'<text x="{x + 20}" y="102" font-size="46" class="t" style="fill:{c}">{v}</text>'
              f'<text x="{x + 20}" y="130" font-size="16" class="s">{u}</text>'
              f'<rect x="{x + 20}" y="142" width="200" height="6" rx="3" fill="rgba(255,255,255,.08)"/>'
              f'<rect class="br" style="animation-delay:{.4 + i * .18:.2f}s" x="{x + 20}" y="142" width="{200 * max(0.05, min(1, frac)):.0f}" height="6" rx="3" fill="{c}"/></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 170" width="1280" height="170">
<style>.t{{{FONT};font-weight:800;fill:#EEF2F7}} .s{{{FONT};fill:#9AA7B8}}
.cd{{animation:up .8s cubic-bezier(.2,.7,.2,1) both}} @keyframes up{{from{{opacity:0;transform:translateY(18px)}}}}
.br{{transform-box:fill-box;transform-origin:0 50%;animation:grow 1.4s cubic-bezier(.2,.7,.2,1) both}} @keyframes grow{{from{{transform:scaleX(0)}}}}
</style>{g}</svg>"""


def pipeline():
    steps = [("161 fotos RGB", "RTK · 4-sep", "#A3E635"), ("OpenDroneMap", "MDS 2,5 cm", "#10B981"), ("Vuelo de mayo", "MDT sin cultivo", "#D6B48C"),
             ("Ajuste A2", "suelo de sept.", "#06B6D4"), ("CHM", "MDS − MDT", "#F59E0B"), ("Validación", "bloques 4 m", "#8B5CF6"),
             ("Métricas", "P95 · lotes", "#EC4899")]
    g = ""
    w = 168
    for i, (t, s, c) in enumerate(steps):
        x = 14 + i * (w + 14)
        g += (f'<g class="nd" style="animation-delay:{i * .25:.2f}s"><rect x="{x}" y="30" width="{w}" height="96" rx="16" fill="#111A2E" stroke="{c}" stroke-width="2"/>'
              f'<circle cx="{x + 24}" cy="56" r="12" fill="{c}"/><text x="{x + 24}" y="61" font-size="14" text-anchor="middle" class="t" style="fill:#0B1220">{i + 1}</text>'
              f'<text x="{x + 42}" y="62" font-size="15" class="t">{t}</text><text x="{x + 16}" y="104" font-size="15" class="s">{s}</text></g>')
    path = "M 14 150 L 1262 150"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 175" width="1280" height="175">
<style>.t{{{FONT};font-weight:800;fill:#EEF2F7}} .s{{{FONT};fill:#9AA7B8}}
.nd{{animation:up .7s ease both}} @keyframes up{{from{{opacity:0;transform:translateY(14px)}}}}
.fl{{stroke-dasharray:10 10;animation:flow 1s linear infinite}} @keyframes flow{{to{{stroke-dashoffset:-20}}}}
.dot{{animation:mv 5s linear infinite}} @keyframes mv{{from{{transform:translateX(0)}}to{{transform:translateX(1240px)}}}}
</style>
<defs><linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#A3E635"/><stop offset=".5" stop-color="#06B6D4"/><stop offset="1" stop-color="#EC4899"/></linearGradient></defs>
{g}<path class="fl" d="{path}" stroke="url(#gl)" stroke-width="4" fill="none"/><circle class="dot" cx="18" cy="150" r="7" fill="#EEF2F7"/></svg>"""


def lots_svg(L):
    lots = L["lotes"]
    W, H = 1280, 420
    x0, y0, y1, vmin, vmax = 90, 50, 350, 1.5, 3.5
    Y = lambda v: y1 - (v - vmin) / (vmax - vmin) * (y1 - y0)  # noqa: E731
    g = ""
    for v in [1.5, 2.0, 2.5, 3.0, 3.5]:
        g += f'<line x1="{x0}" y1="{Y(v):.0f}" x2="700" y2="{Y(v):.0f}" stroke="rgba(255,255,255,.08)"/><text x="{x0 - 12}" y="{Y(v) + 6:.0f}" font-size="16" class="s" text-anchor="end">{nf(v, 1)} m</text>'
    for i, d in enumerate(lots[:2]):
        c = [C1, C2][i]
        cx = 240 + i * 300
        g += (f'<g class="bx" style="animation-delay:{.2 + i * .3:.1f}s">'
              f'<line x1="{cx}" y1="{Y(d["p5"]):.0f}" x2="{cx}" y2="{Y(d["p95"]):.0f}" stroke="{c}" stroke-width="4"/>'
              f'<rect x="{cx - 70}" y="{Y(d["p75"]):.0f}" width="140" height="{Y(d["p25"]) - Y(d["p75"]):.0f}" rx="12" fill="{c}" fill-opacity=".25" stroke="{c}" stroke-width="3"/>'
              f'<line x1="{cx - 70}" y1="{Y(d["p50"]):.0f}" x2="{cx + 70}" y2="{Y(d["p50"]):.0f}" stroke="#fff" stroke-width="5"/>'
              f'<text x="{cx + 82}" y="{Y(d["p50"]) + 7:.0f}" font-size="24" class="t">{nf(d["p50"])} m</text>'
              f'<text x="{cx}" y="{y1 + 40}" font-size="22" class="t" text-anchor="middle" style="fill:{c}">{d["nombre"]} · {nf(d["area_ha"])} ha</text></g>')
    rows = [("Mediana", "p50", "m", 2), ("P95", "p95", "m", 2), ("P98", "p98", "m", 2), ("CV", "cv", "%", 0), ("Cobertura", "cobertura_pct", "%", 0), ("NDVI", "ndvi_mediana", "", 2)]
    t = f'<text x="780" y="70" font-size="18" class="s">Variable</text><text x="1010" y="70" font-size="18" class="t" style="fill:{C1}" text-anchor="end">{lots[0]["nombre"]}</text><text x="1220" y="70" font-size="18" class="t" style="fill:{C2}" text-anchor="end">{lots[1]["nombre"]}</text>'
    for j, (lab, k, u, dec) in enumerate(rows):
        y = 112 + j * 42
        t += (f'<g class="rw" style="animation-delay:{.5 + j * .12:.2f}s"><rect x="770" y="{y - 28}" width="470" height="36" rx="8" fill="rgba(255,255,255,{.05 if j % 2 == 0 else .02})"/>'
              f'<text x="780" y="{y - 3}" font-size="19" class="s">{lab}</text>'
              f'<text x="1010" y="{y - 3}" font-size="20" class="t" text-anchor="end">{nf(lots[0][k], dec)} {u}</text>'
              f'<text x="1220" y="{y - 3}" font-size="20" class="t" text-anchor="end">{nf(lots[1][k], dec)} {u}</text></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<style>.t{{{FONT};font-weight:800;fill:#EEF2F7}} .s{{{FONT};fill:#9AA7B8}}
.bx{{transform-box:fill-box;transform-origin:50% 100%;animation:rise 1s cubic-bezier(.2,.7,.2,1) both}} @keyframes rise{{from{{opacity:0;transform:scaleY(.2)}}}}
.rw{{animation:fd .6s ease both}} @keyframes fd{{from{{opacity:0}}}}
</style><rect width="{W}" height="{H}" rx="22" fill="#0B1220"/>
<text x="40" y="30" font-size="18" class="s">Altura de planta por lote: caja = P25–P75 · línea = P5–P95 · blanco = mediana</text>{g}{t}</svg>"""


def export_maps(cfg):
    """Copia los mapas A3 (tema claro) a docs/mapas en JPG, miniaturas y un atlas PDF liviano."""
    from PIL import Image
    src = sorted(cfg.out("mapas", "x").parent.glob("*.png"))
    if not src:
        return
    dst = ROOT / "docs" / "mapas"
    (dst / "mini").mkdir(parents=True, exist_ok=True)
    pages = []
    for p in src:
        im = Image.open(p).convert("RGB")
        im.thumbnail((3300, 3300), Image.LANCZOS)
        im.save(dst / f"{p.stem}.jpg", "JPEG", quality=86, optimize=True, progressive=True)
        t = im.copy()
        t.thumbnail((700, 700), Image.LANCZOS)
        t.save(dst / "mini" / f"{p.stem}.jpg", "JPEG", quality=82, optimize=True)
        pages.append(im)
    pages[0].save(dst / "atlas_mapas.pdf", save_all=True, append_images=pages[1:], resolution=200)
    figs = cfg.out("figs", "presentacion", "x").parent
    for k in (1, 2, 3):
        f = figs / f"chm_lote{k}.jpg"
        if f.exists():
            Image.open(f).convert("RGB").save(dst / f"lote{k}_altura.jpg", "JPEG", quality=88, optimize=True)
    print("ok mapas →", dst)


def main():
    cfg = load_config()
    figs = cfg.out("figs", "presentacion", "x").parent
    S = json.loads((figs / "resumen.json").read_text(encoding="utf-8"))
    L = json.loads((figs / "lotes.json").read_text(encoding="utf-8"))
    out = ROOT / "docs" / "readme"
    out.mkdir(parents=True, exist_ok=True)
    for name, svg in (("banner", banner()), ("indicadores", kpis(S, L)), ("flujo", pipeline()), ("lotes", lots_svg(L))):
        (out / f"{name}.svg").write_text(svg, encoding="utf-8")
        print("ok", name)
    if "--sin-mapas" not in sys.argv:
        export_maps(cfg)


if __name__ == "__main__":
    main()
