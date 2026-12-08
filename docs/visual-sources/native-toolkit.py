from pathlib import Path
from xml.sax.saxutils import escape
import csv, statistics, math
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/media'; OUT.mkdir(parents=True,exist_ok=True)
def ink(t):return escape(str(t))
def text(x,y,s,size,fill='#f5f3ff',weight=400,mono=False,spacing=0):
 return f'<text x="{x}" y="{y}" font-family="{("Consolas, DejaVu Sans Mono, monospace" if mono else "Segoe UI, Arial, sans-serif")}" font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}" fill="{fill}">{ink(s)}</text>'
def ln(x,y,X,Y,c,w=1):return f'<path d="M {x} {y} L {X} {Y}" stroke="{c}" stroke-width="{w}" fill="none"/>'
def rect(x,y,w,h,c):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'
def poly(pts,c,stroke='none',sw=1):return '<polygon points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)+f'" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def circ(x,y,r,c):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
def svg(w,h,elems,title):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{ink(title)}</title>'+''.join(elems)+'</svg>'
def save(n,w,h,b,t): (OUT/n).write_text(svg(w,h,b,t),encoding='utf-8')
rows=list(csv.reader((ROOT/'skills/r-academic-plots/examples/heatmap_demo.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
data=[[float(u) for u in x[1:]] for x in rows[1:]]
zs=[[ (v-statistics.mean(c))/statistics.stdev(c) for v,c in zip(row,zip(*data))] for row in data]
def heat(z):
 a=(43,43,68);b=(128,116,248);c=(179,240,252)
 u=min(1,max(-1,z/1.8))
 l,r,f=(a,b,u+1) if u<=0 else (b,c,u)
 return '#'+''.join(f'{round(q+(o-q)*f):02x}' for q,o in zip(l,r))
def grid(x,y,dx,dy,coX,coY):
 def sub(x0,y0,w,h):return [(x+x0*dx+w*0+y0*coX,y+x0*dy+y0*coY),(x+(x0+w)*dx+y0*coX,y+(x0+w)*dy+y0*coY),(x+(x0+w)*dx+(y0+h)*coX,y+(x0+w)*dy+(y0+h)*coY),(x+x0*dx+(y0+h)*coX,y+x0*dy+(y0+h)*coY)]
 return [poly(sub(i,j,.92,.91),heat(zs[j][i])) for j in range(6) for i in range(5)]
def hero(m=False):
 w,h=(680,665) if m else (1440,495)
 b=[rect(0,0,w,h,'#111320'),rect(0,0,w,5,'#a599ff')]
 b+=[text(40,49,'PROTOCOLS  /  REFERENCE EDITION',17,'#adabe8',600,True,2)]
 b.extend([text(33,138 if m else 182,'prototypes',91 if m else 121,'#f4f2ff',740,False,-5),text(42,182 if m else 241,'An instrument kit for agents.',30 if m else 40,'#c6bdff',520,False,-1),text(42,218 if m else 292,'Inspect a model. Read a page. Plot a matrix.',20 if m else 24,'#c7cadc',400)])
 ox,oy,sc=(37,252,.74) if m else (716,29,.91)
 plate=[]
 # axonometric instrument stack; not a software screenshot
 def sheet(x,y,co,edges,shift=0):
  p=[(x,y),(x+336,y-82),(x+542,y+21),(x+202,y+112)]
  return [poly([(u,v+10) for u,v in p],'#15182c',edges,2),poly(p,co,edges,2)]
 plate+=sheet(33,288,'#232451','#6d6ab5')
 for j in range(4):
  plate+= [ln(107+j*24,299+j*12,328+j*24,245+j*12,'#b8b4f4',3)]
 plate+=sheet(61,194,'#292458','#7772ea')
 for k in range(6):
  p=(117+58*k,210-14*k); plate.extend([circ(*p,5,'#a79fff'),ln(*p,p[0]+40,p[1]+31,'#9587ff',3)])
 plate+=sheet(89,96,'#262b49','#acadff')
 plate+=grid(112,98,59,-14,27,14)
 for x,y,n in [(605,86,'02'),(575,191,'01'),(547,296,'03')]:
  plate+=[ln(x,y,x+45,y+21,'#c0c8e8',1.5),text(x+50,y+27,n,20,'#b4bdfb',550,True)]
 b+=[f'<g transform="translate({ox} {oy}) scale({sc})">'+''.join(plate)+'</g>']
 fy=h-52
 b.extend([ln(40,fy-22,w-40,fy-22,'#414459'),text(41,fy+10,'01  ALP',18,'#d3d7ed',650,True),text(184,fy+10,'02  TSV',18,'#d3d7ed',650,True),text(331,fy+10,'03  PDF',18,'#d3d7ed',650,True)])
 save('native-toolkit'+('-mobile' if m else '')+'.svg',w,h,b,'Prototypes: independent agent tools; top plate is the 6 by 5 standardized bundled example')
for m in (False,True):hero(m)
def plate(i):
 w,h=750,264
 if i==1:
  b=[rect(0,0,w,h,'#dadff1'),text(29,39,'01    MODEL INSPECTION',16,'#484b77',600,True,1.5)]
  # Intentionally no fabricated road geometry; the field names are generic labels for a read-only inspection gate.
  b += [rect(31,68,241,142,'#222c4d'),text(48,110,'.alp',42,'#eff0ff',650),text(48,145,'OBJECTS',14,'#a6b1e8',600,True),text(48,177,'REFERENCES',14,'#a6b1e8',600,True),ln(279,145,347,145,'#565f94',3),poly([(345,138),(357,145),(345,152)],'#565f94'),text(382,113,'Static check',30,'#20294a',700),text(383,150,'≠',29,'#5b51c8',600),text(382,188,'IDE run',32,'#20294a',700),text(31,243,'NATIVE OBJECTS     /     VALIDATION GATE',13,'#424971',600,True,1.5)]
 if i==2:
  b=[rect(0,0,w,h,'#202638'),text(29,39,'02    SCIENTIFIC PLOTTING',16,'#c0ccf0',600,True,1.5)]
  b+=grid(36,67,31,0,0,24)+[text(233,110,'6 samples',44,'#f2f3ff',700),text(235,153,'× 5 features',33,'#b8c4ed',500),text(236,196,'column-wise z-score',19,'#c1c4d5',500,True),text(30,243,'BUNDLED EXAMPLE TSV    /    SYNTHETIC DATA',13,'#c8cbea',600,True,1.3)]
 if i==3:
  b=[rect(0,0,w,h,'#ebe6f3'),text(29,39,'03    DOCUMENT EXTRACTION',16,'#5b4a7b',600,True,1.5)]
  for j in range(3):
   x=32+j*82;b.extend([rect(x+3,68+3,66,132,'#b8a7ca'),rect(x,68,66,132,'#faf5fb'),text(x+7,87,'P'+str(j+1),12,'#675781',600,True)])
   if j<2:
    for n,l in enumerate([44,34,43,30,39]):b.append(ln(x+8,107+n*11,x+8+l,107+n*11,'#83729d',3))
   else:
    for n,c in enumerate(['#8073a9','#d6a991','#647791']):b.append(rect(x+8,104+n*19,49,13,c))
  b+=[text(305,115,'3 pages',47,'#312646',700),text(305,162,'2 pages with text',28,'#554967',500),text(305,191,'1 graphics-only page',21,'#635371',500),text(30,243,'FIELD NOTES    /    CONTENT INSPECTION',13,'#67587a',600,True,1.5)]
 save(f'native-tool-{i}.svg',w,h,b,'Independent skill preview '+str(i))
for i in (1,2,3):plate(i)
