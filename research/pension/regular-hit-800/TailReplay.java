import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.zip.GZIPOutputStream;

public final class TailReplay {
    private static final long RAW_SALT = 0x3D64A790237175EAL;
    private static final long SHORT_SALT = 0x10AF14B51D7180B3L;
    private static final long PICK_SALT = 0x6229D44E034A208FL;
    private static final int NONE = 65535;
    private static final int[] REUSE = {0,1,3,5,6,9};
    private static final int[] SEED_OFFSET = {0,104729,32452843,0,0};

    record Pool(int[] values,int attempts,int opposite) {}
    record Shortlist(int parent,int[] values) {}
    record Entry(int[] raw,int[] shortlists,int[] issued) {}
    record RawKey(int rule,int previous) {}
    record ShortKey(int raw,int rule,int other) {}

    static final class Bridge {
        final Object bridge;
        final Constructor<?> history;
        final Method generate, numbers, attempts, eligible;

        Bridge() throws ReflectiveOperationException {
            Class<?> b=Class.forName("StagedReplay$Bridge"),h=Class.forName("StagedReplay$History"),
                     p=Class.forName("StagedReplay$Pool");
            Constructor<?> constructor=b.getDeclaredConstructor();
            history=h.getDeclaredConstructor(int[].class,b);
            generate=StagedReplay.class.getDeclaredMethod("generate",int.class,h,int[].class,int.class,long.class,b);
            numbers=p.getDeclaredMethod("numbers");
            attempts=p.getDeclaredMethod("attempts");
            eligible=StagedReplay.class.getDeclaredMethod("eligible",int[].class,int[].class,int.class,int[].class);
            for (var item:List.of(constructor,history,generate,numbers,attempts,eligible)) item.setAccessible(true);
            bridge=constructor.newInstance();
        }

        Pool previousRaw(int rule,History h,int[] issued,int count,long seed) throws ReflectiveOperationException {
            Object pool=generate.invoke(null,rule,h.source,issued,count,seed,bridge);
            return new Pool((int[])numbers.invoke(pool),(int)attempts.invoke(pool),count==0?-1:issued[0]);
        }
    }

    static final class History {
        final Object source;
        final Set<Integer> winners = new HashSet<>();
        final int[] last16=new int[10], last26=new int[10], previous52=new int[10], last78=new int[10];
        final int[] decay=new int[10], gap=new int[10], tails=new int[100], following=new int[10];

        History(int[] past,Bridge b) throws ReflectiveOperationException {
            source=b.history.newInstance(past,b.bridge);
            Arrays.fill(gap,past.length);
            int last=past[past.length-1]%10;
            for (int i=0;i<past.length;i++) {
                int n=past[i], age=past.length-1-i, d=n%10;
                winners.add(n);
                if (age<16) last16[d]++;
                if (age<26) last26[d]++;
                else if (age<78) previous52[d]++;
                if (age<52) decay[d]+=age<13?4:age<26?2:1;
                if (age<78) {last78[d]++;tails[n%100]++;}
                gap[d]=age;
                if (age<156 && i>0 && past[i-1]%10==last) following[d]++;
            }
        }
    }

    private static int distance(int a,int b) {
        int difference=0;
        for(int i=0;i<6;i++,a/=10,b/=10) if (a%10!=b%10) difference++;
        return difference;
    }

    private static int chooseTail(List<Integer> digits,int[] history,SplittableRandom random) {
        int total=0;
        for (int d:digits) total+=history[d]+3;
        int cursor=random.nextInt(total);
        for (int d:digits) if ((cursor-=history[d]+3)<0) return d;
        throw new IllegalStateException();
    }

    private static Pool raw(int rule,History h,int[] issued,int count,long seed,Bridge b) throws ReflectiveOperationException {
        if (rule<REUSE.length) return b.previousRaw(REUSE[rule],h,issued,count,seed);
        int other=count==0?-1:issued[0], blocked=other<0?-1:other%10;
        var random=new SplittableRandom(seed^RAW_SALT);
        var deck=new ArrayList<Integer>();
        int strata=rule==6 || rule==9 ? 10:100;
        for (int d=0;d<strata;d++) if (d%10!=blocked) deck.add(d);
        Collections.shuffle(deck,new Random(seed^SHORT_SALT));
        int[] results=new int[250];
        var used=new HashSet<Integer>();
        int accepted=0,attempts=0;
        while (accepted<250 && attempts<20000) {
            int d=deck.get(accepted%deck.size()), n;
            if (rule==6) n=random.nextInt(100000)*10+d;
            else if (rule==7) n=random.nextInt(10000)*100+d;
            else if (rule==8) n=(d/10)*100000+random.nextInt(10000)*10+d%10;
            else {
                if (accepted>=2*deck.size()) d=chooseTail(deck,h.last78,random);
                n=random.nextInt(100000)*10+d;
            }
            attempts++;
            if ((other<0 || distance(n,other)>=3) && n!=other && !h.winners.contains(n) && used.add(n)) results[accepted++]=n;
        }
        return new Pool(Arrays.copyOf(results,accepted),attempts,other);
    }

