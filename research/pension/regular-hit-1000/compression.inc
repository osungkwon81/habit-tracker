    private static int[] compressNew(int[] raw,int rule,History h,int[] other,long seed) {
        int[] earlier={0,1,2,3,4,7,9};
        if (rule<earlier.length) return compress(raw,earlier[rule],h,other,seed);
        var order=shuffled(raw,seed);
        if (rule==9) {
            var chosen=new LinkedHashSet<Integer>();
            boolean[][] regions=new boolean[10][3];
            for(int n:order) {
                int d=n%10, band=n/1000/334;
                if (!regions[d][band]) {regions[d][band]=true;chosen.add(n);}
            }
            chosen.addAll(order);
            return chosen.stream().limit(50).mapToInt(Integer::intValue).toArray();
        }
        boolean[] usedAcross=new boolean[1000];
        if (other!=null) for(int n:other) usedAcross[n%1000]=true;
        var groups=new LinkedHashMap<Integer,List<Integer>>();
        for(int n:order) groups.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
        var rows=new ArrayList<ArrayDeque<Integer>>();
        for(var g:groups.values()) {
            if(rule==7) {
                var first=new LinkedHashSet<Integer>();
                var ending=new boolean[100];
                for(int n:g) if(!ending[n%100]) {ending[n%100]=true;first.add(n);}
                first.addAll(g);
                rows.add(new ArrayDeque<>(first));
            } else {
                g.sort(Comparator.comparingInt(n->usedAcross[n%1000]?1:0));
                rows.add(new ArrayDeque<>(g));
            }
        }
        double[] weights=new double[rows.size()];
        Arrays.fill(weights,1);
        return fillSeats(rows,0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
