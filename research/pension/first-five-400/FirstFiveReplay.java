import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.IntUnaryOperator;
import java.util.zip.GZIPOutputStream;

public final class FirstFiveReplay {
    private static final int[] PLACE = {100000,10000,1000,100,10,1};
    private static final int[] REUSED = {2,4,10,13,17};
    private static final long RAW_SALT=0x3D64A790237175EAL, SHORT_SALT=0x10AF14B51D7180B3L, PICK_SALT=0x6229D44E034A208FL;

    private record Pool(int[] values, int attempts) {}

    private static final class GridBridge {
        final Constructor<?> history;
        final Method generate, numbers, attempts;

        GridBridge() throws ReflectiveOperationException {
            Class<?> h=Class.forName("GridReplay$History"), p=Class.forName("GridReplay$Pool");
            history=h.getDeclaredConstructor(int[].class);
            generate=GridReplay.class.getDeclaredMethod("generate",int.class,h,int[].class,int.class,long.class);
            numbers=p.getDeclaredMethod("numbers");
            attempts=p.getDeclaredMethod("attempts");
            for (var member:List.of(history,generate,numbers,attempts)) member.setAccessible(true);
        }

        Pool prepare(int rule, History h,int[] issued,int size,long seed) throws ReflectiveOperationException {
            Object pool=generate.invoke(null,rule,h.reusedHistory,issued,size,seed);
            return new Pool((int[])numbers.invoke(pool),(int)attempts.invoke(pool));
        }
    }

    private static int digit(int n,int pos) {return n/PLACE[pos]%10;}
    private static int distance(int a,int b) {
        int gap=0;
        for (int p=0;p<6;p++,a/=10,b/=10) if (a%10!=b%10) gap++;
        return gap;
    }
    private static boolean compatible(int n,int other) {
        return other<0 || n%10!=other%10 && distance(n,other)>=3;
    }
    private static boolean contains(int[] issued,int size,int n) {
        for (int i=0;i<size;i++) if (issued[i]==n) return true;
        return false;
    }

    private static final class History {
        final Object reusedHistory;
        final int[] past,recent;
        final Set<Integer> winners=new HashSet<>();
        final int[][] weights=new int[6][10];
        final int[] suffixCounts=new int[100];
        final List<int[]> repeatedPairs=new ArrayList<>();

        History(int[] before, GridBridge bridge) throws ReflectiveOperationException {
            past=before;
            recent=Arrays.copyOfRange(before,before.length-26,before.length);
            reusedHistory=bridge.history.newInstance((Object)before);
            for (int[] row:weights) Arrays.fill(row,24);
            for (int i=0;i<before.length;i++) {
                int n=before[i], age=before.length-1-i;
                winners.add(n);
                if (age>=156) continue;
                suffixCounts[n%100]++;
                for (int p=0;p<6;p++) {
                    int d=digit(n,p);
                    weights[p][d]+=age<16?4:age<52?2:1;
                    for (int q=p+1;q<6;q++)
                        if (d==digit(n,q)) repeatedPairs.add(new int[]{p,q,d});
                }
            }
        }
    }

    private static int weightDraw(int[] w,SplittableRandom random) {
        int total=0;
        for (int value:w) total+=value;
        int draw=random.nextInt(total);
        for (int i=0;i<w.length;i++) {
            draw-=w[i];
            if (draw<0) return i;
        }
        throw new IllegalStateException();
    }

    private static Pool generate(int rule,History h,int[] issued,int size,long seed,GridBridge bridge)
        throws ReflectiveOperationException {
        if (rule<REUSED.length) return bridge.prepare(REUSED[rule],h,issued,size,seed);
        var random=new SplittableRandom(seed^RAW_SALT);
        long start=0,step=1;
        if (rule==5) {
            start=random.nextInt(1_000_000);
            do {step=random.nextInt(1,1_000_000);} while (step%2==0 || step%5==0);
        }
        var seen=new HashSet<Integer>();
        int[] raw=new int[250];
        int attempts=0,count=0,paired=0,opposite=size==0?-1:issued[size-1];
        while (count<250 && attempts<20000) {
            int trial=attempts++, n;
            if (rule==5) {
                n=(int)((start+step*trial)%1_000_000);
            } else if (rule==6 && trial%2==1) {
                n=0;
                for (int[] row:h.weights) n=n*10+weightDraw(row,random);
            } else if (rule==9) {
                if (trial%2==0) {paired=random.nextInt(1_000_000);n=paired;}
                else n=999999-paired;
            } else {
                n=random.nextInt(1_000_000);
                if (rule==7) {
                    int[] pair=h.repeatedPairs.get(random.nextInt(h.repeatedPairs.size()));
                    n+=(pair[2]-digit(n,pair[0]))*PLACE[pair[0]]+(pair[2]-digit(n,pair[1]))*PLACE[pair[1]];
                }
            }
            if (!compatible(n,opposite) || h.winners.contains(n) || contains(issued,size,n) || seen.contains(n)) continue;
            if (rule==8) {
                boolean near=false;
                for (int past:h.recent) if (distance(n,past)<4) { near=true; break; }
                if (near) continue;
            }
            seen.add(n);
            raw[count++]=n;
        }
        return new Pool(Arrays.copyOf(raw,count),attempts);
    }

