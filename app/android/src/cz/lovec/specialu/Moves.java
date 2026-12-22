package cz.lovec.specialu;
/** Rozhodnutí "jsi tady": čistá logika bez Androidu, aby šla testovat (test/MovesTest.java). */
final class Moves{
 static final double STAY=0.7,AREA=2.0;static final int MAX_DAY=2;static final long H=3600000L;
 static double km(double a,double b,double c,double d){double p=Math.PI/180,x=Math.pow(Math.sin((c-a)*p/2),2)+Math.cos(a*p)*Math.cos(c*p)*Math.pow(Math.sin((d-b)*p/2),2);return 12742*Math.asin(Math.sqrt(x));}
 /** Zastavil se? Předchozí kontrola byla 5 až 90 minut zpět a skoro na stejném místě. Projíždějícího nerušíme. */
 static boolean settled(double[] prev,long prevT,double[] now,long t){return prev!=null&&t-prevT>=5*60000L&&t-prevT<=90*60000L&&km(prev[0],prev[1],now[0],now[1])<=STAY;}
 /** areas: "lat,lon,do;..." místa, kde už jsme byli a do kdy tam mlčíme */
 static boolean quiet(String areas,double[] p,long t){for(String s:areas.split(";")){String[] a=s.split(",");if(a.length==3&&Long.parseLong(a[2])>t&&km(Double.parseDouble(a[0]),Double.parseDouble(a[1]),p[0],p[1])<AREA)return true;}return false;}
 static String remember(String areas,double[] p,long until,long t){StringBuilder o=new StringBuilder(p[0]+","+p[1]+","+until);int n=1;for(String s:areas.split(";")){String[] a=s.split(",");if(a.length==3&&Long.parseLong(a[2])>t&&n++<60)o.append(';').append(s);}return o.toString();}
 /** Je do dosahu některé hledané místo? cile: "lat,lon;lat,lon" */
 static boolean near(String cile,double[] p,double kmMax){for(String s:cile.split(";")){int i=s.indexOf(',');if(i>0&&km(Double.parseDouble(s.substring(0,i)),Double.parseDouble(s.substring(i+1)),p[0],p[1])<=kmMax)return true;}return false;}
 /** Společný strop všech upozornění: nejvýš 3 denně. Běžné tipy smějí vyčerpat jen 2 a mají rozestup 2 hodiny, takže na hledané pivo vždy zbude místo (rozestup 30 minut). */
 static boolean allow(int today,long last,long t,boolean wish){return today<(wish?3:2)&&t-last>=(wish?30*60000L:2*H);}
 static boolean hour(int h){return h>=10&&h<21;}
}
