import json, zipfile, hashlib, xml.etree.ElementTree as E
from pathlib import Path
report=json.loads(Path('build/report.json').read_text())
assert report['unique_icons']==21233, report
assert report['components']==59058, report
with zipfile.ZipFile('deliver/Mega_Mono_Artwork.zip','a',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for src,dst in [('package.sh','build_source/package.sh'),('shellsrc/mega/mono/MainActivity.java','build_source/shellsrc/mega/mono/MainActivity.java'),('build/CC-BY-SA-4.0.txt','sources/arcticons/CC-BY-SA-4.0.txt'),('build/report.json','build_report.json'),('check_release.py','build_source/check_release.py'),('.github/workflows/release.yml','build_source/release.yml'),('RELEASE.md','build_source/RELEASE.md')]:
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
 print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
