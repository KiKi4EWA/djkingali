#!/usr/bin/env python3
"""Baut index.html (Startseite = Mixtapes) aus den Fuchsbau-MP3s + Tracklisten.
Aufruf: python3 tools/build_mixtapes.py  (im Repo-Root)
Neue MP3s vorher hochladen: npx wrangler r2 object put "kingali-mixtapes/<datei>" --file <datei> --content-type audio/mpeg --remote"""
import os, re, json, subprocess, html, datetime
REC = os.path.expanduser("~/Music/rekordbox/Recording")
MP3 = os.path.join(REC, "KingAli Mixtapes Fuchsbau")
TXT = os.path.join(REC, "KingAli Tracklisten")
AUDIO_BASE = os.environ.get("AUDIO_BASE", "https://pub-1809abae7250423bbaf1eb6f83d465cf.r2.dev/")  # R2-Bucket kingali-mixtapes; lokal: AUDIO_BASE=media/
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Nur diese Abende auf der Seite zeigen (Nummern). Leer = alle.
PUBLISH = {"01","02","04","05","09","10"}  # Nur diese Dateinummern (02 = 31.05. Side B, liegt in den Daten, wird nicht gezeigt, siehe HIDE_REST); alle anderen Mixes bleiben ausgeblendet (Daniel, 09.12.)
# Angezeigtes Datum je Dateinummer = Flyer-Datum (egal, ob sachlich korrekt; Daniel, 09.12.)
DATE_OVERRIDE = {"04":"2026-09-11","05":"2026-10-17"}  # 09 (04.12.) und 01 (30.05.) bleiben
# Dateien, die zum selben Abend gehören: {Dateinummer: Abend, an den sie als nächste Side angehängt wird}
MERGE = {"02": "01"}  # 31.05. ist die Fortsetzung vom 30.05. (Side B)
# Nummern auf der Seite lückenlos nach Datum vergeben (Dateinummern bleiben unverändert, alte Links #set-NN werden umgeleitet)
RENUMBER = True
# Cover pro Abend (Flyer), als WebP in img/ (Schlüssel = Dateinummer)
COVERS = {"09": "img/cover_09.webp", "05": "img/cover_10.webp", "04": "img/cover_06.webp", "01": "img/cover_01.webp"}
# Kanäle vom Fuchsbau: erscheinen als Icons beim Hover/Tap auf „FUCHSBAU“: (Label, URL). Leer = nicht anzeigen.
FUCHSBAU_LINKS = [("WEBSITE","https://fuchsbaukreuzberg.de/"),("INSTAGRAM","https://www.instagram.com/fuchsbau_kreuzberg_berlin/"),("FACEBOOK","https://www.facebook.com/fuchsbaukreuzberg/")]
# Kanäle von DJ KINGALI im Footer: (Label, URL). Leer = nicht anzeigen.
KINGALI_LINKS = [("INSTAGRAM","https://www.instagram.com/mil_dolores_pequenos/"),("SOUNDCLOUD","https://soundcloud.com/daniel-matysiak"),("4SPUR RECORDS","https://4spur-records.de/")]
# Booking-Adresse für Footer und schema.org. Leer = nicht anzeigen.
BOOKING = "hallo@danielmatysiak.de"

FX_ICONS={"WEBSITE":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/></svg>',
 "INSTAGRAM":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3" cy="6.7" r=".9" fill="currentColor" stroke="none"/></svg>',
 "FACEBOOK":'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M13.4 21v-7.6h2.6l.4-3h-3V8.5c0-.9.3-1.5 1.5-1.5h1.6V4.3c-.3 0-1.2-.1-2.3-.1-2.3 0-3.9 1.4-3.9 4V10.4H7.7v3h2.6V21z"/></svg>'}
def fx_html(label="FUCHSBAU"):
    if not FUCHSBAU_LINKS: return label
    ico="".join(f'<a href="{u}" target="_blank" rel="noopener" aria-label="Fuchsbau {l.title()}" title="Fuchsbau {l.title()}">{FX_ICONS.get(l,l)}</a>' for l,u in FUCHSBAU_LINKS)
    return f'<span class="fx" tabindex="0">{label}<span class="fx-ico">{ico}</span></span>'
