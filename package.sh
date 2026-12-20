#!/usr/bin/env bash
set -euo pipefail
SDK=sdk/android-14
PACK_COLORS=(white black blue green red)
if [[ "${MEGA_YELLOW:-0}" == '1' ]]; then PACK_COLORS=(yellow); fi
for c in "${PACK_COLORS[@]}"; do
 p=build/$c
 cap=${c^}
 cat > "$p/AndroidManifest.xml" <<EOF
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="mega.mono.$c" android:versionCode="1" android:versionName="1.0">
<uses-sdk android:minSdkVersion="23" android:targetSdkVersion="34"/>
<application android:label="Mega Mono $cap" android:icon="@drawable/pack_logo" android:allowBackup="false" android:theme="@android:style/Theme.Material.NoActionBar" android:supportsRtl="true">
 <activity android:name="mega.mono.MainActivity" android:exported="true">
  <intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
  <intent-filter><action android:name="com.novalauncher.THEME"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
  <intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="com.anddoes.launcher.THEME"/></intent-filter>
  <intent-filter><action android:name="org.adw.launcher.THEMES"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
  <intent-filter><action android:name="com.teslacoilsw.launcher.THEME"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
  <intent-filter><action android:name="com.sonymobile.home.ICON_PACK"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
  <intent-filter><action android:name="ginlemon.smartlauncher.THEMES"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
 </activity>
 <meta-data android:name="com.teslacoilsw.launcher.iconpack" android:resource="@xml/appfilter"/>
</application></manifest>
EOF
done
python - <<'PY'
from PIL import Image,ImageDraw
import os
from pathlib import Path
colors={'white':'#FFFFFF','black':'#000000','blue':'#2196F3','green':'#4CAF50','red':'#F44336'}
if os.environ.get('MEGA_YELLOW') == '1': colors={'yellow':'#FFEB3B'}
for c,col in colors.items():
 im=Image.new('RGBA',(160,160)); d=ImageDraw.Draw(im); d.rounded_rectangle((4,4,155,155),radius=33,fill='#dedede' if c=='black' else '#202124')
 for x in (35,88):
  for y in (35,88):d.rounded_rectangle((x,y,x+37,y+37),radius=8,fill=col)
 im.save(f'build/{c}/res/drawable-nodpi/pack_logo.png')
PY
build_one(){
 c=$1; p=build/$c; cap=${c^}
 "$SDK/aapt2" compile --dir "$p/res" --no-crunch -o "$p/compiled.zip"
 "$SDK/aapt2" link -o "$p/raw.apk" -I sdk/android-35/android.jar --manifest "$p/AndroidManifest.xml" -A "$p/assets" "$p/compiled.zip"
 python - "$p/raw.apk" <<'PY'
import zipfile,sys
with zipfile.ZipFile(sys.argv[1],'a',zipfile.ZIP_DEFLATED) as z:z.write('dex/classes.dex','classes.dex')
PY
 "$SDK/zipalign" -f 4 "$p/raw.apk" "$p/aligned.apk"
 "$SDK/apksigner" sign --ks build/mega-mono-signing.jks --ks-pass pass:megamono --key-pass pass:megamono --out "deliver/Mega_Mono_${cap}.apk" "$p/aligned.apk"
 "$SDK/apksigner" verify --verbose "deliver/Mega_Mono_${cap}.apk" > "$p/signature.txt"
 "$SDK/aapt2" dump badging "deliver/Mega_Mono_${cap}.apk" > "$p/badging.txt"
 "$SDK/zipalign" -c 4 "deliver/Mega_Mono_${cap}.apk"
 echo "Verified $c"
}
export SDK
export -f build_one
# Limit simultaneous compilers and JVMs.
printf '%s\n' "${PACK_COLORS[@]}" | xargs -P 3 -I '{}' bash -c 'build_one "$1"' _ '{}'
