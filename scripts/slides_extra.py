"""Diapositivas adicionales: metodología detallada, resultados por lote y veredicto.

Los gráficos se generan como SVG en línea (nítidos y animados al entrar en la diapositiva).
"""
from __future__ import annotations

C1, C2 = "#A3E635", "#06B6D4"           # Lote 1, Lote 2
COLS = [C1, C2, "#F59E0B", "#EC4899"]

EXTRA_CSS = r"""
.ln{stroke-dasharray:1;stroke-dashoffset:1;transition:stroke-dashoffset 1.8s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i,0)*160ms + 350ms)}
.slide.active .ln{stroke-dashoffset:0}
.gy{transform:scaleY(0);transform-box:fill-box;transform-origin:50% 100%;transition:transform 1.1s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i,0)*110ms + 350ms)}
.slide.active .gy{transform:scaleY(1)}
.gx{transform:scaleX(0);transform-box:fill-box;transform-origin:0 50%;transition:transform 1.1s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i,0)*110ms + 350ms)}
.slide.active .gx{transform:scaleX(1)}
.fd{opacity:0;transition:opacity .9s ease;transition-delay:calc(var(--i,0)*120ms + 400ms)}
.slide.active .fd{opacity:1}
.pp{opacity:0;transform:scale(.4);transform-box:fill-box;transform-origin:center;transition:all .6s cubic-bezier(.2,.9,.3,1.3);transition-delay:calc(var(--i,0)*18ms + 300ms)}
.slide.active .pp{opacity:1;transform:none}
@keyframes ray{0%{stroke-dashoffset:40}100%{stroke-dashoffset:0}}
.ray{stroke-dasharray:8 6;animation:ray 1.2s linear infinite}
.mtxt{font-size:31px;line-height:1.45;color:#C9D3E0;max-width:760px}
.mtxt b{color:var(--fg)}
.msplit{display:flex;gap:64px;flex:1;min-height:0;margin-top:36px;align-items:center}
.msplit>.l{flex:0 0 760px;display:flex;flex-direction:column;gap:28px}
.msplit>.rr{flex:1;min-width:0;display:flex;align-items:center;justify-content:center;height:100%}
.chips{display:flex;flex-wrap:wrap;gap:12px}
.chip{padding:9px 18px;border-radius:999px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);font-size:21px;color:#DCE3EC}
.chip b{color:var(--lime)}
.step{display:inline-flex;align-items:center;gap:14px;font-size:22px;color:var(--mut);letter-spacing:.12em;text-transform:uppercase;font-weight:700}
.step i{font-style:normal;width:46px;height:46px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:var(--g1);color:#0B1220;font-size:22px;letter-spacing:0}
.spec{display:grid;grid-template-columns:repeat(2,1fr);gap:16px;width:100%}
.spec div{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px 22px}
.spec span{display:block;font-size:18px;color:var(--mut);letter-spacing:.06em;text-transform:uppercase}
.spec strong{display:block;font-size:30px;margin-top:6px}
.qa{width:100%;border-collapse:separate;border-spacing:0 10px;font-size:23px}
.qa td{padding:14px 18px;background:rgba(255,255,255,.04)}
.qa td:first-child{border-radius:14px 0 0 14px;font-weight:700}
.qa td:last-child{border-radius:0 14px 14px 0;text-align:right;white-space:nowrap}
.ok{color:#A3E635;font-weight:800}.wn{color:#F59E0B;font-weight:800}.no{color:#F87171;font-weight:800}
.tbl{width:100%;border-collapse:collapse;font-size:19px;margin-top:26px}
.tbl th{font-size:17px;color:var(--mut);text-transform:uppercase;letter-spacing:.08em;text-align:right;padding:8px 14px;border-bottom:1px solid rgba(255,255,255,.2)}
.tbl th:first-child,.tbl td:first-child{text-align:left}
.tbl td{padding:4px 14px;text-align:right;border-bottom:1px solid rgba(255,255,255,.06)}
.tbl tr.sec td{color:var(--lime);font-weight:700;padding-top:9px;border-bottom:none;font-size:17px;letter-spacing:.08em;text-transform:uppercase}
.tbl tr:hover td{background:rgba(163,230,53,.06)}
.lotgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.lotgrid .card{padding:22px 26px}
.lotgrid .card .k{font-size:20px}
.lotgrid .mid{font-size:56px}
.lotgrid .unit{font-size:28px}
.minibars{display:flex;align-items:flex-end;gap:12px;height:170px}
.minibars div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:17px;color:var(--mut)}
.minibars em{font-style:normal;color:var(--fg);font-weight:700;font-size:19px}
.minibars span{width:100%;border-radius:8px 8px 3px 3px}
.legend{display:flex;gap:28px;font-size:22px;color:#C9D3E0}
.legend i{display:inline-block;width:26px;height:10px;border-radius:5px;margin-right:10px;vertical-align:middle}
"""


