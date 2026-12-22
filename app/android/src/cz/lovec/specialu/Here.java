package cz.lovec.specialu;
import android.Manifest;import android.app.job.*;import android.content.*;import android.content.pm.PackageManager;import android.location.*;import android.os.*;import java.util.*;
/** "Všiml jsem si, že jsi tady": zhruba po čtvrthodině se podívá na přibližnou polohu. Až když se člověk někde zastaví, spustí stránku (#here), která vybere tip z okolí. Poloha neopouští telefon. */
public class Here extends Watch{
 static final long EVERY=15*60000L;double[] at;boolean full;LocationListener wait;
 static boolean may(Context c){return c.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED&&(Build.VERSION.SDK_INT<29||c.checkSelfPermission(Manifest.permission.ACCESS_BACKGROUND_LOCATION)==PackageManager.PERMISSION_GRANTED);}
 static void plan(Context c,boolean on){JobScheduler s=c.getSystemService(JobScheduler.class);if(!on){s.cancel(2);c.getSharedPreferences("here",0).edit().remove("kde").remove("mista").remove("cileTicho").commit();return;}if(s.getPendingJob(2)==null)s.schedule(new JobInfo.Builder(2,new ComponentName(c,Here.class)).setPeriodic(EVERY).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());}
 /** Místa s pivem, které si člověk přeje. Změna seznamu zruší dřívější mlčení. */
 static void targets(Context c,String cile){SharedPreferences s=c.getSharedPreferences("here",0);if(!cile.equals(s.getString("cile","")))s.edit().putString("cile",cile).remove("cileTicho").commit();}
 SharedPreferences mem(){return getSharedPreferences("here",0);}
 @Override public boolean onStartJob(JobParameters p){if(!Tip.allowed(this)||!may(this)||!Moves.hour(Calendar.getInstance().get(Calendar.HOUR_OF_DAY)))return false;
  if(plno()&&mem().getString("cile","").isEmpty())return false;job=p;where();return true;}
 boolean plno(){return today().equals(mem().getString("den",""))&&mem().getInt("kolik",0)>=Moves.MAX_DAY;}
 /** Přibližná poloha bez zapínání GPS: poslední známá do 3 minut, jinak dotaz na síť nejdéle 40 s */
 void where(){LocationManager m=getSystemService(LocationManager.class);Location best=null;try{List<String> on=m.getProviders(true);
   for(String s:on){Location l=m.getLastKnownLocation(s);if(l!=null&&(best==null||l.getTime()>best.getTime()))best=l;}
   if(best!=null&&System.currentTimeMillis()-best.getTime()<180000){got(best);return;}
   String s=on.contains("fused")?"fused":on.contains("network")?"network":null;if(s==null){end();return;}
   wait=new LocationListener(){public void onLocationChanged(Location l){off();got(l);}public void onProviderEnabled(String q){}public void onProviderDisabled(String q){}public void onStatusChanged(String q,int a,Bundle b){}};
   m.requestLocationUpdates(s,0,0,wait,Looper.getMainLooper());ui.postDelayed(this::end,40000);
  }catch(SecurityException|IllegalArgumentException e){end();}}
 void off(){if(wait!=null){getSystemService(LocationManager.class).removeUpdates(wait);wait=null;}}
 void got(Location l){ui.removeCallbacksAndMessages(null);long t=System.currentTimeMillis();double[] now={l.getLatitude(),l.getLongitude()};SharedPreferences s=mem();String[] o=s.getString("kde","").split(",");
  double[] prev=o.length==3?new double[]{Double.parseDouble(o[0]),Double.parseDouble(o[1])}:null;long pt=prev==null?0:Long.parseLong(o[2]);
  s.edit().putString("kde",now[0]+","+now[1]+","+t).commit();
  // Tip z okolí až po zastavení; hledané pivo připomeneme i cestou kolem
  full=!plno()&&allow(false)&&Moves.settled(prev,pt,now,t)&&!Moves.quiet(s.getString("mista",""),now,t);
  boolean cil=allow(true)&&Moves.near(s.getString("cile",""),now,1.5)&&!Moves.quiet(s.getString("cileTicho",""),now,t);
  if(!full&&!cil){end();return;}at=now;if(full)area(24);if(cil)wishQuiet(2);if(!open("#here"))end();}
 void wishQuiet(int hours){long t=System.currentTimeMillis();mem().edit().putString("cileTicho",Moves.remember(mem().getString("cileTicho",""),at,t+hours*Moves.H,t)).commit();}
 @Override void wish(String t,String x,String id){if(!allow(true))return;count();wishQuiet(20);remember(id.replaceAll("@.*",""));Tip.show(this,3,t,x,id);}
 /** Na tomhle místě teď mlčíme: den, když nic nemáme, týden po odeslaném tipu */
 void area(int hours){long t=System.currentTimeMillis();mem().edit().putString("mista",Moves.remember(mem().getString("mista",""),at,t+hours*Moves.H,t)).commit();}
 @Override void end(){off();super.end();}
 @Override String place(){return at==null?"null":"["+at[0]+","+at[1]+","+full+"]";}
 @Override void tell(String t,String x,String id){if(!allow(false))return;count();int n=today().equals(mem().getString("den",""))?mem().getInt("kolik",0):0;mem().edit().putString("den",today()).putInt("kolik",n+1).commit();area(7*24);
  remember(id.replaceAll("@.*",""));Tip.show(this,2,t,x,id);}
}
