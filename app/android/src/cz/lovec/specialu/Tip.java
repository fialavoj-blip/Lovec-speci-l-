package cz.lovec.specialu;
import android.app.*;import android.content.*;
/** Upozornění na pivo. Klepnutí otevře appku rovnou na jeho detailu. */
final class Tip{
 static final String CH="tipy";
 static boolean allowed(Context c){NotificationManager m=c.getSystemService(NotificationManager.class);channel(m);return m.areNotificationsEnabled()&&m.getNotificationChannel(CH).getImportance()!=NotificationManager.IMPORTANCE_NONE;}
 static void channel(NotificationManager m){m.createNotificationChannel(new NotificationChannel(CH,"Tipy na piva",NotificationManager.IMPORTANCE_DEFAULT));}
 static void show(Context c,int nr,String title,String text,String id){NotificationManager m=c.getSystemService(NotificationManager.class);channel(m);
  Intent i=new Intent(c,Main.class).putExtra("pivo",id).putExtra("kdy",System.currentTimeMillis()).setAction("pivo."+id).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_SINGLE_TOP|Intent.FLAG_ACTIVITY_CLEAR_TOP);
  PendingIntent p=PendingIntent.getActivity(c,nr,i,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
  m.notify(nr,new Notification.Builder(c,CH).setSmallIcon(R.drawable.note).setColor(0xFFC4161C).setContentTitle(title).setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text)).setContentIntent(p).setAutoCancel(true).build());}
}
