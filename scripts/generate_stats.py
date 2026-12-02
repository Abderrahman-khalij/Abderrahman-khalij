import datetime as dt, os, json, urllib.request, html, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'assets'
RED='#f85149'; BG='#0d1117'; GRAY='#8b949e'
def text(x,y,v,size=16,color='#e6edf3',anchor='start',weight='normal'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{html.escape(str(v))}</text>'
def panel(w,h,title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><g font-family="monospace"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="{BG}" stroke="#30363d"/>',*[f'<circle cx="{22+i*18}" cy="23" r="5" fill="{c}"/>' for i,c in enumerate(['#ff5f57','#febc2e','#28c840'])],text(77,28,title,14,GRAY),f'<path d="M18 45H{w-18}" stroke="#30363d"/>']
def save(name,s): (ROOT/name).write_text(''.join(s)+'</g></svg>')
def render(days=None,repos=None,stars=None,followers=None):
    known=days is not None; days=days or []; total=sum(n for _,n in days); run=longest=0
    for _,n in days: run=run+1 if n else 0; longest=max(run,longest)
    fmt=lambda n: f'{n:,}' if n is not None else '--'
    s=panel(900,405,'abderrahman@github: ~/performance'); s += [text(24,75,'$ git activity --last-12-months',17,RED),text(24,128,fmt(total if known else None),43,RED,weight='bold'),text(24,151,'TOTAL CONTRIBUTIONS',13,GRAY),text(876,128,str(longest)+'d' if known else '--',43,weight='bold',anchor='end'),text(876,151,'LONGEST STREAK',13,GRAY,'end')]
    # 52 consecutive buckets, including every day in the rolling window.
    vals=[0]*52
    for i,(_,n) in enumerate(days): vals[min(51,i*52//max(1,len(days)))]+=n
    top=max(4,math.ceil(max(vals)/4)*4); step=top/4
    s.append('<defs><linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop offset="0%" stop-color="#481c20"/><stop offset="100%" stop-color="#f85149"/></linearGradient></defs>')
    for j in range(5):
        y=310-j*32; s.extend([f'<path d="M49 {y}H875" stroke="#21262d" stroke-dasharray="4 5"/>',text(40,y+4,int(step*j),11,GRAY,'end')])
    if known:
        for i,n in enumerate(vals):
            h=n/top*128
            if h: s.append(f'<rect x="{52+i*15.8:.2f}" y="{310-h:.2f}" width="9" height="{h:.2f}" rx="4" fill="url(#bar)"/>')
        for i in [0,10,20,31,41,51]:
            d=days[min(len(days)-1,i*len(days)//52)][0]; s.append(text(56+i*15.8,330,d.strftime('%b'),11,GRAY,'middle'))
    else: s.append(text(450,245,'Awaiting first GitHub sync',16,GRAY,'middle'))
    s.append('<path d="M24 344H876" stroke="#30363d"/>')
    for i,(label,n) in enumerate(zip(['REPOSITORIES','STARS EARNED','FOLLOWERS'],[repos,stars,followers])):
        x=150+i*300;s += [text(x,373,fmt(n),23,RED,'middle','bold'),text(x,392,label,12,GRAY,'middle')]
    save('performance.svg',s)
    s=panel(900,235,'~/contributions');s.append(text(24,75,'$ git log --calendar',17,RED))
    if known:
        offset=(days[0][0].weekday()+1)%7; last=None
        for i,(d,n) in enumerate(days):
            k=i+offset; x=48+(k//7)*15.5;y=109+(k%7)*15
            if d.month!=last:
                s.append(text(x,101,d.strftime('%b'),10,GRAY));last=d.month
            color=['#161b22','#481c20','#8e2529','#da3633',RED][0 if not n else min(4,1+(n-1)//3)]
            s.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{color}"><title>{d}: {n} contributions</title></rect>')
    else:s.append(text(450,150,'Awaiting first GitHub sync',16,GRAY,'middle'))
    save('contributions.svg',s)
def api(query,variables):
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':variables}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'ak-profile'})
    with urllib.request.urlopen(req,timeout=60) as r: data=json.load(r)
    if data.get('errors'): raise RuntimeError(data['errors'])
    return data['data']['user']
if __name__=='__main__':
    today=dt.datetime.now(dt.timezone.utc).date(); start=today-dt.timedelta(days=364); login=os.environ.get('PROFILE_USER','Abderrahman-khalij')
    u=api('query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){followers{totalCount} contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}',{'login':login,'from':start.isoformat()+'T00:00:00Z','to':today.isoformat()+'T23:59:59Z'})
    counts={dt.date.fromisoformat(d['date']):d['contributionCount'] for w in u['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']};days=[(start+dt.timedelta(days=i),counts.get(start+dt.timedelta(days=i),0)) for i in range(365)]
    cursor=None;repos=stars=0
    while True:
        r=api('query($login:String!,$cursor:String){user(login:$login){repositories(first:100,after:$cursor,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{stargazerCount} pageInfo{hasNextPage endCursor}}}}',{'login':login,'cursor':cursor})['repositories'];repos+=len(r['nodes']);stars+=sum(n['stargazerCount'] for n in r['nodes'])
        if not r['pageInfo']['hasNextPage']:break
        cursor=r['pageInfo']['endCursor']
    render(days,repos,stars,u['followers']['totalCount'])
