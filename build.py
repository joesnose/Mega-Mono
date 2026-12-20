import os,sys,io,zipfile,hashlib,re,csv,collections,json,ctypes as C,xml.etree.ElementTree as E
from pathlib import Path
from PIL import Image
from lxml import etree as L
from concurrent.futures import ProcessPoolExecutor
N=160
COLORS={'white':'FFFFFF','black':'000000','blue':'2196F3','green':'4CAF50','red':'F44336'}
if os.environ.get('MEGA_YELLOW') == '1': COLORS={'yellow':'FFEB3B'}
SOURCES=[('monocons','svgs','https://github.com/k4ustu3h/monocons-android','Apache-2.0','solid'),('frost','icons','https://github.com/dkanada/frost','GPL-3.0','solid'),('lawnicons','svgs','https://github.com/LawnchairLauncher/lawnicons','Apache-2.0','outline'),('arcticons','icons/black','https://github.com/Arcticons-Team/Arcticons','CC-BY-SA-4.0 (artwork); GPL-3.0 (project)','outline')]
R=C.CDLL('librsvg-2.so.2'); A=C.CDLL('libcairo.so.2'); G=C.CDLL('libgobject-2.0.so.0')
def sig(lib,name,ret,args):
 f=getattr(lib,name);f.restype=ret;f.argtypes=args;return f
p=C.c_void_p;i=C.c_int;d=C.c_double
handle=sig(R,'rsvg_handle_new_from_data',p,[C.c_char_p,C.c_size_t,p])
class Rect(C.Structure): _fields_=[('x',d),('y',d),('width',d),('height',d)]
render=sig(R,'rsvg_handle_render_document',i,[p,p,C.POINTER(Rect),p])
surf=sig(A,'cairo_image_surface_create_for_data',p,[p,i,i,i,i]); ctx=sig(A,'cairo_create',p,[p]); flush=sig(A,'cairo_surface_flush',None,[p]); destroy=sig(A,'cairo_destroy',None,[p]); sd=sig(A,'cairo_surface_destroy',None,[p]); unref=sig(G,'g_object_unref',None,[p])
def alpha(raw):
 h=handle(raw,len(raw),None)
 if not h: raise ValueError('invalid svg')
 buf=C.create_string_buffer(N*N*4); s=surf(buf,0,N,N,N*4); c=ctx(s)
 ok=render(h,c,C.byref(Rect(0,0,N,N)),None);flush(s)
 mask=Image.frombytes('RGBA',(N,N),buf.raw).getchannel('A')
 destroy(c);sd(s);unref(h)
 if not ok or not mask.getbbox(): raise ValueError('empty/render failed')
 return mask
def svg_color(raw,color):
 # SVG filter uses source alpha, preserving holes and antialiasing without making opaque backgrounds.
 node=L.fromstring(raw,parser=L.XMLParser(resolve_entities=False,no_network=True))
 node.set('width',str(N)); node.set('height',str(N))
 if 'viewBox' not in node.attrib:
  original=L.fromstring(raw); w=re.sub(r'[^0-9.]','',original.get('width','192')); h=re.sub(r'[^0-9.]','',original.get('height','192'));node.set('viewBox',f'0 0 {w or 192} {h or 192}')
 ns='http://www.w3.org/2000/svg'; root=L.Element('{'+ns+'}svg',nsmap={None:ns},width=str(N),height=str(N),viewBox=f'0 0 {N} {N}')
 defs=L.SubElement(root,'{'+ns+'}defs');f=L.SubElement(defs,'{'+ns+'}filter',id='mega_color',x='0%',y='0%',width='100%',height='100%',**{'color-interpolation-filters':'sRGB'})
 L.SubElement(f,'{'+ns+'}feFlood',**{'flood-color':'#'+color,'result':'color'})
 L.SubElement(f,'{'+ns+'}feComposite',**{'in':'color','in2':'SourceAlpha','operator':'in'})
 g=L.SubElement(root,'{'+ns+'}g',filter='url(#mega_color)');g.append(node)
 return L.tostring(root,encoding='utf-8')
