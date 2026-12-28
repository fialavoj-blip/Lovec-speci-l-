package cz.lovec.specialu;
import android.Manifest;import android.app.Activity;import android.content.*;import android.content.pm.PackageManager;import android.net.Uri;import android.os.*;import android.view.*;import android.webkit.*;
import java.util.*;import java.util.concurrent.*;
public class Main extends Activity{
volatile boolean ready;final long born=System.currentTimeMillis();WebView w;final ExecutorService net=Executors.newSingleThreadExecutor();final Handler ui=new Handler(Looper.getMainLooper());
 final Kde kde=new Kde(this,ui,new Kde.Odpoved(){
  public void mereni(){js("window.locating&&locating()");}
  public void poloha(double la,double lo,boolean q,int min){js("window.gps(["+la+","+lo+"],null,"+q+(min<0?"":","+min)+")");}
  public void nic(String t,boolean q,boolean dal){js("window.gps(null,"+Net.q(t)+","+q+(dal?",null":"")+")");}});
 @Override public void onCreate(Bundle b){super.onCreate(b);Net.dir=getCacheDir();open=asked(getIntent());if(b==null)shared=text(getIntent());w=new WebView(this);w.setBackgroundColor(getColor(R.color.bg));
  WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setTextZoom(Math.round(100*getResources().getConfiguration().fontScale));
  // Když systém ukončí vykreslování stránky, appka se znovu načte místo pádu
  w.setWebViewClient(new WebViewClient(){@Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail d){ui.post(()->{if(System.currentTimeMillis()-born>10000)recreate();else finish();});return true;}@Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){Uri u=r.getUrl();if("https".equals(u.getScheme()))try{startActivity(new Intent(Intent.ACTION_VIEW,u));}catch(ActivityNotFoundException e){}return true;}});
  w.addJavascriptInterface(new Bridge(),"Android");
  if(Build.VERSION.SDK_INT>=30)w.setOnApplyWindowInsetsListener((v,i)->{android.graphics.Insets x=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());((View)v.getParent()).setPadding(x.left,x.top,x.right,x.bottom);return WindowInsets.CONSUMED;});
  android.widget.FrameLayout f=new android.widget.FrameLayout(this);f.setBackgroundColor(getColor(R.color.bg));f.addView(w);setContentView(f);
  // Úvodní obrazovka s ikonou zůstane, dokud není stránka vykreslená (nejvýš 2,5 s), takže neproblikne prázdno
  f.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener(){@Override public boolean onPreDraw(){if(!ready&&System.currentTimeMillis()-born<2500)return false;f.getViewTreeObserver().removeOnPreDrawListener(this);return true;}});ui.postDelayed(f::invalidate,2600);
  w.loadUrl("file:///android_asset/index.html");}
 @Override protected void onDestroy(){net.shutdownNow();kde.stop();w.destroy();super.onDestroy();}
 void js(String c){ui.post(()->{if(!isDestroyed())w.evaluateJavascript(c,null);});}
 class Bridge{
  @JavascriptInterface public void load(int id,String url){net.execute(()->js("window.got("+id+","+Net.q(Net.fetch(url))+")"));}
  @JavascriptInterface public void locate(){ui.post(()->Main.this.locate());}
  /** Nastavení polohy, bez povolení nastavení appky. Po návratu se poloha zkusí znovu sama. */
  @JavascriptInterface public void locset(){ui.post(()->{try{startActivity(may()?new Intent(android.provider.Settings.ACTION_LOCATION_SOURCE_SETTINGS):new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,Uri.fromParts("package",getPackageName(),null)));znovu=true;}catch(ActivityNotFoundException e){}});}
  @JavascriptInterface public String locinfo(){return kde.popis();}
  @JavascriptInterface public void refresh(){ui.post(()->{if(may()&&kde.bezi==null)kde.zjisti(true);});}
  @JavascriptInterface public void notify(String t,String x,String id){Tip.show(Main.this,1,t,x,id);}
  @JavascriptInterface public void push(boolean on){ui.post(()->push0(on));}
  @JavascriptInterface public void here(boolean on){ui.post(()->here0(on));}
  @JavascriptInterface public void share(String t,String titul){ui.post(()->startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT,t),titul).putExtra(Intent.EXTRA_EXCLUDE_COMPONENTS,new ComponentName[]{getComponentName()})));}
  @JavascriptInterface public void targets(String c){Here.targets(Main.this,c);}
  @JavascriptInterface public String shared(){String t=shared;shared=null;return t;}
  /** Záloha nastavení a hlášení mimo WebView: kdyby se paměť stránky vyprázdnila, appka si ji odsud obnoví */
  @JavascriptInterface public void keep(String s){if(s!=null&&s.length()<400000)getSharedPreferences("zaloha",0).edit().putString("st",s).apply();}
  @JavascriptInterface public String kept(){return getSharedPreferences("zaloha",0).getString("st",null);}
  @JavascriptInterface public int version(){try{return getPackageManager().getPackageInfo(getPackageName(),0).versionCode;}catch(PackageManager.NameNotFoundException e){return Integer.MAX_VALUE;}}
  @JavascriptInterface public void ready(){ui.post(()->{ready=true;w.invalidate();((View)w.getParent()).invalidate();});}
  @JavascriptInterface public String opened(){String i=open;open=null;return i;}
  @JavascriptInterface public void done(){}}
 volatile String open;
 // Povolení po krocích: upozornění, poloha, a teprve potom poloha "vždy" (Android 11+ ji nedovolí žádat najednou)
 void here0(boolean on){if(!on){Here.plan(this,false);js("window.hereSet(false,1)");return;}
  if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},4);return;}
  if(!may()){requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},5);return;}
  if(!Here.may(this)){requestPermissions(new String[]{Manifest.permission.ACCESS_BACKGROUND_LOCATION},6);return;}
  boolean k=Tip.allowed(this);Here.plan(this,k);js("window.hereSet("+k+")");}
 void push0(boolean on){if(on&&Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},2);return;}boolean k=on&&Tip.allowed(this);Watch.plan(this,k);js("window.pushed("+k+(on?"":",1")+")");}
 /** Pivo z upozornění. Android může obrazovku hned po klepnutí vytvořit znovu, proto platí ještě 15 s po prvním použití, pak už ne. */
 /** Text sdílený z jiné appky, třeba pivo z Untappdu */
 volatile String shared;static String text(Intent i){if(!Intent.ACTION_SEND.equals(i.getAction()))return null;String t=i.getStringExtra(Intent.EXTRA_TEXT);return t==null||t.trim().isEmpty()?null:t.substring(0,Math.min(500,t.length()));}
 static String used="";static long usedAt;
 static String asked(Intent i){String p=i.getStringExtra("pivo");if(p==null||p.isEmpty())return null;String k=p+i.getLongExtra("kdy",0);long t=System.currentTimeMillis();if(!k.equals(used)){used=k;usedAt=t;}return t-usedAt<15000?p:null;}
 @Override protected void onNewIntent(Intent i){super.onNewIntent(i);setIntent(i);String sh=text(i);if(sh!=null){shared=sh;w.evaluateJavascript("window.sharedText?(sharedText("+Net.q(sh)+"),true):false",r->{if("true".equals(r))shared=null;});return;}String p=asked(i);if(p==null)return;open=p;w.evaluateJavascript("window.openItem?(openItem("+Net.q(p)+"),true):false",r->{if("true".equals(r))open=null;});}
 @Override public void onBackPressed(){w.evaluateJavascript("window.back()",r->{if(!"true".equals(r))finish();});}
 boolean znovu;long left;
 @Override protected void onPause(){super.onPause();left=System.currentTimeMillis();}
 @Override protected void onResume(){super.onResume();if(znovu){znovu=false;js("window.znovu&&znovu()");}else if(left>0&&System.currentTimeMillis()-left>300000)js("window.resumed&&resumed()");}
 boolean may(){return checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED;}
 void locate(){if(may())kde.zjisti(false);else requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},1);}
 @Override public void onRequestPermissionsResult(int r,String[] p,int[] g){if(r>=4&&r<=6){boolean k=r==5?may():g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED;if(k)here0(true);else js("window.hereSet(false)");return;}if(r==2){boolean k=g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED;if(k)push0(true);else js("window.pushed(false)");return;}if(r!=1)return;if(may())locate();else kde.o.nic("Bez povolení polohu nezjistím. Povol ji v nastavení, nebo vyber místo ručně.",false,false);}
}
