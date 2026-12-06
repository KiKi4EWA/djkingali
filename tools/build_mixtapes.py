#!/usr/bin/env python3
"""Baut mixtapes.html aus den Fuchsbau-MP3s + Tracklisten.
Aufruf: python3 tools/build_mixtapes.py  (im Repo-Root)
Neue MP3s vorher hochladen: npx wrangler r2 object put "kingali-mixtapes/<datei>" --file <datei> --content-type audio/mpeg --remote"""
import os, re, json, subprocess, html, datetime
REC = os.path.expanduser("~/Music/rekordbox/Recording")
MP3 = os.path.join(REC, "KingAli Mixtapes Fuchsbau")
TXT = os.path.join(REC, "KingAli Tracklisten")
AUDIO_BASE = os.environ.get("AUDIO_BASE", "https://pub-1809abae7250423bbaf1eb6f83d465cf.r2.dev/")  # R2-Bucket kingali-mixtapes; lokal: AUDIO_BASE=media/
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Nur diese Abende auf der Seite zeigen (Nummern). Leer = alle.
PUBLISH = {"09"}
# Cover pro Abend (Flyer), als WebP in img/
COVERS = {"09": "img/cover_09.webp"}
DAYS = ["MON","TUE","WED","THU","FRI","SAT","SUN"]

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).strip())
def hms(s):
    s=int(round(s)); h,r=divmod(s,3600); m,_=divmod(r,60)
    return f"{h}:{m:02d} h" if h else f"{m} min"
def fix(t):
    try: return t.encode("latin-1").decode("utf-8")
    except Exception: return t

sets={}
for f in sorted(os.listdir(MP3)):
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
    s["parts"].append({"file":f,"teil":teil,"dur":dur(path),"tracks":tracks})

def secs(t):
    n=[int(x) for x in t.split(":")]
    return n[0]*3600+n[1]*60+n[2] if len(n)==3 else n[0]*60+n[1]
data=[]
for num in sorted(sets,reverse=True):
    s=sets[num]; d=datetime.date.fromisoformat(s["date"])
    data.append({"cover":COVERS.get(num),"num":num,"day":DAYS[d.weekday()],"date":d.strftime("%d.%m.%y"),
      "sides":[{"side":"AB"[i] if len(s["parts"])>1 else "A","src":AUDIO_BASE+p["file"].replace(" ","%20").replace("(","%28").replace(")","%29"),
        "dur":round(p["dur"]),"tracks":[[secs(t),n] for t,n in p["tracks"]]} for i,p in enumerate(s["parts"])]})
tpl=open(os.path.join(ROOT,"tools","mixtapes.template.html"),encoding="utf-8").read()
js=json.dumps(data,ensure_ascii=False).replace("</","<\\/")
covers=[x["cover"] for x in data if x["cover"]]
hero=(covers[0].replace(".webp","_band.webp") if covers else "img/kingali_fuchsbau.webp")
out=tpl.replace("{{OGIMG}}",covers[0] if covers else "img/kingali_fuchsbau.webp").replace("{{HERO}}",hero).replace("{{HEROCLASS}}","is-blur" if covers else "").replace("{{NIGHTS}}",f"{len(sets)} NIGHT"+("S" if len(sets)!=1 else "")).replace("{{DATA}}",js).replace("{{COUNT}}",str(len(sets)))
open(os.path.join(ROOT,"mixtapes.html"),"w",encoding="utf-8").write(out)
print(f"mixtapes.html: {len(sets)} Abende, {sum(len(s['parts']) for s in sets.values())} Dateien")
