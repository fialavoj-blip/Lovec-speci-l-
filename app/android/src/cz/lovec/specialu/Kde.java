package cz.lovec.specialu;
import android.Manifest;import android.content.Context;import android.content.pm.PackageManager;import android.location.*;import android.os.*;import java.util.*;
/**
 * Kde jsem. Nikdy nenechá člověka čekat na dokonalou polohu:
 *  1. poslední známou polohu do 2 hodin pošle hned a zpřesní ji na pozadí,
 *  2. bez ní odpoví nejpozději za 12 s: polohou starou až den, nebo že hledá dál a místo jde zatím vybrat ručně,
 *  3. měří celkem minutu, protože GPS uvnitř budovy nebo po delší pauze dřív odpovědět nemusí.
 * Po první odpovědi už chodí všechno potichu (ticho = true). Test: test/android/KdeTest.java
 */
final class Kde{
 static final long MIN=60000L,CERSTVA=2*MIN,HNED=120*MIN,DEN=24*60*MIN,ODPOVED=12000,KONEC=60000;
 interface Odpoved{
  void mereni();
  /** min = stáří polohy v minutách, když se ještě zpřesňuje; -1 = konečná */
  void poloha(double la,double lo,boolean ticho,int min);
  /** dal = ještě hledám */
  void nic(String proc,boolean ticho,boolean dal);}
 final Context c;final Handler ui;final Odpoved o;LocationListener bezi;String pokus="zatím nic";
 Kde(Context c,Handler ui,Odpoved o){this.c=c;this.ui=ui;this.o=o;}
 LocationManager lm(){return (LocationManager)c.getSystemService(Context.LOCATION_SERVICE);}
 boolean ma(String p){return c.checkSelfPermission(p)==PackageManager.PERMISSION_GRANTED;}
 /** Stáří podle doby od startu telefonu, takže nevadí špatně nastavené hodiny */
 static long stari(Location l){return Math.max(0,(SystemClock.elapsedRealtimeNanos()-l.getElapsedRealtimeNanos())/1000000L);}
 static boolean zapnuta(LocationManager m){return Build.VERSION.SDK_INT>=28?m.isLocationEnabled():m.isProviderEnabled("gps")||m.isProviderEnabled("network");}
 /** Zdroje polohy. "fused" (spojená poloha) Android 8 až 11 v seznamu neukazuje, ale obvykle ho umí. */
 static List<String> zdroje(LocationManager m){List<String> z=new ArrayList<>(m.getProviders(true));if(!z.contains("fused"))z.add("fused");return z;}
 void stop(){if(bezi!=null){lm().removeUpdates(bezi);bezi=null;}}
 void zjisti(final boolean ticho){
  stop();if(!ticho)o.mereni();final long od=SystemClock.elapsedRealtime();
  try{final LocationManager m=lm();
   if(!zapnuta(m)){pokus="poloha v telefonu vypnutá";o.nic("Telefon má vypnutou polohu. Zapni ji, nebo vyber místo ručně.",ticho,false);return;}
   final List<String> z=zdroje(m);Location l=null;
   for(String p:z)try{Location x=m.getLastKnownLocation(p);if(x!=null&&(l==null||x.getElapsedRealtimeNanos()>l.getElapsedRealtimeNanos()))l=x;}catch(SecurityException|IllegalArgumentException e){}
   final Location stara=l;final long a=l==null?Long.MAX_VALUE:stari(l);
   if(a<CERSTVA){pokus="poslední známá poloha, "+l.getProvider();posli(l,ticho,-1);return;}
   final boolean hned=a<HNED;
   final LocationListener ja=new LocationListener(){
    public void onLocationChanged(Location x){if(bezi!=this)return;stop();pokus=x.getProvider()+" za "+(SystemClock.elapsedRealtime()-od+500)/1000+" s";posli(x,ticho||hned||SystemClock.elapsedRealtime()-od>=ODPOVED,-1);}
    public void onProviderEnabled(String p){}public void onProviderDisabled(String p){}public void onStatusChanged(String p,int s,Bundle b){}};
   bezi=ja;int n=0;
   // S přibližnou polohou některé telefony GPS odmítnou, ostatní zdroje ale fungují dál
   for(String p:z)if(!p.equals("passive"))try{m.requestLocationUpdates(p,0,0,ja,Looper.getMainLooper());n++;}catch(SecurityException|IllegalArgumentException e){}
   if(hned)posli(stara,ticho,(int)(a/MIN));
   if(n==0){stop();pokus="žádný zdroj polohy";o.nic(rada(z),ticho||hned,false);return;}
   if(!ticho&&!hned)ui.postDelayed(()->{if(bezi!=ja)return;if(stara!=null&&stari(stara)<DEN)posli(stara,false,(int)(stari(stara)/MIN));else o.nic("Polohu zatím nemám, hledám ji dál. Mezitím můžeš vybrat místo ručně.",false,true);},ODPOVED);
   ui.postDelayed(()->{if(bezi!=ja)return;stop();pokus="nic za "+KONEC/1000+" s";o.nic(rada(z),true,false);},KONEC);
  }catch(RuntimeException e){stop();pokus="chyba "+e.getClass().getSimpleName();o.nic("Polohu se nepodařilo zjistit. Vyber místo ručně.",ticho,false);}}
 void posli(Location l,boolean ticho,int min){o.poloha(l.getLatitude(),l.getLongitude(),ticho,min);}
 /** Bez sítě (Wi-Fi a vysílače) zbývá jen GPS a ta přes střechu nevidí. To je nejčastější důvod, proč telefon polohu "má povolenou", ale nedá. */
 static String rada(List<String> z){return z.contains("network")?"Telefon polohu neposlal. Zkus to u okna nebo venku, nebo vyber místo ručně.":"Telefon polohu neposlal. Má zapnutou jen GPS, a ta uvnitř budovy nefunguje. V nastavení polohy zapni i zpřesnění přes Wi-Fi a mobilní síť, nebo vyber místo ručně.";}
 /** Pro hlášení chyby: jak na tom telefon s polohou je. Souřadnice tu nikdy nejsou. */
 String popis(){List<String> z;try{z=lm().getProviders(true);}catch(RuntimeException e){z=Collections.emptyList();}
  return Build.MANUFACTURER+" "+Build.MODEL+", Android "+Build.VERSION.RELEASE+", povolení "+(ma(Manifest.permission.ACCESS_FINE_LOCATION)?"přesné":ma(Manifest.permission.ACCESS_COARSE_LOCATION)?"přibližné":"žádné")+", zdroje "+(z.isEmpty()?"žádné":String.join("+",z))+", naposledy: "+pokus;}
}