FOOT_ICONS={**FX_ICONS,
 "SOUNDCLOUD":'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M10 9.2v8.3h8.6a3.4 3.4 0 0 0 .5-6.8A5.3 5.3 0 0 0 10 9.2zM8.4 10.2h1v7.3h-1zM6.8 11h1v6.5h-1zM5.2 11.6h1v5.9h-1zM3.6 12.6h1v4.9h-1zM2 13.6h1v3.3H2z"/></svg>',
 "LABEL":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r=".6" fill="currentColor"/><path d="M12 5.5a6.5 6.5 0 0 1 6.5 6.5" opacity=".5"/></svg>',
 "MAIL":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m3.8 7 8.2 6 8.2-6"/></svg>'}
def foot_links(name,links):
    return (f'<nav class="foot-grp" aria-label="{name}"><b>{name}</b>'+"".join(f'<a href="{u}" target="_blank" rel="noopener">{l}</a>' for l,u in links)+'</nav>') if links else ""
DAYS = ["MON","TUE","WED","THU","FRI","SAT","SUN"]

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).strip())
# Länge je MP3 merken: die alten Originale liegen nicht mehr lokal (nur noch in R2), sollen aber auf der Seite bleiben
DUR_FILE = os.path.join(ROOT,"tools","durations.json")
DURS = json.load(open(DUR_FILE,encoding="utf-8")) if os.path.exists(DUR_FILE) else {}
def hms(s):
    s=int(round(s)); h,r=divmod(s,3600); m,_=divmod(r,60)
    return f"{h}:{m:02d} h" if h else f"{m} min"
def fix(t):
    try: return t.encode("latin-1").decode("utf-8")
    except Exception: return t

sets={}
for f in sorted(set(os.listdir(MP3))|set(DURS)):
    m=re.match(r"(\d\d)([ab]?) (\d{4}-\d\d-\d\d) DJ KINGALI - Fuchsbau(?: \(Teil (\d)\))?\.mp3$",f)
    if not m: continue
    num,_,date,teil=m.groups()
    if PUBLISH and num not in PUBLISH: continue
    s=sets.setdefault(num,{"num":num,"date":date,"parts":[]})
    base=f[:-4]; path=os.path.join(MP3,f)
    # Überarbeitete Fassung (Edits/<name> (Edit).mp3 + Tracklist "<name> (Edit).txt") hat Vorrang, Original bleibt unangetastet
    ed=os.path.join(MP3,"Edits",base+" (Edit).mp3")
    if os.path.exists(ed): f,base,path=os.path.basename(ed),base+" (Edit)",ed
    tl=os.path.join(TXT,base+".txt"); tracks=[]
    if os.path.exists(tl):
        for line in open(tl,encoding="utf-8"):
            line=line.strip()
            if not line: continue
            t,_,name=line.partition(" ")
            tracks.append((t,fix(name)))
    if os.path.exists(path): DURS[f]=round(dur(path),3)
    s["parts"].append({"file":f,"teil":teil,"dur":DURS[f],"tracks":tracks})

json.dump(DURS,open(DUR_FILE,"w",encoding="utf-8"),ensure_ascii=False,indent=1,sort_keys=True)

for k,v in DATE_OVERRIDE.items():
    if k in sets: sets[k]["date"]=v
for a,b in MERGE.items():
    if a in sets and b in sets: sets[b]["parts"]+=sets.pop(a)["parts"]
    elif a in sets: sets.setdefault(b,dict(sets.pop(a),num=b))
ALIAS={a:b for a,b in MERGE.items()}
if RENUMBER:
    new={old:f"{i+1:02d}" for i,old in enumerate(sorted(sets))}
    ALIAS={a:new.get(b,b) for a,b in ALIAS.items()}; ALIAS.update({o:n for o,n in new.items() if o!=n})
    sets={new[o]:dict(s,num=new[o],sid=o) for o,s in sets.items()}
# Alte Nummern nur umleiten, wenn sie nicht selbst schon wieder vergeben sind (sonst landet der Share-Link beim falschen Abend)
ALIAS={a:b for a,b in ALIAS.items() if a not in {s["num"] for s in sets.values()}}
def secs(t):
    n=[int(x) for x in t.split(":")]
    return n[0]*3600+n[1]*60+n[2] if len(n)==3 else n[0]*60+n[1]
