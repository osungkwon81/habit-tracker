import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.IntUnaryOperator;
import java.util.zip.GZIPOutputStream;

public final class StagedReplay {
    private static final int[] PLACE={100000,10000,1000,100,10,1};
    private static final int[] REUSE={0,1,2,4,6,9};
    private static final long RAW_SALT=0x3D64A790237175EAL, SHORT_SALT=0x10AF14B51D7180B3L, PICK_SALT=0x6229D44E034A208FL;
    private static final int NONE=65535;

    private record Pool(int[] numbers,int attempts,int opposite,Object previous) {}
    private record Shortlist(int raw,int[] numbers,long seed) {}
    private record Entry(int[] raw,int[] shortlist,int[] issued) {}
    private record Key(int mode,int first) {}
    private record CompressionKey(int raw,int rule,int other) {}

    private static final class Bridge {
        final Constructor<?> history;
        final Object grid;
        final Method generate,compress,values,attempts;

        Bridge() throws ReflectiveOperationException {
            Class<?> b=Class.forName("FirstFiveReplay$GridBridge"), h=Class.forName("FirstFiveReplay$History"),
                     p=Class.forName("FirstFiveReplay$Pool");
            var builder=b.getDeclaredConstructor();
            history=h.getDeclaredConstructor(int[].class,b);
            generate=FirstFiveReplay.class.getDeclaredMethod("generate",int.class,h,int[].class,int.class,long.class,b);
            compress=FirstFiveReplay.class.getDeclaredMethod("compress",p,int.class,h,int[].class,long.class);
            values=p.getDeclaredMethod("values");
            attempts=p.getDeclaredMethod("attempts");
            for (var member:List.of(builder,history,generate,compress,values,attempts)) member.setAccessible(true);
            grid=builder.newInstance();
        }

        Pool raw(int mode,History h,int[] issued,int count,long seed) throws ReflectiveOperationException {
            Object pool=generate.invoke(null,mode,h.priorHistory,issued,count,seed,grid);
            return new Pool((int[])values.invoke(pool),(int)attempts.invoke(pool),count==0?-1:issued[0],pool);
        }

        int[] compress(Pool pool,int rule,History h,int[] other,long seed) throws ReflectiveOperationException {
            return (int[])compress.invoke(null,pool.previous(),rule,h.priorHistory,other,seed);
        }
    }

    private static int digit(int n,int position) {return n/PLACE[position]%10;}
    private static int distance(int a,int b) {
        int gap=0;
        for (int p=0;p<6;p++,a/=10,b/=10) if (a%10!=b%10) gap++;
        return gap;
    }

    private static int sum(int n) {
        int total=0;
        for (int i=0;i<6;i++,n/=10) total+=n%10;
        return total;
    }

    private static boolean compatible(int n,int other) {
        return other<0 || n%10!=other%10 && distance(n,other)>=3;
    }

    private static final class History {
        final Object priorHistory;
        final int[] draws;
        final Set<Integer> winners=new HashSet<>();
        final int[][] frequency=new int[6][10], rareWeights=new int[6][10];
        final int[] suffix=new int[100];

        History(int[] draws,Bridge bridge) throws ReflectiveOperationException {
            this.draws=draws;
            priorHistory=bridge.history.newInstance(draws,bridge.grid);
            for (int i=0;i<draws.length;i++) {
                int n=draws[i],age=draws.length-1-i;
                winners.add(n);
                if (age<156) suffix[n%100]++;
                if (age<78) for (int p=0;p<6;p++) frequency[p][digit(n,p)]++;
            }
            for (int p=0;p<6;p++) for (int d=0;d<10;d++)
                rareWeights[p][d]=12+60/(1+frequency[p][d]);
        }
    }

    private static int weighted(int[] weights,SplittableRandom random) {
        int total=0;
        for(int v:weights) total+=v;
        int cursor=random.nextInt(total);
        for(int i=0;i<weights.length;i++) if ((cursor-=weights[i])<0) return i;
        throw new IllegalStateException();
    }

    private static int[] deck(SplittableRandom random) {
        var values=new int[1000];
        for (int i=0;i<1000;i++) {
            int j=random.nextInt(i+1);
            values[i]=values[j];values[j]=i;
        }
        return values;
    }

