    private static Pool source32(int family,int rule,History h,int[] past,int[] issued,int count,long seed,Bridge b)
            throws ReflectiveOperationException {
        if(rule==0 && family!=2) return family==0?jointRaw(2,h,past,issued,count,seed,b):
                                                       sourceForFour(1,1,h,past,issued,count,seed,b);
        int other=count==0?-1:issued[0],block=other<0?-1:other%10;
        var rng=new SplittableRandom(seed^RAW_SALT);
        var endings=new ArrayList<Integer>();
        for(int i=0;i<100;i++) if(i%10!=block) endings.add(i);
        Collections.shuffle(endings,new Random(seed^SHORT_SALT));
        int[] quota=new int[4],original=new int[250];
        if(family<2) {
            int window=new int[]{0,13,18,24,32,42,56,68,91,112}[rule];
            int[] masses=new int[4];
            for(int age=0;age<156;age++) {
                int shape=repeatShape(past[past.length-1-age]);
                if(family==0) masses[shape]++;
                if(age<window) masses[shape]+=2;
            }
            for(int i=0;i<4;i++) masses[i]+=family==0?6:70;
            int sum=Arrays.stream(masses).sum(),running=0,assigned=0;
            for(int i=0;i<4;i++) {
                running+=masses[i];
                int boundary=250*running/sum;
                quota[i]=boundary-assigned;
                assigned=boundary;
            }
        }
        var used=new HashSet<Integer>();
        int length=0,attempts=0,start=rng.nextInt(10000),first=0;
        while(length<250 && attempts<20000) {
            int at=attempts++,n;
            if(family<2) {
                n=rng.nextInt(1_000_000);
                if(rule==7) n=n/10*10+Math.floorMod(at/9-stepSum(n/10,5),10);
                if(rule==8) n=(at%10)*100000+n%100000;
                if(rule==9) n=n/10*10+endings.get(at%endings.size())%10;
            } else {
                int tail=endings.get(length%endings.size()),prefix=rng.nextInt(10000);
                switch(rule) {
                    case 1 -> prefix=1000*(length/10%10)+prefix%1000;
                    case 2 -> prefix=(start+7187*at)%10000;
                    case 3 -> prefix=100*(at%100)+prefix%100;
                    case 4 -> prefix=1000*((tail/10+at/10)%10)+prefix%1000;
                    case 5 -> {if(at%3==0) prefix=past[past.length-1-rng.nextInt(156)]/1000*10+prefix%10;}
                    case 6 -> prefix=(prefix/10*10+(at/9)%10);
                    case 7 -> prefix=(prefix/100*100+(tail+at)%100);
                    case 9 -> {
                        if(at%2==0) first=prefix;
                        else prefix=9999-first;
                    }
                    default -> {}
                }
                n=prefix*100+tail;
                if(rule==8) {
                    boolean near=false;
                    for(int j=1;j<=6;j++) if(distance(n,past[past.length-j])<3) {near=true;break;}
                    if(near) continue;
                }
            }
            if((other>=0 && (n%10==block || distance(n,other)<3)) || h.winners.contains(n) || used.contains(n)) continue;
            if(family<2) {
                int shape=repeatShape(n);
                if(quota[shape]==0) continue;
                quota[shape]--;
            }
            used.add(n);
            original[length++]=n;
        }
        return new Pool(Arrays.copyOf(original,length),attempts,other);
    }

    private static int[] short32(int[] values,int family,int rule,History h,int[] other,long seed,JointPolicy profile) {
        if(rule==0) return family==0?jointShort(values,9,h,other,seed,profile):
                           family==1?shortForFour(values,1,5,h,other,seed,profile):compress(values,0,h,other,seed);
        if(rule==1) return compress(values,9,h,other,seed);
        if(rule==2) return compress(values,1,h,other,seed);
        if(rule==3) return compress(values,4,h,other,seed);
        var order=shuffled(values,seed);
        if(rule==4 && other!=null) {
            Set<Integer> fronts=new HashSet<>();
            for(int n:other) fronts.add(n/1000);
            order.sort(Comparator.comparingInt(n->fronts.contains(n/1000)?1:0));
        }
        var groups=new LinkedHashMap<Integer,List<Integer>>();
        for(int n:order) groups.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
        var bins=new ArrayList<ArrayDeque<Integer>>();
        for(var group:groups.values()) {
            Set<Integer> represented=new HashSet<>();
            var prioritized=new LinkedHashSet<Integer>();
            for(int n:group) {
                int a=n/1000,b=n%1000;
                int key=switch(rule) {
                    case 4 -> a/25;
                    case 5 -> family==0?a/30:Math.abs(a-b)/14;
                    case 6 -> n/100%100;
                    case 7 -> h.tails[n%100]/2;
                    case 8 -> family==0?Math.abs(a-b)/15:n/10%10;
                    default -> family==1?4*parityCount(a)+parityCount(b):stepSum(n,6)/3;
                };
                if(family==0) key+=1000*repeatShape(n);
                if(represented.add(key)) prioritized.add(n);
            }
            prioritized.addAll(group);
            bins.add(new ArrayDeque<>(prioritized));
        }
        double[] weights=new double[bins.size()];
        Arrays.fill(weights,1);
        return fillSeats(bins,0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