def nf(v, d=2):
    if v is None:
        return "—"
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ----------------------------------------------------------------------------- metodología
def method_slides(S, L):
    l1, l2 = (L["lotes"] + [{}, {}])[:2]
    adj1 = (l1.get("ajuste_A2_cm") or {}).get("mediana")
    adj2 = (l2.get("ajuste_A2_cm") or {}).get("mediana")
    v2 = l2.get("validacion_cero_cm") or {}
    rm = S.get("val_rmse_cm")

    def head(n, title, eyebrow):
        return (f'<p class="eyebrow r" style="--i:0">Metodología · {eyebrow}</p>'
                f'<h2 class="r" style="--i:1;font-size:62px">{title}</h2>'), n

    out = []
    # 1 adquisición
    out.append(f"""
<!-- M1 -->
<section class="slide" data-t="Adquisición">
  <p class="eyebrow r" style="--i:0">Metodología · 1 · Adquisición</p>
  <h2 class="r" style="--i:1;font-size:62px">Dos vuelos RTK, <span class="grad">mismo dron</span>.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">DJI Mavic 3M a 55 m. <b>Mayo:</b> suelo desnudo. <b>Septiembre:</b> maíz maduro. Las 161 fotos de septiembre tienen posición RTK fija, sin puntos de control en tierra.</p>
      <svg viewBox="0 0 760 170" style="width:100%">
        <line class="ln" pathLength="1" x1="40" y1="85" x2="720" y2="85" stroke="url(#gtl)" stroke-width="6" stroke-linecap="round"/>
        <defs><linearGradient id="gtl"><stop offset="0" stop-color="#D6B48C"/><stop offset="1" stop-color="#A3E635"/></linearGradient></defs>
        <circle class="pp" style="--i:10" cx="40" cy="85" r="16" fill="#D6B48C"/><circle class="pp" style="--i:40" cx="720" cy="85" r="16" fill="#A3E635"/>
        <text x="40" y="45" fill="#D6B48C" font-size="24" font-weight="700" text-anchor="start">8-may-2026</text>
        <text x="40" y="140" fill="#9AA7B8" font-size="21">sin cultivo · terreno</text>
        <text x="720" y="45" fill="#A3E635" font-size="24" font-weight="700" text-anchor="end">4-sep-2026</text>
        <text x="720" y="140" fill="#9AA7B8" font-size="21" text-anchor="end">maíz maduro · superficie</text>
        <text class="fd" style="--i:6" x="380" y="70" fill="#EEF2F7" font-size="28" font-weight="800" text-anchor="middle">119 días</text>
      </svg>
    </div>
    <div class="rr r" style="--i:3">
      <div class="spec">
        <div><span>Cámara RGB</span><strong>20 MP · 4/3 CMOS</strong></div>
        <div><span>Multiespectral</span><strong>G · R · RE · NIR</strong></div>
        <div><span>Altura de vuelo</span><strong>55 m</strong></div>
        <div><span>Píxel en terreno</span><strong>1,5 cm RGB · 2,5 cm MS</strong></div>
        <div><span>Posicionamiento</span><strong>RTK fijo 161/161</strong></div>
        <div><span>Área volada</span><strong>8,2 ha</strong></div>
        <div><span>Alturas</span><strong>Elipsoidales GRS80</strong></div>
        <div><span>Ubicación</span><strong>El Cerrito, Valle</strong></div>
      </div>
    </div>
  </div>
</section>""")

    # 2 fotogrametría
    cams = [(160, 70), (380, 40), (600, 70)]
    pts = [(120, 330), (230, 300), (330, 320), (430, 290), (540, 315), (650, 300)]
    rays = "".join(f'<line class="ray" x1="{cx}" y1="{cy + 22}" x2="{px}" y2="{py}" stroke="#06B6D4" stroke-opacity=".55" stroke-width="2"/>'
                   for cx, cy in cams for px, py in pts[::2] + pts[1::2][:1])
    camsvg = "".join(f'<g class="pp" style="--i:{8 + i * 6}"><rect x="{cx - 34}" y="{cy - 12}" width="68" height="26" rx="8" fill="#E2E8F0"/>'
                     f'<circle cx="{cx}" cy="{cy + 18}" r="7" fill="#06B6D4"/></g>' for i, (cx, cy) in enumerate(cams))
    ptsvg = "".join(f'<circle class="pp" style="--i:{20 + i * 3}" cx="{px}" cy="{py}" r="8" fill="#A3E635"/>' for i, (px, py) in enumerate(pts))
    cloud = "".join(f'<circle class="pp" style="--i:{30 + i}" cx="{100 + (i * 37) % 580}" cy="{300 + ((i * 53) % 60)}" r="3" fill="#A3E635" fill-opacity=".6"/>' for i, _ in enumerate(range(48)))
    out.append(f"""
<!-- M2 -->
<section class="slide" data-t="Fotogrametría">
  <p class="eyebrow r" style="--i:0">Metodología · 2 · Fotogrametría</p>
  <h2 class="r" style="--i:1;font-size:62px">De fotos a <span class="grad">nube 3D</span>, con software libre.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">OpenDroneMap empareja puntos entre fotos, reconstruye la posición de cada cámara y densifica la escena. Resultado: <b>42 millones de puntos</b>, modelo de superficie a 2,5 cm y ortomosaico a 1,5 cm.</p>
      <div class="chips"><span class="chip">ODM <b>3.6.2</b></span><span class="chip">pc-quality <b>high</b></span><span class="chip">feature-quality <b>high</b></span><span class="chip">MDS <b>2,5 cm</b></span><span class="chip">orto <b>1,5 cm</b></span><span class="chip">UTM 18N → <b>EPSG:9377</b></span></div>
    </div>
    <div class="rr r" style="--i:3">
      <svg viewBox="0 0 760 420" style="width:100%;max-height:640px">{rays}{camsvg}{cloud}{ptsvg}
        <path class="ln" style="--i:4" pathLength="1" d="M60 345 Q160 300 240 320 T420 300 T600 318 T720 305" stroke="#A3E635" stroke-width="4" fill="none"/>
        <text x="380" y="405" fill="#9AA7B8" font-size="22" text-anchor="middle">cámaras → puntos homólogos → nube densa → MDS</text>
      </svg>
    </div>
  </div>
</section>""")

    # 3 integración
    layers = [("Ortomosaico RGB · mayo", "#D6B48C"), ("MDS · septiembre (ODM)", "#A3E635"),
              ("Multiespectral · septiembre", "#EC4899"), ("Ortomosaico RGB · septiembre", "#06B6D4")]
    lay = "".join(f'<g class="fd" style="--i:{2 + i * 2}"><path d="M120 {300 - i * 62} L420 {230 - i * 62} L700 {300 - i * 62} L400 {370 - i * 62} Z" fill="{c}" fill-opacity=".22" stroke="{c}" stroke-width="2.5"/>'
                  f'<text x="712" y="{306 - i * 62}" fill="{c}" font-size="20" font-weight="700">{t}</text></g>' for i, (t, c) in enumerate(layers))
    out.append(f"""
<!-- M3 -->
<section class="slide" data-t="Integración">
  <p class="eyebrow r" style="--i:0">Metodología · 3 · Integración</p>
  <h2 class="r" style="--i:1;font-size:62px">Todas las capas en <span class="grad">la misma grilla</span>.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">Todo se reproyecta a <b>MAGNA-SIRGAS Origen Nacional</b> con píxel de 5 cm. Entre vuelos, el desfase es de 3–5 cm en horizontal y +2 cm en vertical; el vertical se corrige.</p>
      <div class="chips"><span class="chip">grilla <b>5 cm</b></span><span class="chip">desfase H <b>3–5 cm</b></span><span class="chip">sesgo V <b>+2,0 cm</b></span><span class="chip">MS ↔ RGB <b>1–9 cm</b></span></div>
    </div>
    <div class="rr r" style="--i:3"><svg viewBox="0 0 1000 420" style="width:100%">{lay}</svg></div>
  </div>
</section>""")

    # 4 MDT A
    out.append("""
<!-- M4 -->
<section class="slide" data-t="Terreno">
  <p class="eyebrow r" style="--i:0">Metodología · 4 · Terreno (MDT)</p>
  <h2 class="r" style="--i:1;font-size:62px">El suelo de mayo <span class="grad">es el terreno</span>.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">Del modelo de mayo se retiran objetos (filtro <b>top-hat</b> de 8 m, más de 30 cm) y vegetación (<b>ExG &gt; 0,15</b>). Los huecos se rellenan interpolando el suelo vecino.</p>
      <div class="legend"><span><i style="background:#9AA7B8"></i>MDS de mayo</span><span><i style="background:#D6B48C"></i>MDT limpio</span></div>
    </div>
    <div class="rr r" style="--i:3">
      <svg viewBox="0 0 900 420" style="width:100%">
        <path class="ln" pathLength="1" d="M20 300 L150 296 L170 150 L290 150 L300 296 L420 300 Q470 160 540 300 L640 298 L650 270 L660 300 L680 268 L690 300 L880 296" stroke="#9AA7B8" stroke-width="4" fill="none"/>
        <path class="ln" style="--i:5" pathLength="1" d="M20 304 Q300 300 450 306 T880 300" stroke="#D6B48C" stroke-width="7" fill="none" stroke-dasharray="1"/>
        <text class="fd" style="--i:3" x="230" y="135" fill="#9AA7B8" font-size="22" text-anchor="middle">casa</text>
        <text class="fd" style="--i:4" x="480" y="148" fill="#9AA7B8" font-size="22" text-anchor="middle">árbol</text>
        <text class="fd" style="--i:5" x="670" y="250" fill="#9AA7B8" font-size="22" text-anchor="middle">maleza</text>
        <text class="fd" style="--i:8" x="450" y="360" fill="#D6B48C" font-size="24" font-weight="700" text-anchor="middle">MDT: superficie del suelo</text>
      </svg>
    </div>
  </div>
</section>""")

    # 5 MDT A2
    soil = [(90, 282), (160, 279), (250, 284), (420, 281), (530, 276), (610, 279), (700, 274), (800, 277)]
    soilsvg = "".join(f'<circle class="pp" style="--i:{16 + i * 3}" cx="{x}" cy="{y}" r="9" fill="#06B6D4"/>' for i, (x, y) in enumerate(soil))
    out.append(f"""
<!-- M5 -->
<section class="slide" data-t="Ajuste del terreno">
  <p class="eyebrow r" style="--i:0">Metodología · 5 · Ajuste (MDT A2)</p>
  <h2 class="r" style="--i:1;font-size:62px">Septiembre <span class="grad">corrige</span> los cambios del suelo.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">Donde el suelo se ve en septiembre (NDVI &lt; 0,25, mínimo local, rugosidad &lt; 4 cm) se mide la diferencia con mayo y se aplica un <b>ajuste suave</b>, limitado a ±15 cm.</p>
      <div class="chips"><span class="chip">celdas <b>10 m</b></span><span class="chip">mínimo <b>200 px</b></span><span class="chip">ajuste Lote 1 <b>+{nf(adj1, 1)} cm</b></span><span class="chip">ajuste Lote 2 <b>+{nf(adj2, 1)} cm</b></span></div>
    </div>
    <div class="rr r" style="--i:3">
      <svg viewBox="0 0 900 420" style="width:100%">
        <path class="ln" pathLength="1" d="M40 300 Q300 296 450 302 T860 296" stroke="#D6B48C" stroke-width="6" fill="none"/>
        {soilsvg}
        <path class="ln" style="--i:6" pathLength="1" d="M40 284 Q300 280 450 280 T860 275" stroke="#A3E635" stroke-width="6" fill="none"/>
        <text class="fd" style="--i:2" x="40" y="340" fill="#D6B48C" font-size="23">MDT de mayo</text>
        <text class="fd" style="--i:5" x="40" y="240" fill="#06B6D4" font-size="23">suelo visible en septiembre</text>
        <text class="fd" style="--i:8" x="860" y="250" fill="#A3E635" font-size="23" text-anchor="end" font-weight="700">MDT A2 ajustado</text>
      </svg>
    </div>
  </div>
</section>""")

    # 6 CHM
    plants = "".join(f'<g class="plant"><path class="gy" style="--i:{4 + i}" d="M{x} 330 L{x} {330 - h}" stroke="#10B981" stroke-width="7" stroke-linecap="round"/>'
                     f'<path class="fd" style="--i:{6 + i}" d="M{x} {330 - h * 0.55} q-38 -18 -58 4 M{x} {330 - h * 0.7} q38 -20 60 2" stroke="#A3E635" stroke-width="5" fill="none"/>'
                     f'<path class="fd" style="--i:{8 + i}" d="M{x} {330 - h} l-10 -26 M{x} {330 - h} l0 -30 M{x} {330 - h} l10 -26" stroke="#FDE68A" stroke-width="4"/></g>'
                     for i, (x, h) in enumerate([(140, 200), (290, 230), (440, 215), (590, 240), (740, 205)]))
    out.append(f"""
<!-- M6 -->
<section class="slide" data-t="Altura (CHM)">
  <p class="eyebrow r" style="--i:0">Metodología · 6 · Altura de planta</p>
  <h2 class="r" style="--i:1;font-size:62px">Altura = <span class="grad">superficie</span> − <span class="grad2">terreno</span>.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">A cada píxel de 5 cm se le resta el terreno ajustado. Se considera cultivo todo valor <b>entre 0,20 y 4 m</b> dentro de los lotes; lo demás se excluye.</p>
      <div class="chips"><span class="chip">CHM = MDS − MDT A2</span><span class="chip">cultivo <b>0,2–4 m</b></span><span class="chip">{nf(L["total"].get("n_px", 0) / 1e6, 1)} <b>M píxeles</b></span></div>
    </div>
    <div class="rr r" style="--i:3">
      <svg viewBox="0 0 900 440" style="width:100%">
        <defs><marker id="ar2" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#F59E0B"/></marker></defs>
        <path class="ln" pathLength="1" d="M40 332 Q450 326 860 334" stroke="#D6B48C" stroke-width="7" fill="none"/>
        {plants}
        <path class="ln" style="--i:9" pathLength="1" d="M60 120 Q140 100 220 112 T360 90 T520 106 T660 82 T840 116" stroke="#A3E635" stroke-width="5" fill="none" stroke-dasharray="1"/>
        <line class="fd" style="--i:11" x1="830" y1="122" x2="830" y2="326" stroke="#F59E0B" stroke-width="5" marker-start="url(#ar2)" marker-end="url(#ar2)"/>
        <text class="fd" style="--i:11" x="815" y="230" fill="#F59E0B" font-size="26" font-weight="800" text-anchor="end">CHM</text>
        <text x="60" y="80" fill="#A3E635" font-size="22">MDS septiembre</text><text x="60" y="380" fill="#D6B48C" font-size="22">MDT A2</text>
      </svg>
    </div>
  </div>
</section>""")

    # 7 validación
    import random
    rnd = random.Random(7)
    blocks = []
    for r_ in range(7):
        for c_ in range(11):
            if rnd.random() < 0.82:
                hold = rnd.random() < 0.2
                blocks.append(f'<rect class="pp" style="--i:{r_ * 11 + c_}" x="{30 + c_ * 72}" y="{20 + r_ * 56}" width="62" height="46" rx="8" '
                              f'fill="{"#F97316" if hold else "#0EA5E9"}" fill-opacity="{0.95 if hold else 0.55}"/>')
    out.append(f"""
<!-- M7 -->
<section class="slide" data-t="Diseño de validación">
  <p class="eyebrow r" style="--i:0">Metodología · 7 · Validación</p>
  <h2 class="r" style="--i:1;font-size:62px">Bloques de suelo <span class="grad">reservados</span> miden el error.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">El suelo visible se divide en bloques de 4 m: <b>80 % ajusta</b>, <b>20 % valida</b>. Sobre suelo la altura debería ser cero; se reportan sesgo, RMSE y NMAD (Höhle &amp; Höhle, 2009).</p>
      <div class="chips"><span class="chip">RMSE global <b>{nf(rm, 1)} cm</b></span><span class="chip">Lote 2 RMSE <b>{nf(v2.get("rmse"), 1)} cm</b></span><span class="chip">Lote 2 NMAD <b>{nf(v2.get("nmad"), 1)} cm</b></span></div>
      <div class="legend"><span><i style="background:#0EA5E9"></i>ajuste (80 %)</span><span><i style="background:#F97316"></i>validación (20 %)</span></div>
    </div>
    <div class="rr r" style="--i:3"><svg viewBox="0 0 830 420" style="width:100%">{''.join(blocks)}</svg></div>
  </div>
</section>""")

    # 8 métricas
    import math
    dots = []
    rnd = random.Random(3)
    vals = sorted(min(3.4, max(0.3, rnd.gauss(2.45, 0.42))) for _ in range(120))
    for i, v in enumerate(vals):
        col = i % 15
        dots.append((v, col))
    cnt = {}
    svgd = []
    for i, (v, col) in enumerate(dots):
        b = round(v * 10)
        k = cnt.get(b, 0)
        cnt[b] = k + 1
        x = 60 + (v - 0.2) / 3.4 * 740
        y = 360 - k * 18
        svgd.append(f'<circle class="pp" style="--i:{i // 2}" cx="{x:.1f}" cy="{y}" r="7.5" fill="#10B981" fill-opacity=".85"/>')
    pq = lambda p: vals[min(len(vals) - 1, int(p / 100 * len(vals)))]  # noqa: E731
    marks = ""
    for i, (p, c) in enumerate([(50, "#EEF2F7"), (90, "#FDE725"), (95, "#F59E0B"), (98, "#EC4899")]):
        x = 60 + (pq(p) - 0.2) / 3.4 * 740
        marks += (f'<line class="fd" style="--i:{10 + i * 2}" x1="{x:.1f}" y1="60" x2="{x:.1f}" y2="375" stroke="{c}" stroke-width="3" stroke-dasharray="7 6"/>'
                  f'<text class="fd" style="--i:{10 + i * 2}" x="{x:.1f}" y="{48 - (i % 2) * 22}" fill="{c}" font-size="22" font-weight="800" text-anchor="middle">P{p}</text>')
    out.append(f"""
<!-- M8 -->
<section class="slide" data-t="Métricas">
  <p class="eyebrow r" style="--i:0">Metodología · 8 · Métricas</p>
  <h2 class="r" style="--i:1;font-size:62px">Percentiles, <span class="grad">no promedios</span>.</h2>
  <div class="msplit">
    <div class="l r" style="--i:2">
      <p class="mtxt">El dron ve el dosel y subestima las puntas delgadas. Por eso se reportan <b>P90, P95 y P98</b> en celdas de 5 m con al menos 100 píxeles de cultivo (Malambo et al., 2018).</p>
      <div class="chips"><span class="chip">celdas <b>5 × 5 m</b></span><span class="chip">≥ <b>100 px</b></span><span class="chip">P50 · P90 · <b>P95</b> · P98 · P99</span></div>
    </div>
    <div class="rr r" style="--i:3"><svg viewBox="0 0 860 420" style="width:100%">{''.join(svgd)}{marks}
      <line x1="50" y1="378" x2="820" y2="378" stroke="#33415A" stroke-width="2"/>
      <text x="430" y="412" fill="#9AA7B8" font-size="21" text-anchor="middle">altura de los píxeles de una celda de 5 m (m)</text></svg></div>
  </div>
</section>""")

    # 9 control de calidad
    out.append(f"""
<!-- M9 -->
<section class="slide" data-t="Control de calidad">
  <p class="eyebrow r" style="--i:0">Metodología · 9 · Control de calidad</p>
  <h2 class="r" style="--i:1;font-size:62px">Seis pruebas antes de <span class="grad">creer el número</span>.</h2>
  <table class="qa r" style="--i:2;margin-top:34px">
    <tr><td>Calibración radiométrica</td><td>árboles NDVI 0,79 · techos 0,04 · suelo 0,23</td><td class="ok">✓ reflectancia</td></tr>
    <tr><td>Alineación horizontal mayo–septiembre</td><td>3 cm N · 5 cm E en casas y caminos</td><td class="ok">✓ &lt; 1 mm en altura</td></tr>
    <tr><td>Sesgo vertical en zonas estables</td><td>+2,0 cm, corregido</td><td class="ok">✓</td></tr>
    <tr><td>Valores extremos en lotes</td><td>&lt; −0,10 m: 0,17 % · &gt; 4 m: 0,03 %</td><td class="ok">✓</td></tr>
    <tr><td>MDT por nube (CSF, ODM)</td><td>bajo maíz denso no ve el suelo</td><td class="no">✗ descartados</td></tr>
    <tr><td>Suelo de referencia por lote</td><td>Lote 2: {nf((l2.get("validacion_cero_cm") or {}).get("area_m2"), 0)} m² · Lote 1: {nf((l1.get("validacion_cero_cm") or {}).get("area_m2"), 1)} m²</td><td class="wn">⚠ Lote 1 débil</td></tr>
  </table>
</section>""")
    return "\n".join(out)


