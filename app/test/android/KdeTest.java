package cz.lovec.specialu;
import static org.junit.Assert.*;import static org.robolectric.Shadows.shadowOf;
import android.Manifest;import android.app.Application;import android.location.*;import android.os.*;
import java.time.Duration;import java.util.*;
import org.junit.*;import org.junit.runner.RunWith;import org.robolectric.*;import org.robolectric.annotation.Config;import org.robolectric.shadows.*;
/** Poloha: co a kdy se člověk dozví. Zápis odpovědi: "poloha 50.03 ticho|nahlas min" nebo "nic ticho|nahlas dal|konec text" */
@RunWith(RobolectricTestRunner.class) @Config(sdk=34,manifest=Config.NONE)
public class KdeTest{
 final Application app=RuntimeEnvironment.getApplication();final LocationManager m=(LocationManager)app.getSystemService("location");final ShadowLocationManager s=shadowOf(m);
 final List<String> r=new ArrayList<>();int mereni;
 final Kde kde=new Kde(app,new Handler(Looper.getMainLooper()),new Kde.Odpoved(){
  public void mereni(){mereni++;}
  public void poloha(double la,double lo,boolean q,int min){r.add("poloha "+la+(q?" ticho ":" nahlas ")+min);}
  public void nic(String t,boolean q,boolean dal){r.add("nic"+(q?" ticho":" nahlas")+(dal?" dal ":" konec ")+t);}});
 @Before public void pred(){SystemClock.setCurrentTimeMillis(1_800_000_000_000L);shadowOf(Looper.getMainLooper()).idleFor(Duration.ofDays(3));shadowOf(app).grantPermissions(Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION);
  s.setLocationEnabled(true);zdroje("gps","network");}
 void zdroje(String... z){for(String p:List.of("gps","network","fused"))s.setProviderEnabled(p,Arrays.asList(z).contains(p));}
 void cas(double sek){shadowOf(Looper.getMainLooper()).idleFor(Duration.ofMillis((long)(sek*1000)));}
 Location l(String p,double la,long min){Location l=new Location(p);l.setLatitude(la);l.setLongitude(14.37);l.setAccuracy(20);l.setTime(System.currentTimeMillis()-min*60000);l.setElapsedRealtimeNanos(SystemClock.elapsedRealtimeNanos()-min*60_000_000_000L);return l;}
 void stara(String p,double la,long min){s.setLastKnownLocation(p,l(p,la,min));}
 @Test public void cerstvaStaciHned(){stara("network",50.1,1);kde.zjisti(false);cas(0);assertEquals(List.of("poloha 50.1 nahlas -1"),r);assertNull(kde.bezi);cas(90);assertEquals(1,r.size());assertEquals(1,mereni);}
 @Test public void staraHnedAPakZpresni(){stara("gps",50.1,40);kde.zjisti(false);assertEquals(List.of("poloha 50.1 nahlas 40"),r);cas(5);s.simulateLocation(l("network",50.2,0));cas(0);assertEquals("poloha 50.2 ticho -1",r.get(1));cas(90);assertEquals(2,r.size());assertTrue(kde.pokus,kde.pokus.startsWith("network za 5 s"));}
 @Test public void staraHnedAZadnaDalsi(){zdroje("gps");stara("gps",50.1,40);kde.zjisti(false);cas(61);assertEquals(2,r.size());assertTrue(r.get(1),r.get(1).startsWith("nic ticho konec"));assertTrue(r.get(1).contains("jen GPS"));assertNull(kde.bezi);}
 @Test public void vcerejsiAzPoDvanacti(){stara("gps",50.1,600);kde.zjisti(false);cas(11);assertEquals(0,r.size());cas(2);assertEquals(List.of("poloha 50.1 nahlas 600"),r);cas(20);s.simulateLocation(l("gps",50.3,0));cas(0);assertEquals("poloha 50.3 ticho -1",r.get(1));}
 @Test public void bezPoslednihoOdpoviAHledaDal(){stara("gps",50.1,3000);kde.zjisti(false);cas(13);assertEquals(1,r.size());assertTrue(r.get(0),r.get(0).startsWith("nic nahlas dal"));cas(30);s.simulateLocation(l("gps",50.3,0));cas(0);assertEquals("poloha 50.3 ticho -1",r.get(1));}
 @Test public void rychlaOdpoved(){kde.zjisti(false);cas(3);s.simulateLocation(l("network",50.4,0));cas(0);assertEquals(List.of("poloha 50.4 nahlas -1"),r);cas(90);assertEquals(1,r.size());}
 @Test public void vypnutaPoloha(){s.setLocationEnabled(false);stara("gps",50.1,40);kde.zjisti(false);cas(90);assertEquals(1,r.size());assertTrue(r.get(0),r.get(0).startsWith("nic nahlas konec Telefon má vypnutou polohu"));}
 @Test public void tichaNikdyNemluviNahlas(){stara("gps",50.1,600);kde.zjisti(true);cas(20);assertEquals(0,r.size());assertEquals(0,mereni);cas(50);assertEquals(1,r.size());assertTrue(r.get(0).startsWith("nic ticho konec"));r.clear();stara("gps",50.1,30);kde.zjisti(true);assertEquals(List.of("poloha 50.1 ticho 30"),r);}
 @Test public void druheKlepnutiZrusiPrvni(){kde.zjisti(true);cas(5);kde.zjisti(false);cas(8);assertEquals(0,r.size());cas(5);assertEquals(1,r.size());s.simulateLocation(l("gps",50.5,0));cas(0);assertEquals(2,r.size());cas(90);assertEquals(2,r.size());}
 @Test public void zavrenaAppkaNemeri(){kde.zjisti(false);kde.stop();cas(90);assertEquals(0,r.size());}
 @Test public void popisBezSouradnic(){stara("gps",50.1,1);kde.zjisti(false);String t=kde.popis();assertTrue(t,t.contains("povolení přesné, zdroje "));assertTrue(t,t.contains("gps")&&t.contains("poslední známá"));assertFalse(t,t.contains("50.")||t.contains("14.37"));}
 @Test @Config(sdk=28) public void staryAndroid(){assertTrue(Kde.zdroje(m).contains("fused"));kde.zjisti(false);cas(3);s.simulateLocation(l("network",50.4,0));cas(0);assertEquals(List.of("poloha 50.4 nahlas -1"),r);}
}
