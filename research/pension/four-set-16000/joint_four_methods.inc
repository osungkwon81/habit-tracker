    private static Pool sourceForFour(int family,int rule,History h,int[] past,int[] issued,int count,long seed,Bridge b)
            throws ReflectiveOperationException {
        if(rule==0 && family!=2) return family==0?jointRaw(2,h,past,issued,count,seed,b):
                                                   rawVariant(0,1,h,past,issued,count,seed,b);
        int other=count==0?-1:issued[0];
        var rng=new SplittableRandom(seed^RAW_SALT);
        int[] quota=new int[4];
        if(family!=2) {
            int[] window={0,13,20,26,39,52,65,78,104,130};
            int[] seen=new int[4],longTerm=new int[4],mass=new int[4];
            for(int i=0;i<156;i++) {
                int shape=repeatShape(past[past.length-1-i]);
                longTerm[shape]++;
                if(i<window[rule]) seen[shape]++;
            }
            for(int j=0;j<4;j++) mass[j]=family==0?(3+longTerm[j]+2*seen[j]):(60+2*seen[j]);
            int total=Arrays.stream(mass).sum(),sum=0,accum=0;
            for(int j=0;j<4;j++) {
                sum+=mass[j];
                int boundary=250*sum/total;
                quota[j]=boundary-accum;
                accum=boundary;
            }
        }
        var deck=new ArrayList<Integer>();
        for(int n=0;n<100;n++) if(other<0 || n%10!=other%10) deck.add(n);
        Collections.shuffle(deck,new Random(seed^SHORT_SALT));
        var seen=new HashSet<Integer>();
        int[] result=new int[250];
        int size=0,attempts=0;
        int offset=rng.nextInt(10000);
        while(size<250 && attempts<20000) {
            int at=attempts++,n;
            if(family==2) {
                int suffix=deck.get(size%deck.size()), front=rng.nextInt(10000);
                switch(rule) {
                    case 1 -> front=(front%1000)+(at%10)*1000;
                    case 2 -> front=front/1000%2==at%2?front:(front+1000)%10000;
                    case 3 -> front=(at/deck.size()%10)*1000+front%1000;
                    case 4 -> front=(deck.get((size+13)%deck.size())*100+deck.get((at/3)%deck.size()));
                    case 5 -> {if(at%3==0) front=past[past.length-1-rng.nextInt(156)]/1000*10+front%10;}
                    case 6 -> front=(offset+size*173+at*143)%10000;
                    case 7 -> front=(front/100*100+(at+offset)%100)%10000;
                    case 9 -> front=(offset+at*3313)%10000;
                    default -> {}
                }
                n=front*100+suffix;
            } else {
                n=rng.nextInt(1_000_000);
            }
            if(h.winners.contains(n) || seen.contains(n) || (other>=0 && (n%10==other%10 || distance(n,other)<3))) continue;
            if(family!=2) {
                int type=repeatShape(n);
                if(quota[type]==0) continue;
                quota[type]--;
            }
            if(family==2 && rule==8) {
                boolean close=false;
                for(int j=1;j<=26;j++) if(distance(n,past[past.length-j])<3) {close=true;break;}
                if(close) continue;
            }
            seen.add(n);
            result[size++]=n;
        }
        return new Pool(Arrays.copyOf(result,size),attempts,other);
    }

    private static int[] shortForFour(int[] values,int family,int rule,History h,int[] other,long seed,JointPolicy profile) {
        if(rule==0) return family==2?compress(values,0,h,other,seed):jointShort(values,9,h,other,seed,profile);
        if(family==2 && rule==2) return compress(values,4,h,other,seed);
        var order=shuffled(values,seed);
        var byLast=new LinkedHashMap<Integer,List<Integer>>();
        for(int n:order) byLast.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
        List<ArrayDeque<Integer>> groups=new ArrayList<>();
        double[] weights=new double[byLast.size()];
        Arrays.fill(weights,1);
        Set<Integer> oppositeEnds=new HashSet<>();
        if(other!=null && rule==8) for(int n:other) oppositeEnds.add(n%1000);
        for(var group:byLast.values()) {
            if(family==1 && rule==1) {
                var fronts=group.stream().map(n->n/1000).sorted().toList();
                int center=fronts.get(fronts.size()/2);
                group.sort(Comparator.comparingInt(n->Math.abs(n/1000-center)));
            }
            if(rule==8 && family!=0) group.sort(Comparator.comparingInt(n->oppositeEnds.contains(n%1000)?1:0));
            var selected=new LinkedHashSet<Integer>();
            var used=new HashSet<Integer>();
            for(int n:group) {
                int front=n/1000,back=n%1000;
                int v=switch(rule) {
                    case 1 -> front/20;
                    case 2 -> n%100;
                    case 3 -> family==2?n/10000:family==1?front/20:n/100%100;
                    case 4 -> family==0?stepSum(n,6):n/100%100;
                    case 5 -> family==0?n/10000:Math.abs(front-back)/15;
                    case 6 -> family==0?Math.abs(front-back)/10:n/10%10;
                    case 7 -> family==0?h.tails[n%100]:10*(n/100000)+n%10;
                    case 8 -> n/10%10;
                    default -> 8*parityCount(front)+parityCount(back);
                };
                if(family==0) v+=2000*repeatShape(n);
                if(used.add(v)) selected.add(n);
            }
            selected.addAll(group);
            groups.add(new ArrayDeque<>(selected));
        }
        return fillSeats(groups,0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