# ----------------------------------------------------------------------------- gráficos por lote
def _axis_y(x0, y0, y1, vmax, step, H0, fmt="{:.1f}"):
    s = ""
    v = 0.0
    while v <= vmax + 1e-9:
        y = y1 - (v / vmax) * (y1 - y0)
        s += f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + H0}" y2="{y:.1f}" stroke="rgba(255,255,255,.07)"/>'
        s += f'<text x="{x0 - 12}" y="{y + 7:.1f}" fill="#9AA7B8" font-size="20" text-anchor="end">{fmt.format(v).replace(".", ",")}</text>'
        v += step
    return s


def svg_box(lots, W=760, H=600):
    x0, y0, y1, vmax = 80, 30, H - 70, 3.6
    Y = lambda v: y1 - v / vmax * (y1 - y0)  # noqa: E731
    s = _axis_y(x0, y0, y1, vmax, 0.5, W - x0 - 20)
    n = len(lots)
    for i, d in enumerate(lots):
        c = COLS[i % 4]
        cx = x0 + (i + 0.5) * (W - x0 - 20) / n
        bw = 130
        s += (f'<line class="ln" style="--i:{i * 3}" pathLength="1" x1="{cx}" y1="{Y(d["p5"]):.1f}" x2="{cx}" y2="{Y(d["p95"]):.1f}" stroke="{c}" stroke-width="4"/>'
              f'<rect class="gy" style="--i:{i * 3 + 1}" x="{cx - bw / 2}" y="{Y(d["p75"]):.1f}" width="{bw}" height="{Y(d["p25"]) - Y(d["p75"]):.1f}" rx="12" fill="{c}" fill-opacity=".28" stroke="{c}" stroke-width="3"/>'
              f'<line class="fd" style="--i:{i * 3 + 4}" x1="{cx - bw / 2}" y1="{Y(d["p50"]):.1f}" x2="{cx + bw / 2}" y2="{Y(d["p50"]):.1f}" stroke="#fff" stroke-width="5"/>'
              f'<circle class="pp" style="--i:{30 + i * 6}" cx="{cx}" cy="{Y(d["p98"]):.1f}" r="8" fill="{c}"/>'
              f'<text class="fd" style="--i:{i * 3 + 5}" x="{cx + bw / 2 + 12}" y="{Y(d["p50"]) + 8:.1f}" fill="#fff" font-size="24" font-weight="800">{nf(d["p50"])}</text>'
              f'<text x="{cx}" y="{H - 30}" fill="{c}" font-size="26" font-weight="800" text-anchor="middle">{d["nombre"]}</text>')
    s += f'<text x="20" y="{(y0 + y1) / 2}" fill="#9AA7B8" font-size="20" transform="rotate(-90 20 {(y0 + y1) / 2})" text-anchor="middle">altura de planta (m)</text>'
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%;max-height:100%">{s}</svg>'


