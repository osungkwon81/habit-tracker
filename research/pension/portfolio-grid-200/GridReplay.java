import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.IntUnaryOperator;
import java.util.zip.GZIPOutputStream;

public final class GridReplay {
    private static final int[] PLACE = {100000,10000,1000,100,10,1};
    private static final long RAW_SALT = 0x3D64A790237175EAL;
    private static final long SHORT_SALT = 0x10AF14B51D7180B3L;
    private static final long PICK_SALT = 0x6229D44E034A208FL;
    private static final int[][] CHAINS = {
        {0,3,1,4,2,5},{5,2,4,1,3,0},{0,5,1,4,2,3},{2,3,1,4,0,5}
    };
    private static final int[][] MASKS = {{0,2,4},{0,1,4,5},{0,1,3,4}};

    private static int digit(int n,int p) { return n / PLACE[p] % 10; }
    private static int distance(int a,int b) {
        int gap=0;
        for (int p=0;p<6;p++,a/=10,b/=10) if (a%10!=b%10) gap++;
        return gap;
    }
    private static boolean contains(int[] list,int size,int n) {
        for (int i=0;i<size;i++) if (list[i]==n) return true;
        return false;
    }
    private static boolean compatible(int n,int other) {
        return other<0 || n%10!=other%10 && distance(n,other)>=3;
    }
    private static int draw(int[] weights,SplittableRandom rnd) {
        return draw(weights,rnd,0);
    }
    private static int draw(int[] weights,SplittableRandom rnd,int prior) {
        int total=weights.length*prior;
        for (int w:weights) total+=w;
        int cursor=rnd.nextInt(total);
        for (int i=0;i<weights.length;i++) {
            cursor-=weights[i]+prior;
            if (cursor<0) return i;
        }
        throw new IllegalStateException();
    }
    private static int repeatGroup(int n) {
        int[] count=new int[10];
        for (int p=0;p<6;p++,n/=10) count[n%10]++;
        int pairs=0;
        for (int f:count) {
            if (f>=3) return 3;
            if (f==2) pairs++;
        }
        return pairs;
    }
    private record Pool(int[] numbers,int attempts) {}

    private static final class History {
        private final int[] draws;
        private final Set<Integer> past = new HashSet<>();
        private final int[][][] window = new int[3][6][10];
        private final int[][][][] pairs = new int[6][6][10][10];
        private final int[][][] trends = new int[4][6][10];
        private final int[][] frontByTailParity = new int[2][1000];
        private final int[] groups = new int[4];

        History(int[] prior) {
            draws = prior;
            for (int i=0;i<prior.length;i++) {
                int n=prior[i], age=prior.length-1-i;
                past.add(n);
                if (age>=156) continue;
                groups[repeatGroup(n)]++;
                frontByTailParity[n%2][n/1000]++;
                for (int p=0;p<6;p++) {
                    if (age<78) window[age/26][p][digit(n,p)]++;
                    for (int q=0;q<6;q++) if (p!=q) pairs[p][q][digit(n,p)][digit(n,q)]++;
                }
            }
            for (int p=0;p<6;p++) for (int d=0;d<10;d++) {
                int a=window[0][p][d],b=window[1][p][d],c=window[2][p][d];
                int max=Math.max(a,Math.max(b,c)),min=Math.min(a,Math.min(b,c));
                trends[0][p][d]=20+3*min;
                trends[1][p][d]=36/(1+max-min)+12;
                trends[2][p][d]=42/(1+Math.abs(3-a)+Math.abs(3-b)+Math.abs(3-c))+12;
                trends[3][p][d]=42/(1+Math.abs(2*a-b-c))+12;
            }
        }

        int example(int window,SplittableRandom rnd) {
            return draws[draws.length-1-rnd.nextInt(window)];
        }

        int pairScore(int n) {
            int score=0;
            for (int p=0;p<3;p++) for (int q=p+2;q<6;q++) score+=pairs[p][q][digit(n,p)][digit(n,q)];
            return score;
        }

        int frequencyChange(int n) {
            int change=0;
            for (int p=0;p<6;p++) {
                int d=digit(n,p);
                change+=2*window[0][p][d]-window[1][p][d]-window[2][p][d];
            }
            return change;
        }
    }