data=[]
for num in sorted(sets,reverse=True):
    s=sets[num]; d=datetime.date.fromisoformat(s["date"])
    cv=COVERS.get(s.get("sid",num)); jpg=cv and cv.rsplit(".",1)[0]+".jpg"
    if cv and not os.path.exists(os.path.join(ROOT,jpg)):
        subprocess.run(["ffmpeg","-v","error","-i",os.path.join(ROOT,cv),"-q:v","2",os.path.join(ROOT,jpg)],check=True)
    data.append({"cover":cv,"save":jpg,"num":num,"sid":s.get("sid",num),"day":DAYS[d.weekday()],"date":d.strftime("%d.%m.%y"),
      "sides":[{"side":"AB"[i] if len(s["parts"])>1 else "A","src":AUDIO_BASE+p["file"].replace(" ","%20").replace("(","%28").replace(")","%29"),
        "dur":round(p["dur"]),"tracks":[[secs(t),n] for t,n in p["tracks"]]} for i,p in enumerate(s["parts"])]})
SITE="https://kingali.de/"
ICON_PLAY='<svg viewBox="0 0 16 16" fill="currentColor"><path d="M4 2.5v11l9.5-5.5z"/></svg>'
ICON_CHEV='<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 6l4.5 4.5L12.5 6"/></svg>'
ICON_SHARE='<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M8 10V2M5 5l3-3 3 3M3 8v5.5h10V8"/></svg>'
def ln(x): return f"{x//3600}:{x%3600//60:02d} h" if x>=3600 else f"{round(x/60)} min"
def fm(x):
    h,m,sec=x//3600,x%3600//60,x%60
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"
def iso(x): return f"PT{x//3600}H{x%3600//60}M{x%60}S"
e=html.escape
# Gleiche Markup wie das JS rendert, aber schon im HTML (für Suchmaschinen und KI-Crawler ohne JavaScript)
def set_html(si,s,only=None,sid=None):
    # only = Liste der Side-Indizes, die dieser Block zeigt (None = alle); sid = abweichende id
    show=[di for di in range(len(s["sides"])) if only is None or di in only]
    tot=sum(s["sides"][di]["dur"] for di in show); multi=len(s["sides"])>1
    sides="".join(f'<button class="side" data-s="{si}" data-d="{di}" aria-label="Set {s["num"]} Side {s["sides"][di]["side"]} abspielen"><span class="side-ic">{ICON_PLAY}</span><span class="side-l">SIDE {s["sides"][di]["side"]}</span><span class="num">{ln(s["sides"][di]["dur"])}</span></button>' for di in show)
    if only is not None: s=dict(s,sides=[x if di in show else dict(x,tracks=[]) for di,x in enumerate(s["sides"])])
    if any(d["tracks"] for d in s["sides"]):
        li=""
        for di,d in enumerate(s["sides"]):
            if d["tracks"]:
                li+=(f'<li class="tl-side">SIDE {d["side"]}</li>' if multi else "")+"".join(f'<li data-d="{di}" data-t="{ti}"><button data-s="{si}" data-d="{di}" data-at="{t}"><span class="t">{fm(t)}</span><span>{e(n)}</span></button></li>' for ti,(t,n) in enumerate(d["tracks"]))
            else: li+=f'<li class="tl-side">SIDE {d["side"]}</li><li class="tl-empty">Tracklist folgt.</li>'
        tl=f'<ol class="tl">{li}</ol>'
    else: tl='<p class="tl-none">Für diese Nacht gibt es keine Tracklist.</p>'
    ntr=sum(len(d["tracks"]) for d in s["sides"])
    tlb=f'<button class="tl-btn" data-tl aria-expanded="false" aria-controls="tl-{(sid or "set-"+s["num"])[4:]}"><span>TRACKLIST</span><span class="num">{ntr}</span>{ICON_CHEV}</button>' if ntr else ""
    cov=f'<div class="cover"><img src="{s["cover"]}" alt="Flyer {s["day"]} {s["date"]}"></div>' if s["cover"] else f'<div class="set-no">{s["num"]}</div>'
    return (f'<section class="set" id="{sid or "set-"+s["num"]}" data-i="{si}"><div class="set-row{" has-cover" if s["cover"] else ""}">{cov}'
      f'<div><h2 class="set-date">{s["day"]} {s["date"]}</h2><span class="set-sub">NR {s["num"]} · {fx_html()} · <span class="num">{ln(tot)}</span></span>{tlb}</div>'
      f'<div class="sides">{sides}<button class="share" data-share="{s["num"]}" aria-label="Link zu diesem Set teilen">{ICON_SHARE}<span>SHARE</span></button></div></div>'
      f'<div class="tl-wrap" id="tl-{(sid or "set-"+s["num"])[4:]}" inert><div class="tl-inner">{tl}</div></div></section>')
