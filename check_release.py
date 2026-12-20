import json, zipfile, hashlib, xml.etree.ElementTree as E, os, io
from PIL import Image
from pathlib import Path
report=json.loads(Path('build/report.json').read_text())
assert report['unique_icons']==21233, report
assert report['components']==59058, report
workflow='yellow.yml' if os.environ.get('MEGA_YELLOW')=='1' else 'release.yml'
with zipfile.ZipFile('deliver/Mega_Mono_Artwork.zip','a',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for src,dst in [('package.sh','build_source/package.sh'),('shellsrc/mega/mono/MainActivity.java','build_source/shellsrc/mega/mono/MainActivity.java'),('build/CC-BY-SA-4.0.txt','sources/arcticons/CC-BY-SA-4.0.txt'),('build/report.json','build_report.json'),('check_release.py','build_source/check_release.py'),('.github/workflows/'+workflow,'build_source/'+workflow),('RELEASE.md','build_source/RELEASE.md')]:
  z.write(src,dst)
with zipfile.ZipFile('deliver/Mega_Mono_Artwork.zip') as z:
 assert z.testzip() is None
 names=set(z.namelist())
 for c in report['colors']:
  assert len([n for n in names if n.startswith(c+'/png/')])==report['unique_icons']
  assert len([n for n in names if n.startswith(c+'/svg/')])==report['unique_icons']
for p in Path('deliver').glob('*.apk'):
 with zipfile.ZipFile(p) as z:
  mapping=E.fromstring(z.read('assets/appfilter.xml'))
  png={Path(n).stem for n in z.namelist() if n.startswith('res/') and n.endswith('.png')}
  assert len(mapping)==report['components']
  assert {i.get('drawable') for i in mapping}<=png
  assert z.testzip() is None
  if os.environ.get('MEGA_YELLOW')=='1':
   images=[n for n in z.namelist() if n.startswith('res/') and n.endswith('.png') and Path(n).stem.startswith('m_yellow_')]
   assert len(images)==report['unique_icons']
   for n in images:
    im=Image.open(io.BytesIO(z.read(n)))
    assert im.mode=='P' and set(tuple(im.getpalette()[i:i+3]) for i in range(0,len(im.getpalette()),3))=={(255,235,59)}, n
 print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
