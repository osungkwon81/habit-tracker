    private static final int[] PRIOR_RAW={6,7,2,3,8};

    private static Pool jointRaw(int rule,History h,int[] past,int[] issued,int count,long seed,Bridge b)
            throws ReflectiveOperationException {
        if(rule<PRIOR_RAW.length) return raw(PRIOR_RAW[rule],h,issued,count,seed,b);
        int other=count==0?-1:issued[0];
        var rng=new SplittableRandom(seed^RAW_SALT);
        var deck=new ArrayList<Integer>();
        for(int d=0;d<10;d++) if(other<0 || d!=other%10) deck.add(d);
        java.util.Collections.shuffle(deck,new java.util.Random(seed^SHORT_SALT));
        var prefixes=new ArrayList<Integer>();
        for(int n=0;n<100;n++) prefixes.add(n);
        java.util.Collections.shuffle(prefixes,new java.util.Random(seed^0x3180357ED1L));
        int[] accepted=new int[250];
        var seen=new HashSet<Integer>();
        int size=0,attempt=0,offset=rng.nextInt(100000),step=62171;
        while(size<250 && attempt<20000) {
            int roundThroughDeck=size/deck.size(),at=attempt++,d=deck.get(size%deck.size()),n;
            if(rule==5) {
                n=prefixes.get((roundThroughDeck+deck.indexOf(d)*11)%100)*10000+rng.nextInt(1000)*10+d;
            } else if(rule==6) {
                int odd=(roundThroughDeck+d)%6, digits=0;
                int[] positions={0,1,2,3,4};
                for(int j=4;j>0;j--) {int k=rng.nextInt(j+1),t=positions[j];positions[j]=positions[k];positions[k]=t;}
                for(int p=0;p<5;p++) digits=digits*10+2*rng.nextInt(5)+(positions[p]<odd?1:0);
                n=digits*10+d;
            } else if(rule==7) {
                int donor=past[past.length-1-rng.nextInt(156)];
                int start=rng.nextInt(4), a=1;
                for(int j=0;j<start+1;j++) a*=10;
                int middle=donor/a%100;
                int fresh=rng.nextInt(100000)*10;
                n=fresh-(fresh/a%100)*a+middle*a+d;
            } else if(rule==8) {
                int prefix=at%3==0?past[past.length-1-rng.nextInt(156)]/1000:prefixes.get((roundThroughDeck+d)%100)*10+rng.nextInt(10);
                n=prefix*1000+rng.nextInt(100)*10+d;
            } else {
                int front=(int)((offset+step*(long)at)%100000);
                int pos=rng.nextInt(5), magnitude=1;
                for(int j=0;j<pos;j++) magnitude*=10;
                front+=((front/magnitude%10+1+rng.nextInt(9))%10-front/magnitude%10)*magnitude;
                n=front*10+d;
            }
            if((other<0 || distance(n,other)>=3) && !h.winners.contains(n) && seen.add(n)) accepted[size++]=n;
        }
        return new Pool(Arrays.copyOf(accepted,size),attempt,other);
    }

    private static int valueGroup(int n) {
        int[] uses=new int[10];
        for (int i=0;i<6;i++,n/=10) uses[n%10]++;
        int most=0;
        for(int u:uses) most=Math.max(most,u);
        return most;
    }

    private static int[] jointShort(int[] raw,int rule,History h,int[] other,long seed,JointPolicy profiles) {
        int[] previous={9,0,1,3,4,7};
        if(rule<previous.length) return compress(raw,previous[rule],h,other,seed);
        var order=shuffled(raw,seed);
        var groups=new LinkedHashMap<Integer,List<Integer>>();
        for(int n:order) groups.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
        var rows=new ArrayList<ArrayDeque<Integer>>();
        for(var g:groups.values()) {
            if(rule==6) {
                var prefixes=g.stream().map(n->n/1000).sorted().toList();
                int median=prefixes.get(prefixes.size()/2);
                g.sort(Comparator.comparingInt(n->Math.abs(n/1000-median)));
            } else if(rule==8) {
                g.sort(Comparator.comparingInt(profiles::suffixChange));
                var alternating=new ArrayList<Integer>(g.size());
                int lo=0,hi=g.size()-1;
                while(lo<=hi) {
                    alternating.add(g.get(lo++));
                    if(lo<=hi) alternating.add(g.get(hi--));
                }
                g=alternating;
            } else {
                var first=new LinkedHashSet<Integer>();
                var used=new HashSet<Integer>();
                for(int n:g) {
                    int key=rule==7?n/10000*10+n/10%10:8*valueGroup(n)+(n/100000%2)*4+(n/10000%2)*2+n/1000%2;
                    if(used.add(key)) first.add(n);
                }
                first.addAll(g);
                g=new ArrayList<>(first);
            }
            rows.add(new ArrayDeque<>(g));
        }
        double[] weights=new double[rows.size()];
        Arrays.fill(weights,1.0);
        return fillSeats(rows,0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
