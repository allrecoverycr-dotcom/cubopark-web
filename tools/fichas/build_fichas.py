#!/usr/bin/env python3
"""Genera las fichas técnicas en PDF de Cubo Park (ES y EN) y los portafolios con las cinco fincas.

Uso:  python3 tools/fichas/build_fichas.py
Salida: public/fichas/  (carpeta protegida: solo la lee contacto.php para adjuntarlas por correo)

Los datos salen de los mismos valores verificados del sitio (src/data/lots.ts). Si un precio
o un área cambia, actualícelo aquí también y vuelva a generar las fichas.
"""
import io, os
from PIL import Image
from pypdf import PdfWriter, PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
IMG = os.path.join(ROOT, 'public', 'img')
OUT = os.path.join(ROOT, 'public', 'fichas')
FONTS = os.path.join(os.path.dirname(__file__), 'fonts')
for name, f in [('P300', 'Poppins_300Light.ttf'), ('P400', 'Poppins_400Regular.ttf'), ('P500', 'Poppins_500Medium.ttf'), ('P600', 'Poppins_600SemiBold.ttf')]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, f)))

INK = HexColor('#171515'); CHAR = HexColor('#292929'); RED = HexColor('#A0151F'); SAND = HexColor('#D8C7C2')
PAPER = HexColor('#F7F3F0'); MIST = HexColor('#EFE8E3'); GRAY = HexColor('#6B6663'); LINE = HexColor('#DDD3CE')
W, H = A4
M = 40  # margen

WA = '+506 8517-7962'; MAIL = 'info@cuboparkcr.com'; WEB = 'cuboparkcr.com'

# ---------- datos verificados (idénticos a src/data/lots.ts) ----------
LOTS = {
    'ib4': dict(code='FFM-IB-4', kind='house', total=5452.30, rate=350, price=2200000, img='casa-ib4', zv=None),
    'ib5': dict(code='FFM-IB-5', kind='warehouse', land=4230.89, built=5500, price=5600000, img='bodega-aerea'),
    'ib6': dict(code='FFM-IB-6', kind='lot', lot=3631.08, green=1839.36, total=5470.44, rate=250, price=1367610, zv='2', img='terreno-aereo'),
    'ib7': dict(code='FFM-IB-7', kind='lot', lot=3769.60, green=2182.16, total=5951.76, rate=250, price=1487940, zv='3', img='terreno-aereo-2'),
    'ib8': dict(code='FFM-IB-8', kind='lot', lot=3208.66, green=945.47, total=4154.13, rate=250, price=1038532, zv='4', img='calle-interna-2'),
}
RENT = 5500 * 8; IVA = RENT * 0.13; FEE = 5500 * 1; RENT_TOTAL = RENT + IVA + FEE  # 44,000 + 5,720 + 5,500 = 55,220
assert round(RENT_TOTAL) == 55220
assert round(LOTS['ib4']['total'] * 350) == 1908305
for k in ('ib6', 'ib7', 'ib8'):
    v = LOTS[k]; assert abs(v['total'] * 250 - v['price']) <= 1, k

def money(n): return '$' + f'{round(n):,}'
def m2(n, d=2): return f'{n:,.{d}f} m²'

