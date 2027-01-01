import pathlib
# -*- coding: utf-8 -*-
"""
Multi-Color Royal Illustrated Islamic Book PDF Engine — Sheikh Amgad Samir
Art-Directed, Transcribed & Structured by: المهندس محمود النمر
==========================================================================
Generates museum-grade A5 illustrated Arabic books in distinct Royal Color Palettes
(Emerald, Sapphire Navy, Sultan Burgundy, Damascus Amber, Andalusian Amethyst, Ottoman Teal, etc.)
while preserving gleaming 24k gold Mamluk arabesque filigree on every leather cover.
"""
import os
import sys
import json
import html
import base64
import tempfile
import datetime
import numpy as np
import fitz  # PyMuPDF

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sermon_manager_gui as g
import transcript_to_book_pdf as tb

PUBLIC_R2 = tb.PUBLIC_R2

# Warm heartfelt lines underneath المهندس محمود النمر
NEMR_COVER_PRAISE = (
    '«خادمُ العلمِ الشرعيِّ ومُحبُّ الصالحين — غفرَ اللهُ له ولوالدَيه '
    'وجعله صدقةً جاريةً ونوراً ممتداً إلى يوم الدين»'
)
NEMR_SIG_PRAISE = (
    '«خادمُ العلمِ الشرعيِّ ومُحبُّ الصالحين — باركَ اللهُ في همَّته وعلمه '
    'وتقبَّل سعيه في ميزان الصالحات»'
)
NEMR_COLOPHON_PRAISE = (
    '«سخَّرَ وقتَه وجهدَه حُبّاً لكلامِ الله وسُنَّةِ رسوله ﷺ ونشراً لمجالس العلم — '
    'فلا تنسَوه ووالدَيه من دعوةٍ صالحةٍ بظهر الغيب»'
)

ROYAL_THEMES = {
    'emerald': {
        'id': 'emerald',
        'label': 'الطبعة الزمردية',
        'primary': '#0C4A3C',
        'primary_mid': '#156351',
        'primary_dark': '#06261E',
        'cover_deep': '#041712',
        'soft_bg': '#EEF5F1',
        'soft_bg_2': '#E3EFE9',
        'soft_border': '#B5D1C5',
    },
    'sapphire': {
        'id': 'sapphire',
        'label': 'الطبعة الياقوتية الكحلية',
        'primary': '#122F63',
        'primary_mid': '#1C4488',
        'primary_dark': '#081836',
        'cover_deep': '#050F24',
        'soft_bg': '#EDF2FA',
        'soft_bg_2': '#E2EAF7',
        'soft_border': '#B3C6E6',
    },
    'burgundy': {
        'id': 'burgundy',
        'label': 'الطبعة السلطانية العنابية',
        'primary': '#631527',
        'primary_mid': '#821E35',
        'primary_dark': '#360913',
        'cover_deep': '#22050B',
        'soft_bg': '#F9EEF0',
        'soft_bg_2': '#F3E3E7',
        'soft_border': '#DFB6BF',
    },
    'amber': {
        'id': 'amber',
        'label': 'الطبعة العنبرية الدمشقية',
        'primary': '#633C11',
        'primary_mid': '#825119',
        'primary_dark': '#361F07',
        'cover_deep': '#231303',
        'soft_bg': '#FAF3E8',
        'soft_bg_2': '#F3E8D5',
        'soft_border': '#DEC69E',
    },
    'amethyst': {
        'id': 'amethyst',
        'label': 'الطبعة الأندلسية البنفسجية',
        'primary': '#3D1D61',
        'primary_mid': '#552985',
        'primary_dark': '#200D36',
        'cover_deep': '#130722',
        'soft_bg': '#F3EEF9',
        'soft_bg_2': '#EAE2F4',
        'soft_border': '#C8B6E0',
    },
    'teal': {
        'id': 'teal',
        'label': 'الطبعة الفيروزية العثمانية',
        'primary': '#0D4F5C',
        'primary_mid': '#156B7C',
        'primary_dark': '#062930',
        'cover_deep': '#03191E',
        'soft_bg': '#ECF5F7',
        'soft_bg_2': '#E0EFF2',
        'soft_border': '#AFD1D8',
    },
    'olive': {
        'id': 'olive',
        'label': 'الطبعة الزيتونية التراثية',
        'primary': '#2E4C1E',
        'primary_mid': '#426B2C',
        'primary_dark': '#18290F',
        'cover_deep': '#0E1908',
        'soft_bg': '#F1F6EE',
        'soft_bg_2': '#E6EFE0',
        'soft_border': '#BBD1AE',
    },
    'walnut': {
        'id': 'walnut',
        'label': 'الطبعة الجوزية المملوكية',
        'primary': '#4E2A17',
        'primary_mid': '#6B3B21',
        'primary_dark': '#29150B',
        'cover_deep': '#190C06',
        'soft_bg': '#F8F2EE',
        'soft_bg_2': '#F1E6DF',
        'soft_border': '#D8BFAF',
    },
    'crimson': {
        'id': 'crimson',
        'label': 'الطبعة العقيقية المدنية',
        'primary': '#7A1422',
        'primary_mid': '#9E1B2E',
        'primary_dark': '#420810',
        'cover_deep': '#280409',
        'soft_bg': '#FBEFF1',
        'soft_bg_2': '#F5DFE3',
        'soft_border': '#E4B2BA',
    },
    'indigo': {
        'id': 'indigo',
        'label': 'الطبعة النيلية القرطبية',
        'primary': '#1E2563',
        'primary_mid': '#2B368A',
        'primary_dark': '#0D1136',
        'cover_deep': '#070921',
        'soft_bg': '#EEF0FA',
        'soft_bg_2': '#E1E5F6',
        'soft_border': '#B5BEE5',
    },
    'bronze': {
        'id': 'bronze',
        'label': 'الطبعة البرونزية المقدسية',
        'primary': '#5C4312',
        'primary_mid': '#7D5C1A',
        'primary_dark': '#302207',
        'cover_deep': '#1D1403',
        'soft_bg': '#FAF5EA',
        'soft_bg_2': '#F3EAD5',
        'soft_border': '#DFCA9B',
    },
    'turquoise': {
        'id': 'turquoise',
        'label': 'الطبعة الفيروزية السمرقندية',
        'primary': '#0A5E55',
        'primary_mid': '#127E73',
        'primary_dark': '#04332E',
        'cover_deep': '#021E1B',
        'soft_bg': '#EAF6F4',
        'soft_bg_2': '#DCEEEB',
        'soft_border': '#A9D6CF',
    },
}