def svg_hist(lots, W=900, H=470):
    x0, x1, y0, y1 = 70, W - 20, 30, H - 60
    hmax = max(max(d["hist"]) for d in lots) * 1.08
    s = ""
    for v in range(0, 5):
        x = x0 + v / 4 * (x1 - x0)
        s += f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="rgba(255,255,255,.07)"/><text x="{x:.1f}" y="{y1 + 30}" fill="#9AA7B8" font-size="20" text-anchor="middle">{v} m</text>'
    for i, d in enumerate(lots):
        c = COLS[i % 4]
        e, h = d["hist_edges"], d["hist"]
        pts = [(x0 + (e[j] + e[j + 1]) / 2 / 4 * (x1 - x0), y1 - h[j] / hmax * (y1 - y0)) for j in range(len(h))]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        area = f"M{pts[0][0]:.1f},{y1} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{pts[-1][0]:.1f},{y1} Z"
        s += (f'<path class="fd" style="--i:{4 + i * 2}" d="{area}" fill="{c}" fill-opacity=".18"/>'
              f'<polyline class="ln" style="--i:{i * 2}" pathLength="1" points="{line}" fill="none" stroke="{c}" stroke-width="4"/>')
        xm = x0 + d["p50"] / 4 * (x1 - x0)
        s += f'<line class="fd" style="--i:{8 + i}" x1="{xm:.1f}" y1="{y0}" x2="{xm:.1f}" y2="{y1}" stroke="{c}" stroke-width="2" stroke-dasharray="6 6"/>'
    s += f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="#33415A" stroke-width="2"/>'
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%">{s}</svg>'