    private static int[][] permutations(SplittableRandom rnd) {
        int[][] values=new int[6][10];
        for (int[] line:values) {
            for (int d=0;d<10;d++) line[d]=d;
            for (int i=9;i>0;i--) {
                int j=rnd.nextInt(i+1), temp=line[i];
                line[i]=line[j]; line[j]=temp;
            }
        }
        return values;
    }

    private static int lattice(int mode,int at,int[][] perm) {
        int x=at/100%10,y=at/10%10,z=at%10, block=at/1000;
        int[] coordinates=switch (mode) {
            case 0 -> new int[]{x,y,z,z+block,y+3*block,x+7*block};
            case 1 -> new int[]{x,y,z,x+y+block,y+z+3*block,z+x+7*block};
            case 2 -> new int[]{x,y,z,3*x+y+block,3*y+z+3*block,3*z+x+7*block};
            case 3 -> new int[]{x,y,z,x*y+block,y*z+3*block,z*x+7*block};
            default -> throw new IllegalArgumentException();
        };
        int n=0;
        for (int p=0;p<6;p++) n=n*10+perm[p][coordinates[p]%10];
        return n;
    }

    private static int proposal(int mode,int index,int[][] perm,History hist,SplittableRandom rnd) {
        if (mode<4) return lattice(mode,index,perm);
        if (mode<8) {
            int[] order=CHAINS[mode-4];
            int previous=rnd.nextInt(10), n=previous*PLACE[order[0]];
            for (int i=1;i<6;i++) {
                int[] counts=hist.pairs[order[i-1]][order[i]][previous];
                // 40%의 시도는 인접 관계에 상관없이 자리 숫자를 추출한다.
                previous = rnd.nextInt(5)<2 ? rnd.nextInt(10) : draw(counts,rnd,1);
                n+=previous*PLACE[order[i]];
            }
            return n;
        }
        if (mode<12) {
            int original=hist.example(mode==8?26:156,rnd);
            int n=rnd.nextInt(1_000_000);
            if (mode<11) {
                int another= mode==10 ? hist.example(156,rnd) : original;
                for (int p:MASKS[mode-8]) {
                    int source=p%2==0?original:another;
                    n+=(digit(source,p)-digit(n,p))*PLACE[p];
                }
            } else {
                int[] freq=new int[10];
                for (int p=0;p<6;p++) freq[digit(original,p)]++;
                for (int p=0;p<6;p++) if (freq[digit(original,p)]>=2)
                    n+=(digit(original,p)-digit(n,p))*PLACE[p];
            }
            return n;
        }
        if (mode<16) {
            int n=0;
            for (int p=0;p<6;p++) n=n*10+draw(hist.trends[mode-12][p],rnd);
            return n;
        }
        return rnd.nextInt(1_000_000);
    }

    private static int[] quotas(int mode,History hist) {
        int[] result=new int[4];
        if (mode<16) return result;
        int[] weights = new int[4];
        for (int k=0;k<4;k++) weights[k]=switch (mode) {
            case 16 -> 1;
            case 17 -> hist.groups[k]+1;
            case 18 -> hist.groups[k]+40;
            case 19 -> 160/(hist.groups[k]+10)+1;
            default -> throw new IllegalArgumentException();
        };
        int total=Arrays.stream(weights).sum(), partial=0, prior=0;
        for (int k=0;k<4;k++) {
            partial+=weights[k];
            int boundary=250*partial/total;
            result[k]=boundary-prior;
            prior=boundary;
        }
        return result;
    }

    private static Pool generate(int rule,History hist,int[] prior,int count,long seed) {
        var rnd=new SplittableRandom(seed^RAW_SALT);
        int[][] perm=rule<4?permutations(rnd):null;
        int[] selected=new int[250];
        int[] seats=quotas(rule,hist);
        int opposite=count==0?-1:prior[count-1];
        Set<Integer> added=new HashSet<>();
        int size=0,attempts=0;
        while (size<250 && attempts<20000) {
            int n=proposal(rule,attempts++,perm,hist,rnd);
            if (!compatible(n,opposite) || hist.past.contains(n) || contains(prior,count,n) || added.contains(n)) continue;
            if (rule>=16) {
                int group=repeatGroup(n);
                if (seats[group]==0) continue;
                seats[group]--;
            }
            added.add(n);
            selected[size++]=n;
        }
        return new Pool(Arrays.copyOf(selected,size),attempts);
    }