def hex_to_rgb01(h: str) -> np.ndarray:
    s = h.lstrip('#')
    return np.array([int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)], dtype=np.float32) / 255.0


def hex_to_rgba_css(h: str, alpha: float) -> str:
    s = h.lstrip('#')
    r, g_c, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    return f'rgba({r}, {g_c}, {b}, {alpha})'


def _load_rgb_pixmap(path: str, max_w: int = 900) -> fitz.Pixmap:
    pix = fitz.Pixmap(path)
    while pix.width > max_w * 1.6:
        pix.shrink(1)
    if pix.alpha or pix.colorspace != fitz.csRGB:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    if pix.alpha:
        pix = fitz.Pixmap(pix, 0)
    return pix


def file_to_data_uri(path: str, max_w: int = 900) -> str:
    if not path or not os.path.exists(path):
        return ''
    pix = _load_rgb_pixmap(path, max_w=max_w)
    jpg_bytes = pix.tobytes('jpeg', jpg_quality=84)
    return 'data:image/jpeg;base64,' + base64.b64encode(jpg_bytes).decode('ascii')


def make_tinted_leather_cover_uri(base_cover_path: str, theme: dict, max_w: int = 920) -> str:
    """
    Shifts the embossed Mamluk leather background to `theme['primary']` while keeping
    100% of the 24k metallic gold arabesque ornaments gleaming pure gold!
    """
    if not base_cover_path or not os.path.exists(base_cover_path):
        return ''
    if theme['id'] == 'emerald':
        return file_to_data_uri(base_cover_path, max_w=max_w)

    pix = _load_rgb_pixmap(base_cover_path, max_w=max_w)

    w, h = pix.width, pix.height
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape((h, w, 3)).astype(np.float32) / 255.0
    r, gr, b = arr[..., 0], arr[..., 1], arr[..., 2]

    # Detect warm 24k gold pixels (R > G*0.92 and R > B*1.30 and bright/warm)
    max_c = np.maximum(np.maximum(r, gr), b)
    warmth = np.clip((r - b) / np.maximum(max_c, 1e-4), 0.0, 1.0)
    red_vs_green = np.clip((r - gr * 0.86) / 0.22, 0.0, 1.0)
    bright_gate = np.clip((max_c - 0.16) / 0.26, 0.0, 1.0)
    gold_mask = np.clip(warmth * red_vs_green * bright_gate * 1.35, 0.0, 1.0)[..., None]

    # Preserve exact embossed leather grain, depth & vignette via luminance ramp
    lum = (0.299 * r + 0.587 * gr + 0.114 * b)[..., None]
    c_deep = hex_to_rgb01(theme['cover_deep'])[None, None, :]
    c_prim = hex_to_rgb01(theme['primary'])[None, None, :]
    c_mid = hex_to_rgb01(theme['primary_mid'])[None, None, :]

    # Two-segment leather shading curve: shadows -> primary -> mid highlight
    t_low = np.clip(lum / 0.24, 0.0, 1.0)
    t_high = np.clip((lum - 0.24) / 0.45, 0.0, 1.0)
    leather_rgb = c_deep * (1.0 - t_low) + c_prim * t_low
    leather_rgb = leather_rgb * (1.0 - t_high * 0.65) + c_mid * (t_high * 0.65)

    out = np.clip(gold_mask * arr + (1.0 - gold_mask) * leather_rgb, 0.0, 1.0)
    out_u8 = (out * 255.0 + 0.5).astype(np.uint8).tobytes()
    out_pix = fitz.Pixmap(fitz.csRGB, w, h, out_u8, False)
    jpg_bytes = out_pix.tobytes('jpeg', jpg_quality=85)
    return 'data:image/jpeg;base64,' + base64.b64encode(jpg_bytes).decode('ascii')


def fmt_mmss(sec: int) -> str:
    m = max(0, int(sec)) // 60
    s = max(0, int(sec)) % 60
    return f'{m:02d}:{s:02d}'