T = {
    'es': dict(sheet='FICHA TÉCNICA', sale='EN VENTA', both='VENTA O ALQUILER', place='Cubo Park Condominio · Calle Potrerillos, San Rafael de Alajuela, Costa Rica',
               kind={'house': 'Terreno con casa existente', 'warehouse': 'Bodega industrial de 5,500 m²', 'lot': 'Lote industrial'},
               data='Datos de la finca', loc='Ubicación en el condominio', plan='Plano catastrado', fit='Apta para', infra='Infraestructura del condominio',
               incl='La bodega incluye', contact='Información y visitas', page='Página', total='Precio total', usd='USD',
               useful='Área útil de la finca', green='Zona verde A.C.L.R.', tarea='Área total', ppm='Precio por m² (área total)',
               land='Área del terreno', building='Construcción existente', house='Casa', lppm='Precio por m² del terreno', lval='Valor del terreno', hval='Valor asignado a la casa',
               wland='Terreno según catastro', wbuilt='Construcción', mezz='Niveles de mezzanine', sale_global='Venta · precio global', sale_note='Terreno y bodega. No se cotiza por m².',
               lease='Alquiler mensual de referencia', rent_l='Renta · 5,500 m² × $8', iva_l='IVA 13%', fee_l='Mantenimiento · $1/m²', month='/mes',
               lot_note='Precio calculado a $250/m² sobre el área total (finca más su zona verde A.C.L.R. asignada).',
               house_note='Terreno a $350/m² más el valor asignado a la casa existente.',
               fit_txt='Industria, bodegas y ofibodegas', frontage='Frente', street='Calle pública', internal='Calle interna',
               infra_l=['Calle interna asfaltada con acceso vehicular', 'Planta de tratamiento y laguna de retención', 'Zonas verdes y protección del río Bermúdez', 'Conexión con Radial Lindora y Ruta 27'],
               incl_l=['Nave de estructura metálica de gran luz', 'Mezzanines en dos niveles con pasarelas', 'Oficinas en planta baja y segundo nivel', 'Cortinas enrollables de acceso vehicular', 'Ventilación natural por celosías', 'Lucernarios e iluminación industrial', 'Red y gabinetes contra incendio', 'Estacionamientos frontales'],
               desc={
                   'house': 'La finca FFM-IB-4 está a la entrada del condominio, con frente a la calle pública. Incluye una casa existente con jardines y árboles maduros. Como el resto de las fincas, es apta para industria, bodegas y ofibodegas, con la ventaja del frente a la calle pública.',
                   'warehouse': 'La bodega ocupa la finca filial FFM-IB-5, en el centro del condominio. Su nave principal ofrece un piso amplio y libre, rodeado por mezzanines metálicos en dos niveles con pasarelas y barandas de vidrio que conectan las oficinas. Incluye oficinas con cerramiento de vidrio, recepción, áreas de servicio, cortinas de acceso vehicular, ventilación natural y lucernarios.',
                   'lot': 'La finca {code} tiene {lot} de área útil con frente a la calle interna del condominio, más {green} de zona verde A.C.L.R. asignada (zona verde {zv}). Es apta para industria, bodegas y ofibodegas, con acceso directo a la infraestructura común.'},
               plan_cap='Plano catastrado de la finca {code} (Registro Público).', loc_cap='Master plan sobre fotografía aérea. Ubicación ilustrativa; los linderos oficiales son los del plano catastrado.',
               legal='Áreas según planos catastrados y cuadros de áreas del condominio. El área útil indicada no equivale al área edificable, que depende del reglamento del condominio y de la normativa municipal. Precios en USD, sujetos a cambio sin previo aviso. Este documento es informativo y no constituye una oferta vinculante.',
               web_l='Ficha en línea', url={'ib4': '/lotes/ffm-ib-4/', 'ib5': '/bodega/', 'ib6': '/lotes/ffm-ib-6/', 'ib7': '/lotes/ffm-ib-7/', 'ib8': '/lotes/ffm-ib-8/'}),
    'en': dict(sheet='TECHNICAL SHEET', sale='FOR SALE', both='SALE OR LEASE', place='Cubo Park Condominio · Calle Potrerillos, San Rafael, Alajuela, Costa Rica',
               kind={'house': 'Land with existing house', 'warehouse': '5,500 m² industrial warehouse', 'lot': 'Industrial lot'},
               data='Lot details', loc='Location in the condominium', plan='Cadastral survey', fit='Suitable for', infra='Condominium infrastructure',
               incl='The warehouse includes', contact='Information and visits', page='Page', total='Total price', usd='USD',
               useful='Usable lot area', green='A.C.L.R. green zone', tarea='Total area', ppm='Price per m² (total area)',
               land='Land area', building='Existing building', house='House', lppm='Land price per m²', lval='Land value', hval='Value assigned to the house',
               wland='Land per cadastral survey', wbuilt='Building', mezz='Mezzanine levels', sale_global='Sale · package price', sale_note='Land and warehouse. Not priced per m².',
               lease='Monthly lease (reference)', rent_l='Rent · 5,500 m² × $8', iva_l='VAT 13%', fee_l='Maintenance · $1/m²', month='/month',
               lot_note='Priced at $250/m² on the total area (lot plus its assigned A.C.L.R. green zone).',
               house_note='Land at $350/m² plus the value assigned to the existing house.',
               fit_txt='Industry, warehouses, office-warehouses', frontage='Frontage', street='Public street', internal='Internal road',
               infra_l=['Paved internal road with vehicle access', 'Treatment plant and retention pond', 'Green areas and Bermúdez River buffer', 'Links to Radial Lindora and Route 27'],
               incl_l=['Long-span steel-frame hall', 'Two mezzanine levels with walkways', 'Ground- and second-floor offices', 'Roll-up vehicle doors', 'Natural ventilation through louvers', 'Skylights and industrial lighting', 'Fire main and hose cabinets', 'Front parking'],
               desc={
                   'house': 'Lot FFM-IB-4 sits at the condominium entrance, fronting the public street. It includes an existing house with mature gardens and trees. Like the other lots, it is suitable for industry, warehouses and office-warehouses, with the added benefit of public street frontage.',
                   'warehouse': 'The warehouse sits on lot FFM-IB-5, at the center of the condominium. The main hall offers a wide, open floor surrounded by two levels of steel mezzanines with glass-railed walkways linking the offices. It includes glass-enclosed offices, a reception, service areas, roll-up vehicle doors, natural ventilation and skylights.',
                   'lot': 'Lot {code} has {lot} of usable area facing the condominium’s internal road, plus {green} of assigned A.C.L.R. green zone (green zone {zv}). It is suitable for industry, warehouses and office-warehouses, with direct access to the shared infrastructure.'},
               plan_cap='Cadastral survey of lot {code} (Public Registry).', loc_cap='Master plan over an aerial photo. Positions are illustrative; the official boundaries are those of the cadastral survey.',
               legal='Areas per the cadastral surveys and the condominium area tables. Usable area is not the same as buildable area, which depends on the condominium bylaws and municipal regulations. Prices in USD, subject to change without notice. This document is for information only and is not a binding offer.',
               web_l='Online details', url={'ib4': '/en/lots/ffm-ib-4/', 'ib5': '/en/warehouse/', 'ib6': '/en/lots/ffm-ib-6/', 'ib7': '/en/lots/ffm-ib-7/', 'ib8': '/en/lots/ffm-ib-8/'}),
}

