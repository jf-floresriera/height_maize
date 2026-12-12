#!/usr/bin/env python
"""Genera presentacion/index.html: UN archivo autocontenido (HTML/CSS/JS puro, imágenes en base64).

Lee outputs/figs/presentacion/*.png|jpg y resumen.json (de scripts/make_figures.py).
    python scripts/build_presentation.py [--data-root H:/Drone_valle] [--autor "Nombre"]
"""
import argparse
import base64
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from maizeh.config import load_config  # noqa: E402


def fmt(v, d=2):
    if v is None:
        return "—"
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def img_uri(folder: Path, name: str, max_px=1500):
    """Imagen como data URI (JPEG reducido para que el HTML no pese demasiado)."""
    for ext in (".jpg", ".png"):
        p = folder / f"{name}{ext}"
        if p.exists():
            try:
                from io import BytesIO
                from PIL import Image
                im = Image.open(p).convert("RGB")
                im.thumbnail((max_px, max_px))
                buf = BytesIO()
                im.save(buf, "JPEG", quality=86, optimize=True, progressive=True)
                data = buf.getvalue()
            except Exception:
                data = p.read_bytes()
            return "data:image/jpeg;base64," + base64.b64encode(data).decode()
    return None


def figure(uri, alt, cls="map"):
    if uri:
        return f'<img class="{cls}" src="{uri}" alt="{alt}">'
    return f'<div class="{cls} pending">Figura pendiente: {alt}</div>'


TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="{{autor}}">
<title>Altura de maíz con dron · Finca La Lorenza</title>
<style>
:root{--bg:#0B1220;--bg2:#111A2E;--fg:#EEF2F7;--mut:#9AA7B8;--lime:#A3E635;--em:#10B981;--amb:#F59E0B;--vio:#8B5CF6;--cy:#06B6D4;--pk:#EC4899;
--g1:linear-gradient(135deg,#A3E635 0%,#10B981 50%,#06B6D4 100%);--g2:linear-gradient(135deg,#F59E0B 0%,#EC4899 55%,#8B5CF6 100%);--g3:linear-gradient(135deg,#06B6D4,#8B5CF6);}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100vw;height:100vh;overflow:hidden;background:var(--bg);color:var(--fg);font-family:"Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif}
#viewport{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;background:radial-gradient(1200px 700px at 15% 10%,#1B2B4A 0%,transparent 60%),radial-gradient(900px 600px at 90% 90%,#2A1B4A 0%,transparent 60%),var(--bg)}
#stage{width:1920px;height:1080px;position:relative;flex:none;transform-origin:center center}
.slide{position:absolute;inset:0;padding:96px 120px;display:flex;flex-direction:column;opacity:0;visibility:hidden;transition:opacity .6s ease,visibility .6s}
.slide.active{opacity:1;visibility:visible}
.r{opacity:0;transform:translateY(36px);transition:opacity .8s cubic-bezier(.2,.7,.2,1),transform .8s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i,0)*120ms + 150ms)}
.slide.active .r{opacity:1;transform:none}
.rl{opacity:0;transform:translateX(-60px);transition:all .9s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i,0)*120ms + 150ms)}
.slide.active .rl{opacity:1;transform:none}
.eyebrow{font-size:24px;letter-spacing:.18em;text-transform:uppercase;font-weight:700;background:var(--g1);-webkit-background-clip:text;background-clip:text;color:transparent}
h1{font-size:112px;line-height:1.0;font-weight:800;letter-spacing:-.03em}
h2{font-size:68px;line-height:1.06;font-weight:800;letter-spacing:-.02em;max-width:1500px}
.grad{background:var(--g1);-webkit-background-clip:text;background-clip:text;color:transparent}
.grad2{background:var(--g2);-webkit-background-clip:text;background-clip:text;color:transparent}
.lead{font-size:34px;color:var(--mut);max-width:1100px;line-height:1.35}
.row{display:flex;gap:48px;align-items:stretch;flex:1;min-height:0;margin-top:40px}
.col{display:flex;flex-direction:column;gap:28px;justify-content:center}
.map{height:100%;max-height:820px;width:auto;border-radius:24px;box-shadow:0 30px 80px rgba(0,0,0,.45);transition:transform .5s ease,box-shadow .5s ease;object-fit:contain;background:#0B1220}
.map:hover{transform:scale(1.025);box-shadow:0 40px 100px rgba(16,185,129,.25)}
.chart{width:100%;height:100%;max-height:100%;min-height:0;object-fit:contain;border-radius:20px;background:#0B1220}
.col{min-height:0}
.pending{display:flex;align-items:center;justify-content:center;width:520px;border:2px dashed #33415A;color:var(--mut);font-size:26px;text-align:center;padding:40px}
.bento{display:grid;gap:28px;flex:1;margin-top:48px}
.card{background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.09);border-radius:28px;padding:36px;display:flex;flex-direction:column;justify-content:space-between;transition:transform .35s ease,border-color .35s ease,background .35s ease;position:relative;overflow:hidden}
.card:hover{transform:translateY(-8px);border-color:rgba(163,230,53,.55);background:linear-gradient(180deg,rgba(163,230,53,.10),rgba(255,255,255,.02))}
.card .k{font-size:26px;color:var(--mut)}
.big{font-size:120px;font-weight:800;line-height:1;letter-spacing:-.04em}
.mid{font-size:72px;font-weight:800;line-height:1}
.unit{font-size:40px;font-weight:700;color:var(--mut);margin-left:8px}
.ring{width:260px;height:260px}
.ring circle{fill:none;stroke-width:22}
.ring .bg{stroke:rgba(255,255,255,.08)}
.ring .fg{stroke-linecap:round;transform:rotate(-90deg);transform-origin:50% 50%;transition:stroke-dashoffset 1.8s cubic-bezier(.2,.7,.2,1) .4s}
.ringwrap{position:relative;display:inline-flex;align-items:center;justify-content:center}
.ringwrap .lbl{position:absolute;text-align:center;font-weight:800;font-size:52px}
.ringwrap .lbl small{display:block;font-size:20px;color:var(--mut);font-weight:600}
.bars{display:flex;align-items:flex-end;gap:28px;height:420px;margin-top:24px}
.bar{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.bar .fill{width:100%;border-radius:16px 16px 6px 6px;background:var(--g1);height:0;transition:height 1.4s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i,0)*140ms + 300ms)}
.bar:nth-child(even) .fill{background:var(--g3)}
.bar .v{font-size:30px;font-weight:800;margin-bottom:10px}
.bar .t{font-size:24px;color:var(--mut);margin-top:12px}
.refs{columns:2;column-gap:64px;font-size:17px;line-height:1.4;color:#C9D3E0;margin-top:40px}
.refs p{break-inside:avoid;margin-bottom:16px;padding-left:28px;text-indent:-28px}
.refs i{color:var(--fg)}
.foot{position:absolute;left:120px;right:120px;bottom:40px;display:flex;justify-content:space-between;font-size:20px;color:#6B7A90}
/* navegación */
#nav{position:fixed;right:28px;bottom:24px;display:flex;gap:12px;z-index:9}
#nav button{width:56px;height:56px;border-radius:50%;border:1px solid rgba(255,255,255,.18);background:rgba(17,26,46,.8);color:var(--fg);font-size:24px;cursor:pointer;transition:all .25s}
#nav button:hover{background:#10B981;border-color:#10B981;transform:scale(1.08)}
#prog{position:fixed;left:0;top:0;height:5px;background:var(--g1);z-index:9;transition:width .5s ease}
.atlas{display:grid;grid-template-columns:repeat(7,1fr);gap:16px;margin-top:34px}
.atlas figure{margin:0;cursor:zoom-in;border-radius:12px;overflow:hidden;border:1px solid rgba(255,255,255,.10);background:#0B1220;transition:transform .3s ease,border-color .3s ease,box-shadow .3s ease}
.atlas figure:hover{transform:translateY(-6px) scale(1.03);border-color:#A3E635;box-shadow:0 18px 40px rgba(163,230,53,.18)}
.atlas img{width:100%;display:block;aspect-ratio:1.414;object-fit:cover}
.atlas figcaption{font-size:15px;color:#C9D3E0;padding:7px 10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.atlas figcaption b{color:#A3E635;margin-right:6px}
#lb{position:fixed;inset:0;background:rgba(4,7,14,.96);display:none;align-items:center;justify-content:center;z-index:60;cursor:zoom-out;flex-direction:column;gap:12px;overflow:hidden;touch-action:none}
#lb.on{display:flex}
#lb img{max-width:97vw;max-height:90vh;border-radius:8px;box-shadow:0 30px 90px rgba(0,0,0,.6);transform-origin:center center;user-select:none;-webkit-user-drag:none}
#lb p{position:absolute;bottom:14px;left:50%;transform:translateX(-50%);text-align:center;pointer-events:none;background:rgba(4,7,14,.85);border:1px solid rgba(255,255,255,.12);padding:8px 18px;border-radius:999px;white-space:nowrap;color:#C9D3E0}
#lbx{position:absolute;top:18px;right:24px;width:52px;height:52px;border-radius:50%;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:#fff;font-size:26px;cursor:pointer}
#lb p{color:#9AA7B8;font-size:15px;letter-spacing:.06em}
#count{position:fixed;left:28px;bottom:34px;font-size:16px;color:#6B7A90;z-index:9;letter-spacing:.1em}
/* ilustraciones */
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-14px)}}
@keyframes spin{0%{transform:scaleX(1)}50%{transform:scaleX(.25)}100%{transform:scaleX(1)}}
@keyframes sway{0%,100%{transform:rotate(-2.2deg)}50%{transform:rotate(2.2deg)}}
@keyframes beam{0%,100%{opacity:.18}50%{opacity:.42}}
@keyframes scan{0%{transform:translateX(-60px)}100%{transform:translateX(60px)}}
.drone{animation:bob 3.2s ease-in-out infinite}
.rotor{transform-box:fill-box;transform-origin:center;animation:spin .18s linear infinite}
.plant{transform-box:fill-box;transform-origin:50% 100%;animation:sway 4s ease-in-out infinite}
.plant:nth-of-type(2){animation-delay:-1.3s}.plant:nth-of-type(3){animation-delay:-2.6s}
.beam{animation:beam 2.4s ease-in-out infinite}
.draw path,.draw line,.draw polyline{stroke-dasharray:1400;stroke-dashoffset:1400;transition:stroke-dashoffset 2s ease .5s}
.slide.active .draw path,.slide.active .draw line,.slide.active .draw polyline{stroke-dashoffset:0}
.node{opacity:0;transform:translateY(20px);transition:all .7s ease;transition-delay:calc(var(--i,0)*260ms + 300ms)}
.slide.active .node{opacity:1;transform:none}
.pill{display:inline-block;padding:10px 22px;border-radius:999px;background:rgba(16,185,129,.15);border:1px solid rgba(16,185,129,.45);color:#A7F3D0;font-size:22px;font-weight:600}
</style>
</head>
<body>
<div id="prog"></div>
<div id="viewport"><div id="stage">

<!-- 1 PORTADA -->
<section class="slide" data-t="Portada">
  <div style="display:flex;justify-content:space-between;align-items:center;height:100%">
    <div style="max-width:1050px">
      <p class="eyebrow r" style="--i:0">Finca La Lorenza · 4 de septiembre de 2026</p>
      <h1 class="r" style="--i:1;margin-top:28px">¿Qué tan alto<br>está el <span class="grad">maíz</span>?</h1>
      <p class="lead r" style="--i:2;margin-top:36px">El dron lo mide en todo el lote, cada 5 centímetros.</p>
      <p class="r" style="--i:3;margin-top:56px;font-size:24px;color:#6B7A90">{{autor}} · DJI Mavic 3M RTK · OpenDroneMap · Python</p>
    </div>
    <svg class="r" style="--i:2" width="620" height="760" viewBox="0 0 620 760" aria-label="Dron sobrevolando plantas de maíz">
      <defs>
        <linearGradient id="gb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A3E635" stop-opacity=".9"/><stop offset="1" stop-color="#10B981" stop-opacity="0"/></linearGradient>
        <linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#A3E635"/><stop offset="1" stop-color="#10B981"/></linearGradient>
        <linearGradient id="gc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FDE68A"/><stop offset="1" stop-color="#F59E0B"/></linearGradient>
      </defs>
      <polygon class="beam" points="250,190 370,190 560,690 60,690" fill="url(#gb)"/>
      <g class="drone">
        <rect x="230" y="150" width="160" height="44" rx="18" fill="#E2E8F0"/>
        <rect x="290" y="194" width="40" height="22" rx="6" fill="#475569"/>
        <line x1="230" y1="160" x2="150" y2="130" stroke="#CBD5E1" stroke-width="10" stroke-linecap="round"/>
        <line x1="390" y1="160" x2="470" y2="130" stroke="#CBD5E1" stroke-width="10" stroke-linecap="round"/>
        <ellipse class="rotor" cx="150" cy="122" rx="70" ry="8" fill="#94A3B8"/>
        <ellipse class="rotor" cx="470" cy="122" rx="70" ry="8" fill="#94A3B8"/>
        <circle cx="310" cy="205" r="8" fill="#06B6D4"/>
      </g>
      <g>
        <g class="plant"><path d="M140 740 C140 600 150 520 145 420" stroke="url(#gl)" stroke-width="12" fill="none"/><path d="M144 600 C100 560 70 560 40 590" stroke="#10B981" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M146 520 C190 480 220 480 250 500" stroke="#A3E635" stroke-width="10" fill="none" stroke-linecap="round"/><ellipse cx="160" cy="560" rx="14" ry="40" fill="url(#gc)" transform="rotate(20 160 560)"/><path d="M145 420 l-14 -40 M145 420 l14 -44 M145 420 l0 -50" stroke="#FDE68A" stroke-width="5" stroke-linecap="round"/></g>
        <g class="plant"><path d="M310 740 C310 590 318 500 312 380" stroke="url(#gl)" stroke-width="13" fill="none"/><path d="M312 590 C260 545 225 545 195 575" stroke="#10B981" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M314 500 C360 455 395 455 425 480" stroke="#A3E635" stroke-width="10" fill="none" stroke-linecap="round"/><ellipse cx="330" cy="540" rx="15" ry="44" fill="url(#gc)" transform="rotate(18 330 540)"/><path d="M312 380 l-16 -44 M312 380 l16 -46 M312 380 l0 -54" stroke="#FDE68A" stroke-width="5" stroke-linecap="round"/></g>
        <g class="plant"><path d="M480 740 C480 620 488 540 482 450" stroke="url(#gl)" stroke-width="12" fill="none"/><path d="M482 620 C440 585 410 585 385 610" stroke="#10B981" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M484 545 C525 505 555 505 585 525" stroke="#A3E635" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M482 450 l-14 -38 M482 450 l14 -40 M482 450 l0 -46" stroke="#FDE68A" stroke-width="5" stroke-linecap="round"/></g>
      </g>
      <line x1="20" y1="742" x2="600" y2="742" stroke="#7C5A3A" stroke-width="6" stroke-linecap="round"/>
    </svg>
  </div>
</section>

<!-- 2 EL RETO -->
<section class="slide" data-t="El reto">
  <p class="eyebrow r" style="--i:0">El reto</p>
  <h2 class="r" style="--i:1">Medir a mano toma días; <span class="grad">el dron mide todo en un vuelo.</span></h2>
  <div class="bento" style="grid-template-columns:1.3fr 1fr 1fr;grid-template-rows:1fr 1fr">
    <div class="card r" style="--i:2;grid-row:span 2;background:linear-gradient(160deg,rgba(163,230,53,.18),rgba(6,182,212,.06))"><span class="k">Fotos RGB de 20 MP</span><div><span class="big grad count" data-to="161">0</span></div><span class="k">todas con posición RTK fija</span></div>
    <div class="card r" style="--i:3"><span class="k">Tamaño de píxel</span><div><span class="mid count" data-to="5">0</span><span class="unit">cm</span></div></div>
    <div class="card r" style="--i:4"><span class="k">Área con cultivo medida</span><div><span class="mid count" data-to="{{area_ha}}" data-dec="1">0</span><span class="unit">ha</span></div></div>
    <div class="card r" style="--i:5"><span class="k">Posicionamiento RTK fijo</span><div><span class="mid count" data-to="100">0</span><span class="unit">%</span></div></div>
    <div class="card r" style="--i:6"><span class="k">Puntos de altura</span><div><span class="mid count" data-to="{{n_puntos_m}}" data-dec="1">0</span><span class="unit">millones</span></div></div>
  </div>
</section>

<!-- 3 LA IDEA -->
<section class="slide" data-t="La idea">
  <p class="eyebrow r" style="--i:0">La idea</p>
  <h2 class="r" style="--i:1">Altura = <span class="grad">superficie con maíz</span> − <span class="grad2">suelo desnudo</span></h2>
  <svg class="draw" viewBox="0 0 1680 600" style="width:100%;flex:1;margin-top:30px" aria-label="Diagrama: la altura es la diferencia entre la superficie del cultivo y el suelo">
    <defs><linearGradient id="gs" x1="0" x2="1"><stop offset="0" stop-color="#A3E635"/><stop offset="1" stop-color="#06B6D4"/></linearGradient>
    <marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#F59E0B"/></marker></defs>
    <path d="M40 200 Q120 120 200 190 T360 180 T520 200 T680 170 T840 190 T1000 160 T1160 195 T1320 170 T1480 190 T1640 175" stroke="url(#gs)" stroke-width="10" fill="none" stroke-linecap="round"/>
    <path d="M40 470 Q400 455 840 465 T1640 450" stroke="#B7895B" stroke-width="10" fill="none" stroke-linecap="round"/>
    <line x1="840" y1="205" x2="840" y2="450" stroke="#F59E0B" stroke-width="6" marker-start="url(#ar)" marker-end="url(#ar)"/>
    <text x="870" y="340" fill="#F59E0B" font-size="44" font-weight="800">altura de planta</text>
    <text x="40" y="100" fill="#A3E635" font-size="34" font-weight="700">MDS · 4-sep (con maíz)</text>
    <text x="40" y="545" fill="#D6B48C" font-size="34" font-weight="700">MDT · 8-may (sin cultivo)</text>
  </svg>
</section>

<!-- 4 DOS MOMENTOS -->
<section class="slide" data-t="Dos momentos">
  <p class="eyebrow r" style="--i:0">Dos momentos del mismo lote</p>
  <h2 class="r" style="--i:1">Mayo: <span class="grad2">suelo desnudo</span>. Septiembre: <span class="grad">maíz maduro</span>.</h2>
  <div class="row" style="justify-content:center">
    <div class="rl" style="--i:2;height:100%">{{fig_ortho_mayo}}</div>
    <div class="rl" style="--i:3;height:100%">{{fig_ortho_sept}}</div>
  </div>
</section>

<!-- 5 VIGOR -->
<section class="slide" data-t="Vigor">
  <p class="eyebrow r" style="--i:0">Vigor del cultivo</p>
  <h2 class="r" style="--i:1">{{frase_vigor}}</h2>
  <div class="row">
    <div class="rl" style="--i:2;height:100%">{{fig_ndvi}}</div>
    <div class="rl" style="--i:3;height:100%">{{fig_ndre}}</div>
    <div class="col r" style="--i:4;flex:1;align-items:center">
      <div class="ringwrap"><svg class="ring" viewBox="0 0 260 260"><circle class="bg" cx="130" cy="130" r="105"/><circle class="fg" cx="130" cy="130" r="105" stroke="#A3E635" data-val="{{ndvi_mediana_num}}" data-max="1"/></svg><div class="lbl">{{ndvi_mediana}}<small>NDVI mediano</small></div></div>
      <div class="ringwrap"><svg class="ring" viewBox="0 0 260 260"><circle class="bg" cx="130" cy="130" r="105"/><circle class="fg" cx="130" cy="130" r="105" stroke="#06B6D4" data-val="{{ndre_mediana_num}}" data-max="1"/></svg><div class="lbl">{{ndre_mediana}}<small>NDRE mediano</small></div></div>
    </div>
  </div>
</section>

<!-- 6 NIVEL CERO -->
<section class="slide" data-t="Nivel cero">
  <p class="eyebrow r" style="--i:0">Nivel cero</p>
  <h2 class="r" style="--i:1">El vuelo sin cultivo nos da <span class="grad">el suelo real</span> del lote.</h2>
  <div class="row">
    <div class="rl" style="--i:2;height:100%">{{fig_mdt}}</div>
    <div class="col" style="flex:1">
      <div class="card r" style="--i:3"><span class="k">Desnivel dentro del área</span><div><span class="mid grad count" data-to="{{desnivel}}" data-dec="1">0</span><span class="unit">m</span></div></div>
      <div class="card r" style="--i:4"><span class="k">Ajuste vertical mayo → septiembre</span><div><span class="mid grad2 count" data-to="{{coreg_cm}}" data-dec="1">0</span><span class="unit">cm</span></div></div>
      <p class="lead r" style="--i:5;font-size:28px">Casas, árboles y pasto se retiran; el suelo se completa con sus vecinos.</p>
    </div>
  </div>
</section>

<!-- 7 VALIDACIÓN -->
<section class="slide" data-t="Validación">
  <p class="eyebrow r" style="--i:0">¿Qué tan preciso?</p>
  <h2 class="r" style="--i:1">{{frase_validacion}}</h2>
  <div class="row">
    <div class="col r" style="--i:2;flex:0 0 520px;align-items:center">
      <div class="ringwrap"><svg class="ring" viewBox="0 0 260 260" style="width:380px;height:380px"><circle class="bg" cx="130" cy="130" r="105"/><circle class="fg" cx="130" cy="130" r="105" stroke="url(#gv)" data-val="{{rmse_num}}" data-max="5"/><defs><linearGradient id="gv"><stop offset="0" stop-color="#A3E635"/><stop offset="1" stop-color="#06B6D4"/></linearGradient></defs></svg><div class="lbl" style="font-size:78px">{{rmse}}<small>cm de error (RMSE)<br>meta: 5 cm</small></div></div>
      <span class="pill">Sesgo medio: {{bias}} cm</span>
    </div>
    <div class="col r" style="--i:3;flex:1">{{fig_validacion}}</div>
  </div>
</section>

<!-- 8 ALTURA -->
<section class="slide" data-t="Mapa de altura">
  <p class="eyebrow r" style="--i:0">Mapa de altura</p>
  <h2 class="r" style="--i:1">La altura de cada planta, <span class="grad">en todo el lote</span>.</h2>
  <div class="row">
    <div class="rl" style="--i:2;height:100%">{{fig_chm}}</div>
    <div class="col" style="flex:1">
      <div class="card r" style="--i:3"><span class="k">Altura mediana</span><div><span class="big grad count" data-to="{{mediana}}" data-dec="2">0</span><span class="unit">m</span></div></div>
      <div class="card r" style="--i:4"><span class="k">Plantas más altas (P95)</span><div><span class="big grad2 count" data-to="{{p95}}" data-dec="2">0</span><span class="unit">m</span></div></div>
    </div>
  </div>
</section>

<!-- 9 DISTRIBUCIÓN -->
<section class="slide" data-t="Distribución">
  <p class="eyebrow r" style="--i:0">Distribución</p>
  <h2 class="r" style="--i:1">{{frase_dist}}</h2>
  <div class="row">
    <div class="col r" style="--i:2;flex:1.2">{{fig_hist}}</div>
    <div class="col r" style="--i:3;flex:1"><p class="k" style="font-size:26px;color:var(--mut)">Unidades de 5 m por clase de altura P95</p>
      <div class="bars">{{barras}}</div></div>
  </div>
</section>

<!-- 10 UNIDADES -->
<section class="slide" data-t="Por unidad">
  <p class="eyebrow r" style="--i:0">Unidades de manejo</p>
  <h2 class="r" style="--i:1">Celdas de 5 m muestran <span class="grad2">dónde creció menos</span> el maíz.</h2>
  <div class="row">
    <div class="rl" style="--i:2;height:100%">{{fig_p95}}</div>
    <div class="col" style="flex:1">
      <div class="card r" style="--i:3"><span class="k">Unidades analizadas</span><div><span class="mid grad count" data-to="{{n_unidades}}">0</span></div></div>
      <div class="card r" style="--i:4"><span class="k">Rango de altura P95 (5 %–95 %)</span><div><span class="mid">{{p95_min}}–{{p95_max}}</span><span class="unit">m</span></div></div>
      <div class="card r" style="--i:5"><span class="k">Cobertura media del dosel</span><div><span class="mid grad2 count" data-to="{{cobertura}}">0</span><span class="unit">%</span></div></div>
    </div>
  </div>
</section>

<!-- 11 ALTURA Y VIGOR -->
<section class="slide" data-t="Altura y vigor">
  <p class="eyebrow r" style="--i:0">Altura y vigor</p>
  <h2 class="r" style="--i:1">{{frase_corr}}</h2>
  <div class="row">
    <div class="col r" style="--i:2;flex:1.2">{{fig_scatter}}</div>
    <div class="col r" style="--i:3;flex:0 0 520px;align-items:center">
      <div class="ringwrap"><svg class="ring" viewBox="0 0 260 260" style="width:380px;height:380px"><circle class="bg" cx="130" cy="130" r="105"/><circle class="fg" cx="130" cy="130" r="105" stroke="#EC4899" data-val="{{r2_num}}" data-max="1"/></svg><div class="lbl" style="font-size:78px">{{r2}}<small>R² altura P95 vs NDVI</small></div></div>
    </div>
  </div>
</section>

<!-- ATLAS -->
<section class="slide" data-t="Cartografía">
  <p class="eyebrow r" style="--i:0">Cartografía</p>
  <h2 class="r" style="--i:1">{{n_mapas}} mapas a escala 1:2.000, <span class="grad">listos para imprimir</span>.</h2>
  <div class="atlas r" style="--i:2">{{atlas}}</div>
</section>

<!-- 12 MÉTODO -->
<section class="slide" data-t="Método">
  <p class="eyebrow r" style="--i:0">Método</p>
  <h2 class="r" style="--i:1">Software libre, <span class="grad">reproducible</span> y documentado.</h2>
  <div style="display:flex;gap:24px;align-items:stretch;margin-top:80px">
    {{nodos}}
  </div>
  <p class="r" style="--i:8;margin-top:64px;font-size:28px;color:var(--mut)">Código y pasos: <span class="grad" style="font-weight:700">github.com/jf-floresriera/height_maize</span></p>
</section>

<!-- 13 PRÓXIMOS PASOS -->
<section class="slide" data-t="Próximos pasos">
  <p class="eyebrow r" style="--i:0">Próximos pasos</p>
  <h2 class="r" style="--i:1">Medir en campo, delimitar parcelas y <span class="grad">repetir en cada etapa</span>.</h2>
  <div class="bento" style="grid-template-columns:repeat(3,1fr)">
    <div class="card r" style="--i:2"><svg width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="#A3E635" stroke-width="1.8"><path d="M12 22V8M12 8l-4 4M12 8l4 4M5 22h14"/></svg><h3 style="font-size:40px;margin-top:20px">Alturas de campo</h3><span class="k">Validar el CHM con plantas medidas el día del vuelo.</span></div>
    <div class="card r" style="--i:3"><svg width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="#06B6D4" stroke-width="1.8"><rect x="3" y="3" width="8" height="8" rx="1"/><rect x="13" y="3" width="8" height="8" rx="1"/><rect x="3" y="13" width="8" height="8" rx="1"/><rect x="13" y="13" width="8" height="8" rx="1"/></svg><h3 style="font-size:40px;margin-top:20px">Parcelas reales</h3><span class="k">Polígonos de tratamientos en lugar de celdas automáticas.</span></div>
    <div class="card r" style="--i:4"><svg width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="#EC4899" stroke-width="1.8"><path d="M3 17l5-6 4 4 8-10"/><path d="M14 5h6v6"/></svg><h3 style="font-size:40px;margin-top:20px">Curva de crecimiento</h3><span class="k">Procesar los 13 vuelos del ciclo para ver la altura en el tiempo.</span></div>
  </div>
</section>

<!-- 14 REFERENCIAS -->
<section class="slide" data-t="Referencias">
  <p class="eyebrow r" style="--i:0">Referencias</p>
  <div class="refs r" style="--i:1">{{referencias}}</div>
</section>

</div></div>
<div id="nav"><button id="prev" aria-label="Anterior">&#8592;</button><button id="next" aria-label="Siguiente">&#8594;</button></div>
<div id="count"></div>
<div id="lb"><button id="lbx" aria-label="Cerrar">&#10005;</button><img alt=""><p></p></div>
<script>
(function(){
  const stage=document.getElementById('stage');
  const slides=[...document.querySelectorAll('.slide')];
  let cur=0, lock=false;
  function fit(){const s=Math.min(innerWidth/1920,innerHeight/1080);stage.style.transform='scale('+s+')';}
  addEventListener('resize',fit);fit();
  function fmt(v,dec){return v.toLocaleString('es-CO',{minimumFractionDigits:dec,maximumFractionDigits:dec});}
  function counters(sl){sl.querySelectorAll('.count').forEach(el=>{const to=parseFloat(el.dataset.to)||0,dec=parseInt(el.dataset.dec||'0'),t0=performance.now(),dur=1600;
    function step(t){const p=Math.min(1,(t-t0)/dur),e=1-Math.pow(1-p,3);el.textContent=fmt(to*e,dec);if(p<1)requestAnimationFrame(step);}requestAnimationFrame(step);setTimeout(()=>{el.textContent=fmt(to,dec);},dur+200);});}
  function rings(sl,on){sl.querySelectorAll('.ring .fg').forEach(c=>{const r=c.r.baseVal.value,L=2*Math.PI*r,v=Math.max(0,Math.min(1,parseFloat(c.dataset.val)/parseFloat(c.dataset.max)));c.style.strokeDasharray=L;c.style.strokeDashoffset=on?L*(1-v):L;});}
  function bars(sl,on){sl.querySelectorAll('.bar .fill').forEach(b=>{b.style.height=on?b.dataset.h+'%':'0';});}
  function go(i){i=Math.max(0,Math.min(slides.length-1,i));slides.forEach((s,k)=>{if(k!==i){s.classList.remove('active');rings(s,false);bars(s,false);}});
    cur=i;const s=slides[i];s.classList.add('active');requestAnimationFrame(()=>{rings(s,true);bars(s,true);});counters(s);
    document.getElementById('prog').style.width=((i+1)/slides.length*100)+'%';
    document.getElementById('count').textContent=String(i+1).padStart(2,'0')+' / '+slides.length+'  ·  '+(s.dataset.t||'');
    history.replaceState(null,'','#'+(i+1));}
  function step(d){if(lock)return;lock=true;go(cur+d);setTimeout(()=>lock=false,650);}
  const lb=document.getElementById('lb'),lbi=lb.querySelector('img'),lbp=lb.querySelector('p');
  let items=[],li=0,zs=1,zx=0,zy=0,zdrag=null,zmoved=false;
  const HELP='rueda o +/− zoom · arrastrar para mover · doble clic acerca/restablece · Esc cierra';
  function apply(){lbi.style.transform='translate('+zx+'px,'+zy+'px) scale('+zs+')';lbi.style.cursor=zs>1?'grab':'zoom-in';}
  function reset(){zs=1;zx=0;zy=0;apply();}
  function zoomAt(f,cx,cy){const r=lbi.getBoundingClientRect(),ns=Math.min(14,Math.max(1,zs*f));
    const dx=cx-(r.left+r.width/2),dy=cy-(r.top+r.height/2);zx+=dx*(1-ns/zs);zy+=dy*(1-ns/zs);zs=ns;if(zs===1){zx=0;zy=0;}apply();}
  function lbOpen(list,i){items=list;li=(i+list.length)%list.length;const it=items[li];lbi.src=it.src;
    lbp.textContent=it.cap+'  ·  '+(items.length>1?'← → cambiar · ':'')+HELP;reset();lb.classList.add('on');}
  const lbClose=()=>{lb.classList.remove('on');reset();};
  const atlas=[...document.querySelectorAll('.atlas figure')].map(f=>({src:f.querySelector('img').src,cap:f.querySelector('img').alt}));
  document.querySelectorAll('.atlas figure').forEach((f,i)=>f.addEventListener('click',e=>{e.stopPropagation();lbOpen(atlas,i);}));
  document.querySelectorAll('img.map,img.chart').forEach(im=>{im.style.cursor='zoom-in';im.title='Clic para ampliar';
    im.addEventListener('click',e=>{e.stopPropagation();lbOpen([{src:im.src,cap:im.alt}],0);});});
  lb.addEventListener('wheel',e=>{e.preventDefault();e.stopPropagation();zoomAt(e.deltaY<0?1.25:0.8,e.clientX,e.clientY);},{passive:false});
  lbi.addEventListener('mousedown',e=>{e.preventDefault();zdrag={x:e.clientX,y:e.clientY,zx:zx,zy:zy};zmoved=false;lbi.style.cursor='grabbing';});
  addEventListener('mousemove',e=>{if(!zdrag)return;const dx=e.clientX-zdrag.x,dy=e.clientY-zdrag.y;if(Math.abs(dx)+Math.abs(dy)>4)zmoved=true;zx=zdrag.zx+dx;zy=zdrag.zy+dy;apply();});
  addEventListener('mouseup',()=>{if(zdrag){zdrag=null;apply();}});
  lbi.addEventListener('dblclick',e=>{e.stopPropagation();if(zs>1)reset();else zoomAt(3,e.clientX,e.clientY);});
  lbi.addEventListener('click',e=>{e.stopPropagation();});
  lb.addEventListener('click',e=>{if(zmoved){zmoved=false;return;}lbClose();});
  let zpinch=null;
  lb.addEventListener('touchstart',e=>{if(e.touches.length===2){const[a,b]=e.touches;zpinch={d:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)};}
    else if(e.touches.length===1){zdrag={x:e.touches[0].clientX,y:e.touches[0].clientY,zx:zx,zy:zy};}},{passive:true});
  lb.addEventListener('touchmove',e=>{e.preventDefault();if(e.touches.length===2&&zpinch){const[a,b]=e.touches,d=Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);
    zoomAt(d/zpinch.d,(a.clientX+b.clientX)/2,(a.clientY+b.clientY)/2);zpinch.d=d;}else if(zdrag&&e.touches.length===1){zx=zdrag.zx+e.touches[0].clientX-zdrag.x;zy=zdrag.zy+e.touches[0].clientY-zdrag.y;zmoved=true;apply();}},{passive:false});
  lb.addEventListener('touchend',()=>{zpinch=null;zdrag=null;},{passive:true});
  addEventListener('keydown',e=>{if(!lb.classList.contains('on'))return;e.stopImmediatePropagation();e.preventDefault();
    const cx=innerWidth/2,cy=innerHeight/2;
    if(e.key==='Escape')lbClose();else if(e.key==='+'||e.key==='=')zoomAt(1.4,cx,cy);else if(e.key==='-'||e.key==='_')zoomAt(1/1.4,cx,cy);else if(e.key==='0')reset();
    else if(items.length>1&&['ArrowRight','ArrowDown',' '].includes(e.key))lbOpen(items,li+1);else if(items.length>1&&['ArrowLeft','ArrowUp'].includes(e.key))lbOpen(items,li-1);},true);
  document.getElementById('lbx').addEventListener('click',e=>{e.stopPropagation();lbClose();});
  addEventListener('keydown',e=>{if(['ArrowRight','ArrowDown','PageDown',' '].includes(e.key)){e.preventDefault();step(1);}
    else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();step(-1);}
    else if(e.key==='Home')go(0);else if(e.key==='End')go(slides.length-1);
    else if(e.key==='f'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();}});
  addEventListener('wheel',e=>{if(lb.classList.contains('on')||Math.abs(e.deltaY)<20)return;step(e.deltaY>0?1:-1);},{passive:true});
  let tx=null;addEventListener('touchstart',e=>tx=e.touches[0].clientX);addEventListener('touchend',e=>{if(tx===null||document.getElementById('lb').classList.contains('on')){tx=null;return;}const d=e.changedTouches[0].clientX-tx;if(Math.abs(d)>50)step(d<0?1:-1);tx=null;});
  document.getElementById('prev').onclick=()=>step(-1);document.getElementById('next').onclick=()=>step(1);
  slides.forEach(s=>rings(s,false));
  go(Math.max(0,(parseInt(location.hash.slice(1))||1)-1));
})();
</script>
</body>
</html>
"""

REFS = [
    "Barnes, E. M., Clarke, T. R., Richards, S. E., Colaizzi, P. D., Haberland, J., Kostrzewski, M., Waller, P., Choi, C., Riley, E., Thompson, T., Lascano, R. J., Li, H., &amp; Moran, M. S. (2000). Coincident detection of crop water stress, nitrogen status and canopy density using ground-based multispectral data. En P. C. Robert, R. H. Rust y W. E. Larson (Eds.), <i>Proceedings of the Fifth International Conference on Precision Agriculture</i>. ASA-CSSA-SSSA.",
    "Bendig, J., Bolten, A., Bennertz, S., Broscheit, J., Eichfuss, S., &amp; Bareth, G. (2014). Estimating biomass of barley using crop surface models (CSMs) derived from UAV-based RGB imaging. <i>Remote Sensing, 6</i>(11), 10395–10412. https://doi.org/10.3390/rs61110395",
    "Gitelson, A. A., Kaufman, Y. J., &amp; Merzlyak, M. N. (1996). Use of a green channel in remote sensing of global vegetation from EOS-MODIS. <i>Remote Sensing of Environment, 58</i>(3), 289–298. https://doi.org/10.1016/S0034-4257(96)00072-7",
    "Huete, A. R. (1988). A soil-adjusted vegetation index (SAVI). <i>Remote Sensing of Environment, 25</i>(3), 295–309. https://doi.org/10.1016/0034-4257(88)90106-X",
    "Höhle, J., &amp; Höhle, M. (2009). Accuracy assessment of digital elevation models by means of robust statistical methods. <i>ISPRS Journal of Photogrammetry and Remote Sensing, 64</i>(4), 398–406. https://doi.org/10.1016/j.isprsjprs.2009.02.003",
    "Malambo, L., Popescu, S. C., Murray, S. C., Putman, E., Pugh, N. A., Horne, D. W., Richardson, G., Sheridan, R., Rooney, W. L., Avant, R., Vidrine, M., McCutchen, B., Baltensperger, D., &amp; Bishop, M. (2018). Multitemporal field-based plant height estimation using 3D point clouds generated from small unmanned aerial systems high-resolution imagery. <i>International Journal of Applied Earth Observation and Geoinformation, 64</i>, 31–42. https://doi.org/10.1016/j.jag.2017.08.014",
    "OpenDroneMap Authors. (2026). <i>ODM: A command line toolkit to generate maps, point clouds, 3D models and DEMs from drone, balloon or kite images</i> (Versión 3.6.2) [Software]. GitHub. https://github.com/OpenDroneMap/ODM",
    "Rondeaux, G., Steven, M., &amp; Baret, F. (1996). Optimization of soil-adjusted vegetation indices. <i>Remote Sensing of Environment, 55</i>(2), 95–107. https://doi.org/10.1016/0034-4257(95)00186-7",
    "Rouse, J. W., Haas, R. H., Schell, J. A., &amp; Deering, D. W. (1974). Monitoring vegetation systems in the Great Plains with ERTS. En <i>Third Earth Resources Technology Satellite-1 Symposium</i> (NASA SP-351, Vol. 1, pp. 309–317). NASA.",
    "Runfola, D., Anderson, A., Baier, H., Crittenden, M., Dowker, E., Fuhrig, S., Goodman, S., Grimsley, G., Layko, R., Melville, G., Mulder, M., Oberman, R., Panganiban, J., Peck, A., Seitz, L., Shea, S., Slevin, H., Youngerman, R., &amp; Hobbs, L. (2020). geoBoundaries: A global database of political administrative boundaries. <i>PLoS ONE, 15</i>(4), e0231866. https://doi.org/10.1371/journal.pone.0231866",
    "Woebbecke, D. M., Meyer, G. E., Von Bargen, K., &amp; Mortensen, D. A. (1995). Color indices for weed identification under various soil, residue, and lighting conditions. <i>Transactions of the ASAE, 38</i>(1), 259–269. https://doi.org/10.13031/2013.27838",
    "Zhang, W., Qi, J., Wan, P., Wang, H., Xie, D., Wang, X., &amp; Yan, G. (2016). An easy-to-use airborne LiDAR data filtering method based on cloth simulation. <i>Remote Sensing, 8</i>(6), 501. https://doi.org/10.3390/rs8060501",
]

NODES = [
    ("161 fotos RGB", "Vuelo RTK", "#A3E635"),
    ("OpenDroneMap", "Modelo 3D (MDS)", "#10B981"),
    ("Vuelo de mayo", "Suelo (MDT)", "#06B6D4"),
    ("Validación", "Error del cero", "#8B5CF6"),
    ("CHM", "Altura por píxel", "#EC4899"),
    ("Métricas", "P95 por unidad", "#F59E0B"),
]


def assemble(template, figs, S):
    """Inserta metodología detallada, resultados por lote y veredicto, y ordena las diapositivas."""
    import re
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import slides_extra as SX
    lp = figs / "lotes.json"
    L = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else {"lotes": [], "total": {}}
    uris = {f"chm_lote{i}": img_uri(figs, f"chm_lote{i}", max_px=2000) for i in (1, 2, 3)}
    html = template.replace("</style>", SX.EXTRA_CSS + "</style>")
    html = html.replace('<p class="eyebrow r" style="--i:0">Método</p>', '<p class="eyebrow r" style="--i:0">Metodología · flujo general</p>')
    pat = re.compile(r'<!-- [^\n]*?-->\s*<section class="slide" data-t="([^"]+)">.*?</section>', re.S)
    found = {m.group(1): m.group(0) for m in pat.finditer(html)}
    first, last = pat.search(html).start(), [m for m in pat.finditer(html)][-1].end()
    extra = {}
    for m in pat.finditer(SX.method_slides(S, L) + SX.lot_slides(L, uris) + SX.verdict_slide(L) if L["lotes"] else SX.method_slides(S, L)):
        extra[m.group(1)] = m.group(0)
    order = ["Portada", "El reto", "La idea", "Dos momentos",
             "Método", "Adquisición", "Fotogrametría", "Integración", "Terreno", "Ajuste del terreno", "Altura (CHM)",
             "Diseño de validación", "Métricas", "Control de calidad",
             "Nivel cero", "Validación", "Mapa de altura", "Distribución",
             "Lote por lote"] + [d["nombre"] for d in L["lotes"]] + ["Curvas por lote", "Tabla por lote",
             "Por unidad", "Vigor", "Altura y vigor", "Cartografía", "Veredicto", "Próximos pasos", "Referencias"]
    allsec = {**found, **extra}
    body = "\n\n".join(allsec[t] for t in order if t in allsec)
    missing = [t for t in allsec if t not in order]
    if missing:
        print("diapositivas sin orden (van al final):", missing)
        body += "\n\n" + "\n\n".join(allsec[t] for t in missing)
    return html[:first] + body + html[last:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--autor", default="jf-floresriera")
    ap.add_argument("--out", default=str(ROOT / "presentacion" / "index.html"))
    a = ap.parse_args()
    if a.data_root:
        os.environ["MAIZEH_DATA_ROOT"] = a.data_root
    cfg = load_config()
    figs = cfg.out("figs", "presentacion", "x").parent
    S = json.loads((figs / "resumen.json").read_text(encoding="utf-8")) if (figs / "resumen.json").exists() else {}
    g = S.get

    nd = g("ndvi_mediana")
    rm = g("val_rmse_cm")
    med = g("chm_mediana_m")
    r2 = g("r2_p95_ndvi")
    v = {
        "autor": a.autor,
        "area_ha": f"{g('area_cultivo_ha') or 0:.2f}",
        "n_puntos_m": f"{(g('area_cultivo_ha') or 0) * 1e4 / 0.0025 / 1e6:.2f}",
        "ndvi_mediana": fmt(nd, 2), "ndvi_mediana_num": f"{nd or 0:.3f}",
        "ndre_mediana": fmt(g("ndre_mediana"), 2), "ndre_mediana_num": f"{g('ndre_mediana') or 0:.3f}",
        "desnivel": f"{g('desnivel_lote_m') or 0:.2f}",
        "coreg_cm": f"{abs(g('coreg_offset_cm') or 0):.2f}",
        "rmse": fmt(rm, 1), "rmse_num": f"{rm or 0:.3f}", "bias": fmt(g("val_bias_cm"), 1),
        "mediana": f"{med or 0:.3f}", "p95": f"{g('chm_p95_m') or 0:.3f}",
        "n_unidades": str(g("n_unidades") or 0),
        "p95_min": fmt(g("p95_unidades_min_m"), 2), "p95_max": fmt(g("p95_unidades_max_m"), 2),
        "cobertura": f"{(g('cobertura_media') or 0) * 100:.0f}",
        "r2": fmt(r2, 2), "r2_num": f"{r2 or 0:.3f}",
    }
    v["frase_vigor"] = (f'El maíz ya está secando: <span class="grad2">NDVI mediano de {fmt(nd, 2)}</span>.'
                        if nd is not None and nd < 0.5 else
                        f'El cultivo mantiene buen vigor: <span class="grad">NDVI mediano de {fmt(nd, 2)}</span>.')
    v["frase_validacion"] = (f'Sobre suelo desnudo, el error es de solo <span class="grad">{fmt(rm, 1)} cm</span>.'
                             if rm is not None else "Validación del nivel cero sobre suelo desnudo reservado.")
    v["frase_dist"] = (f'La mitad del cultivo supera <span class="grad">{fmt(med, 2)} m</span> de altura.'
                       if med is not None else "Distribución de la altura de planta.")
    if r2 is not None:
        rr = g("r_p95_ndvi") or 0
        if r2 < 0.2:
            v["frase_corr"] = f'Con el maíz seco, <span class="grad2">el NDVI no predice la altura</span>.'
        else:
            rel = "más vigor, más altura" if rr > 0 else "más altura, menos verdor: el maíz alto ya secó"
            v["frase_corr"] = f'Altura y NDVI: <span class="grad2">R² = {fmt(r2, 2)}</span>, {rel}.'
    else:
        v["frase_corr"] = "Altura frente a vigor por unidad de manejo."
    clases = g("clases_p95") or {}
    v["barras"] = "".join(
        f'<div class="bar" style="--i:{i}"><span class="v">{pct:.0f}%</span><div class="fill" data-h="{max(pct, 1.5) / max(clases.values()) * 100:.1f}"></div><span class="t">{lab} m</span></div>'
        for i, (lab, pct) in enumerate(clases.items())) if clases else '<p class="k">Pendiente</p>'
    v["nodos"] = "".join(
        f'<div class="card node" style="--i:{i};flex:1;border-top:6px solid {c};min-height:260px"><span class="mid" style="font-size:44px;color:{c}">{i + 1:02d}</span>'
        f'<h3 style="font-size:32px;margin-top:18px">{t}</h3><span class="k">{s}</span></div>'
        for i, (t, s, c) in enumerate(NODES))
    v["referencias"] = "".join(f"<p>{r}</p>" for r in REFS)
    atlas_dir = figs.parent.parent / "mapas" / "oscuro"
    caps = {"ortomosaico_sept": "Ortomosaico septiembre", "ortomosaico_mayo": "Ortomosaico mayo", "falso_color": "Falso color NIR-R-G",
            "mdt": "Terreno (MDT)", "mds": "Superficie (MDS)", "altura_dosel": "Altura del dosel", "clases_altura": "Clases de altura",
            "p95_unidades": "P95 por unidad", "p90_unidades": "P90 por unidad", "p98_unidades": "P98 por unidad",
            "mediana_unidades": "Mediana por unidad", "media_unidades": "Media por unidad", "variabilidad_unidades": "Variabilidad",
            "cobertura_unidades": "Cobertura", "indice_ndvi": "NDVI", "indice_ndre": "NDRE", "indice_gndvi": "GNDVI",
            "indice_savi": "SAVI", "indice_osavi": "OSAVI", "indice_exg": "ExG (RGB)", "suelo_validacion": "Suelo de validación"}
    items = []
    for p in sorted(atlas_dir.glob("*.jpg")) if atlas_dir.exists() else []:
        num, key = p.stem.split("_", 1)
        uri = img_uri(atlas_dir, p.stem, max_px=2400)
        items.append(f'<figure><img src="{uri}" alt="Mapa {int(num)}: {caps.get(key, key)}"><figcaption><b>{int(num)}</b>{caps.get(key, key)}</figcaption></figure>')
    v["atlas"] = "".join(items)
    v["n_mapas"] = str(len(items))
    figmap = {"fig_ortho_mayo": ("ortho_mayo", "Ortomosaico de mayo", "map"),
              "fig_ortho_sept": ("ortho_sept", "Ortomosaico de septiembre", "map"),
              "fig_ndvi": ("ndvi", "Mapa NDVI", "map"), "fig_ndre": ("ndre", "Mapa NDRE", "map"),
              "fig_mdt": ("mdt", "Modelo digital de terreno", "map"), "fig_chm": ("chm", "Mapa de altura de dosel", "map"),
              "fig_p95": ("p95_unidades", "Altura P95 por unidad", "map"),
              "fig_validacion": ("validacion_cero", "Histograma de validación del cero", "chart"),
              "fig_hist": ("hist_altura", "Histograma de altura de planta", "chart"),
              "fig_scatter": ("scatter_p95_ndvi", "Altura P95 frente a NDVI", "chart")}
    for k, (name, alt, cls) in figmap.items():
        v[k] = figure(img_uri(figs, name, max_px=2000 if cls == 'map' else 1500), alt, cls)
    html = assemble(TEMPLATE, figs, S)
    for k, val in v.items():
        html = html.replace("{{" + k + "}}", str(val))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"{out}  ({out.stat().st_size / 2**20:.1f} MB)")


if __name__ == "__main__":
    main()
