package cz.lovec.specialu;
public class MovesTest{static void ok(boolean b,String s){if(!b)throw new AssertionError(s);}
 public static void main(String[] a){double[] brno={49.195,16.607},vedle={49.197,16.610},praha={50.083,14.42};long t=1000000000000L,m=60000;
  ok(Math.abs(Moves.km(49.195,16.607,50.083,14.42)-184)<4,"km");
  ok(!Moves.settled(null,0,brno,t),"poprvé");ok(Moves.settled(vedle,t-15*m,brno,t),"stojí");ok(!Moves.settled(praha,t-15*m,brno,t),"jede");ok(!Moves.settled(brno,t-m,brno,t),"moc brzy");ok(!Moves.settled(brno,t-300*m,brno,t),"stará poloha");
  String s=Moves.remember("",brno,t+Moves.H,t);ok(Moves.quiet(s,vedle,t),"ticho tady");ok(!Moves.quiet(s,praha,t),"jinde ne");ok(!Moves.quiet(s,brno,t+2*Moves.H),"vyprší");
  for(int i=0;i<200;i++)s=Moves.remember(s,new double[]{48+i*.05,15},t+Moves.H,t);ok(s.split(";").length<=61,"neroste");ok(!Moves.quiet("",brno,t),"prázdno");ok(Moves.hour(10)&&!Moves.hour(21)&&!Moves.hour(3),"hodiny");ok(Moves.near("50.0,14.0;49.196,16.608",brno,1.5),"u hledaného");ok(!Moves.near("50.0,14.0",brno,1.5)&&!Moves.near("",brno,1.5),"není poblíž");System.out.println("moves OK");}}
