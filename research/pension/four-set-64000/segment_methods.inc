    private static Pool raw64(int family,int rule,History h,int[] past,int[] issued,int count,long seed,Bridge b)
            throws ReflectiveOperationException {
        if(family<2 && rule==0) return source32(0,0,h,past,issued,count,seed,b);
        int other=count==0?-1:issued[0];
        var rng=new SplittableRandom(seed^RAW_SALT);
        var deck=new ArrayList<Integer>();
        for(int d=0;d<100;d++) if(other<0 || d%10!=other%10) deck.add(d);
        Collections.shuffle(deck,new Random(seed^SHORT_SALT));
        var used=new HashSet<Integer>();
        int[] target=new int[4],original=new int[250];
        if(family<2) {
            int[] mass=new int[4],base=new int[4],recent=new int[4];
            int window=new int[]{0,13,26,39,52,78,100,26,24,52,78,117}[rule];
            for(int age=0;age<156;age++) {
                int shape=repeatShape(past[past.length-1-age]);
                base[shape]++;
                if(age<window) recent[shape]++;
            }
            for(int i=0;i<4;i++) {
                mass[i]=24+base[i]*(family==0?3:4)+recent[i]*(family==0?2:1);
                if(rule==6) mass[i]+=72;
                if(rule==7) mass[i]+=100/(1+recent[i]);
            }
            int denominator=Arrays.stream(mass).sum(),acc=0,assigned=0;
            for(int i=0;i<4;i++) {
                acc+=mass[i];
                int boundary=250*acc/denominator;
                target[i]=boundary-assigned;
                assigned=boundary;
            }
        }
        int k=0,tries=0,phase=rng.nextInt(10000);
        while(k<250 && tries<20000) {
            int attempt=tries++,n;
            if(family<2) {
                n=rng.nextInt(1_000_000);
                int tail=deck.get(attempt%deck.size());
                if(rule==8) n=n/10*10+tail%10;
                if(rule==9) n=(attempt%10)*100000+n%100000;
                if(rule==10) n=n/100*100+tail;
                if(rule==11) n=n/1000*1000+Math.floorMod(attempt/5-stepSum(n/1000,3),10)*100+n%100;
            } else {
                int tail=deck.get(k%deck.size()),a=rng.nextInt(10000);
                switch(rule) {
                    case 1 -> a=100*deck.get((k+23)%deck.size())+a%100;
                    case 2 -> a=(phase+3571*attempt)%10000;
                    case 3 -> a=1000*(k/10%10)+a%1000;
                    case 4 -> {if(attempt%3==0) a=past[past.length-1-rng.nextInt(78)]/1000*10+a%10;}
                    case 5 -> a=a/10*10+(2*(a%5)+attempt%2);
                    case 6 -> a=a/100*100+(phase+k*53)%100;
                    case 7 -> a=attempt%2==0?a/2:9999-a/2;
                    default -> {}
                }
                n=a*100+tail;
            }
            if(h.winners.contains(n) || used.contains(n) || (other>=0 && (n%10==other%10 || distance(n,other)<3))) continue;
            if(family<2) {
                int key=repeatShape(n);
                if(target[key]==0) continue;
                target[key]--;
            }
            used.add(n);
            original[k++]=n;
        }
        return new Pool(Arrays.copyOf(original,k),tries,other);
    }

    private static int[] short64(int[] raw,int family,int rule,History h,int[] other,long seed,JointPolicy profiles) {
        if(rule==0) return family==0?jointShort(raw,9,h,other,seed,profiles):
                family==1?compress(raw,4,h,other,seed):compress(raw,0,h,other,seed);
        var order=shuffled(raw,seed);
        var byDigit=new LinkedHashMap<Integer,List<Integer>>();
        int[] opposition=new int[10];
        Set<Integer> otherFront=new HashSet<>();
        if(rule==4 && other!=null) for(int n:other) {
            opposition[n%10]++;
            otherFront.add(n/1000);
        }
        for(int n:order) byDigit.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
        var rows=new ArrayList<ArrayDeque<Integer>>();
        var weights=new double[byDigit.size()];
        int idx=0;
        for(var row:byDigit.entrySet()) {
            List<Integer> v=row.getValue();
            if(rule==4) v.sort(Comparator.comparingInt(n->otherFront.contains(n/1000)?1:0));
            if(rule==8) v.sort(Comparator.comparingInt(n->h.tails[n%100]));
            if(rule==3) v.sort(Comparator.comparingInt(n->Math.abs(h.tails[n%100]-1)));
            if(rule==2 || rule==7) {
                v.sort(Comparator.comparingInt(n->rule==2?n/1000:stepSum(n,6)));
                var folded=new ArrayList<Integer>();
                int low=0,high=v.size()-1;
                while(low<=high) {
                    folded.add(v.get(low++));
                    if(low<=high) folded.add(v.get(high--));
                }
                v=folded;
            }
            var keep=new LinkedHashSet<Integer>();
            var categories=new HashSet<Integer>();
            for(int n:v) {
                int prefix=n/1000,tail=n%1000;
                int key=switch(rule) {
                    case 1 -> 10*(prefix/100)+tail/100;
                    case 2,4 -> prefix/30;
                    case 3,8 -> n%100;
                    case 5 -> Math.abs(prefix-tail)/15;
                    case 6 -> 10*(n/100000)+n/10%10;
                    case 7 -> stepSum(n,6)/2;
                    default -> prefix/10;
                };
                if(family==0 && rule>=5) key+=1000*repeatShape(n);
                if(categories.add(key)) keep.add(n);
            }
            keep.addAll(v);
            rows.add(new ArrayDeque<>(keep));
            weights[idx++]=rule==4?18.0/(3+opposition[row.getKey()]):1;
        }
        return fillSeats(rows,rule==4?2:0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
