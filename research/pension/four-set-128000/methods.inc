    private static Pool raw128(int family,int rule,History history,int[] past,int[] issued,int count,long seed,Bridge bridge)
            throws ReflectiveOperationException {
        if(family==1 && rule==0) return raw64(0,6,history,past,issued,count,seed,bridge);
        if(family==0 && rule>=8) seed^=0x14B5685FF84633DEL;
        if(family==2) seed^=0x7432A09832ABDF77L;
        return raw64(family,rule,history,past,issued,count,seed,bridge);
    }

    private static int[] short128(int[] raw,int family,int rule,History history,int[] other,long seed,JointPolicy profiles) {
        if(family==1 && rule==0) return short64(raw,0,7,history,other,seed,profiles);
        if(family==1 && rule==7) return short64(raw,0,7,history,other,seed^0x24D3944469EE68A1L,profiles);
        return short64(raw,family,rule,history,other,seed,profiles);
    }