_cache = {}
def jpg(name, maxw, q=80, crop=None):
    key = (name, maxw, crop)
    if key in _cache: return _cache[key]
    im = Image.open(os.path.join(IMG, name)).convert('RGB')
    if crop:  # crop = relación ancho/alto deseada, centrada
        w, h = im.size; r = w / h
        if r > crop: nw = int(h * crop); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else: nh = int(w / crop); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q, optimize=True, progressive=True); b.seek(0)
    _cache[key] = (ImageReader(b), im.size); return _cache[key]

def png(name):
    return ImageReader(os.path.join(IMG, name)), Image.open(os.path.join(IMG, name)).size

def spaced(c, x, y, s, font='P500', size=7, color=GRAY, sp=1.6, anchor='l'):
    c.saveState(); c.setFont(font, size); c.setFillColor(color)
    t = c.beginText(); t.setCharSpace(sp)
    w = pdfmetrics.stringWidth(s, font, size) + sp * (len(s) - 1)
    if anchor == 'r': x -= w
    t.setTextOrigin(x, y); t.textOut(s); c.drawText(t); c.restoreState(); return w

def para(c, txt, x, ytop, width, size=9.5, leading=15, color=CHAR, font='P300'):
    st = ParagraphStyle('p', fontName=font, fontSize=size, leading=leading, textColor=color)
    p = Paragraph(txt, st); _, h = p.wrap(width, 1000); p.drawOn(c, x, ytop - h); return h