def render_block_html(block: dict, gift_url: str, banner_uri: str) -> str:
    btype = block['type']
    if btype in ('para', 'khutbah_para'):
        cls = 'book-para khutbah-para' if btype == 'khutbah_para' else 'book-para'
        sec = int(block.get('sec', 0))
        ts_html = f'<a class="ts-inline" href="{gift_url}&t={sec}">[{fmt_mmss(sec)}]</a> ' if 'sec' in block else ''
        return f'<p class="{cls}">{ts_html}{block["html"]}</p>'

    if btype in ('callout', 'ayah_box'):
        cls = 'callout ayah-box' if btype == 'ayah_box' else 'callout'
        sec = int(block.get('sec', 0))
        pill = f'<a class="ts-pill" href="{gift_url}&t={sec}">▶ {fmt_mmss(sec)}</a>' if 'sec' in block else ''
        return (
            f'<div class="{cls}">'
            f'<div class="callout-head"><span>{block["title"]}</span>{pill}</div>'
            f'<p>{block["html"]}</p>'
            f'</div>'
        )

    if btype == 'art_banner':
        b_uri = ''
        if block.get('img_path') and os.path.exists(block['img_path']):
            b_uri = file_to_data_uri(block['img_path'], max_w=880)
        elif banner_uri:
            b_uri = banner_uri
        if not b_uri:
            return ''
        badge = f'<div class="art-badge">{block["badge"]}</div>' if block.get('badge') else ''
        return (
            f'<div class="art-banner">'
            f'<div class="art-img-wrap">{badge}<img src="{b_uri}" alt="لوحة فنية إسلامية" /></div>'
            f'<div class="art-caption">{block["caption"]}</div>'
            f'</div>'
        )

    if btype == 'hikmah_card':
        return (
            f'<div class="hikmah-card">'
            f'<div class="hikmah-ribbon">❖ درَّةٌ وفائدةٌ نفيسةٌ من المجلس ❖</div>'
            f'<div class="hikmah-quote">« {block["html"]} »</div>'
            f'</div>'
        )

    if btype == 'diagram_flow_3':
        items = block['items']  # list of 3 dicts: {head, desc, center?:bool}
        cells = []
        for idx, it in enumerate(items):
            c_cls = 'tanzil-box center' if it.get('center') else 'tanzil-box'
            cells.append(
                f'<div class="{c_cls}">'
                f'<div class="tanzil-surah">{it["head"]}</div>'
                f'<div class="tanzil-desc">{it["desc"]}</div>'
                f'</div>'
            )
            if idx < 2:
                cells.append('<div style="color:#C5A059;font-weight:900;font-size:13pt;">⬅</div>')
        return (
            f'<div class="diagram-card">'
            f'<div class="diagram-title">{block["title"]}</div>'
            f'<div class="tanzil-row">{"".join(cells)}</div>'
            f'</div>'
        )

    if btype == 'diagram_stepper':
        steps = block['steps']
        cols = len(steps)
        s_html = []
        for i, st in enumerate(steps, 1):
            h_cls = 'j-step highlight' if st.get('highlight') else 'j-step'
            s_html.append(
                f'<div class="{h_cls}">'
                f'<div class="j-num">{i}</div>'
                f'<div class="j-title">{st["title"]}</div>'
                f'<div class="j-sub">{st["sub"]}</div>'
                f'</div>'
            )
        return (
            f'<div class="diagram-card">'
            f'<div class="diagram-title">{block["title"]}</div>'
            f'<div class="journey-steps" style="grid-template-columns:repeat({cols}, 1fr);">{"".join(s_html)}</div>'
            f'</div>'
        )

    if btype == 'diagram_pillars':
        pillars = block['pillars']
        cols = len(pillars)
        p_html = []
        for pl in pillars:
            p_html.append(
                f'<div class="name-pillar">'
                f'<div class="name-arabic">{pl["head"]}</div>'
                f'<div class="name-meaning">{pl["body"]}</div>'
                f'</div>'
            )
        outcome = (
            f'<div class="triad-outcome">{block["outcome"]}</div>'
            if block.get('outcome')
            else ''
        )
        return (
            f'<div class="diagram-card">'
            f'<div class="diagram-title">{block["title"]}</div>'
            f'<div class="names-triad" style="grid-template-columns:repeat({cols}, 1fr);">{"".join(p_html)}</div>'
            f'{outcome}'
            f'</div>'
        )

    if btype == 'diagram_table':
        headers = block['headers']
        rows = block['rows']
        th_html = ''.join(f'<th>{h}</th>' for h in headers)
        tr_html = []
        for r in rows:
            tds = [
                f'<td class="kahf-scene">{r[0]}</td>',
                f'<td class="kahf-apparent">{r[1]}</td>',
                f'<td class="kahf-hidden">{r[2]}</td>',
            ]
            tr_html.append(f'<tr>{"".join(tds)}</tr>')
        return (
            f'<div class="diagram-card">'
            f'<div class="diagram-title">{block["title"]}</div>'
            f'<table class="kahf-table"><thead><tr>{th_html}</tr></thead>'
            f'<tbody>{"".join(tr_html)}</tbody></table>'
            f'</div>'
        )

    if btype == 'diagram_rx':
        items_html = ''.join(f'<div class="rx-item">{it}</div>' for it in block['items'])
        return (
            f'<div class="diagram-card">'
            f'<div class="diagram-title">{block["title"]}</div>'
            f'<div class="rx-list">{items_html}</div>'
            f'</div>'
        )

    return ''


def build_book_html(spec: dict, base_cover_path: str, banner_art_path: str, sheikh_jpg_path: str) -> str:
    theme = ROYAL_THEMES[spec['theme']]
    p_col = theme['primary']
    p_mid = theme['primary_mid']
    p_dark = theme['primary_dark']
    c_deep = theme['cover_deep']
    soft_bg = theme['soft_bg']
    soft_bg_2 = theme['soft_bg_2']
    soft_border = theme['soft_border']

    cover_uri = make_tinted_leather_cover_uri(base_cover_path, theme)
    banner_uri = file_to_data_uri(banner_art_path, max_w=860) if spec.get('use_banner') else ''
    sheikh_uri = file_to_data_uri(sheikh_jpg_path, max_w=320)
    gift_url = f'{PUBLIC_R2}/amgad_samir/gift.html?id={spec["track_id"]}'

    corner_svg = f"""
    <svg viewBox="0 0 60 60" width="34" height="34" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M2 2H38C22 2 14 10 14 26V38C14 20 8 14 2 14V2Z" fill="#C5A059" fill-opacity="0.28"/>
      <path d="M2 2H46M2 2V46M8 8H34M8 8V34" stroke="#C5A059" stroke-width="1.8" stroke-linecap="round"/>
      <circle cx="14" cy="14" r="3.5" fill="{p_col}" stroke="#C5A059" stroke-width="1.4"/>
      <circle cx="2" cy="2" r="2.5" fill="#C5A059"/>
    </svg>
    """

    divider_svg = f"""
    <div style="text-align:center;margin:10px 0 12px;">
      <svg width="220" height="18" viewBox="0 0 220 18" xmlns="http://www.w3.org/2000/svg">
        <line x1="10" y1="9" x2="88" y2="9" stroke="#C5A059" stroke-width="1.1" stroke-dasharray="3 2"/>
        <polygon points="110,2 117,9 110,16 103,9" fill="{p_col}" stroke="#C5A059" stroke-width="1.3"/>
        <circle cx="96" cy="9" r="2.3" fill="#C5A059"/>
        <circle cx="124" cy="9" r="2.3" fill="#C5A059"/>
        <line x1="132" y1="9" x2="210" y2="9" stroke="#C5A059" stroke-width="1.1" stroke-dasharray="3 2"/>
      </svg>
    </div>
    """

    ov_top = hex_to_rgba_css(c_deep, 0.28)
    ov_mid = hex_to_rgba_css(p_dark, 0.50)
    ov_bot = hex_to_rgba_css(c_deep, 0.76)
    plaque_1 = hex_to_rgba_css(p_dark, 0.90)
    plaque_2 = hex_to_rgba_css(c_deep, 0.95)
    pill_1 = hex_to_rgba_css(p_col, 0.92)
    pill_2 = hex_to_rgba_css(p_mid, 0.92)

    cover_bg_css = (
        f"background-image: linear-gradient(180deg, {ov_top} 0%, {ov_mid} 50%, {ov_bot} 100%), url('{cover_uri}');"
        "background-size: 118% 116%; background-position: center;"
        if cover_uri
        else f"background: radial-gradient(circle at 50% 26%, {p_mid} 0%, {p_dark} 62%, {c_deep} 100%);"
    )

    sheikh_avatar_html = (
        f'<img src="{sheikh_uri}" class="cover-portrait" alt="الشيخ أمجد سمير" />'
        if sheikh_uri
        else ''
    )

    # Dedication paragraphs
    ded_paras_html = ''.join(f'<p class="ded-text">{p}</p>' for p in spec['dedication_paragraphs'])

    # Mind map nodes
    mm_nodes_html = []
    for nd in spec['mindmap']['nodes']:
        st_cls = f"mm-node {nd.get('style', '')}".strip()
        mm_nodes_html.append(
            f'<div class="{st_cls}">'
            f'<div class="mm-node-head">{nd["title"]}</div>'
            f'<div class="mm-node-body">{nd["body"]}</div>'
            f'</div>'
        )

    # TOC rows
    toc_rows_html = []
    for row in spec['toc']:
        sec = int(row['sec'])
        toc_rows_html.append(
            f'<div class="toc-row">'
            f'<span class="toc-num">{row["num"]}</span>'
            f'<span class="toc-t">{row["title"]}</span>'
            f'<span class="toc-dots"></span>'
            f'<a class="toc-ts" href="{gift_url}&t={sec}">🎧 {fmt_mmss(sec)}</a>'
            f'</div>'
        )

    # Chapters
    chapters_html = []
    for ch in spec['chapters']:
        blocks_rendered = '\n'.join(render_block_html(b, gift_url, banner_uri) for b in ch['blocks'])
        chapters_html.append(
            f'<div class="chapter-header">'
            f'<div class="chapter-kicker">{ch["kicker"]}</div>'
            f'<h2>{ch["title"]}</h2>'
            f'</div>\n{blocks_rendered}'
        )

    fonts_css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'local_arabic_fonts.css')
    if os.path.exists(fonts_css_path):
        fonts_head_html = '<style>\n' + open(fonts_css_path, 'r', encoding='utf-8').read() + '\n</style>'
    else:
        fonts_head_html = (
            '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            '<link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Aref+Ruqaa:wght@700&family=Cairo:wght@500;600;700;800;900&display=swap" rel="stylesheet">'
        )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8" />