    private static Pool generate(int rule,History h,int[] issued,int count,long seed,Bridge bridge)
            throws ReflectiveOperationException {
        if (rule<REUSE.length) return bridge.raw(REUSE[rule],h,issued,count,seed);
        int opposite=count==0?-1:issued[0];
        var random=new SplittableRandom(seed^RAW_SALT);
        var seen=new HashSet<Integer>();
        int[] first=rule==8?deck(random):null,last=rule==8?deck(random):null,values=new int[250];
        int attempts=0,size=0;
        while (size<250 && attempts<20000) {
            int at=attempts++,n=0;
            if (rule==6) {
                for (int p=0;p<6;p++) n=n*10+(p%2==0?weighted(h.rareWeights[p],random):random.nextInt(10));
            } else if (rule==7) {
                n=random.nextInt(1_000_000);
                if (at%4==0) n=n/1000*1000+h.draws[h.draws.length-1-random.nextInt(156)]%1000;
            } else if (rule==8) {
                n=first[at%1000]*1000+last[(at+137*(at/1000))%1000];
            } else {
                int prior=h.draws[h.draws.length-1-random.nextInt(156)],d=random.nextInt(10);
                n=d;
                int skipA=random.nextInt(5),skipB=(skipA+1+random.nextInt(4))%5;
                for (int p=0;p<5;p++) {
                    d=(d+(p==skipA || p==skipB?random.nextInt(10):10+digit(prior,p+1)-digit(prior,p)))%10;
                    n=n*10+d;
                }
            }
            if (compatible(n,opposite) && !h.winners.contains(n) && n!=opposite && seen.add(n)) values[size++]=n;
        }
        return new Pool(Arrays.copyOf(values,size),attempts,opposite,null);
    }

    private static List<Integer> shuffled(int[] raw,long seed) {
        var list=new ArrayList<Integer>(raw.length);
        for (int n:raw) list.add(n);
        Collections.shuffle(list,new Random(seed^SHORT_SALT));
        return list;
    }

    private static List<Integer> cycle(List<Integer> values,IntUnaryOperator key) {
        var groups=new LinkedHashMap<Integer,List<Integer>>();
        for (int n:values) groups.computeIfAbsent(key.applyAsInt(n),k->new ArrayList<>()).add(n);
        var seats=new ArrayList<Integer>(50);
        for (int i=0;seats.size()<50;i++) for (var group:groups.values()) {
            if (i<group.size()) seats.add(group.get(i));
            if (seats.size()==50) break;
        }
        return seats;
    }

    private static int[] compress(Pool p,int rule,History hist,int[] other,long seed,Bridge bridge)
            throws ReflectiveOperationException {
        if (p.previous()!=null && rule<5) {
            int[] priorRules={0,1,2,6,5};
            return bridge.compress(p,priorRules[rule],hist,other,seed);
        }
        var order=shuffled(p.numbers(),seed);
        switch (rule) {
            case 1,5 -> {
                if (other!=null) {
                    var covered=new boolean[1000];
                    IntUnaryOperator index=rule==1?n->n%1000:n->n/1000;
                    for (int n:other) covered[index.applyAsInt(n)]=true;
                    order.sort(Comparator.comparingInt(n->covered[index.applyAsInt(n)]?1:0));
                }
            }
            case 2 -> order=cycle(order,n->{
                int front=n/1000,end=n%1000;
                return 4*(front%2+front/10%2+front/100%2)+end%2+end/10%2+end/100%2;
            });
            case 3 -> {
                var sorted=new ArrayList<>(order);
                sorted.sort(Comparator.comparingInt(n->hist.suffix[n%100]));
                var seats=new LinkedHashSet<>(sorted.subList(0,25));
                seats.addAll(order);
                order=new ArrayList<>(seats);
            }
            case 4 -> {
                var seats=new ArrayList<Integer>(50);
                for (int i=0;i<5;i++) seats.addAll(shuffled(Arrays.copyOfRange(p.numbers(),50*i,50*i+50),seed^i).subList(0,10));
                Collections.shuffle(seats,new Random(seed^SHORT_SALT));
                order=seats;
            }
            case 6 -> order=cycle(order,n->Math.abs(n/1000-n%1000)/200);
            case 7 -> {
                boolean[] outer=new boolean[100], middle=new boolean[100];
                var first=new ArrayList<Integer>();
                var reserve=new ArrayList<Integer>();
                for (int n:order) {
                    int a=n/100000*10+n%10,b=n/100%100;
                    if (!outer[a] && !middle[b]) {
                        outer[a]=middle[b]=true;
                        first.add(n);
                    } else reserve.add(n);
                }
                first.addAll(reserve);order=first;
            }
            case 8 -> {
                order.sort(Comparator.comparingInt(n->{
                    int score=0;
                    for (int pos=0;pos<6;pos++) score+=hist.frequency[pos][digit(n,pos)];
                    return score;
                }));
                var seats=new ArrayList<Integer>(50);
                for (int i=0;i<5;i++) {
                    var group=new ArrayList<>(order.subList(i*50,(i+1)*50));
                    Collections.shuffle(group,new Random(seed^SHORT_SALT^i));
                    seats.addAll(group.subList(0,10));
                }
                order=seats;
            }
            case 9 -> {
                int[] high=new int[10],low=new int[10];
                Arrays.fill(high,-1);Arrays.fill(low,-1);
                for (int n:order) {
                    int d=n%10;
                    if (high[d]<0 || sum(n)>sum(high[d])) high[d]=n;
                    if (low[d]<0 || sum(n)<sum(low[d])) low[d]=n;
                }
                var seats=new LinkedHashSet<Integer>();
                for (int d=0;d<10;d++) if (low[d]>=0) {seats.add(low[d]);seats.add(high[d]);}
                seats.addAll(order);
                order=new ArrayList<>(seats);
            }
            default -> {}
        }
        return order.stream().limit(50).mapToInt(Integer::intValue).toArray();
    }