    private static List<Integer> shuffled(int[] raw,long seed) {
        var numbers=new ArrayList<Integer>(raw.length);
        for (int n:raw) numbers.add(n);
        Collections.shuffle(numbers,new Random(seed^SHORT_SALT));
        return numbers;
    }

    private static int digitSum(int n) {
        int sum=0;
        for (int p=0;p<6;p++,n/=10) sum+=n%10;
        return sum;
    }

    private static List<Integer> cycle(List<Integer> order,IntUnaryOperator key) {
        var buckets=new LinkedHashMap<Integer,ArrayDeque<Integer>>();
        for (int n:order) buckets.computeIfAbsent(key.applyAsInt(n),v->new ArrayDeque<>()).add(n);
        var selected=new ArrayList<Integer>(50);
        while (selected.size()<50) for (var bucket:buckets.values()) {
            if (!bucket.isEmpty()) selected.add(bucket.removeFirst());
            if (selected.size()==50) break;
        }
        return selected;
    }

    private static int[] compress(Pool pool,int rule,History hist,long seed) {
        var order=shuffled(pool.numbers(),seed);
        switch (rule) {
            case 0 -> order=cycle(order,n->digitSum(n)/5);
            case 1 -> order=cycle(order,n->2*(digit(n,2)%2)+digit(n,3)%2);
            case 2 -> {
                Set<Integer> ends=new HashSet<>(), edges=new HashSet<>();
                var accepted=new ArrayList<Integer>(250);
                var reserve=new ArrayList<Integer>(250);
                for (int n:order) {
                    int end=n%10000,edge=n/100000*10+n%10;
                    if (!ends.contains(end) && !edges.contains(edge)) {
                        ends.add(end); edges.add(edge); accepted.add(n);
                    } else reserve.add(n);
                }
                accepted.addAll(reserve);
                order=accepted;
            }
            case 3 -> {
                order.sort(Comparator.comparingInt(hist::pairScore));
                var seats=new ArrayList<Integer>(50);
                for (int i=0;i<5;i++) {
                    var group=new ArrayList<>(order.subList(i*50,(i+1)*50));
                    Collections.shuffle(group,new Random(seed^SHORT_SALT^i));
                    seats.addAll(group.subList(0,10));
                }
                order=seats;
            }
            case 4 -> {
                order.sort(Comparator.comparingInt(hist::frequencyChange));
                var seats=new ArrayList<>(order.subList(0,25));
                seats.addAll(order.subList(225,250));
                Collections.shuffle(seats,new Random(seed^SHORT_SALT));
                order=seats;
            }
            default -> {}
        }
        return order.stream().limit(50).mapToInt(Integer::intValue).toArray();
    }

    private static int parity(int n) {
        int key=0;
        for (int p=0;p<6;p++,n/=10) key=2*key+n%2;
        return key;
    }