    private static List<Integer> shuffled(int[] raw,long seed) {
        List<Integer> order=new ArrayList<>(raw.length);
        for (int n:raw) order.add(n);
        Collections.shuffle(order,new Random(seed^SHORT_SALT));
        return order;
    }

    private static int parityCount(int n) {
        return n%2+n/10%2+n/100%2;
    }

    private static List<Integer> cycle(List<Integer> order,IntUnaryOperator key,boolean frontSpread) {
        Map<Integer,List<Integer>> groups=new LinkedHashMap<>();
        for (int n:order) groups.computeIfAbsent(key.applyAsInt(n),k->new ArrayList<>()).add(n);
        List<List<Integer>> lists=new ArrayList<>(groups.values());
        if (frontSpread) for (var group:lists) {
            boolean[] seen=new boolean[10];
            var reserve=new ArrayList<Integer>();
            group.removeIf(n->{
                int start=n/100000;
                if (!seen[start]) {seen[start]=true;return false;}
                reserve.add(n);return true;
            });
            group.addAll(reserve);
        }
        List<Integer> seats=new ArrayList<>(50);
        for (int i=0;seats.size()<50;i++) for (var group:lists) {
            if (i<group.size()) seats.add(group.get(i));
            if (seats.size()==50) break;
        }
        return seats;
    }

    private static List<Integer> combine(List<Integer> order,List<Integer> priority,int preferred) {
        Set<Integer> first=new LinkedHashSet<>(priority.subList(0,Math.min(preferred,priority.size())));
        for (int n:order) {
            first.add(n);
            if (first.size()==50) break;
        }
        return new ArrayList<>(first);
    }

    private static int[] compress(Pool source,int rule,History h,int[] other,long seed) {
        var order=shuffled(source.values(),seed);
        switch (rule) {
            case 1 -> {
                if (other!=null) {
                    var ends=new boolean[1000];
                    for (int n:other) ends[n%1000]=true;
                    order.sort(Comparator.comparingInt(n->ends[n%1000]?1:0));
                }
            }
            case 2 -> order=cycle(order,n->4*parityCount(n/1000)+parityCount(n%1000),false);
            case 3 -> order=cycle(order,n->n/100000,false);
            case 4 -> order=cycle(order,n->n%10,true);
            case 5 -> {
                var seats=new ArrayList<Integer>(50);
                for (int q=0;q<5;q++) {
                    var group=shuffled(Arrays.copyOfRange(source.values(),q*50,(q+1)*50),seed^q);
                    seats.addAll(group.subList(0,10));
                }
                Collections.shuffle(seats,new Random(seed^SHORT_SALT));
                order=seats;
            }
            case 6 -> {
                var rare=new ArrayList<>(order);
                rare.sort(Comparator.comparingInt(n->h.suffixCounts[n%100]));
                order=combine(order,rare,25);
            }
            case 7 -> {
                int anchor=order.getFirst();
                var spaced=order.stream().filter(n->distance(n,anchor)>=4).toList();
                order=combine(order,spaced,25);
            }
            default -> {}
        }
        return order.stream().limit(50).mapToInt(Integer::intValue).toArray();
    }

    private static int eligible(int[] shortList,int[] issued,int size,int[] out) {
        int[] lastUses=new int[10];
        for (int i=0;i<size;i++) lastUses[issued[i]%10]++;
        int min=Integer.MAX_VALUE,count=0;
        for (int n:shortList) {
            if (lastUses[n%10]>min || !compatible(n,size==0?-1:issued[size-1]) || contains(issued,size,n)) continue;
            boolean blocked=false;
            for (int j=Math.max(size-3,0);j<size;j++) if (n%100==issued[j]%100) {blocked=true;break;}
            if (blocked) continue;
            if (lastUses[n%10]<min) {min=lastUses[n%10];count=0;}
            out[count++]=n;
        }
        return count;
    }

    private static int futurePick(int[] options,int count,int[] own,int[] other,int[] issued,int size,int rule,Random rnd) {
        if (other==null) return options[rnd.nextInt(count)];
        var following=new int[50];
        var response=new int[50];
        int best=-1,selected=-1,ties=0;
        int limit=rule==1?count:Math.min(4,count);
        for (int i=0;i<limit;i++) {
            int n;
            if (rule==3) {
                int j=i+rnd.nextInt(count-i);
                n=options[j]; options[j]=options[i]; options[i]=n;
            } else n=options[i];
            issued[size]=n;
            int next=eligible(other,issued,size+1,following);
            int score=next;
            if (rule==3 && next>0) {
                int maximum=0;
                for (int j=0;j<Math.min(3,next);j++) {
                    int k=j+rnd.nextInt(next-j), followingNumber=following[k];
                    following[k]=following[j]; following[j]=followingNumber;
                    issued[size+1]=followingNumber;
                    maximum=Math.max(maximum,eligible(own,issued,size+2,response));
                }
                score=next+2*maximum;
            }
            if (score>best) {best=score;selected=n;ties=1;}
            else if (score==best && rnd.nextInt(++ties)==0) selected=n;
        }
        return selected;
    }

