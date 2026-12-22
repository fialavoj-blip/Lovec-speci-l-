package cz.lovec.specialu;
import android.app.job.*;import android.content.*;import android.os.*;import android.webkit.*;import java.util.concurrent.*;
/** Hlídání na pozadí: několikrát denně spustí tutéž logiku jako appka (index.html#watch). Kdy a co poslat, rozhoduje app.js. */
public class Watch extends JobService{
 WebView w;ExecutorService net;JobParameters job;final Handler ui=new Handler(Looper.getMainLooper());
 static void plan(Context c,boolean on){JobScheduler s=c.getSystemService(JobScheduler.class);if(!on){s.cancel(1);return;}if(s.getPendingJob(1)!=null)return;
  s.schedule(new JobInfo.Builder(1,new ComponentName(c,Watch.class)).setPeriodic(3*3600000L).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());}
 @Override public boolean onStartJob(JobParameters p){if(!Tip.allowed(this)||today().equals(getSharedPreferences("tip",0).getString("den",""))||!allow(false))return false;job=p;if(open("#watch"))return true;job=null;return false;}
 /** Spustí logiku appky bez obrazovky; stránka skončí voláním Android.done() */
 boolean open(String hash){net=Executors.newSingleThreadExecutor();Net.dir=getCacheDir();
  try{w=new WebView(this);}catch(RuntimeException e){net.shutdownNow();return false;}
  WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);w.addJavascriptInterface(new Bridge(),"Android");w.setWebViewClient(new WebViewClient(){@Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail d){ui.post(Watch.this::end);return true;}});w.loadUrl("file:///android_asset/index.html"+hash);
  ui.postDelayed(this::end,8*60000L);return true;}
 @Override public boolean onStopJob(JobParameters p){job=null;end();return false;}
 /** Druhá pojistka, že přijde nejvýš jedno upozornění denně */
 static String today(){return java.time.LocalDate.now().toString();}
 void end(){ui.removeCallbacksAndMessages(null);if(net!=null)net.shutdownNow();if(w!=null){w.destroy();w=null;}if(job!=null){jobFinished(job,false);job=null;}}
 boolean allow(boolean wish){SharedPreferences s=getSharedPreferences("tip",0);return Moves.allow(today().equals(s.getString("denV",""))?s.getInt("vsech",0):0,s.getLong("posl",0),System.currentTimeMillis(),wish);}
 void count(){SharedPreferences s=getSharedPreferences("tip",0);int n=today().equals(s.getString("denV",""))?s.getInt("vsech",0):0;s.edit().putString("denV",today()).putInt("vsech",n+1).putLong("posl",System.currentTimeMillis()).commit();}
 String place(){return "null";}
 void wish(String t,String x,String id){}
 void remember(String id){getSharedPreferences("tip",0).edit().putLong("p:"+id,System.currentTimeMillis()).commit();}
 void tell(String t,String x,String id){getSharedPreferences("tip",0).edit().putString("den",today()).commit();if(!allow(false))return;count();remember(id);Tip.show(this,1,t,x,id);}
 class Bridge{
  @JavascriptInterface public void load(int id,String url){net.execute(()->{String r="window.got("+id+","+Net.q(Net.fetch(url))+")";ui.post(()->{if(w!=null)w.evaluateJavascript(r,null);});});}
  @JavascriptInterface public void notify(String t,String x,String id){ui.post(()->{if(job!=null)tell(t,x,id);});}
  @JavascriptInterface public void notifyWant(String t,String x,String id){ui.post(()->{if(job!=null)wish(t,x,id);});}
  @JavascriptInterface public void targets(String c){Here.targets(Watch.this,c);}
  @JavascriptInterface public String place(){return Watch.this.place();}
  /** Historie odeslaných tipů {id: čas}. Drží ji Android, localStorage se při rychlém konci úlohy nemusí stihnout uložit. */
  @JavascriptInterface public String sent(){org.json.JSONObject o=new org.json.JSONObject();try{for(java.util.Map.Entry<String,?> e:getSharedPreferences("tip",0).getAll().entrySet())if(e.getKey().startsWith("p:"))o.put(e.getKey().substring(2),e.getValue());}catch(org.json.JSONException x){}return o.toString();}
  @JavascriptInterface public void done(){ui.post(Watch.this::end);}}
}
