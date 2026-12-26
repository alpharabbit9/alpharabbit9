"""Redraws assets/dashboard.svg and assets/rabbit-run.svg from live GitHub data.

Standard library only. Run by .github/workflows/stats.yml every day.
  GH_TOKEN=<token> python scripts/update_stats.py
"""
import datetime as dt, json, os, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT/'assets'
LOGIN, FIRST_YEAR = os.environ.get('GH_LOGIN', 'alpharabbit9'), 2024
IGNORE_LANGS = {'RouterOS Script'}      # GitHub mislabels files in Evora as this
BLACK, CREAM, MUTED, GRAY, LINE = '#0B0B0B', '#F8F1E7', '#D8CEC1', '#A49C93', '#302D2B'
WINE, WINE_D, RED, ROSE = '#5B0F18', '#3A0A10', '#B62E43', '#D0576A'

def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;')
def T(x, y, t, f='I', s=20, c=CREAM, a='start', extra=''):
    return f'<text x="{x}" y="{y}" class="{f}" font-size="{s}" fill="{c}" text-anchor="{a}" {extra}>{esc(t)}</text>'
def save(name, w, h, body, css='', label=''):
    fonts = json.loads((ROOT/'scripts/fonts.json').read_text())
    fonts = ''.join(v for k, v in fonts.items() if f'class="{k}"' in body)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
           f'<style>{fonts}.B{{letter-spacing:.01em}}{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
           f'<defs><clipPath id="fr"><rect width="{w}" height="{h}" rx="20"/></clipPath></defs>'
           f'<g clip-path="url(#fr)">{body}</g></svg>')
    (OUT/f'{name}.svg').write_text(svg, encoding='utf8')