def png_color(mask,color):
 rgb=bytes.fromhex(color); im=Image.frombytes('P',(N,N),mask.tobytes());im.putpalette(list(rgb)*256); b=io.BytesIO();im.save(b,format='PNG',transparency=bytes(range(256)),compress_level=3);return b.getvalue()
def task(x):
 src,name,raw=x
 try:
  mask=alpha(raw); return src,name,raw,mask.tobytes(),None
 except Exception as e: return src,name,raw,None,str(e)
def xml_bytes(mappings):
 root=E.Element('resources')
 for comp,icon in sorted(mappings.items()): E.SubElement(root,'item',component=comp,drawable=icon)
 return E.tostring(root,encoding='utf-8',xml_declaration=True)
def main():
 data={}; archives={}; all_items={}; rows=[]; selected=set(); chosen={}; pkg_map={}; missed=[]; aliases={}; original_maps={}
 for source,folder,url,license,style in SOURCES:
  z=zipfile.ZipFile('sources/'+source+'.zip'); archives[source]=z; root=z.namelist()[0].split('/')[0]
  prefix=root+'/'+folder+'/'
  icons={Path(n).stem:n for n in z.namelist() if n.startswith(prefix) and n.endswith('.svg') and '/' not in n[len(prefix):]}
  path=next(n for n in z.namelist() if n.endswith('/appfilter.xml')); original_maps[source]=z.read(path)
  items=[]
  for i in E.fromstring(z.read(path)).findall('item'):
   c=i.get('component',''); nm=i.get('drawable','')
   if not re.fullmatch(r'ComponentInfo\{[^{}]+/[^{}]+\}',c) or nm not in icons: continue
   items.append((c,nm))
  data[source]=icons; all_items[source]=items
  # Prefer existing exact matches, then a more solid source's single known artwork for that app.
  grouped=collections.defaultdict(set)
  for c,nm in items: grouped[c.split('/')[0]].add(nm)
  for c,nm in items:
   if c in chosen: continue
   pkg=c.split('/')[0]
   if pkg in pkg_map and len(pkg_map[pkg])==1: k=next(iter(pkg_map[pkg]))
   else: k=(source,nm)
   chosen[c]=k;selected.add(k)
  for pkg,nms in grouped.items():
   if pkg not in pkg_map: pkg_map[pkg]={(source,n) for n in nms}
  print(source,len(icons),len(items),'cumulative',len(chosen),len(selected),flush=True)
 # Preserve extra solid alternatives, including manual picker icons.
 for source in ['monocons','frost']:
  selected.update((source,n) for n in data[source])
 jobs=[(s,n,archives[s].read(data[s][n])) for s,n in sorted(selected,key=lambda k:([x[0] for x in SOURCES].index(k[0]),k[1]))]
 for color in COLORS:
  Path(f'build/{color}/res/drawable-nodpi').mkdir(parents=True,exist_ok=True);Path(f'build/{color}/res/xml').mkdir(exist_ok=True);Path(f'build/{color}/assets').mkdir(exist_ok=True)
 seen={}; refs={}; stats=collections.Counter(); output=Path('deliver/Mega_Mono_Artwork.zip')
 with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
  for s,folder,url,license,style in SOURCES:
   a=archives[s]; root=a.namelist()[0].split('/')[0]
   for n in [root+'/LICENSE',root+'/README.md']:
    if n in a.namelist(): z.writestr('sources/'+s+'/'+Path(n).name,a.read(n))
   z.writestr('sources/'+s+'/appfilter.xml',original_maps[s])
  with ProcessPoolExecutor(max_workers=7) as pool:
   for idx,(s,n,raw,maskbytes,err) in enumerate(pool.map(task,jobs,chunksize=24)):
    if err: missed.append([s,n,err]);continue
    h=hashlib.sha256(maskbytes).hexdigest()
    if h in seen: refs[(s,n)]=seen[h]; aliases[(s,n)]=seen[h];continue
    name=('m_yellow_' if os.environ.get('MEGA_YELLOW')=='1' else 'm_')+s+'_'+re.sub('[^a-z0-9_]','_',n.lower()); name=name[:160]
    if name in seen.values(): name+='_'+h[:8]
    seen[h]=name;refs[(s,n)]=name;stats[s]+=1;mask=Image.frombytes('L',(N,N),maskbytes)
    z.writestr(f'sources/{s}/original_svg/{n}.svg',raw)
    for c,hex in COLORS.items():
     png=png_color(mask,hex);z.writestr(f'{c}/png/{name}.png',png);z.writestr(f'{c}/svg/{name}.svg',svg_color(raw,hex))
     Path(f'build/{c}/res/drawable-nodpi/{name}.png').write_bytes(png)
    rows.append([name,s,n, next(t[4] for t in SOURCES if t[0]==s)])
    if idx%1000==0: print('render',idx,'/',len(jobs),'unique',len(seen),flush=True)
  mapping={c:refs[k] for c,k in chosen.items() if k in refs}
  b=xml_bytes(mapping);z.writestr('appfilter.xml',b)
  root=E.Element('resources')
  for style in ['solid','outline']:
   E.SubElement(root,'category',title=style.title()+' icons')
   for n,s,orig,t in rows:
    if t==style:E.SubElement(root,'item',drawable=n)
  draw=E.tostring(root,encoding='utf-8',xml_declaration=True);z.writestr('drawable.xml',draw)
  def table(name,header,items):
   f=io.StringIO();w=csv.writer(f);w.writerow(header);w.writerows(items);z.writestr(name,f.getvalue())
  table('icon_index.csv',['drawable','source','original','style'],rows)
  table('duplicate_aliases.csv',['source','original','canonical'],[(s,n,k) for (s,n),k in aliases.items()])
  table('app_index.csv',['component','drawable'],sorted(mapping.items()))
  table('render_failures.csv',['source','icon','error'],missed)
  report={'unique_icons':len(rows),'sources':dict(stats),'solid':sum(r[3]=='solid' for r in rows),'outline':sum(r[3]=='outline' for r in rows),'components':len(mapping),'packages':len(set(c.split('/')[0] for c in mapping)),'exact_render_duplicates':len(aliases),'failed_render':len(missed),'unmapped_selected_components':len(chosen)-len(mapping),'png_size':N,'colors':COLORS}
  readme='Mega Mono Android Icon Pack\n'+json.dumps(report,indent=2)+'\n\nSolid-first, outline fallbacks preserve recognizability and app coverage. Exact raster-alpha duplicates merged; visually similar alternatives may remain. Static calendar icons; dynamic calendars/clocks not implemented. Source project names/marks belong to respective owners; no affiliation. Artwork changed by recoloring, rasterization and app mapping merge.\n\nATTRIBUTION / LICENSING\n'+ '\n'.join(f'{s}: {url} — {lic}. Original project and contributors credited; original SVG and license included.' for s,folder,url,lic,style in SOURCES)+'\nCC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/legalcode ; Arcticons-derived artwork remains CC BY-SA 4.0. Frost-derived artwork remains GPL-3.0. Monocons and Lawnicons-derived artwork retain Apache-2.0 notices. APK shell/build script GPL-3.0; separate artwork retains its upstream license.\n'
  z.writestr('README.txt',readme);z.write('build.py','build_source/build.py')
  Path('build/report.json').write_text(json.dumps(report,indent=2));Path('build/README.txt').write_text(readme)
  for c in COLORS:
   p=Path(f'build/{c}'); (p/'res/xml/appfilter.xml').write_bytes(b);(p/'res/xml/drawable.xml').write_bytes(draw);(p/'assets/appfilter.xml').write_bytes(b);(p/'assets/drawable.xml').write_bytes(draw);(p/'assets/README.txt').write_text(readme)
   for s in archives:
    a=archives[s]; root=a.namelist()[0].split('/')[0];(p/'assets'/f'LICENSE_{s}.txt').write_bytes(a.read(root+'/LICENSE'))
  print(json.dumps(report),flush=True)
if __name__=='__main__': main()