# ARCHIV: ältere Tapes. Upload: npx wrangler r2 object put "kingali-mixtapes/_upload/<datei>" --file <datei> --content-type audio/mpeg (bei .m4a: audio/mp4) --remote
# (SoundCloud-Ära) aus tools/archiv.json, Audio in R2 unter _upload/<datei>
# Nur Einträge, bei denen jede Side eine Datei hat. ARCHIV_DIR = lokaler Ordner mit den Dateien (für die Längen).
ARCHIV_DIR=os.path.expanduser(os.environ.get("ARCHIV_DIR","~/Music/KingAli Archiv"))
def enc(f): return f.replace(" ","%20").replace("(","%28").replace(")","%29").replace("'","%27").replace(",","%2C")
arch=[]
for a in json.load(open(os.path.join(ROOT,"tools","archiv.json"),encoding="utf-8")):
    if a.get("hold") and not os.environ.get("ARCHIV_ALL"): continue  # "hold": true = vorerst nicht zeigen
    if not all(s.get("file") for s in a["sides"]):
        if not os.environ.get("ARCHIV_ALL"): continue  # ARCHIV_ALL=1: Layout-Vorschau mit allen Einträgen
        a=dict(a,sides=[dict(s,file=s.get("file") or "fehlt.mp3") for s in a["sides"]])
    sides=[]
    for i,s in enumerate(a["sides"]):
        lp=os.path.join(ARCHIV_DIR,s["file"])
        sides.append({"side":"AB"[i] if len(a["sides"])>1 else "A","src":AUDIO_BASE+"_upload/"+enc(s["file"]),
                      "dur":round(dur(lp)) if os.path.exists(lp) else s["dur"],
                      # Mix-CD: "tracks" = Startzeiten in Sekunden, die Audiodatei läuft ohne Pausen durch
                      "tracks":[[t,f"Track {n:02d}"] for n,t in enumerate(s.get("tracks",[]),1)]})
    arch.append({"kind":"a","num":a["id"],"year":a["year"],"title":a["title"],"cover":a.get("cover"),"save":a.get("cover"),"day":"","date":str(a["year"]),"sides":sides})
arch.sort(key=lambda x:-x["year"])  # neueste oben, Reihenfolge innerhalb eines Jahres wie in archiv.json
def arch_html(si,s):
    tot=sum(d["dur"] for d in s["sides"])
    sides="".join(f'<button class="side" data-s="{si}" data-d="{di}" aria-label="{e(s["title"])} Side {d["side"]} abspielen"><span class="side-ic">{ICON_PLAY}</span><span class="side-l">{"SIDE "+d["side"] if len(s["sides"])>1 else "PLAY"}</span><span class="num">{ln(d["dur"])}</span></button>' for di,d in enumerate(s["sides"]))
    ntr=sum(len(d["tracks"]) for d in s["sides"]); tl=tlb=""
    if ntr:
        li="".join((f'<li class="tl-side">SIDE {d["side"]}</li>' if len(s["sides"])>1 else "")+"".join(f'<li data-d="{di}" data-t="{ti}"><button data-s="{si}" data-d="{di}" data-at="{t}"><span class="t">{fm(t)}</span><span>{e(n)}</span></button></li>' for ti,(t,n) in enumerate(d["tracks"])) for di,d in enumerate(s["sides"]))
        tl=f'<div class="tl-wrap" id="tl-{s["num"]}" inert><div class="tl-inner"><ol class="tl">{li}</ol></div></div>'
        tlb=f'<button class="tl-btn" data-tl aria-expanded="false" aria-controls="tl-{s["num"]}"><span>TRACKLIST</span><span class="num">{ntr}</span>{ICON_CHEV}</button>'
    return (f'<section class="set is-arch" id="set-{s["num"]}" data-i="{si}"><div class="set-row"><div class="set-no arch-y num">{s["year"]}</div>'
      f'<div><h3 class="arch-t">{e(s["title"])}</h3><span class="set-sub"><span class="num">{ln(tot)}</span></span>{tlb}</div>'
      f'<div class="sides">{sides}<button class="share" data-share="{s["num"]}" aria-label="Link zu diesem Tape teilen">{ICON_SHARE}<span>SHARE</span></button></div></div>{tl}</section>')