def gql(query, **variables):
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': query, 'variables': variables}).encode(),
        {'Authorization': 'bearer '+os.environ['GH_TOKEN'], 'User-Agent': 'profile-readme', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r: data = json.load(r)
    if data.get('errors'): raise SystemExit(f"GitHub API error: {data['errors']}")
    return data['data']['user']

def fetch():
    now = dt.datetime.now(dt.timezone.utc); D = {}
    for y in range(FIRST_YEAR, now.year+1):
        end = min(now, dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        u = gql('query($l:String!,$a:DateTime!,$b:DateTime!){user(login:$l){contributionsCollection(from:$a,to:$b){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}',
                l=LOGIN, a=f'{y}-01-01T00:00:00Z', b=end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        for w in u['contributionsCollection']['contributionCalendar']['weeks']:
            for d in w['contributionDays']: D[d['date']] = d['contributionCount']
    size, cur, repos = {}, None, 0
    while True:
        r = gql('query($l:String!,$c:String){user(login:$l){repositories(first:100,after:$c,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount pageInfo{hasNextPage endCursor} nodes{isFork languages(first:12,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}', l=LOGIN, c=cur)['repositories']
        repos = r['totalCount']
        for n in r['nodes']:
            if not n['isFork']:
                for e in n['languages']['edges']: size[e['node']['name']] = size.get(e['node']['name'], 0)+e['size']
        if not r['pageInfo']['hasNextPage']: break
        cur = r['pageInfo']['endCursor']
    return D, now.date().isoformat(), sorted(size.items(), key=lambda x: -x[1]), repos

# ───────────────────────── GitHub dashboard
def dashboard(D, TODAY, langs, repos):
    days = [d for d in sorted(D) if d <= TODAY]
    tot = sum(D[d] for d in days); best = c = 0
    for d in days: c = c+1 if D[d] else 0; best = max(best, c)
    last = days[-371:]; year = sum(D[d] for d in last)
    W, H = 1200, 540
    b = f'<rect width="{W}" height="{H}" fill="#0D0C0C"/>{T(40,136,str(tot),"B",104,CREAM)}{T(42,172,"contributions since 2024","I",20,MUTED)}'
    for i, (v, l) in enumerate([(year,'in the last year'),(best,'day best streak'),(repos,'public repos')]):
        b += T(400, 80+i*46, str(v), 'B', 34)+T(474, 78+i*46, l, 'I', 19.5, MUTED)
    top = [l for l in langs if l[0] not in IGNORE_LANGS][:]
    L = top[:5]+([('Other', sum(v for _, v in top[5:]))] if top[5:] else [])
    L = [(t, v, c) for (t, v), c in zip(L, [RED, CREAM, '#E9B9A0', '#8d2334', GRAY, '#4a4340'])]
    s = sum(x[1] for x in L); x = 720; b += T(720, 60, 'Most used languages', 'S', 20)
    for i, (t, v, c) in enumerate(L):
        w = 440*v/s; b += f'<rect x="{x:.1f}" y="78" width="{w-3:.1f}" height="16" rx="3" fill="{c}"/>'; x += w
        cx, cy = 720+(i%2)*228, 126+(i//2)*31
        b += f'<rect x="{cx}" y="{cy-14}" width="15" height="15" rx="4" fill="{c}"/>{T(cx+25,cy,t,"I",18.5,MUTED)}{T(cx+208,cy,f"{v/s*100:.0f}%","S",18.5,CREAM,"end")}'
    b += f'<rect x="40" y="212" width="1120" height="1.500" fill="{LINE}"/>{T(40,254,"Weekly activity","S",20)}'
    wk = [sum(D[d] for d in last[i:i+7]) for i in range(0, 371, 7)]; mx = max(max(wk), 1)
    X = lambda i: 40+i*1120/(len(wk)-1); Y = lambda v: 486-v/mx*186
    pts = [(X(i), Y(v)) for i, v in enumerate(wk)]
    path = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'+''.join(f'C{(p[0]+q[0])/2:.1f} {p[1]:.1f} {(p[0]+q[0])/2:.1f} {q[1]:.1f} {q[0]:.1f} {q[1]:.1f}' for p, q in zip(pts, pts[1:]))
    b += f'<defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity=".65"/><stop offset="1" stop-color="{WINE_D}" stop-opacity=".1"/></linearGradient></defs><path d="{path}L1160 486L40 486z" fill="url(#ar)"/><path d="{path}" fill="none" stroke="{ROSE}" stroke-width="3.500" stroke-linejoin="round"/><path class="ru" d="{path}" pathLength="1000" fill="none" stroke="{CREAM}" stroke-width="4" stroke-linecap="round"/>'
    pk = wk.index(mx); b += f'<circle cx="{X(pk):.1f}" cy="{Y(mx):.1f}" r="7" fill="{CREAM}"/>{T(round(X(pk))-16 if pk>40 else round(X(pk))+16, round(Y(mx))+7, f"{mx} in one week", "S", 18.5, CREAM, "end" if pk>40 else "start")}'
    seen = ''
    for i in range(len(wk)):
        m = dt.date.fromisoformat(last[i*7]).strftime('%b')
        if m != seen and i < 51 and i > 0: b += T(round(X(i)), 518, m, 'I', 17, GRAY, 'middle')
        seen = m
    b += f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="19" fill="none" stroke="{LINE}" stroke-width="2"/>'
    save('dashboard', W, H, b, '.ru{stroke-dasharray:60 940;animation:ru 7s linear infinite}@keyframes ru{from{stroke-dashoffset:60}to{stroke-dashoffset:-940}}', f'{tot} contributions since 2024, {year} in the last year, best streak {best} days, {repos} public repositories.')

# ───────────────────────── rabbit run
HEAD = ['........WW.WW.......','........WPWWPW......','.........WPWWPW.....','..........WWWWWW....','..........WWWWWWW...','..........WWWWKWW...','...WWWWWWWWWWWWWWP..','..WWWWWWWWRRRWWWW...','WWWWWWWWWWWRRRWW....','WWWWWWWWWWWWWRR.....','.WWWWWWWWWWWWWW.....']
RUN = [HEAD+['..SWWWWWWSWWWWS.....','.SWWS......SSWWW....','WWS...........WW....'], HEAD+['..SWWWWWWWWWWWS.....','....SWWWWSWWS.......','.....WWWW.WW........']]
def sprite(rows, px):
    col = {'W': CREAM, 'S': '#CDBFAE', 'P': ROSE, 'K': BLACK, 'R': RED}
    return '<g shape-rendering="crispEdges">'+''.join(f'<rect x="{m.start()*px}" y="{y*px}" width="{len(m[0])*px}" height="{px}" fill="{col[m[1]]}"/>' for y, r in enumerate(rows) for m in re.finditer(r'([A-Z])\1*', r))+'</g>'
def rabbit(D, TODAY):
    W, H, X0, Y0, S, C = 1200, 262, 44, 62, 21, 17
    DUR = 16; start = dt.date.fromisoformat(TODAY); col0 = start-dt.timedelta(days=(start.weekday()+1)%7+52*7)
    lv = lambda v: 0 if v == 0 else 1 if v < 3 else 2 if v < 6 else 3 if v < 10 else 4
    pal = ['#1c1a1a', '#5B0F18', '#8d2334', '#B62E43', '#E58A98']
    run = lambda x: (x+130)/(W+260)                     # moment the rabbit passes x
    b = f'<rect width="{W}" height="{H}" fill="#0D0C0C"/>'; seen = ''
    for w in range(53):
        x = X0+w*S; g = ''
        m = (col0+dt.timedelta(days=w*7)).strftime('%b')
        if m != seen and 0 < w < 51: b += T(x, 42, m, 'I', 16.5, GRAY)
        seen = m
        for r in range(7):
            d = (col0+dt.timedelta(days=w*7+r)).isoformat()
            if d <= TODAY: g += f'<rect x="{x}" y="{Y0+r*S}" width="{C}" height="{C}" rx="4" fill="{pal[lv(D.get(d,0))]}"/>'
        b += f'<g>{g}</g><g class="fl" style="animation-delay:{run(x)*DUR-DUR-9:.2f}s"><rect x="{x}" y="{Y0+5*S}" width="{C}" height="{C}" rx="4" fill="{CREAM}"/></g>'
    b += T(44, 238, 'The rabbit runs through every day I shipped something.', 'I', 18, MUTED)
    b += f'<g class="go"><g class="hp">{"".join(f"""<g class="f{i}">{sprite(r,6)}</g>""" for i, r in enumerate(RUN))}</g></g>'
    b += f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="19" fill="none" stroke="{LINE}" stroke-width="2"/>'
    save('rabbit-run', W, H, b, f'''.go{{animation:go {DUR}s linear infinite;animation-delay:-9s;transform:translate(620px,92px)}}@keyframes go{{from{{transform:translate(-130px,92px)}}to{{transform:translate({W+130}px,92px)}}}}.fl{{opacity:0;animation:fl {DUR}s linear infinite;margin:0}}@keyframes fl{{0%{{opacity:.9}}9%,100%{{opacity:0}}}}.hp{{animation:hp .3s cubic-bezier(.3,0,.5,1) infinite alternate}}@keyframes hp{{to{{transform:translateY(-26px)}}}}.f0{{animation:ff .6s steps(1) infinite}}.f1{{opacity:0;animation:ff .6s steps(1) -.3s infinite}}@keyframes ff{{0%{{opacity:1}}50%,100%{{opacity:0}}}}'''.replace('.fl{opacity:0;', '.fl{opacity:0;'), 'Contribution heatmap for the last year with a pixel-art rabbit running across it.')

def main():
    D, today, langs, repos = fetch()
    if not D or not langs: raise SystemExit('No data returned; keeping the current images.')
    dashboard(D, today, langs, repos); rabbit(D, today)
    print(f'{today}: {sum(D.values())} contributions, {repos} repos')

if __name__ == '__main__': main()