    private static List<Integer> shuffled(int[] raw,long seed) {
        var list=new ArrayList<Integer>(raw.length);
        for (int n:raw) list.add(n);
        Collections.shuffle(list,new Random(seed^SHORT_SALT));
        return list;
    }

    private static List<Integer> fillSeats(List<ArrayDeque<Integer>> groups,int floor,double[] weight) {
        List<Integer> seats=new ArrayList<>(50);
        int[] used=new int[groups.size()];
        for (int i=0;i<floor;i++) for (int d=0;d<groups.size();d++) {
            if (!groups.get(d).isEmpty()) {seats.add(groups.get(d).removeFirst());used[d]++;}
        }
        while (seats.size()<50) {
            int chosen=-1;
            double priority=Double.NEGATIVE_INFINITY;
            for (int d=0;d<groups.size();d++) if (!groups.get(d).isEmpty()) {
                double score=weight[d]/(used[d]+1);
                if (score>priority) {priority=score;chosen=d;}
            }
            seats.add(groups.get(chosen).removeFirst());used[chosen]++;
        }
        return seats;
    }

    private static int[] compress(int[] raw,int rule,History h,int[] other,long seed) {
        var order=shuffled(raw,seed);
        if (rule==0) return order.stream().limit(50).mapToInt(Integer::intValue).toArray();
        if (rule==4 || rule==9) {
            var first=new LinkedHashSet<Integer>();
            if (rule==4) {
                boolean[] belongs=new boolean[100];
                for (int n:order) if (!belongs[n%100]) {belongs[n%100]=true;first.add(n);}
            } else {
                int[] low=new int[10],high=new int[10];
                Arrays.fill(low,-1);Arrays.fill(high,-1);
                for (int n:order) {
                    int d=n%10;
                    if (low[d]<0 || n/1000<low[d]/1000) low[d]=n;
                    if (high[d]<0 || n/1000>high[d]/1000) high[d]=n;
                }
                for (int d=0;d<10;d++) if (low[d]>=0) {first.add(low[d]);first.add(high[d]);}
            }
            first.addAll(order);
            return first.stream().limit(50).mapToInt(Integer::intValue).toArray();
        }
        Map<Integer,List<Integer>> grouped=new LinkedHashMap<>();
        for (int n:order) grouped.computeIfAbsent(n%10,d->new ArrayList<>()).add(n);
        var groups=new ArrayList<ArrayDeque<Integer>>(10);
        int[] opposing=new int[10];
        if (other!=null) for (int n:other) opposing[n%10]++;
        double[] weights=new double[grouped.size()];
        int i=0;
        for (var entry:grouped.entrySet()) {
            int digit=entry.getKey();
            List<Integer> group=entry.getValue();
            if (rule==5) {
                Set<Integer> front=new HashSet<>();
                var first=new ArrayList<Integer>();
                var reserve=new ArrayList<Integer>();
                for (int n:group) (front.add(n/1000)?first:reserve).add(n);
                first.addAll(reserve);group=first;
            }
            if (rule==6 || rule==8) group.sort(Comparator.comparingInt(n->(rule==6?-1:1)*h.tails[n%100]));
            groups.add(new ArrayDeque<>(group));
            weights[i++]=switch(rule) {
                case 2 -> h.last78[digit]+5;
                case 3 -> 25.0/(h.last78[digit]+5);
                case 7 -> 12.0/(opposing[digit]+2);
                default -> 1.0;
            };
        }
        int floor=rule==2 || rule==3 || rule==7 ? 2:0;
        return fillSeats(groups,floor,weights).stream().mapToInt(Integer::intValue).toArray();
    }

    private static int pick(int[] list,int[] issued,int count,int rule,History h,Bridge b,long seed)
            throws ReflectiveOperationException {
        int[] choices=new int[50], sizeByDigit=new int[10];
        int size=(int)b.eligible.invoke(null,list,issued,count,choices);
        if (size==0) return -1;
        var rnd=new Random(seed^PICK_SALT);
        for (int i=0;i<size;i++) sizeByDigit[choices[i]%10]++;
        if (rule==6) {
            int total=0;
            int[] weights=new int[size];
            for (int i=0;i<size;i++) {
                int n=choices[i];
                weights[i]=12+h.last78[n%10]+4*h.tails[n%100];
                total+=weights[i];
            }
            int target=rnd.nextInt(total);
            for (int i=0;i<size;i++) if ((target-=weights[i])<0) return choices[i];
        }
        int[] weights=new int[10];
        int total=0,best=-1;
        for (int d=0;d<10;d++) if (sizeByDigit[d]>0) {
            weights[d]=switch(rule) {
                case 1 -> 8+3*h.last16[d];
                case 2 -> 20+h.decay[d];
                case 3 -> 12+Math.min(h.gap[d],30);
                case 4 -> 16+Math.max(-8,2*h.last26[d]-h.previous52[d]);
                case 5 -> 10+4*h.following[d];
                case 7 -> 1+h.last78[d];
                default -> 1;
            };
            total+=weights[d];best=Math.max(best,weights[d]);
        }
        if (rule==7) {
            total=0;
            for (int d=0;d<10;d++) {
                weights[d]=weights[d]==best?1:0;total+=weights[d];
            }
        }
        int target=rnd.nextInt(total),chosen=-1;
        for (int d=0;d<10;d++) if ((target-=weights[d])<0) {chosen=d;break;}
        int ordinal=rnd.nextInt(sizeByDigit[chosen]);
        for (int i=0;i<size;i++) if (choices[i]%10==chosen && ordinal--==0) return choices[i];
        throw new IllegalStateException();
    }