<title>{html.escape(spec['title'])}</title>
{fonts_head_html}
<style>
  @page {{
    size: 148mm 210mm;
    margin: 12mm 11mm 13mm 11mm;
    background: #FBF7EC;
  }}
  @page :first {{
    margin: 0;
    background: {c_deep};
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #FBF7EC;
    color: #17231E;
    font-family: 'Amiri', serif;
    font-size: 12.7pt;
    line-height: 1.84;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  /* ================= 1. MULTI-COLOR ROYAL EMBOSSED COVER ================= */
  .cover {{
    width: 148mm;
    height: 210mm;
    {cover_bg_css}
    color: #FFF9EA;
    padding: 8.5mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
    position: relative;
    overflow: hidden;
  }}
  .cover-inner {{
    border: 2.2px solid rgba(212, 175, 55, 0.90);
    outline: 1px solid rgba(255, 232, 178, 0.40);
    outline-offset: -5px;
    border-radius: 20px;
    height: 100%;
    padding: 8mm 7.5mm 7.5mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    text-align: center;
    background: radial-gradient(circle at 50% 44%, {hex_to_rgba_css(p_dark, 0.56)} 0%, {hex_to_rgba_css(c_deep, 0.30)} 100%);
  }}
  .cover-top-pill {{
    font-family: 'Cairo', sans-serif;
    font-size: 8.2pt;
    font-weight: 800;
    color: #FFE7AD;
    background: linear-gradient(90deg, {pill_1}, {pill_2});
    border: 1.3px solid #D4AF37;
    padding: 4px 15px;
    border-radius: 99px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.45);
  }}
  .cover-center-plaque {{
    background: linear-gradient(160deg, {plaque_1} 0%, {plaque_2} 100%);
    border: 1.8px solid #D4AF37;
    border-radius: 24px;
    padding: 13px 15px 15px;
    width: 95%;
    box-shadow: 0 12px 32px rgba(0,0,0,0.62), inset 0 0 22px rgba(212,175,55,0.14);
  }}
  .cover-portrait {{
    width: 70px;
    height: 70px;
    border-radius: 50%;
    object-fit: cover;
    border: 2.6px solid #D4AF37;
    box-shadow: 0 0 18px rgba(212, 175, 55, 0.50);
    margin-bottom: 5px;
  }}
  .cover-kicker {{
    font-family: 'Cairo', sans-serif;
    font-size: 8.5pt;
    color: #E7C873;
    font-weight: 700;
    margin-bottom: 2px;
  }}
  .cover-main-title {{
    font-family: 'Aref Ruqaa', 'Amiri', serif;
    font-size: 27pt;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.32;
    text-shadow: 0 3px 12px rgba(0,0,0,0.65);
    margin: 4px 0 6px;
  }}
  .cover-subtitle {{
    font-family: 'Amiri', serif;
    font-size: 13pt;
    color: #FFE7AD;
    line-height: 1.44;
    margin-bottom: 8px;
  }}
  .cover-features-row {{
    display: flex;
    justify-content: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-top: 5px;
  }}
  .cover-feat-chip {{
    font-family: 'Cairo', sans-serif;
    font-size: 7.3pt;
    font-weight: 800;
    color: {c_deep};
    background: linear-gradient(90deg, #F5D993, #C9A048);
    padding: 2px 9px;
    border-radius: 99px;
  }}
  .cover-bottom-box {{
    width: 97%;
    background: linear-gradient(145deg, {plaque_1}, {plaque_2});
    border: 1.5px solid #D4AF37;
    border-radius: 16px;
    padding: 8px 11px 9px;
    box-shadow: 0 8px 20px rgba(0,0,0,0.52);
  }}
  .cover-sheikh-line {{
    font-family: 'Cairo', sans-serif;
    font-size: 8.6pt;
    color: #E2C485;
    font-weight: 700;
  }}
  .cover-sheikh-name {{
    font-family: 'Aref Ruqaa', 'Amiri', serif;
    font-size: 18pt;
    color: #FFFFFF;
    margin: 0 0 4px;
  }}
  .cover-nemr-ribbon {{
    border-top: 1px solid rgba(212, 175, 55, 0.42);
    padding-top: 5px;
    font-family: 'Cairo', sans-serif;
    font-size: 9pt;
    font-weight: 900;
    color: #FFE4A3;
  }}
  .cover-nemr-praise {{
    font-family: 'Amiri', serif;
    font-size: 9.8pt;
    font-style: italic;
    color: #FFF4D2;
    line-height: 1.42;
    margin-top: 2px;
  }}

  /* ================= 2. DEDICATION / FOREWORD PAGE ================= */
  .dedication-page {{
    page-break-after: always;
    height: 184mm;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }}
  .illuminated-frame {{
    background: linear-gradient(180deg, #FFFDF7 0%, #F5EFE0 100%);
    border: 2px solid #C5A059;
    border-radius: 18px;
    padding: 15px 17px;
    position: relative;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.06);
  }}
  .corner {{ position: absolute; }}
  .corner.tr {{ top: 5px; right: 5px; }}
  .corner.tl {{ top: 5px; left: 5px; transform: scaleX(-1); }}
  .corner.br {{ bottom: 5px; right: 5px; transform: scaleY(-1); }}
  .corner.bl {{ bottom: 5px; left: 5px; transform: scale(-1, -1); }}

  .bismillah {{
    font-family: 'Aref Ruqaa', 'Amiri', serif;
    font-size: 18pt;
    color: {p_col};
    text-align: center;
    margin-bottom: 3px;
  }}
  .ded-heading {{
    font-family: 'Cairo', sans-serif;
    font-size: 12pt;
    font-weight: 900;
    color: #8E6920;
    text-align: center;
    margin-bottom: 6px;
  }}
  .ded-text {{
    font-family: 'Amiri', serif;
    font-size: 12.3pt;
    line-height: 1.84;
    text-align: justify;
    color: #1B2428;
    margin: 0 0 8px;
  }}
  .signature-card {{
    margin-top: 9px;
    background: linear-gradient(95deg, {p_col}, {p_mid});
    color: #FFF9EA;
    border-radius: 14px;
    border: 1.4px solid #C5A059;
    padding: 9px 13px;
  }}
  .sig-top-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .sig-title {{
    font-family: 'Cairo', sans-serif;
    font-size: 8pt;
    color: #FFE4A3;
    font-weight: 700;
  }}
  .sig-name {{
    font-family: 'Aref Ruqaa', 'Amiri', serif;
    font-size: 15.5pt;
    color: #FFFFFF;
  }}
  .sig-seal {{
    background: rgba(255, 228, 163, 0.18);
    border: 1px solid #D4AF37;
    color: #FFE4A3;
    font-family: 'Cairo', sans-serif;
    font-size: 7.5pt;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 99px;
  }}
  .sig-praise {{
    margin-top: 5px;
    padding-top: 5px;
    border-top: 1px dashed rgba(255, 228, 163, 0.38);
    font-family: 'Amiri', serif;
    font-size: 10.4pt;
    color: #FFF3CF;
    line-height: 1.45;
  }}

  /* ================= 3. FULL-PAGE MIND MAP & TOC ================= */
  .mindmap-page {{ page-break-after: always; }}
  .sec-heading {{
    font-family: 'Cairo', sans-serif;
    font-size: 12pt;
    font-weight: 900;
    color: {p_col};
    border-bottom: 2px solid #C5A059;
    padding-bottom: 4px;
    margin-bottom: 9px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .mm-hub {{
    background: linear-gradient(135deg, {p_col}, {p_dark});
    color: #FFF9EA;
    border: 2px solid #D4AF37;
    border-radius: 16px;
    padding: 8px 14px;
    text-align: center;
    margin: 0 auto 10px;
    width: 88%;
  }}
  .mm-hub-title {{
    font-family: 'Cairo', sans-serif;
    font-size: 10.8pt;
    font-weight: 900;
    color: #FFE4A3;
  }}
  .mm-hub-sub {{
    font-family: 'Cairo', sans-serif;
    font-size: 7.9pt;
    color: #EAEFF5;
  }}
  .mm-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-bottom: 11px;
  }}
  .mm-node {{
    background: #FFFDF8;
    border-radius: 12px;
    padding: 8px 10px;
    border: 1.4px solid #D7C393;
    border-top: 4px solid {p_col};
  }}
  .mm-node.gold {{ border-top-color: #B88928; }}
  .mm-node.teal {{ border-top-color: #0E7490; }}
  .mm-node.rose {{ border-top-color: #9F1239; }}
  .mm-node-head {{
    font-family: 'Cairo', sans-serif;
    font-size: 8.6pt;
    font-weight: 900;
    color: {p_col};
    margin-bottom: 3px;
  }}
  .mm-node.gold .mm-node-head {{ color: #8A6418; }}
  .mm-node.teal .mm-node-head {{ color: #0E7490; }}
  .mm-node.rose .mm-node-head {{ color: #9F1239; }}
  .mm-node-body {{
    font-family: 'Cairo', sans-serif;
    font-size: 7.6pt;
    line-height: 1.52;
    color: #2C3539;
  }}

  .toc-box {{
    background: #F4EFE1;
    border: 1.2px solid #D8C394;
    border-radius: 13px;
    padding: 9px 12px;
  }}
  .toc-row {{
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 6px;
    font-family: 'Cairo', sans-serif;
    font-size: 8.3pt;
  }}
  .toc-row:last-child {{ margin-bottom: 0; }}
  .toc-num {{
    background: {p_col};
    color: #FFE4A3;
    width: 18px;
    height: 18px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 7.5pt;
    font-weight: 800;
    flex-shrink: 0;
  }}
  .toc-t {{ font-weight: 700; color: #1A242B; }}
  .toc-dots {{ flex: 1; border-bottom: 1px dotted #C5A059; min-width: 10px; }}
  .toc-ts {{
    background: #FFF9EA;
    border: 1px solid #D4AF37;
    color: #7A5A1B;
    font-weight: 800;
    text-decoration: none;
    font-size: 7.4pt;
    padding: 1px 7px;
    border-radius: 99px;
    flex-shrink: 0;
  }}

  /* ================= CHAPTERS & DIAGRAMS ================= */
  .chapter-header {{
    background: linear-gradient(90deg, {p_col} 0%, {p_mid} 100%);
    color: #FFF9EA;
    border-right: 5px solid #D4AF37;
    border-radius: 12px;
    padding: 8px 13px;
    margin: 10px 0 10px;
    page-break-inside: avoid;
    break-inside: avoid;
    page-break-after: avoid;
    break-after: avoid;
  }}
  .chapter-kicker {{
    font-family: 'Cairo', sans-serif;
    font-size: 7.5pt;
    color: #FFE4A3;
    font-weight: 700;
  }}
  .chapter-header h2 {{
    font-family: 'Cairo', sans-serif;
    font-size: 10.5pt;
    font-weight: 900;
    margin: 1px 0 0;
    line-height: 1.42;
  }}
  .book-para {{
    text-align: justify;
    margin: 0 0 9px;
    text-indent: 4mm;
  }}
  .khutbah-para {{
    background: #F6F0E2;
    border-right: 3.5px solid {p_col};
    padding: 8px 11px;
    border-radius: 9px;
    text-indent: 0;
    margin-bottom: 10px;
  }}
  .ts-inline {{
    font-family: 'Cairo', sans-serif;
    font-size: 7.5pt;
    color: #8F6B24;
    text-decoration: none;
    font-weight: 800;
    margin-left: 3px;
  }}
  .callout {{
    background: linear-gradient(180deg, #F6F0E0 0%, #EFE7D2 100%);
    border-right: 4px solid #C5A059;
    border-top: 1px solid #DCC89B;
    border-bottom: 1px solid #DCC89B;
    border-left: 1px solid #DCC89B;
    border-radius: 12px;
    padding: 8px 12px;
    margin: 10px 0;
    page-break-inside: avoid;
  }}
  .ayah-box {{
    background: linear-gradient(180deg, {soft_bg} 0%, {soft_bg_2} 100%);
    border-right: 4.5px solid {p_col};
    border-top: 1.4px solid #C5A059;
    border-bottom: 1.4px solid #C5A059;
    border-left: 1.4px solid {soft_border};
    box-shadow: 0 3px 12px rgba(0, 0, 0, 0.05);
  }}
  .ayah-box p {{
    font-family: 'Amiri', serif;
    font-size: 13.5pt;
    font-weight: 700;
    line-height: 1.95;
    color: {p_dark};
    text-align: center !important;
    padding: 3px 4px;
  }}
  .hikmah-card {{
    background: linear-gradient(135deg, #FFFDF6 0%, #F5EBD3 100%);
    border: 1.6px solid #C5A059;
    border-radius: 14px;
    padding: 9px 13px 10px;
    margin: 11px 0;
    text-align: center;
    page-break-inside: avoid;
    box-shadow: 0 4px 14px rgba(197, 160, 89, 0.16);
  }}
  .hikmah-ribbon {{
    display: inline-block;
    background: linear-gradient(90deg, {p_col}, {p_mid});
    color: #FFE4A3;
    font-family: 'Cairo', sans-serif;
    font-size: 7.5pt;
    font-weight: 900;
    padding: 2px 12px;
    border-radius: 99px;
    border: 1px solid #D4AF37;
    margin-bottom: 5px;
  }}
  .hikmah-quote {{
    font-family: 'Amiri', serif;
    font-size: 12.6pt;
    font-weight: 700;
    color: #1A2421;
    line-height: 1.72;
  }}
  .callout-head {{
    font-family: 'Cairo', sans-serif;
    font-size: 8.2pt;
    font-weight: 900;
    color: {p_col};
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;
  }}
  .callout p {{ margin: 0; text-align: justify; color: #161F24; }}
  .ts-pill {{
    background: {p_col};
    color: #FFE4A3;
    text-decoration: none;
    padding: 1px 8px;
    border-radius: 99px;
    font-size: 7.2pt;
    font-weight: 700;
  }}

  .diagram-card {{
    background: #FFFDF8;
    border: 1.6px solid #C5A059;
    border-radius: 14px;
    padding: 10px 11px;
    margin: 11px 0;
    page-break-inside: avoid;
    box-shadow: 0 4px 14px rgba(197, 160, 89, 0.12);
  }}
  .diagram-title {{
    font-family: 'Cairo', sans-serif;
    font-size: 8.6pt;
    font-weight: 900;
    color: {p_col};
    text-align: center;
    margin-bottom: 8px;
    background: #F4EFE1;
    border-radius: 8px;
    padding: 3px 8px;
    border: 1px solid #E2D2AC;
  }}
  .tanzil-row {{
    display: grid;
    grid-template-columns: 1fr auto 1.25fr auto 1fr;
    align-items: center;
    gap: 5px;
    font-family: 'Cairo', sans-serif;
    text-align: center;
  }}
  .tanzil-box {{
    background: #F7F3E8;
    border: 1.2px solid #D1BE91;
    border-radius: 10px;
    padding: 6px 5px;
  }}
  .tanzil-box.center {{
    background: linear-gradient(145deg, {p_col}, {p_mid});
    color: #FFF9EA;
    border: 1.5px solid #D4AF37;
    padding: 8px 6px;
  }}
  .tanzil-surah {{ font-size: 8.3pt; font-weight: 900; color: {p_col}; }}
  .tanzil-box.center .tanzil-surah {{ color: #FFE4A3; font-size: 9pt; }}
  .tanzil-desc {{ font-size: 7.1pt; line-height: 1.4; color: #364147; margin-top: 2px; }}
  .tanzil-box.center .tanzil-desc {{ color: #F0F4F8; }}

  .art-banner {{
    border-radius: 15px;
    overflow: hidden;
    border: 2px solid #C5A059;
    margin: 11px 0;
    page-break-inside: avoid;
    background: linear-gradient(160deg, {p_dark}, {c_deep});
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.16);
  }}
  .art-img-wrap {{ position: relative; }}
  .art-badge {{
    position: absolute;
    top: 7px;
    right: 8px;
    background: rgba(10, 18, 16, 0.80);
    color: #FFE4A3;
    border: 1px solid #D4AF37;
    font-family: 'Cairo', sans-serif;
    font-size: 7pt;
    font-weight: 800;
    padding: 2px 9px;
    border-radius: 99px;
  }}
  .art-banner img {{ width: 100%; height: 136px; object-fit: cover; display: block; }}
  .art-caption {{
    font-family: 'Cairo', sans-serif;
    font-size: 7.9pt;
    font-weight: 700;
    color: #FFE7AD;
    text-align: center;
    padding: 6px 11px;
    border-top: 1px solid rgba(212, 175, 55, 0.45);
  }}

  .journey-steps {{
    display: grid;
    gap: 5px;
    font-family: 'Cairo', sans-serif;
    text-align: center;
  }}
  .j-step {{
    background: #F7F2E4;
    border: 1px solid #D8C394;
    border-radius: 10px;
    padding: 6px 4px;
  }}
  .j-step.highlight {{
    background: linear-gradient(160deg, {p_col}, {p_mid});
    color: #FFF9EA;
    border-color: #D4AF37;
  }}
  .j-num {{
    display: inline-block;
    width: 17px;
    height: 17px;
    line-height: 17px;
    border-radius: 50%;
    background: #C5A059;
    color: {c_deep};
    font-size: 7.5pt;
    font-weight: 900;
    margin-bottom: 3px;
  }}
  .j-title {{ font-size: 7.5pt; font-weight: 800; line-height: 1.3; }}
  .j-sub {{ font-size: 6.6pt; opacity: 0.88; margin-top: 2px; line-height: 1.25; }}

  .names-triad {{
    display: grid;
    gap: 7px;
    font-family: 'Cairo', sans-serif;
    text-align: center;
  }}
  .name-pillar {{
    background: linear-gradient(180deg, #FAF5E8 0%, #EFE6CE 100%);
    border: 1.3px solid #C5A059;
    border-radius: 12px;
    padding: 8px 6px;
  }}
  .name-arabic {{
    font-family: 'Aref Ruqaa', 'Amiri', serif;
    font-size: 14.5pt;
    color: {p_col};
    margin-bottom: 2px;
  }}
  .name-meaning {{
    font-size: 7.2pt;
    line-height: 1.45;
    color: #2B343B;
    font-weight: 600;
  }}
  .triad-outcome {{
    margin-top: 7px;
    background: {p_col};
    color: #FFE4A3;
    border-radius: 9px;
    padding: 5px 10px;
    text-align: center;
    font-family: 'Cairo', sans-serif;
    font-size: 7.9pt;
    font-weight: 800;
  }}

  .kahf-table {{
    width: 100%;
    border-collapse: collapse;
    font-family: 'Cairo', sans-serif;
    font-size: 7.5pt;
  }}
  .kahf-table th {{
    background: {p_col};
    color: #FFE4A3;
    padding: 6px 7px;
    font-weight: 800;
    border: 1px solid {p_col};
  }}
  .kahf-table td {{
    padding: 6px 7px;
    border: 1px solid #DFCCA0;
    vertical-align: top;
    line-height: 1.45;
  }}
  .kahf-table tr:nth-child(even) td {{ background: #F8F3E6; }}
  .kahf-scene {{ font-weight: 900; color: {p_col}; white-space: nowrap; }}
  .kahf-apparent {{ color: #7F1D1D; font-weight: 600; }}
  .kahf-hidden {{ color: {p_col}; font-weight: 700; }}

  .rx-list {{
    display: grid;
    grid-template-columns: 1fr;
    gap: 5px;
    font-family: 'Cairo', sans-serif;
    font-size: 7.9pt;
  }}
  .rx-item {{
    background: #F7F2E4;
    border-right: 3.5px solid {p_col};
    border-radius: 8px;
    padding: 5px 9px;
    font-weight: 700;
    color: #182329;
  }}

  .colophon {{
    margin-top: 12px;
    background: linear-gradient(145deg, {p_dark}, {c_deep});
    color: #FFF9EA;
    border: 1.8px solid #D4AF37;
    border-radius: 16px;
    padding: 11px 14px;
    text-align: center;
    font-family: 'Cairo', sans-serif;
    page-break-inside: avoid;
  }}
  .colophon-praise {{
    font-family: 'Amiri', serif;
    font-size: 9.8pt;
    color: #FFF1C9;
    margin-top: 3px;
    line-height: 1.42;
  }}
</style>
</head>
<body>

  <!-- ================= PAGE 1: MULTI-COLOR ROYAL COVER ================= -->
  <div class="cover">
    <div class="cover-inner">
      <div class="cover-top-pill">۞ المكتبة العلمية المصوَّرة • {html.escape(theme['label'])} ۞</div>

      <div class="cover-center-plaque">
        {sheikh_avatar_html}
        <div class="cover-kicker">{html.escape(spec['series_name'])}</div>
        <div class="cover-main-title">{html.escape(spec['title'])}</div>
        <div class="cover-subtitle">{html.escape(spec['subtitle'])}</div>
        <div class="cover-features-row">
          <span class="cover-feat-chip">🗺️ خريطة ذهنية شاملة</span>
          <span class="cover-feat-chip">📊 رسومات وتشجيرات تفصيلية</span>
          <span class="cover-feat-chip">🎧 مربوط بالصوت بالثانية</span>
        </div>
      </div>

      <div class="cover-bottom-box">
        <div class="cover-sheikh-line">من مجالس وخطب فضيلة الشيخ</div>
        <div class="cover-sheikh-name">أمجد سمير — حفظه الله</div>
        <div class="cover-nemr-ribbon">✨ تفريغ وتشجير وإخراج فني: المهندس محمود النمر ✨</div>
        <div class="cover-nemr-praise">{NEMR_COVER_PRAISE}</div>
      </div>
    </div>
  </div>

  <!-- ================= PAGE 2: FOREWORD & DEDICATION ================= -->
  <div class="dedication-page">
    <div class="illuminated-frame">
      <div class="corner tr">{corner_svg}</div>
      <div class="corner tl">{corner_svg}</div>
      <div class="corner br">{corner_svg}</div>
      <div class="corner bl">{corner_svg}</div>

      <div class="bismillah">بسم الله الرحمن الرحيم</div>
      <div class="ded-heading">❦ كلمة الإهداء والتقديم ❦</div>
      {divider_svg}

      {ded_paras_html}

      <div class="signature-card">
        <div class="sig-top-row">
          <div>
            <div class="sig-title">جمع وتفريغ وتشجير وإخراج فني</div>
            <div class="sig-name">المهندس محمود النمر</div>
          </div>
          <div class="sig-seal">صدقة جارية • ١٤٤٨ هـ</div>
        </div>
        <div class="sig-praise">{NEMR_SIG_PRAISE}</div>
      </div>
    </div>
  </div>

  <!-- ================= PAGE 3: FULL-PAGE MIND MAP & TOC ================= -->
  <div class="mindmap-page">
    <div class="sec-heading">
      <span>🗺️ الخريطة الذهنية الشاملة للكتاب</span>
      <span style="font-size:8pt;color:#8E6920;">تشجير: م. محمود النمر</span>
    </div>

    <div class="mm-hub">
      <div class="mm-hub-title">{spec['mindmap']['hub_title']}</div>
      <div class="mm-hub-sub">{spec['mindmap']['hub_sub']}</div>
    </div>

    <div class="mm-grid">
      {"".join(mm_nodes_html)}
    </div>

    <div class="sec-heading" style="margin-top:6px;">
      <span>📑 فهرس المباحث والتوقيتات الصوتية التفاعلية</span>
      <span style="font-size:7.6pt;color:#6D7B75;">اضغط التوقيت للسماع</span>
    </div>
    <div class="toc-box">
      {"".join(toc_rows_html)}
    </div>
  </div>

  <!-- ================= CHAPTERS & EMBEDDED DIAGRAMS ================= -->
  {"".join(chapters_html)}

  <!-- ================= FINAL COLOPHON ================= -->
  <div class="colophon">
    <div style="font-size:9.5pt;font-weight:900;color:#FFE4A3;margin-bottom:3px;">
      ۞ تمَّ بحمد الله وتوفيقه ۞
    </div>
    <div style="font-size:8.6pt;color:#FFFFFF;font-weight:800;">
      تفريغ وتشجير وإخراج فني: <span style="color:#FFE4A3;">المهندس محمود النمر</span>
    </div>
    <div class="colophon-praise">{NEMR_COLOPHON_PRAISE}</div>
    <div style="font-size:7.2pt;color:rgba(255,255,255,0.72);margin-top:4px;">
      جميع الحقوق مفتوحة للنشر الدعوي المجاني • منبر الشيخ أمجد سمير
    </div>
  </div>

</body>
</html>
"""


def render_and_upload_royal_book(
    spec: dict,
    base_cover_path: str,
    banner_art_path: str,
    sheikh_jpg_path: str,
    out_dir: str,
    preview_dir: str = '',
    version_tag: str = 'v4',
) -> dict:
    """Renders a BookSpec to A5 PDF, runs strict PyMuPDF quality audit, and uploads cache-busted PDF to R2."""
    import quran_mushaf_verifier as qmv
    os.makedirs(out_dir, exist_ok=True)
    tid = spec['track_id']
    theme = ROYAL_THEMES[spec['theme']]
    suffix = f'_{version_tag}' if version_tag else ''
    pdf_filename = f'book_{tid}{suffix}.pdf'
    local_pdf = os.path.join(out_dir, pdf_filename)
    html_str = build_book_html(spec, base_cover_path, banner_art_path, sheikh_jpg_path)

    from playwright.sync_api import sync_playwright
    browser_exe = tb.find_browser_exe()
    with tempfile.NamedTemporaryFile('w', suffix='.html', encoding='utf-8', delete=False) as tf:
        tf.write(html_str)
        html_path = tf.name

    try:
        file_url = pathlib.Path(html_path).resolve().as_uri()
        with sync_playwright() as p:
            launch_kw = {'headless': True, 'args': ['--no-sandbox', '--disable-dev-shm-usage']}
            if browser_exe:
                launch_kw['executable_path'] = browser_exe
            browser = p.chromium.launch(**launch_kw)
            page = browser.new_page()
            page.goto(file_url, wait_until='networkidle', timeout=60000)
            page.pdf(
                path=local_pdf,
                width='148mm',
                height='210mm',
                print_background=True,
                display_header_footer=False,
            )
            browser.close()
    finally:
        try:
            os.remove(html_path)
        except Exception:
            pass

    # Stamp page numbers on pages 2..N (skip page 0 = Royal Cover)
    doc = fitz.open(local_pdf)
    total_p = len(doc)
    for idx in range(1, total_p):
        pg = doc[idx]
        rect = pg.rect
        pg.draw_line(
            fitz.Point(34, rect.height - 24),
            fitz.Point(rect.width - 34, rect.height - 24),
            color=(0.77, 0.63, 0.35),
            width=0.55,
        )
        pg.insert_textbox(
            fitz.Rect(34, rect.height - 22, rect.width - 34, rect.height - 6),
            f'- {idx + 1} / {total_p} -',
            fontsize=8.5,
            align=fitz.TEXT_ALIGN_CENTER,
            color=(0.36, 0.29, 0.14),
        )
    tmp_stamped = local_pdf + '.stamped.pdf'
    doc.save(tmp_stamped, garbage=4, deflate=True)
    doc.close()
    os.replace(tmp_stamped, local_pdf)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        doc = fitz.open(local_pdf)
        doc[0].get_pixmap(dpi=165).save(os.path.join(preview_dir, f'cover_{tid}_{spec["theme"]}.png'))
        if len(doc) > 1:
            doc[1].get_pixmap(dpi=160).save(os.path.join(preview_dir, f'foreword_{tid}_{spec["theme"]}.png'))
        if len(doc) > 2:
            doc[2].get_pixmap(dpi=160).save(os.path.join(preview_dir, f'mindmap_{tid}_{spec["theme"]}.png'))
        doc.close()

    # Hard PyMuPDF Quality Gate BEFORE uploading to Cloudflare R2!
    ok_pdf, pdf_issues = qmv.audit_rendered_pdf(local_pdf)
    if not ok_pdf:
        raise ValueError(f'PDF Quality Gate rejected {pdf_filename}: {pdf_issues}')

    sz = os.path.getsize(local_pdf)
    s3 = g.get_s3_client()
    with open(local_pdf, 'rb') as fp:
        raw_pdf_bytes = fp.read()
    # Upload cache-busted `_v2.pdf` AND also overwrite legacy `book_{tid}.pdf` so any direct link works cleanly!
    g.r2_put_bytes(
        s3,
        f'amgad_samir/books/{pdf_filename}',
        raw_pdf_bytes,
        content_type='application/pdf',
        cache_max_age=31536000,
    )
    if suffix:
        g.r2_put_bytes(
            s3,
            f'amgad_samir/books/book_{tid}.pdf',
            raw_pdf_bytes,
            content_type='application/pdf',
            cache_max_age=3600,
        )

    return {
        'id': f'book_tr_{tid}',
        'track_id': tid,
        'title': f'كتاب: {spec["title"]} — {spec["subtitle"]}',
        'author': 'الشيخ أمجد سمير • تفريغ وتشجير: م. محمود النمر',
        'description': spec['catalog_description'],
        'pdf_url': f'{PUBLIC_R2}/amgad_samir/books/{pdf_filename}',
        'transcript_url': f'{PUBLIC_R2}/amgad_samir/transcripts/{tid}.json',
        'pages': total_p,
        'size': tb.fmt_size(sz),
        'kind': 'transcribed_book',
        'theme_color': theme['primary'],
        'theme_dark': theme['primary_dark'],
        'theme_label': theme['label'],
    }