def svg_profile(lots, W=900, H=470):
    x0, x1, y0, y1 = 80, W - 20, 30, H - 60
    dmax = max(max(p[0] for p in d["perfil_ns"]) - min(p[0] for p in d["perfil_ns"]) for d in lots if d.get("perfil_ns"))
    vmin, vmax = 1.5, 3.5
    s = ""
    v = vmin
    while v <= vmax + 1e-9:
        y = y1 - (v - vmin) / (vmax - vmin) * (y1 - y0)
        s += f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="rgba(255,255,255,.07)"/><text x="{x0 - 12}" y="{y + 7:.1f}" fill="#9AA7B8" font-size="20" text-anchor="end">{nf(v, 1)}</text>'
        v += 0.5
    for t in range(0, int(dmax) + 1, 50):
        x = x0 + t / dmax * (x1 - x0)
        s += f'<text x="{x:.1f}" y="{y1 + 30}" fill="#9AA7B8" font-size="20" text-anchor="middle">{t} m</text>'
    for i, d in enumerate(lots):
        c = COLS[i % 4]
        pr = d.get("perfil_ns") or []
        if not pr:
            continue
        ytop = max(p[0] for p in pr)
        for k, dash in ((1, ""), (2, ' stroke-dasharray="1"')):
            pts = " ".join(f"{x0 + (ytop - p[0]) / dmax * (x1 - x0):.1f},{y1 - (min(max(p[k], vmin), vmax) - vmin) / (vmax - vmin) * (y1 - y0):.1f}" for p in pr)
            s += f'<polyline class="ln" style="--i:{i * 2 + k}" pathLength="1" points="{pts}" fill="none" stroke="{c}" stroke-width="{4 if k == 1 else 2.5}" stroke-opacity="{1 if k == 1 else .55}"/>'
    s += f'<text x="{(x0 + x1) / 2}" y="{H - 4}" fill="#9AA7B8" font-size="20" text-anchor="middle">distancia desde el borde norte del lote</text>'
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%">{s}</svg>'


