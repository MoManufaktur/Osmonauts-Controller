#!/usr/bin/env python3
"""Osmonauts – builds the public project page (GitHub Pages): logo, newest release, download statistics.

usage: python3 tools/stats_page.py <data folder> <site folder> [owner/repo]

Design: Wasserveredelung corporate design (MoManufaktur) - colours tiefblau / wasserblau / aqua / nachtblau /
gletscherweiss, headings Cormorant Garamond 600, text Lato, radius 10/18 px, lines instead of shadows.
Active devices per day = increase of the download counter of ping-*.json between two daily snapshots:
every ESP32 controller with the update check enabled downloads this file once a day.
"""
import datetime, html, json, os, re, shutil, sys

data, site = sys.argv[1], sys.argv[2]
repo = sys.argv[3] if len(sys.argv) > 3 else 'MoManufaktur/Osmonauts-Controller'
here = os.path.dirname(os.path.abspath(__file__))
logo_dir = os.path.join(here, '..', 'docs', 'logo')
os.makedirs(os.path.join(site, 'logo'), exist_ok=True)
for f in os.listdir(logo_dir):
    if f.endswith(('.svg', '.png')):
        shutil.copy(os.path.join(logo_dir, f), os.path.join(site, 'logo', f))

# corporate design colours
TIEFBLAU, WASSERBLAU, AQUA, AQUA_HELL = '#0B6FA8', '#0095E3', '#00D8F1', '#2CCFEF'
INK, PAPER, LINE, MUTED = '#0B1C2A', '#F3F8FA', '#CFE0E8', '#4A6274'


def load(name, default):
    p = os.path.join(data, name)
    return json.load(open(p)) if os.path.exists(p) else default


def esc(s):
    return html.escape(str(s))


def de_date(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]).strftime('%d.%m.%Y')
    except ValueError:
        return iso


def size(n):
    return f'{n / 1048576:.2f} MB'.replace('.', ',') if n >= 1048576 else f'{max(1, round(n / 1024))} KB'


downloads, views, clones = load('downloads.json', {}), load('views.json', {}), load('clones.json', {})
summary, release = load('summary.json', {}), load('latest_release.json', None)
days = sorted(downloads)
is_ping = lambda name: name.startswith('ping-')

# active devices per day and variant
active, variants = [], set()
for prev, day in zip(days, days[1:]):
    per = {}
    for asset, count in downloads[day].items():
        name = asset.split('/', 1)[1]
        if is_ping(name):
            variant = name[5:].rsplit('.', 1)[0]
            variants.add(variant)
            per[variant] = per.get(variant, 0) + max(0, count - downloads[prev].get(asset, 0))
    active.append((day, per))
active_total = [(d, sum(p.values())) for d, p in active]
last_active = active_total[-1][1] if active_total else 0
week = [v for _, v in active_total[-7:]]
avg7 = str(round(sum(week) / len(week), 1)).replace('.', ',') if week else '0'

# firmware downloads: total over time and per release (latest snapshot)
fw_series = [(d, sum(c for a, c in downloads[d].items() if not is_ping(a.split('/', 1)[1]))) for d in days]
latest = downloads[days[-1]] if days else {}
fw = {}
for asset, count in latest.items():
    tag, name = asset.split('/', 1)
    if not is_ping(name):
        fw.setdefault(tag, {})[name] = count
fw_total = sum(c for t in fw.values() for c in t.values())
rel_total = sum(a['downloads'] for a in release['assets'] if not is_ping(a['name'])) if release else 0