    private static int pick(int[] own,int[] other,int[] issued,int count,int rule,long seed) {
        int[] options=new int[50];
        int size=eligible(own,issued,count,options);
        if (size==0) return -1;
        Random rnd=new Random(seed^PICK_SALT);
        if (count>=5 || rule==0) return options[rnd.nextInt(size)];
        if (rule==1 || rule==3) return futurePick(options,size,own,other,issued,count,rule,rnd);
        int[] weights=new int[size];
        int total=0;
        for (int i=0;i<size;i++) {
            int n=options[i], penalty=0;
            for (int j=0;j<count;j++) {
                int previous=issued[j];
                if (rule==2) penalty+=Math.max(0,4-distance(n,previous));
                else if (n/1000==previous/1000 || n%1000==previous%1000) penalty++;
            }
            weights[i]=24/(1+Math.min(7,penalty));
            total+=weights[i];
        }
        int draw=rnd.nextInt(total);
        for (int i=0;i<size;i++) {
            draw-=weights[i];
            if (draw<0) return options[i];
        }
        throw new IllegalStateException();
    }

    private static void write(DataOutputStream out,int[] values) throws IOException {
        if (values==null) {out.writeShort(0);return;}
        out.writeShort(values.length);
        for (int n:values) {out.writeByte(n>>>16);out.writeShort(n&65535);}
    }

    private record PoolKey(int rule,int first) {}
    private record ShortKey(int rule,int compression,int first) {}

    private static void replay(DataOutputStream out,History h,int round,GridBridge bridge) throws Exception {
        int[] offsets={0,104729,32452843,0,0};
        for (int context=0;context<5;context++) {
            boolean single=context>=3;
            long base=(0x145B2L+round*1000003L+offsets[context])*32;
            Map<PoolKey,Pool> rawCache=new HashMap<>();
            Map<ShortKey,int[]> shortCache=new HashMap<>();
            for (int id=1;id<=400;id++) {
                int raw=(id-1)/40, compression=(id-1)%40/5, policy=(id-1)%5;
                int[][] lists=new int[2][];
                int[] issued=new int[12];
                int count=0,pools=0;
                out.writeShort(round);out.writeByte(context);out.writeShort(id);
                for (int position=0;position<(single?1:10);position++) {
                    int type=position%2;
                    long rawSeed=base+(single?context-3:position)+1;
                    if (lists[type]==null) {
                        int first=count==0?-1:issued[0];
                        var key=new PoolKey(raw,first);
                        Pool source=rawCache.get(key);
                        if (source==null) {
                            source=generate(raw,h,issued,count,rawSeed,bridge);
                            rawCache.put(key,source);
                        }
                        out.writeShort(source.attempts());
                        write(out,source.values());
                        pools++;
                        if (source.values().length!=250) {write(out,null);break;}
                        var shortlistKey=new ShortKey(raw,compression,first);
                        int[] shortlist = compression==1 && first>=0 ? null : shortCache.get(shortlistKey);
                        if (shortlist==null) {
                            shortlist=compress(source,compression,h,lists[1-type],rawSeed);
                            if (compression!=1 || first<0) shortCache.put(shortlistKey,shortlist);
                        }
                        lists[type]=shortlist;
                        write(out,shortlist);
                    }
                    int n=pick(lists[type],lists[1-type],issued,count,policy,single?rawSeed:rawSeed+16);
                    if (n<0) break;
                    issued[count++]=n;
                }
                while (pools<(single?1:2)) {out.writeShort(0);write(out,null);write(out,null);pools++;}
                write(out,Arrays.copyOf(issued,count));
            }
        }
    }

    public static void main(String[] args) throws Exception {
        var rows=Files.readAllLines(Path.of(args[0]));
        if (rows.size()!=344 || !rows.getFirst().equals("round\tgroup\tnumber")) throw new IOException("당첨 이력 개수·형식 오류");
        var prior=new int[343];
        for (int round=1;round<=343;round++) {
            var row=rows.get(round).split("\t");
            if (Integer.parseInt(row[0])!=round) throw new IOException("당첨 이력 회차 오류");
            prior[round-1]=Integer.parseInt(row[2]);
        }
        var bridge=new GridBridge();
        try (var out=new DataOutputStream(new GZIPOutputStream(Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW),262144))) {
            for (int round=157;round<=341;round++) {
                replay(out,new History(Arrays.copyOf(prior,round-1),bridge),round,bridge);
                if ((round-156)%25==0) System.out.println("생성 기록을 고정한 마지막 회차 "+round);
            }
        }
    }
}