# Startansicht: nur der neueste Abend. Ältere Abende und die Tapes liegen eingeklappt hinter dem ARCHIV-Knopf (bleiben im HTML).
# TOP: Datum -> Side-Indizes oben (None = alle). Alles andere (und nicht gezeigte Sides) liegt im ARCHIV.
TOP={"11.12.26":None,"04.12.26":None,"17.10.26":None,"11.09.26":None,"30.05.26":[0]}
HIDE_REST={"30.05.26"}  # nicht gezeigte Sides dieser Abende auch nicht ins ARCHIV
sets_html=""; old_html=""
for i,x in enumerate(data):
    t=TOP.get(x["date"],"-")
    if t=="-": old_html+=set_html(i,x); continue
    sets_html+=set_html(i,x,t)
    rest=[di for di in range(len(x["sides"])) if t is not None and di not in t and x["date"] not in HIDE_REST]
    if rest: old_html+=set_html(i,x,rest,f'set-{x["num"]}-rest')
arch_html_all="".join(arch_html(len(data)+i,x) for i,x in enumerate(arch))
ARCH_BLOCK=('<details class="roll" id="archiv"><summary>ARCHIV</summary>'
  +(f'<div id="sets-old">{old_html}</div>' if old_html else "")
  +(f'<h2 class="arch-h">TAPES</h2><div id="arch">{arch_html_all}</div>' if arch else "")
  +'</details>') if (old_html or arch) else ""

ARTIST={"@type":"Person","@id":SITE+"#kingali","name":"DJ KINGALI","url":SITE}
PERSON=dict(ARTIST,jobTitle="DJ",homeLocation={"@type":"Place","name":"Berlin"},knowsAbout=["House","Minimal","Tech House","Techno","Dub Techno"],
  **({"email":BOOKING,"contactPoint":{"@type":"ContactPoint","contactType":"Booking","email":BOOKING}} if BOOKING else {}),
  sameAs=[u for _,u in KINGALI_LINKS],
  description="DJ aus Berlin, legt seit rund 30 Jahren auf. House, Minimal, Tech House, Techno und Dub Techno, geprägt von der Berliner Clubkultur 2005 bis 2015.")
def split(n):
    a,_,t=n.partition(" - ")
    return ({"@type":"MusicRecording","name":t,"byArtist":{"@type":"MusicGroup","name":a}} if t else {"@type":"MusicRecording","name":n})
graph=[{"@type":"CollectionPage","@id":SITE+"","url":SITE+"","name":"DJ KINGALI · Mixtapes live aus dem Fuchsbau Berlin","inLanguage":"de",
        "description":"Live aufgenommene DJ-Sets von DJ KINGALI aus dem Fuchsbau in Berlin, mit Tracklist. House, Minimal, Tech House, Dub Techno.",
        "author":{"@id":SITE+"#kingali"},"hasPart":[{"@id":SITE+"#set-"+x["num"]} for x in data]}]
graph.append(PERSON)
for x,s in zip(data,[sets[n] for n in sorted(sets,reverse=True)]):
    tracks=[t for d in x["sides"] for t in d["tracks"]]
    graph.append({"@type":"MusicPlaylist","@id":SITE+"#set-"+x["num"],"url":SITE+"#set-"+x["num"],
      "name":f"DJ KINGALI live im Fuchsbau Berlin, {x['date']}","dateCreated":s["date"],"byArtist":ARTIST,"genre":["House","Minimal","Tech House","Dub Techno"],
      "image":SITE+x["cover"] if x["cover"] else None,"numTracks":len(tracks),
      "duration":iso(sum(d["dur"] for d in x["sides"])),
      "track":[dict(split(n),position=i+1) for i,(t,n) in enumerate(tracks)],
      "audio":[{"@type":"AudioObject","name":f"Side {d['side']}","contentUrl":d["src"],"encodingFormat":"audio/mpeg","duration":iso(d["dur"])} for d in x["sides"]],
      "recordedAt":{"@type":"MusicEvent","name":"DJ KINGALI im Fuchsbau","startDate":s["date"],"performer":ARTIST,
        "location":{"@type":"Place","name":"Fuchsbau","address":{"@type":"PostalAddress","addressLocality":"Berlin","addressCountry":"DE"}}}})