def svg_pct(lots, W=900, H=470):
    keys = [1, 5, 10, 25, 50, 75, 90, 95, 98, 99]
    x0, x1, y0, y1 = 80, W - 30, 30, H - 60
    vmin, vmax = 1.0, 3.5
    s = ""
    v = vmin
    while v <= vmax + 1e-9:
        y = y1 - (v - vmin) / (vmax - vmin) * (y1 - y0)
        s += f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="rgba(255,255,255,.07)"/><text x="{x0 - 12}" y="{y + 7:.1f}" fill="#9AA7B8" font-size="20" text-anchor="end">{nf(v, 1)}</text>'
        v += 0.5
    X = lambda j: x0 + j / (len(keys) - 1) * (x1 - x0)  # noqa: E731
    for j, k in enumerate(keys):
        s += f'<text x="{X(j):.1f}" y="{y1 + 30}" fill="#9AA7B8" font-size="19" text-anchor="middle">P{k}</text>'
    for i, d in enumerate(lots):
        c = COLS[i % 4]
        pts = [(X(j), y1 - (d[f"p{k}"] - vmin) / (vmax - vmin) * (y1 - y0)) for j, k in enumerate(keys)]
        s += f'<polyline class="ln" style="--i:{i * 2}" pathLength="1" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="4"/>'
        s += "".join(f'<circle class="pp" style="--i:{20 + i * 12 + j}" cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{c}"/>' for j, (x, y) in enumerate(pts))
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%">{s}</svg>'


def minibars(d, c):
    labs = ["0,2–1", "1–1,5", "1,5–2", "2–2,5", "2,5–3", "&gt;3"]
    pc = d.get("clases_pct") or [0] * 6
    mx = max(pc) or 1
    return "".join(f'<div><em>{nf(p, 0)}%</em><span class="gy" style="--i:{8 + j};height:{max(2, p / mx * 120):.0f}px;background:{c}"></span>{l}</div>'
                   for j, (p, l) in enumerate(zip(pc, labs)))