    private static int pick(int[] shortList,int[] prior,int count,int rule,History hist,long seed) {
        int[] uses=new int[10], shortlist=new int[50];
        boolean[] suffix=new boolean[100];
        for (int i=0;i<count;i++) {
            uses[prior[i]%10]++;
            if (i>=count-3) suffix[prior[i]%100]=true;
        }
        int size=0,min=Integer.MAX_VALUE;
        for (int n:shortList) {
            if (!compatible(n,count==0?-1:prior[count-1]) || contains(prior,count,n) || suffix[n%100]) continue;
            if (uses[n%10]>min) continue;
            if (uses[n%10]<min) {min=uses[n%10];size=0;}
            shortlist[size++]=n;
        }
        if (size==0) return -1;
        var rnd=new Random(seed^PICK_SALT);
        if (rule==5 || rule==7) {
            IntUnaryOperator key=rule==5?n->n/100%100:GridReplay::parity;
            int[] usage=new int[100];
            for (int i=0;i<count;i++) usage[key.applyAsInt(prior[i])]++;
            int best=Integer.MAX_VALUE,keep=0;
            for (int i=0;i<size;i++) {
                int n=shortlist[i], reuse=usage[key.applyAsInt(n)];
                if (reuse<best) {best=reuse;keep=0;}
                if (reuse==best) shortlist[keep++]=n;
            }
            size=keep;
        } else if (rule==8) {
            var heads=new LinkedHashMap<Integer,List<Integer>>();
            for (int i=0;i<size;i++) heads.computeIfAbsent(shortlist[i]/1000,k->new ArrayList<>()).add(shortlist[i]);
            var head=new ArrayList<>(heads.values()).get(rnd.nextInt(heads.size()));
            return head.get(rnd.nextInt(head.size()));
        } else if (rule==6 || rule==9) {
            int total=0;
            int[] weights=new int[size];
            for (int i=0;i<size;i++) {
                int n=shortlist[i], overlaps=0;
                if (rule==9) for (int j=0;j<count;j++)
                    if (Math.abs(n%10000-prior[j]%10000)<=20) overlaps++;
                weights[i]=rule==6 ? 12+Math.min(hist.frontByTailParity[n%2][n/1000],3) : 12/(1+Math.min(overlaps,3));
                total+=weights[i];
            }
            int draw=rnd.nextInt(total);
            for (int i=0;i<size;i++) {
                draw-=weights[i];
                if (draw<0) return shortlist[i];
            }
        }
        return shortlist[rnd.nextInt(size)];
    }

    private static void write(DataOutputStream out,int[] values) throws IOException {
        if (values==null) {out.writeShort(0); return;}
        out.writeShort(values.length);
        for (int n:values) {out.writeByte(n>>>16);out.writeShort(n&65535);}
    }

    private static void replay(DataOutputStream out,History hist,int round) throws IOException {
        int[] salts={0,104729,32452843,0,0};
        for (int context=0;context<5;context++) {
            boolean single=context>=3;
            long base=0x145B2L+round*1000003L+salts[context];
            var first=new Pool[20];
            for (int arm=1;arm<=200;arm++) {
                int raw=(arm-1)/10,rule=(arm-1)%10;
                int[] issued=new int[10];
                int[][] shortlists=new int[2][];
                int count=0,pools=0;
                out.writeShort(round);out.writeByte(context);out.writeByte(arm);
                for (int slot=0;slot<(single?1:10);slot++) {
                    long rawSeed=base*32+(single?context-3:slot)+1;
                    int type=slot%2;
                    if (shortlists[type]==null) {
                        Pool source;
                        if (slot==0) {
                            if (first[raw]==null) first[raw]=generate(raw,hist,issued,0,rawSeed);
                            source=first[raw];
                        } else source=generate(raw,hist,issued,count,rawSeed);
                        out.writeShort(source.attempts());
                        write(out,source.numbers());
                        pools++;
                        if (source.numbers().length<250) {write(out,null);break;}
                        shortlists[type]=compress(source,rule,hist,rawSeed);
                        write(out,shortlists[type]);
                    }
                    int n=pick(shortlists[type],issued,count,rule,hist,single?rawSeed:rawSeed+16);
                    if (n<0) break;
                    issued[count++]=n;
                }
                while (pools<(single?1:2)) {out.writeShort(0);write(out,null);write(out,null);pools++;}
                write(out,Arrays.copyOf(issued,count));
            }
        }
    }

    public static void main(String[] args) throws IOException {
        var lines=Files.readAllLines(Path.of(args[0]));
        var draws=new int[343];
        if (lines.size()!=344 || !lines.get(0).equals("round\tgroup\tnumber")) throw new IOException("당첨 이력 형식 확인");
        for (int round=1;round<=draws.length;round++) {
            var row=lines.get(round).split("\t");
            if (Integer.parseInt(row[0])!=round) throw new IOException("당첨 이력 회차 확인");
            draws[round-1]=Integer.parseInt(row[2]);
        }
        try (var out=new DataOutputStream(new GZIPOutputStream(Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW),262144))) {
            for (int round=157;round<=341;round++) {
                replay(out,new History(Arrays.copyOf(draws,round-1)),round);
                if ((round-156)%25==0) System.out.println("고정한 마지막 회차 "+round);
            }
        }
    }
}