    private static int eligible(int[] pool,int[] prior,int count,int[] out) {
        int[] uses=new int[10];
        for (int i=0;i<count;i++) uses[prior[i]%10]++;
        int min=Integer.MAX_VALUE,size=0;
        for (int n:pool) {
            int used=uses[n%10];
            if (used>min || !compatible(n,count==0?-1:prior[count-1])) continue;
            boolean repeated=false;
            for (int i=0;i<count;i++) {
                if (n==prior[i] || (i>=count-3 && n%100==prior[i]%100)) {repeated=true;break;}
            }
            if (repeated) continue;
            if (used<min) {size=0;min=used;}
            out[size++]=n;
        }
        return size;
    }

    private static int ordinalLoss(int n,int[] prior,int count) {
        int loss=0;
        for (int i=0;i<count;i++) loss+=6-distance(n,prior[i]);
        return loss;
    }

    private static int planPick(int[] options,int size,Shortlist own,Shortlist other,int[] prior,int count,Random rnd) {
        if (other==null || count>=4) return options[rnd.nextInt(size)];
        int best=Integer.MAX_VALUE,winner=-1;
        int[] future=new int[50];
        for (int i=0;i<Math.min(4,size);i++) {
            int k=i+rnd.nextInt(size-i),n=options[k];
            options[k]=options[i];options[i]=n;
            int cost=ordinalLoss(n,prior,count);
            prior[count]=n;
            for (int t=count+1;t<5;t++) {
                var next=(t-count)%2==1?other:own;
                int choices=eligible(next.numbers(),prior,t,future);
                if (choices==0) {cost+=100;break;}
                int chosen=future[rnd.nextInt(choices)];
                cost+=ordinalLoss(chosen,prior,t);
                prior[t]=chosen;
            }
            if (cost<best) {best=cost;winner=n;}
        }
        return winner;
    }

    private static long priority(int n,long seed) {
        long v=seed+n*0x9E3779B97F4A7C15L;
        return (v^(v>>>27))*0x94D049BB133111EBL;
    }

    private static int pick(Shortlist own,Shortlist other,int[] prior,int count,int mode,History h,long seed) {
        int[] options=new int[50];
        int length=eligible(own.numbers(),prior,count,options);
        if (length==0) return -1;
        var random=new Random(seed^PICK_SALT);
        if (mode==0 && count>=5) return options[random.nextInt(length)];
        if (mode==1) return planPick(options,length,own,other,prior,count,random);
        int[] weights=new int[length];
        int[] sums=new int[12];
        for (int i=0;i<count;i++) sums[sum(prior[i])/5]++;
        int p=count%3, q=5-p;
        int best=Integer.MAX_VALUE,winner=-1,ties=0,total=0;
        long lowest=Long.MAX_VALUE;
        for (int j=0;j<length;j++) {
            int n=options[j];
            if (mode==4) {
                long rank=priority(n,own.seed()^PICK_SALT);
                if (winner<0 || rank<lowest) {lowest=rank;winner=n;}
                continue;
            }
            int loss=0;
            if (mode==0) loss=ordinalLoss(n,prior,count);
            if (mode==5) loss=sums[sum(n)/5];
            if (mode==7) for (int i=0;i<count;i++)
                if (digit(n,p)==digit(prior[i],p) && digit(n,q)==digit(prior[i],q)) loss++;
            if (mode==2 && other!=null) for (int o:other.numbers())
                if (o/1000==n/1000 || o%1000==n%1000) loss++;
            if (mode==3) for (int i=0;i<count;i++) for (int pos=0;pos<5;pos++)
                if (digit(n,pos)==digit(prior[i],pos) && digit(n,pos+1)==digit(prior[i],pos+1)) loss++;
            if (mode==6) for (int pos=0;pos<6;pos++) loss+=Math.abs(8-h.frequency[pos][digit(n,pos)]);
            if (mode==2 || mode==3 || mode==6) {
                weights[j]=mode==6?15+120/(5+loss):24/(1+Math.min(7,loss));
                total+=weights[j];
            } else if (loss<best) {
                best=loss;winner=n;ties=1;
            } else if (loss==best && random.nextInt(++ties)==0) winner=n;
        }
        if (total>0) {
            int target=random.nextInt(total);
            for (int j=0;j<length;j++) if ((target-=weights[j])<0) return options[j];
        }
        return winner;
    }