for x in arch:
    graph.append({"@type":"MusicPlaylist","@id":SITE+"#set-"+x["num"],"url":SITE+"#set-"+x["num"],"name":x["title"],"dateCreated":str(x["year"]),"byArtist":ARTIST,
      "duration":iso(sum(d["dur"] for d in x["sides"])),
      "audio":[{"@type":"AudioObject","name":f"Side {d['side']}","contentUrl":d["src"],"encodingFormat":"audio/mp4" if d["src"].endswith(".m4a") else "audio/mpeg","duration":iso(d["dur"])} for d in x["sides"]]})
jsonld=json.dumps({"@context":"https://schema.org","@graph":[{k:v for k,v in g.items() if v is not None} for g in graph]},ensure_ascii=False).replace("</","<\\/")
# sitemap + llms.txt
today=datetime.date.today().isoformat()
open(os.path.join(ROOT,"sitemap.xml"),"w").write(f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE}</loc><lastmod>{today}</lastmod></url>
</urlset>
''')
L=["# DJ KINGALI","","> DJ aus Berlin. Legt seit rund 30 Jahren auf: House, Minimal, Tech House, Techno und Dub Techno, geprägt von der Berliner Clubkultur 2005 bis 2015.","",
   "## Seite","",f"- [Mixtapes Fuchsbau]({SITE}): live aufgenommene Sets aus dem Fuchsbau in Berlin, zum Anhören im Browser, mit Tracklist","","## Mixtapes",""]
for x in data:
    L.append(f"### {x['day']} {x['date']} · Fuchsbau Berlin · {ln(sum(d['dur'] for d in x['sides']))}"); L.append(f"Link: {SITE}#set-{x['num']}"); L.append("")
    for d in x["sides"]:
        L.append(f"Side {d['side']} ({ln(d['dur'])}):")
        L+= [f"- {fm(t)} {n}" for t,n in d["tracks"]] or ["- Tracklist folgt"]
        L.append("")
open(os.path.join(ROOT,"llms.txt"),"w",encoding="utf-8").write("\n".join(L))
tpl=open(os.path.join(ROOT,"tools","mixtapes.template.html"),encoding="utf-8").read()
js=json.dumps(data+arch,ensure_ascii=False).replace("</","<\\/")
covers=[x["cover"] for x in data if x["cover"]]
hero=(covers[0].replace(".webp","_band.webp") if covers else "img/kingali_fuchsbau.webp")
out=tpl.replace("{{OGIMG}}",covers[0] if covers else "img/kingali_fuchsbau.webp").replace("{{HERO}}",hero).replace("{{HEROCLASS}}","is-blur" if covers else "").replace("{{NIGHTS}}",f"{len(sets)} NIGHT"+("S" if len(sets)!=1 else "")).replace("{{DATA}}",js).replace("{{ALIAS}}",json.dumps(ALIAS)).replace("{{COUNT}}",str(len(sets))).replace("{{SETSHTML}}",sets_html).replace("{{ARCHIV}}",ARCH_BLOCK).replace("{{JSONLD}}",jsonld).replace("{{FX}}",fx_html()).replace("{{FXJS}}",json.dumps(fx_html())).replace("{{KINGALI}}",foot_links("KINGALI",KINGALI_LINKS)).replace("{{BOOKING}}",f'<nav class="foot-grp" aria-label="Booking"><b>BOOKING</b><a class="num" href="mailto:{BOOKING}">{BOOKING}</a></nav>' if BOOKING else "")
open(os.path.join(ROOT,"index.html"),"w",encoding="utf-8").write(out)
# Alte Adresse /mixtapes.html leitet auf die Startseite weiter (Anker #set-NN bleibt erhalten)
open(os.path.join(ROOT,"mixtapes.html"),"w",encoding="utf-8").write('''<!DOCTYPE html>
<html lang="de"><head><meta charset="UTF-8"><title>DJ KINGALI · Mixtapes</title><link rel="icon" href="/favicon.ico?v=4" sizes="48x48">
<link rel="canonical" href="https://kingali.de/"><meta name="robots" content="noindex">
<script>location.replace("/"+location.hash)</script>
<meta http-equiv="refresh" content="0; url=/"></head>
<body><a href="/">kingali.de</a></body></html>
''')
print(f"index.html: {len(arch)} Archiv-Tapes, {len(sets)} Abende, {sum(len(s['parts']) for s in sets.values())} Dateien")
