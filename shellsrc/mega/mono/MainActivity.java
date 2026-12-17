package mega.mono;
import android.app.Activity;
import android.os.Bundle;
import android.graphics.Color;
import android.widget.*;
import android.view.*;
import java.io.*;
public class MainActivity extends Activity {
 public void onCreate(Bundle b) {
  super.onCreate(b);
  ScrollView scroll=new ScrollView(this); LinearLayout layout=new LinearLayout(this);
  layout.setOrientation(1); int p=(int)(24*getResources().getDisplayMetrics().density);
  layout.setPadding(p,p,p,p); layout.setBackgroundColor(Color.rgb(25,25,28)); scroll.addView(layout);
  TextView title=new TextView(this); title.setText(getApplicationInfo().loadLabel(getPackageManager()));title.setTextColor(Color.WHITE);title.setTextSize(30);layout.addView(title);
  TextView intro=new TextView(this);intro.setText("\nOpen your launcher settings, choose Icon pack / Icon theme, then select this Mega Mono edition.\n\nNo network access, tracking or permissions. Standard static launcher icon mappings.\n\n");intro.setTextColor(Color.WHITE);intro.setTextSize(17);layout.addView(intro);
  TextView credits=new TextView(this);credits.setTextColor(Color.LTGRAY);credits.setTextSize(14);
  try(InputStream in=getAssets().open("README.txt"); ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] buf=new byte[4096];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);credits.setText(out.toString("UTF-8"));}catch(Exception ex){credits.setText("Sources: Monocons, Frost, Lawnicons, Arcticons. Licenses in APK assets.");}layout.addView(credits);
  setContentView(scroll);
 }
}