    private static void writeNumbers(DataOutputStream out,int[] values) throws IOException {
        out.writeShort(values.length);
        for (int n:values) {out.writeByte(n>>>16);out.writeShort(n&65535);}
    }

    private static void context(DataOutputStream out,int round,int context,History h,Bridge b) throws Exception {
        boolean single=context>=3;
        long base=(0x145B2L+round*1000003L+SEED_OFFSET[context])*32;
        var rawIndex=new HashMap<RawKey,Integer>();
        var shortIndex=new HashMap<ShortKey,Integer>();
        var original=new ArrayList<Pool>();
        var compressed=new ArrayList<Shortlist>();
        var entries=new ArrayList<Entry>();
        for (int id=1;id<=800;id++) {
            int source=(id-1)/80,compression=(id-1)%80/8,mode=(id-1)%8;
            int[] rawIds={NONE,NONE},shortIds={NONE,NONE},issued=new int[10];
            int count=0;
            for (int slot=0;slot<(single?1:10);slot++) {
                int type=slot%2,opposing=shortIds[1-type];
                long rawSeed=base+(single?context-3:slot)+1;
                if (shortIds[type]==NONE) {
                    var key=new RawKey(source,count==0?-1:issued[0]);
                    Integer poolId=rawIndex.get(key);
                    if (poolId==null) {
                        poolId=original.size();
                        rawIndex.put(key,poolId);
                        original.add(raw(source,h,issued,count,rawSeed,b));
                    }
                    rawIds[type]=poolId;
                    var pool=original.get(poolId);
                    if (pool.values().length<250) break;
                    var shortKey=new ShortKey(poolId,compression,compression==7?opposing:NONE);
                    Integer shortId=shortIndex.get(shortKey);
                    if (shortId==null) {
                        shortId=compressed.size();
                        shortIndex.put(shortKey,shortId);
                        int[] other=opposing==NONE?null:compressed.get(opposing).values();
                        compressed.add(new Shortlist(poolId,compress(pool.values(),compression,h,other,rawSeed)));
                    }
                    shortIds[type]=shortId;
                }
                int n=pick(compressed.get(shortIds[type]).values(),issued,count,mode,h,b,single?rawSeed:rawSeed+16);
                if (n<0) break;
                issued[count++]=n;
            }
            entries.add(new Entry(rawIds,shortIds,Arrays.copyOf(issued,count)));
        }
        out.writeShort(round);out.writeByte(context);
        out.writeShort(original.size());
        for (Pool p:original) {out.writeInt(p.opposite());out.writeShort(p.attempts());writeNumbers(out,p.values());}
        out.writeShort(compressed.size());
        for (Shortlist s:compressed) {out.writeShort(s.parent());writeNumbers(out,s.values());}
        for (Entry e:entries) {
            for (int i=0;i<(single?1:2);i++) {out.writeShort(e.raw()[i]);out.writeShort(e.shortlists()[i]);}
            writeNumbers(out,e.issued());
        }
    }

    private static byte[] round(int r,int[] all) throws Exception {
        var bridge=new Bridge();
        var h=new History(Arrays.copyOf(all,r-1),bridge);
        var bytes=new ByteArrayOutputStream(600_000);
        try(var out=new DataOutputStream(bytes)) {
            for (int i=0;i<5;i++) context(out,r,i,h,bridge);
        }
        return bytes.toByteArray();
    }

    public static void main(String[] args) throws Exception {
        var lines=Files.readAllLines(Path.of(args[0]));
        if (lines.size()!=344 || !lines.getFirst().equals("round\tgroup\tnumber")) throw new IOException("회차 입력 형식 오류");
        int[] all=new int[343];
        for (int i=1;i<=343;i++) {
            var row=lines.get(i).split("\t");
            if (Integer.parseInt(row[0])!=i) throw new IOException("회차 순서 오류");
            all[i-1]=Integer.parseInt(row[2]);
        }
        try (var workers=Executors.newFixedThreadPool(3);
             var out=new GZIPOutputStream(Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW),262144)) {
            var queue=new ArrayDeque<Future<byte[]>>();
            for (int i=157;i<=162;i++) {int r=i;queue.add(workers.submit(()->round(r,all)));}
            for (int r=157;r<=341;r++) {
                out.write(queue.remove().get());
                int next=r+6;
                if (next<=341) queue.add(workers.submit(()->round(next,all)));
                if ((r-156)%25==0) System.out.println("후보 생성 고정 완료 "+r+"회");
            }
        }
    }
}
