package cz.lovec.specialu;
import java.io.*;import java.net.*;import java.util.*;
/** Stahování jen z povolených webů. */
final class Net{
 static final Set<String> HOSTS=new HashSet<>(Arrays.asList("www.pivnidenicek.cz","www.beershop.cz","raw.githubusercontent.com"));
 static String q(String s){return s==null?"null":org.json.JSONObject.quote(s).replace("\u2028","\\u2028").replace("\u2029","\\u2029");}
 static boolean ok(URL u){return "https".equals(u.getProtocol())&&HOSTS.contains(u.getHost());}
 // Přesměrování sledujeme ručně, aby požadavek nikdy neopustil povolené weby
 static String fetch(String url){try{URL u=new URL(url);for(int hop=0;hop<4;hop++){if("http".equals(u.getProtocol()))u=new URL("https",u.getHost(),u.getFile());if(!ok(u))return null;
   HttpURLConnection c=(HttpURLConnection)u.openConnection();try{c.setInstanceFollowRedirects(false);c.setConnectTimeout(12000);c.setReadTimeout(20000);c.setRequestProperty("User-Agent","LovecSpecialu/4.0 (Android)");
    int k=c.getResponseCode();if(k>=300&&k<400){String l=c.getHeaderField("Location");if(l==null)return null;u=new URL(u,l);continue;}if(k!=200)return null;
    ByteArrayOutputStream o=new ByteArrayOutputStream();byte[] b=new byte[16384];try(InputStream i=c.getInputStream()){int n;while((n=i.read(b))>0){o.write(b,0,n);if(o.size()>12000000)return null;}}return o.toString("UTF-8");
   }finally{c.disconnect();}}return null;}catch(Exception e){return null;}}
}