def header(c, L, v, n):
    c.setFillColor(INK); c.rect(0, H - 64, W, 64, stroke=0, fill=1)
    ic, (iw, ih) = png('icon-white.png'); wd, (ww, wh) = png('word-white.png')
    c.drawImage(ic, M, H - 44, width=26, height=26 * ih / iw, mask='auto')
    c.drawImage(wd, M + 34, H - 38, width=120, height=120 * wh / ww, mask='auto')
    spaced(c, W - M, H - 30, L['sheet'], 'P500', 7.5, SAND, 2.2, 'r')
    spaced(c, W - M, H - 43, v['code'], 'P400', 7.5, white, 1.6, 'r')

def footer(c, L, n):
    c.setStrokeColor(LINE); c.setLineWidth(.6); c.line(M, 46, W - M, 46)
    spaced(c, M, 32, WEB.upper(), 'P500', 6.5, GRAY, 1.6)
    spaced(c, W - M, 32, f"{L['page']} {n}/2".upper(), 'P500', 6.5, GRAY, 1.6, 'r')

def rows_for(L, v):
    if v['kind'] == 'house':
        return [(L['land'], m2(v['total'])), (L['building'], L['house']), (L['lppm'], money(v['rate'])),
                (L['lval'], money(v['total'] * v['rate'])), (L['hval'], money(v['price'] - v['total'] * v['rate'])),
                (L['fit'], L['fit_txt']), (L['frontage'], L['street'])]
    if v['kind'] == 'warehouse':
        return [(L['wbuilt'], m2(v['built'], 0)), (L['wland'], m2(v['land'])), (L['mezz'], '2'), (L['frontage'], L['internal'])]
    return [(L['useful'], m2(v['lot'])), (L['green'] + ' ' + v['zv'], m2(v['green'])), (L['tarea'], m2(v['total'])),
            (L['ppm'], money(v['rate'])), (L['fit'], L['fit_txt']), (L['frontage'], L['internal'])]