def lot_slides(L, uris):
    lots = L["lotes"]
    if not lots:
        return ""
    l1, l2 = lots[0], lots[1] if len(lots) > 1 else lots[0]
    leg = "".join(f'<span><i style="background:{COLS[i % 4]}"></i>{d["nombre"]}</span>' for i, d in enumerate(lots))
    out = [f"""
<!-- L0 -->
<section class="slide" data-t="Lote por lote">
  <p class="eyebrow r" style="--i:0">Resultados · lote por lote</p>
  <h2 class="r" style="--i:1">{l1["nombre"]}, <span class="grad">más alto</span>; {l2["nombre"]}, <span class="grad2">más verde</span>.</h2>
  <div class="row" style="margin-top:30px">
    <div class="col r" style="--i:2;flex:0 0 640px;justify-content:flex-start">{svg_box(lots, 640, 640)}</div>
    <div class="col" style="flex:1;justify-content:flex-start;gap:20px">
      <table class="tbl r" style="--i:3;font-size:24px;margin-top:0">
        <tr><th></th>{"".join(f'<th style="color:{COLS[i % 4]};font-size:22px">{d["nombre"]}</th>' for i, d in enumerate(lots))}</tr>
        <tr><td>Área del lote</td>{"".join(f'<td>{nf(d["area_ha"])} ha</td>' for d in lots)}</tr>
        <tr><td>Altura mediana</td>{"".join(f'<td><b>{nf(d["p50"])} m</b></td>' for d in lots)}</tr>
        <tr><td>Plantas altas (P95)</td>{"".join(f'<td>{nf(d["p95"])} m</td>' for d in lots)}</tr>
        <tr><td>Variación (CV)</td>{"".join(f'<td>{nf(d["cv"], 0)} %</td>' for d in lots)}</tr>
        <tr><td>Cobertura del dosel</td>{"".join(f'<td>{nf(d["cobertura_pct"], 0)} %</td>' for d in lots)}</tr>
        <tr><td>NDVI mediano</td>{"".join(f'<td>{nf(d.get("ndvi_mediana"))}</td>' for d in lots)}</tr>
        <tr><td>Error del cero (RMSE)</td>{"".join(f'<td>{nf((d.get("validacion_cero_cm") or {}).get("rmse"), 1)} cm</td>' for d in lots)}</tr>
      </table>
      <p class="mtxt r" style="--i:4;font-size:26px;max-width:none">El {l1["nombre"]} es {nf((l1["p50"] - l2["p50"]) * 100, 0)} cm más alto y está más seco: <b>más avanzado en su ciclo</b>. El {l2["nombre"]} conserva más verde.</p>
    </div>
  </div>
</section>"""]
    for i, d in enumerate(lots):
        c = COLS[i % 4]
        v = d.get("validacion_cero_cm") or {}
        u = d.get("unidades") or {}
        good = (v.get("area_m2") or 0) >= 20
        pill = (f'<span class="pill">Cero validado: RMSE {nf(v.get("rmse"), 1)} cm · NMAD {nf(v.get("nmad"), 1)} cm · {nf(v.get("area_m2"), 0)} m² de suelo</span>' if good else
                f'<span class="pill" style="background:rgba(245,158,11,.14);border-color:rgba(245,158,11,.5);color:#FDE68A">Cero con poca referencia: {nf(v.get("area_m2"), 1)} m² de suelo visible</span>')
        img = uris.get(f"chm_lote{i + 1}")
        fig = f'<img class="map" src="{img}" alt="Mapa de altura del {d["nombre"]}">' if img else ""
        out.append(f"""
<!-- L{i + 1} -->
<section class="slide" data-t="{d["nombre"]}">
  <p class="eyebrow r" style="--i:0">Resultados · {d["nombre"]}</p>
  <h2 class="r" style="--i:1;font-size:60px">{d["nombre"]}: mediana de <span style="color:{c}">{nf(d["p50"])} m</span> en {nf(d["area_ha"])} ha.</h2>
  <div class="row" style="margin-top:28px">
    <div class="rl" style="--i:2;height:100%">{fig}</div>
    <div class="col" style="flex:1;justify-content:flex-start;gap:18px">
      <div class="lotgrid">
        <div class="card r" style="--i:3"><span class="k">Mediana</span><div><span class="mid count" data-to="{d["p50"]:.3f}" data-dec="2" style="color:{c}">0</span><span class="unit">m</span></div></div>
        <div class="card r" style="--i:4"><span class="k">P95</span><div><span class="mid count" data-to="{d["p95"]:.3f}" data-dec="2">0</span><span class="unit">m</span></div></div>
        <div class="card r" style="--i:5"><span class="k">P98</span><div><span class="mid count" data-to="{d["p98"]:.3f}" data-dec="2">0</span><span class="unit">m</span></div></div>
        <div class="card r" style="--i:6"><span class="k">Media ± desv.</span><div><span class="mid" style="font-size:40px;white-space:nowrap">{nf(d["media"])} ± {nf(d["desv"])}</span><span class="unit">m</span></div></div>
        <div class="card r" style="--i:7"><span class="k">Cobertura</span><div><span class="mid count" data-to="{d["cobertura_pct"]:.1f}">0</span><span class="unit">%</span></div></div>
        <div class="card r" style="--i:8"><span class="k">Unidades 5 m</span><div><span class="mid count" data-to="{u.get("n", 0)}">0</span></div></div>
      </div>
      <div class="card r" style="--i:9;padding:20px 26px"><span class="k" style="font-size:20px">Superficie por clase de altura (m)</span><div class="minibars" style="margin-top:12px">{minibars(d, c)}</div></div>
      <div class="r" style="--i:10;display:flex;gap:14px;flex-wrap:wrap">{pill}<span class="chip">{nf(d["largo_m"], 0)} × {nf(d["ancho_m"], 0)} m</span><span class="chip">desnivel {nf(d["desnivel_m"], 1)} m</span><span class="chip">NDVI {nf(d.get("ndvi_mediana"))}</span></div>
    </div>
  </div>
</section>""")
    out.append(f"""
<!-- L3 -->
<section class="slide" data-t="Curvas por lote">
  <p class="eyebrow r" style="--i:0">Resultados · distribución y gradiente</p>
  <h2 class="r" style="--i:1;font-size:60px">Dos poblaciones distintas, <span class="grad">sin traslape central</span>.</h2>
  <div class="legend r" style="--i:2;margin-top:18px">{leg}<span style="color:#9AA7B8">perfil: línea gruesa = mediana · línea tenue = P95</span></div>
  <div class="row" style="margin-top:14px">
    <div class="col r" style="--i:3;flex:1;justify-content:flex-start"><p class="k" style="font-size:24px;color:var(--mut)">Histograma de altura (fracción de píxeles)</p>{svg_hist(lots, 900, 560)}</div>
    <div class="col r" style="--i:4;flex:1;justify-content:flex-start"><p class="k" style="font-size:24px;color:var(--mut)">Perfil norte → sur: altura por franjas de 5 m</p>{svg_profile(lots, 900, 560)}</div>
  </div>
</section>""")
    rows = [("sec", "Geometría"), ("Área del lote (ha)", "area_ha", 2), ("Largo × ancho (m)", None, None), ("Perímetro (m)", "perimetro_m", 0),
            ("Desnivel del terreno (m)", "desnivel_m", 2), ("Pendiente mediana (%)", "pendiente_media_pct", 1),
            ("sec", "Altura de planta (m)"), ("Media", "media", 2), ("Desviación estándar", "desv", 2), ("Coef. de variación (%)", "cv", 1),
            ("P5 · P25", ("p5", "p25"), 2), ("Mediana (P50)", "p50", 2), ("P75 · P90", ("p75", "p90"), 2), ("P95 · P98 · P99", ("p95", "p98", "p99"), 2),
            ("Cobertura del dosel (%)", "cobertura_pct", 1), ("Área con cultivo (ha)", "area_cultivo_ha", 2),
            ("sec", "Índices (mediana en cultivo)"), ("NDVI · NDRE · GNDVI", ("ndvi_mediana", "ndre_mediana", "gndvi_mediana"), 3),
            ("sec", "Terreno y validación"), ("Ajuste MDT A2, mediana (cm)", ("ajuste_A2_cm", "mediana"), 1),
            ("Suelo reservado (m²)", ("validacion_cero_cm", "area_m2"), 1), ("Cero: mediana · RMSE · NMAD (cm)", "val", 1),
            ("sec", "Unidades de 5 m"), ("Unidades · P95 medio ± desv. (m)", "uni", 2)]

    def cell(d, key, dec):
        if key is None:
            return f'{nf(d["largo_m"], 0)} × {nf(d["ancho_m"], 0)}'
        if key == "val":
            v = d.get("validacion_cero_cm") or {}
            return f'{nf(v.get("mediana"), 1)} · {nf(v.get("rmse"), 1)} · {nf(v.get("nmad"), 1)}'
        if key == "uni":
            u = d.get("unidades") or {}
            return f'{u.get("n", "—")} · {nf(u.get("p95_media"))} ± {nf(u.get("p95_desv"))}'
        if isinstance(key, tuple) and len(key) == 2 and key[0] in ("ajuste_A2_cm", "validacion_cero_cm"):
            return nf((d.get(key[0]) or {}).get(key[1]), dec)
        if isinstance(key, tuple):
            return " · ".join(nf(d.get(k), dec) for k in key)
        return nf(d.get(key), dec)

    body = ""
    for r in rows:
        if r[0] == "sec":
            body += f'<tr class="sec"><td colspan="{len(lots) + 1}">{r[1]}</td></tr>'
        else:
            body += f'<tr><td>{r[0]}</td>' + "".join(f"<td>{cell(d, r[1], r[2])}</td>" for d in lots) + "</tr>"
    out.append(f"""
<!-- L4 -->
<section class="slide" data-t="Tabla por lote">
  <p class="eyebrow r" style="--i:0">Resultados · tabla completa</p>
  <h2 class="r" style="--i:1;font-size:52px">Toda la información, <span class="grad">lote por lote</span>.</h2>
  <div class="row" style="margin-top:8px;gap:40px">
    <div class="col r" style="--i:2;flex:1.25;justify-content:flex-start">
      <table class="tbl" style="font-size:16.5px;margin-top:0"><tr><th>Variable</th>{"".join(f'<th style="color:{COLS[i % 4]}">{d["nombre"]}</th>' for i, d in enumerate(lots))}</tr>{body}</table>
    </div>
    <div class="col r" style="--i:3;flex:0.75;justify-content:flex-start"><p class="k" style="font-size:22px;color:var(--mut)">Curva de percentiles por lote (m)</p>{svg_pct(lots, 700, 520)}
      <div class="legend">{leg}</div></div>
  </div>
</section>""")
    return "\n".join(out)