    private static void writeNumbers(DataOutputStream out,int[] values) throws IOException {
        out.writeShort(values.length);
        for (int n:values) {out.writeByte(n>>>16);out.writeShort(n&65535);}
    }

    private static void context(DataOutputStream out,int round,int context,History h,Bridge bridge) throws Exception {
        boolean single=context>=3;
        int[] offsets={0,104729,32452843,0,0};
        long base=(0x145B2L+round*1000003L+offsets[context])*32;
        Map<Key,Integer> rawIndex=new HashMap<>();
        Map<CompressionKey,Integer> shortIndex=new HashMap<>();
        var raw=new ArrayList<Pool>();
        var compressed=new ArrayList<Shortlist>();
        var entries=new ArrayList<Entry>();
        for (int arm=1;arm<=800;arm++) {
            int source=(arm-1)/80,compression=(arm-1)%80/8,mode=(arm-1)%8;
            int[] poolIds={NONE,NONE},shortIds={NONE,NONE},issued=new int[12];
            int count=0;
            for (int slot=0;slot<(single?1:10);slot++) {
                int type=slot%2,otherId=shortIds[1-type];
                Shortlist other=otherId==NONE?null:compressed.get(otherId);
                long rawSeed=base+(single?context-3:slot)+1;
                if (shortIds[type]==NONE) {
                    var rawKey=new Key(source,count==0?-1:issued[0]);
                    Integer poolId=rawIndex.get(rawKey);
                    if (poolId==null) {
                        poolId=raw.size();rawIndex.put(rawKey,poolId);
                        raw.add(generate(source,h,issued,count,rawSeed,bridge));
                    }
                    poolIds[type]=poolId;
                    Pool pool=raw.get(poolId);
                    if (pool.numbers().length!=250) break;
                    var shortKey=new CompressionKey(poolId,compression,compression==1 || compression==5?otherId:NONE);
                    Integer shortId=shortIndex.get(shortKey);
                    if (shortId==null) {
                        shortId=compressed.size();shortIndex.put(shortKey,shortId);
                        var list=compress(pool,compression,h,other==null?null:other.numbers(),rawSeed,bridge);
                        compressed.add(new Shortlist(poolId,list,rawSeed));
                    }
                    shortIds[type]=shortId;
                }
                int n=pick(compressed.get(shortIds[type]),other,issued,count,mode,h,single?rawSeed:rawSeed+16);
                if (n<0) break;
                issued[count++]=n;
            }
            entries.add(new Entry(poolIds,shortIds,Arrays.copyOf(issued,count)));
        }
        out.writeShort(round);out.writeByte(context);
        out.writeShort(raw.size());
        for (Pool pool:raw) {
            out.writeInt(pool.opposite());out.writeShort(pool.attempts());writeNumbers(out,pool.numbers());
        }
        out.writeShort(compressed.size());
        for (Shortlist s:compressed) {out.writeShort(s.raw());writeNumbers(out,s.numbers());}
        for (Entry entry:entries) {
            for (int i=0;i<(single?1:2);i++) {out.writeShort(entry.raw()[i]);out.writeShort(entry.shortlist()[i]);}
            writeNumbers(out,entry.issued());
        }
    }

    private static byte[] round(int r,int[] draws) throws Exception {
        var bridge=new Bridge();
        var h=new History(Arrays.copyOf(draws,r-1),bridge);
        var bytes=new ByteArrayOutputStream(800_000);
        try(var out=new DataOutputStream(bytes)) {
            for (int context=0;context<5;context++) context(out,r,context,h,bridge);
        }
        return bytes.toByteArray();
    }

    public static void main(String[] args) throws Exception {
        var rows=Files.readAllLines(Path.of(args[0]));
        if (rows.size()!=344 || !rows.getFirst().equals("round\tgroup\tnumber")) throw new IOException("입력 회차 오류");
        int[] draws=new int[343];
        for (int r=1;r<=343;r++) {
            var row=rows.get(r).split("\t");
            if (Integer.parseInt(row[0])!=r) throw new IOException("당첨 회차 순서 오류");
            draws[r-1]=Integer.parseInt(row[2]);
        }
        try(var workers=Executors.newFixedThreadPool(3);
            var out=new GZIPOutputStream(Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW),262144)) {
            var queue=new ArrayDeque<Future<byte[]>>();
            for (int r=157;r<=162;r++) {
                int current=r;
                queue.add(workers.submit(()->round(current,draws)));
            }
            for (int r=157;r<=341;r++) {
                out.write(queue.remove().get());
                int next=r+6;
                if (next<=341) queue.add(workers.submit(()->round(next,draws)));
                if ((r-156)%25==0) System.out.println("고정 완료 회차 "+r);
            }
        }
    }
}