def page1(c, L, k, v):
    c.setFillColor(PAPER); c.rect(0, 0, W, H, stroke=0, fill=1)
    header(c, L, v, 1)
    # foto principal
    ph_h = 255; ph, _ = jpg(v['img'] + '.webp', 1600, 78, crop=W / ph_h)
    c.drawImage(ph, 0, H - 64 - ph_h, width=W, height=ph_h)
    y = H - 64 - ph_h - 36
    spaced(c, M, y, f"{v['code']}  ·  {L['both'] if v['kind'] == 'warehouse' else L['sale']}", 'P600', 7.5, RED, 2.0)
    c.setFont('P300', 27); c.setFillColor(CHAR); c.drawString(M - 1, y - 34, L['kind'][v['kind']])
    c.setFont('P400', 8.5); c.setFillColor(GRAY); c.drawString(M, y - 52, L['place'])
    y -= 80
    # columna izquierda: datos
    colw = 300
    spaced(c, M, y, L['data'].upper(), 'P500', 7, GRAY, 1.8)
    yy = y - 12
    for lab, val in rows_for(L, v):
        c.setStrokeColor(LINE); c.setLineWidth(.6); c.line(M, yy, M + colw, yy)
        c.setFont('P400', 8.5); c.setFillColor(GRAY); c.drawString(M, yy - 17, lab)
        c.setFont('P500', 9.5); c.setFillColor(CHAR); c.drawRightString(M + colw, yy - 17, val)
        yy -= 27
    c.line(M, yy, M + colw, yy)
    # columna derecha: precio
    bx = M + colw + 24; bw = W - M - bx; by_top = y + 6
    if v['kind'] == 'warehouse':
        bh = 236
        c.setFillColor(INK); c.rect(bx, by_top - bh, bw, bh, stroke=0, fill=1)
        ty = by_top - 24
        spaced(c, bx + 18, ty, L['sale_global'].upper(), 'P500', 6.5, SAND, 1.6)
        c.setFont('P300', 25); c.setFillColor(white); c.drawString(bx + 17, ty - 30, money(v['price']))
        c.setFont('P400', 7.5); c.setFillColor(HexColor('#B9B2AE')); c.drawString(bx + 18, ty - 45, L['sale_note'])
        ty -= 70; c.setStrokeColor(HexColor('#3A3636')); c.line(bx + 18, ty + 8, bx + bw - 18, ty + 8)
        spaced(c, bx + 18, ty - 6, L['lease'].upper(), 'P500', 6.5, SAND, 1.6)
        c.setFont('P300', 21); c.setFillColor(white); c.drawString(bx + 17, ty - 32, money(RENT_TOTAL) + L['month'])
        ty -= 52
        for lab, val in [(L['rent_l'], money(RENT)), (L['iva_l'], money(IVA)), (L['fee_l'], money(FEE))]:
            c.setFont('P400', 7.5); c.setFillColor(HexColor('#B9B2AE')); c.drawString(bx + 18, ty, lab)
            c.setFillColor(white); c.drawRightString(bx + bw - 18, ty, val); ty -= 15
    else:
        bh = 150 if v['kind'] == 'lot' else 178
        c.setFillColor(INK); c.rect(bx, by_top - bh, bw, bh, stroke=0, fill=1)
        ty = by_top - 24
        spaced(c, bx + 18, ty, L['total'].upper(), 'P500', 6.5, SAND, 1.6)
        c.setFont('P300', 27); c.setFillColor(white); c.drawString(bx + 17, ty - 33, money(v['price']))
        c.setFont('P500', 7); c.setFillColor(SAND); c.drawString(bx + 18, ty - 47, L['usd'])
        if v['kind'] == 'house':
            lv = v['total'] * v['rate']; ty2 = ty - 72
            for lab, val in [(L['lval'], money(lv)), (L['hval'], money(v['price'] - lv))]:
                c.setFont('P400', 7.5); c.setFillColor(HexColor('#B9B2AE')); c.drawString(bx + 18, ty2, lab)
                c.setFillColor(white); c.drawRightString(bx + bw - 18, ty2, val); ty2 -= 15
            para(c, L['house_note'], bx + 18, ty2 - 4, bw - 36, 7.5, 11, HexColor('#B9B2AE'), 'P400')
        else:
            para(c, L['lot_note'], bx + 18, ty - 62, bw - 36, 7.5, 11, HexColor('#B9B2AE'), 'P400')
    # descripción
    d = L['desc'][v['kind']].format(code=v['code'], lot=m2(v.get('lot', 0)), green=m2(v.get('green', 0)), zv=v.get('zv'))
    yd = min(yy, by_top - bh) - 26
    para(c, d, M, yd, W - 2 * M, 9.5, 15.5, CHAR, 'P300')
    footer(c, L, 1)