def chart(series, title, color=TIEFBLAU, series2=None, label2=None):
    """small self-contained SVG line chart: series = [(date, value)]"""
    if len(series) < 2:
        return (f'<figure class="chart"><h3>{esc(title)}</h3><p class="empty">Noch zu wenige Tage – '
                f'die Kurve erscheint, sobald der tägliche Lauf ein paar Werte gesammelt hat.</p></figure>')
    W, H, L, B = 720, 220, 44, 28
    vals = [v for _, v in series] + ([v for _, v in series2] if series2 else [])
    raw = max(1, max(vals)) / 4                 # 4 grid steps of 1, 2, 2.5 or 5 x 10^n -> round axis labels
    mag = 10 ** (len(str(int(raw))) - 1)
    stepv = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    stepv = max(1, stepv)
    vmax = stepv * 4
    n = len(series)
    x = lambda i: L + (W - L - 12) * (i / max(1, n - 1))
    y = lambda v: H - B - (H - B - 12) * v / vmax
    path = lambda s: ' '.join(f'{"M" if i == 0 else "L"}{x(i):.1f},{y(v):.1f}' for i, (_, v) in enumerate(s))
    grid = ''.join(f'<line x1="{L}" x2="{W-12}" y1="{y(vmax*k/4):.1f}" y2="{y(vmax*k/4):.1f}" stroke="{LINE}"/>'
                   f'<text x="{L-6}" y="{y(vmax*k/4)+4:.1f}" text-anchor="end">{vmax*k/4:g}</text>' for k in range(5))
    step = max(1, n // 6)
    xl = ''.join(f'<text x="{x(i):.1f}" y="{H-8}" text-anchor="middle">{de_date(series[i][0])[:6]}</text>' for i in range(0, n, step))
    dots = ''.join(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="3" fill="{color}"><title>{de_date(d)}: {v}</title></circle>'
                   for i, (d, v) in enumerate(series))
    second = f'<path d="{path(series2)}" fill="none" stroke="{WASSERBLAU}" stroke-width="2" stroke-dasharray="5 4"/>' if series2 else ''
    legend = (f'<figcaption><span style="color:{color}">━ {esc(title)}</span>' +
              (f' <span style="color:{WASSERBLAU}">┅ {esc(label2)}</span>' if series2 else '') + '</figcaption>')
    return (f'<figure class="chart"><h3>{esc(title)}</h3><svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">'
            f'{grid}{xl}<path d="{path(series)}" fill="none" stroke="{color}" stroke-width="2.5"/>{second}{dots}</svg>{legend}</figure>')


FILE_INFO = {
    'osmonauts-esp32-relay4.bin': ('ESP32 4-Relais-Board', 'Update über die Weboberfläche'),
    'osmonauts-esp32-relay4-full.bin': ('ESP32 4-Relais-Board', 'Erstes Flashen an Adresse 0x0'),
    'osmonauts-uno.hex': ('Arduino Uno / Nano', 'Upload mit avrdude oder XLoader'),
    'osmonauts-mega.hex': ('Arduino Mega', 'Upload mit avrdude'),
}


def notes_html(md):
    """release notes, simplified: paragraphs, lists, tables become list lines"""
    out, in_list = [], False
    for line in md.replace('\r', '').split('\n'):
        line = line.strip()
        if not line or re.fullmatch(r'\|?[\s:|-]+\|?', line):
            continue
        line = esc(line)
        line = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
        line = re.sub(r'`(.+?)`', r'<code>\1</code>', line)
        item = None
        if line.startswith('|'):
            item = ' – '.join(c.strip() for c in line.strip('|').split('|'))
        elif line.startswith(('- ', '* ')):
            item = line[2:]
        if item is not None:
            out.append(('' if in_list else '<ul>') + f'<li>{item}</li>'); in_list = True
        else:
            out.append(('</ul>' if in_list else '') + '<p>' + line.lstrip('#').strip() + '</p>'); in_list = False
    return '\n'.join(out) + ('</ul>' if in_list else '')


if release:
    files = [a for a in release['assets'] if not is_ping(a['name'])]
    rows = ''.join(
        f'<tr><td><b>{esc(FILE_INFO.get(a["name"], ("", ""))[0] or a["name"])}</b>'
        f'<small>{esc(a["name"])} · {size(a["size"])}{" · " + esc(FILE_INFO[a["name"]][1]) if a["name"] in FILE_INFO else ""}</small></td>'
        f'<td class="num" data-asset="{esc(a["name"])}">{a["downloads"]}</td>'
        f'<td><a class="btn" href="{esc(a["url"])}">Herunterladen</a></td></tr>' for a in files)
    notes = notes_html(release.get('notes', ''))
    release_html = f'''<div class="release">
  <div class="rel-head"><div><span class="label">Neueste Version</span>
    <h2><a href="{esc(release["url"])}">{esc(release["tag"])}</a></h2>
    <p class="muted">{esc(release["name"]) if release["name"] != release["tag"] else ""} veröffentlicht am {de_date(release["published"])}</p></div>
    <div class="big"><b id="rel-total">{rel_total}</b><span>Downloads dieser Version</span></div></div>
  <table class="files"><tr><th>Firmware</th><th class="num">Downloads</th><th></th></tr>{rows}</table>
  {f'<details><summary>Versionshinweise</summary><div class="notes">{notes}</div></details>' if notes else ''}
  <p class="muted small">Alle Versionen und den Quellcode findest du unter <a href="https://github.com/{repo}/releases">Releases</a>.
  Die Arduino-Varianten lassen sich auch direkt in der Arduino IDE aus dem Quellcode bauen.</p>
</div>'''
else:
    release_html = f'''<div class="release"><span class="label">Neueste Version</span>
  <h2>Noch kein Release</h2>
  <p>Sobald eine Version getaggt ist (z. B. <code>v6.1</code>), baut GitHub die Firmware für Uno, Mega und ESP32
  und sie erscheint hier mit Download-Knöpfen. Bis dahin: <a href="https://github.com/{repo}">Quellcode und Anleitung auf GitHub</a>.</p></div>'''

views_s = [(d, views[d]['count']) for d in sorted(views)]
uniq_s = [(d, views[d]['uniques']) for d in sorted(views)]
clones_s = [(d, clones[d]['count']) for d in sorted(clones)]

cards = [
    ('Firmware-Downloads', fw_total, 'alle Versionen'),
    ('Aktive Geräte', last_active, 'gestern, per Update-Prüfung'),
    ('Ø 7 Tage', avg7, 'aktive Geräte pro Tag'),
    ('Nachbauten', summary.get('build_reports', 0), 'gemeldet über GitHub'),
    ('Stars', summary.get('stars', 0), 'auf GitHub'),
    ('Forks', summary.get('forks', 0), 'eigene Weiterentwicklungen'),
]
card_html = ''.join(f'<div class="card"><b>{esc(v)}</b><span>{esc(t)}</span><small>{esc(s)}</small></div>' for t, v, s in cards)
rel_rows = ''.join(f'<tr><td>{esc(tag)}</td><td>{esc(name)}</td><td class="num">{c}</td></tr>'
                   for tag in sorted(fw, reverse=True) for name, c in sorted(fw[tag].items()))
variant_rows = ''.join(f'<tr><td>{esc(v)}</td><td class="num">{active[-1][1].get(v, 0) if active else 0}</td></tr>' for v in sorted(variants))
traffic = ''
if views_s:
    traffic += chart(views_s, 'Seitenaufrufe auf GitHub pro Tag', TIEFBLAU, uniq_s, 'eindeutige Besucher')
if clones_s:
    traffic += chart(clones_s, 'Klone des Codes pro Tag')
logo = open(os.path.join(logo_dir, 'osmonauts_logo_flach_hell.svg'), encoding='utf-8').read()
logo = re.sub(r' width="\d+" height="\d+"', '', logo, count=1).replace('<svg ', '<svg class="logo" ', 1)
mark_dark = open(os.path.join(logo_dir, 'osmonauts_zeichen_flach_dunkel.svg'), encoding='utf-8').read()
mark_dark = re.sub(r' width="\d+" height="\d+"', '', mark_dark, count=1).replace('<svg ', '<svg class="mark" ', 1)
owner, name = repo.split('/')
page_url = f'https://{owner.lower()}.github.io/{name}/'      # absolute URL - link previews need it
updated = summary.get('updated', datetime.date.today().isoformat())

page = f'''<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Osmonauts – OpenOsmosis Controller</title>
<meta name="description" content="Freie Steuerung für DIY-Umkehrosmoseanlagen mit Arduino oder ESP32: Spülen, Filterwechsel-Erinnerung, Aquastop. Neueste Firmware und Downloadstatistik.">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Osmonauts">
<meta property="og:url" content="{page_url}">
<meta property="og:title" content="Osmonauts – OpenOsmosis Controller">
<meta property="og:description" content="Freie Steuerung für DIY-Umkehrosmoseanlagen mit Arduino oder ESP32: Spülen, Filterwechsel-Erinnerung, Aquastop. Neueste Firmware und Downloadstatistik.">
<meta property="og:image" content="{page_url}logo/osmonauts_social.png">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta property="og:image:alt" content="Osmonauts – OpenOsmosis Controller: Logo mit Helm, Wassertropfen und Welle">
<meta property="og:locale" content="de_DE">
<meta name="twitter:card" content="summary_large_image">
<link rel="apple-touch-icon" href="logo/osmonauts_zeichen_512.png">
<link rel="icon" href="logo/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/cormorant-garamond@5/600.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/lato@5/400.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/lato@5/700.css">
<style>
:root{{--tiefblau:{TIEFBLAU};--wasserblau:{WASSERBLAU};--aqua:{AQUA};--aqua-hell:{AQUA_HELL};--ink:{INK};--paper:{PAPER};--line:{LINE};--muted:{MUTED};
  --serif:"Cormorant Garamond",Georgia,serif;--sans:Lato,"Helvetica Neue",Arial,sans-serif}}
*{{box-sizing:border-box}}
body{{margin:0;font:17px/1.6 var(--sans);background:var(--paper);color:var(--ink)}}
a{{color:var(--tiefblau)}}
h1,h2,h3{{font-family:var(--serif);font-weight:600;line-height:1.15;margin:0}}
h2{{font-size:34px}} h3{{font-size:22px;margin-bottom:8px}}
.wrap{{max-width:980px;margin:0 auto;padding:0 24px}}
header{{background:#fff;border-bottom:1px solid var(--line)}}
.top{{display:flex;align-items:center;justify-content:space-between;gap:24px;padding:24px 0;flex-wrap:wrap}}
.logo{{width:min(500px,100%);height:auto;display:block}}
nav a{{margin-left:20px;font-weight:700;font-size:15px;text-decoration:none}} nav a:hover{{text-decoration:underline}}
.hero{{padding:8px 0 40px;max-width:720px}}
.lead{{font-size:20px;margin:0 0 8px}} .muted{{color:var(--muted)}} .small{{font-size:14px}}
section{{padding:56px 0 0}}
.label{{display:block;font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--tiefblau)}}
.release{{background:#fff;border:1px solid var(--line);border-radius:18px;padding:28px}}
.release h2 a{{color:var(--ink);text-decoration:none;font-size:46px}}
.rel-head{{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:16px}}
.big b{{display:block;font-family:var(--serif);font-size:46px;line-height:1;color:var(--tiefblau);text-align:right}}
.big span{{font-size:14px;color:var(--muted)}}
table{{width:100%;border-collapse:collapse;font-size:15px}}
th{{text-align:left;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:700}}
td,th{{padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:middle}}
td small{{display:block;color:var(--muted);font-size:13px}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.btn{{display:inline-block;background:var(--tiefblau);color:#fff;text-decoration:none;font-weight:700;font-size:14px;
  padding:9px 16px;border-radius:10px;white-space:nowrap}} .btn:hover{{background:var(--ink)}}
details{{margin:16px 0 0}} summary{{cursor:pointer;font-weight:700;color:var(--tiefblau)}}
.notes{{font-size:15px}} .notes p{{margin:10px 0 4px}} code{{background:var(--paper);padding:1px 5px;border-radius:4px;font-size:.9em}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:20px 0}}
.card{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;display:flex;flex-direction:column}}
.card b{{font-family:var(--serif);font-size:40px;line-height:1.05;color:var(--tiefblau)}}
.card span{{font-weight:700;font-size:15px}} .card small{{color:var(--muted);font-size:13px}}
.chart,.box{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 20px;margin:0 0 16px}}
svg text{{font:11px var(--sans);fill:var(--muted)}} .chart svg{{width:100%;height:auto}}
figcaption,.empty{{font-size:13px;color:var(--muted)}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}}
.links a{{display:inline-block;margin:4px 20px 4px 0;font-weight:700}}
.wave{{display:block;width:120px;height:14px;margin:0 0 16px}}
footer{{background:var(--ink);color:var(--paper);margin-top:64px;padding:32px 0}}
footer .wrap{{display:flex;gap:20px;align-items:center}} footer a{{color:var(--aqua-hell)}}
.mark{{width:64px;height:64px;flex:none}} footer p{{margin:0;font-size:14px;opacity:.9}}
@media (max-width:600px){{.cards{{grid-template-columns:1fr 1fr}} nav a{{margin:0 16px 0 0}} .release{{padding:18px}} h2{{font-size:28px}}
  .files th.num,.files td.num{{display:none}} .files td{{padding:10px 4px}} .btn{{padding:8px 11px;font-size:13px}}
  .big b{{text-align:left}}}}
</style></head><body>
<header><div class="wrap">
  <div class="top"><a href="./" aria-label="Osmonauts – Startseite">{logo}</a>
    <nav><a href="#release">Download</a><a href="#statistik">Statistik</a><a href="https://github.com/{repo}">Code</a></nav></div>
  <div class="hero">
    <p class="lead">Die freie Steuerung für Umkehrosmoseanlagen zum Selbstbauen: spült die Membran vor und nach dem Zapfen,
    hält stehendes Wasser frisch, erinnert an den Filterwechsel und sperrt bei Leckage alle Ventile.</p>
    <p class="muted">Für Arduino Uno, Nano und Mega sowie das ESP32-4-Relais-Board mit Weboberfläche und Updates.
    Entwickelt von Kai Mommsen und Elias Dörre · MoManufaktur Wasserveredelung.</p>
  </div>
</div></header>
<main class="wrap">
<section id="release">{release_html}</section>

<section id="statistik">
  <svg class="wave" viewBox="0 0 120 14" aria-hidden="true"><path d="M2 9 q7.25 -6 14.5 0 t14.5 0 t14.5 0 t14.5 0 t14.5 0 t14.5 0 t14.5 0 t14.5 0" fill="none" stroke="{WASSERBLAU}" stroke-width="2.5" stroke-linecap="round"/></svg>
  <h2>Downloads und Nutzung</h2>
  <p class="muted small">Stand {de_date(updated)} · wird jede Nacht aktualisiert</p>
  <div class="cards">{card_html}</div>
  {chart(fw_series, "Firmware-Downloads insgesamt")}
  {chart(active_total, "Aktive Geräte pro Tag")}
  {traffic}
  <div class="grid2">
    <div class="box"><h3>Downloads nach Version</h3>
      <table><tr><th>Version</th><th>Datei</th><th class="num">Downloads</th></tr>{rel_rows or '<tr><td colspan="3" class="muted">noch kein Release</td></tr>'}</table></div>
    <div class="box"><h3>Aktive Geräte nach Hardware</h3>
      <table><tr><th>Variante</th><th class="num">gestern</th></tr>{variant_rows or '<tr><td colspan="2" class="muted">noch keine Daten</td></tr>'}</table></div>
  </div>
  <p class="muted small">So wird gezählt: Jeder ESP32-Controller mit eingeschalteter Update-Prüfung lädt einmal am Tag eine kleine
  Datei aus dem neuesten Release. GitHub zählt diese Downloads, wir sehen nur die Summe. Es werden keine Geräte-, Standort-
  oder Nutzungsdaten übertragen. Arduino-Controller haben kein Netzwerk und tauchen nur als Firmware-Download auf.</p>
</section>

<section><div class="box links"><h3>Mehr zum Projekt</h3>
  <a href="https://github.com/{repo}/issues/new?template=build-report.yml">Eigenen Nachbau melden</a>
  <a href="blockschaltbild.png">Blockschaltbild</a>
  <a href="animation.html">Animation der Spülvorgänge</a>
  <a href="https://github.com/{repo}#readme">Anleitung</a>
  <a href="https://github.com/{repo}/blob/main/LICENSE">Lizenz CC BY-NC-SA 4.0</a></div></section>
</main>
<footer><div class="wrap">{mark_dark}
  <p><b>Osmonauts – OpenOsmosis Controller</b><br>Kai Mommsen &amp; Elias Dörre · MoManufaktur Wasserveredelung<br>
  Frei für private, nicht kommerzielle Nutzung (CC BY-NC-SA 4.0) · <a href="https://github.com/{repo}">GitHub</a></p></div></footer>
<script>
// live download counts of the newest release (GitHub API, no login; falls back to the nightly numbers)
fetch('https://api.github.com/repos/{repo}/releases/latest').then(r => r.ok ? r.json() : null).then(rel => {{
  if (!rel) return;
  let total = 0;
  for (const a of rel.assets || []) {{
    if (a.name.startsWith('ping-')) continue;
    total += a.download_count;
    const td = document.querySelector('[data-asset="' + a.name + '"]');
    if (td) td.textContent = a.download_count;
  }}
  const t = document.getElementById('rel-total');
  if (t) t.textContent = total;
}}).catch(() => {{}});
</script>
</body></html>'''
open(os.path.join(site, 'index.html'), 'w', encoding='utf-8').write(page)
print('project page written to', site)