def verdict_slide(L):
    lots = L["lotes"]
    l2 = lots[1] if len(lots) > 1 else lots[0]
    v2 = l2.get("validacion_cero_cm") or {}
    return f"""
<!-- V -->
<section class="slide" data-t="Veredicto">
  <p class="eyebrow r" style="--i:0">¿Funcionó?</p>
  <h2 class="r" style="--i:1">Sí: el método mide la altura. <span class="grad2">Falta calibrarlo en campo.</span></h2>
  <div class="bento" style="grid-template-columns:repeat(3,1fr)">
    <div class="card r" style="--i:2;border-color:rgba(163,230,53,.45)"><span class="k" style="color:#A3E635;font-weight:800;letter-spacing:.1em">✓ CONFIRMADO</span>
      <p class="mtxt" style="font-size:27px">Cero preciso en {l2["nombre"]} (RMSE {nf(v2.get("rmse"), 1)} cm). Datos RTK y radiometría coherentes. Alturas de 2,2–2,8 m, típicas de maíz maduro.</p></div>
    <div class="card r" style="--i:3;border-color:rgba(245,158,11,.45)"><span class="k" style="color:#F59E0B;font-weight:800;letter-spacing:.1em">⚠ POR CONFIRMAR</span>
      <p class="mtxt" style="font-size:27px">La fotogrametría suele subestimar la espiga. El Lote 1 tiene poco suelo de referencia. Hay una sola fecha.</p></div>
    <div class="card r" style="--i:4;border-color:rgba(6,182,212,.45)"><span class="k" style="color:#06B6D4;font-weight:800;letter-spacing:.1em">→ SIGUIENTE</span>
      <p class="mtxt" style="font-size:27px">Medir 30 plantas por lote el día del vuelo, marcar parches de suelo y repetir vuelos en el ciclo.</p></div>
  </div>
</section>"""