def page2(c, L, k, v):
    c.setFillColor(PAPER); c.rect(0, 0, W, H, stroke=0, fill=1)
    header(c, L, v, 2)
    y = H - 64 - 34
    spaced(c, M, y, L['loc'].upper(), 'P500', 7, GRAY, 1.8)
    mp, (mw, mh) = jpg('masterplan-lotes.webp', 1600, 80, crop=3.3)
    iw = W - 2 * M; ih = iw * mh / mw
    c.drawImage(mp, M, y - 12 - ih, width=iw, height=ih)
    para(c, L['loc_cap'], M, y - 18 - ih, iw, 7, 10, GRAY, 'P400')
    y = y - 12 - ih - 40
    # plano catastrado
    pl, (pw, phh) = jpg(f'plano-ffm-{k.replace("ib", "ib-")}.webp', 1100, 80)
    ph = 300; pwid = ph * pw / phh
    spaced(c, M, y, L['plan'].upper(), 'P500', 7, GRAY, 1.8)
    c.setFillColor(white); c.rect(M, y - 12 - ph, pwid, ph, stroke=0, fill=1)
    c.drawImage(pl, M, y - 12 - ph, width=pwid, height=ph)
    para(c, L['plan_cap'].format(code=v['code']), M, y - 18 - ph, pwid, 7, 10, GRAY, 'P400')
    # columna derecha: listas + contacto
    rx = M + pwid + 26; rw = W - M - rx; ry = y
    def lst(title, items, ry):
        spaced(c, rx, ry, title.upper(), 'P500', 7, GRAY, 1.8); ry -= 18
        for it in items:
            c.setFillColor(RED); c.rect(rx, ry + 2.5, 4, 4, stroke=0, fill=1)
            h = para(c, it, rx + 12, ry + 9, rw - 12, 8.5, 12, CHAR, 'P400'); ry -= h + 5
        return ry - 14
    if v['kind'] == 'warehouse': ry = lst(L['incl'], L['incl_l'], ry)
    else: ry = lst(L['fit'], [L['fit_txt']], ry)
    ry = lst(L['infra'], L['infra_l'], ry)
    # contacto
    bh = 112; c.setFillColor(RED); c.rect(rx, ry - bh + 8, rw, bh, stroke=0, fill=1)
    ty = ry - 12
    spaced(c, rx + 16, ty, L['contact'].upper(), 'P500', 6.5, white, 1.6)
    for lab, val in [('WhatsApp', WA), ('Email', MAIL), (L['web_l'], WEB + L['url'][k])]:
        ty -= 26
        c.setFont('P400', 6.5); c.setFillColor(HexColor('#F1D9DB')); c.drawString(rx + 16, ty + 9, lab.upper())
        c.setFont('P500', 8.5 if len(val) < 30 else 7.5); c.setFillColor(white); c.drawString(rx + 16, ty - 2, val)
        if lab == 'WhatsApp': c.linkURL('https://wa.me/50685177962', (rx, ty - 6, rx + rw, ty + 18))
        elif lab == 'Email': c.linkURL('mailto:' + MAIL, (rx, ty - 6, rx + rw, ty + 18))
        else: c.linkURL('https://' + WEB + L['url'][k], (rx, ty - 6, rx + rw, ty + 18))
    # nota legal
    para(c, L['legal'], M, 96, W - 2 * M, 6.8, 10, GRAY, 'P400')
    footer(c, L, 2)

def build_one(k, lang):
    L = T[lang]; v = LOTS[k]
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    c.setTitle(f"{v['code']} · {L['kind'][v['kind']]} · Cubo Park"); c.setAuthor('Cubo Park Condominio'); c.setSubject(L['sheet'].title())
    page1(c, L, k, v); c.showPage(); page2(c, L, k, v); c.showPage(); c.save()
    return b.getvalue()

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for lang in ('es', 'en'):
        pw = PdfWriter()
        for k in ('ib4', 'ib5', 'ib6', 'ib7', 'ib8'):
            data = build_one(k, lang)
            name = f"ficha-{LOTS[k]['code'].lower()}-{lang}.pdf"
            open(os.path.join(OUT, name), 'wb').write(data)
            for p in PdfReader(io.BytesIO(data)).pages: pw.add_page(p)
            print(name, len(data) // 1024, 'KB')
        pw.add_metadata({'/Title': 'Cubo Park · ' + ('Fichas técnicas' if lang == 'es' else 'Technical sheets'), '/Author': 'Cubo Park Condominio'})
        pw.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
        with open(os.path.join(OUT, f'cubo-park-fichas-{lang}.pdf'), 'wb') as f: pw.write(f)
        print(f'cubo-park-fichas-{lang}.pdf', os.path.getsize(os.path.join(OUT, f'cubo-park-fichas-{lang}.pdf')) // 1024, 'KB')
