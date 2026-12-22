int overlap(Mask a,Mask b){return pairs[bits(a&b)]-400;}
Picks direct(const Input& src,const Picks& prior,int fixed){
    Picks picks{};auto g=src.game;
    int sum[L]{};bool used[L]{};
    for(int k=0;k<10;k++){
        int next=-1;
        if(k<fixed)next=prior[k];
        else{
            int best=1000000000;
            for(int j=0;j<L;j++)if(!used[j]&&sum[j]<best){
                best=sum[j];next=j;
            }
        }
        assert(next>=0&&!used[next]);picks[k]=next;used[next]=true;
        for(int j=0;j<L;j++)sum[j]+=overlap(g[j],g[next]);
    }
    for(int move=0;move<6;move++){
        int best=0,next=-1,slot=-1;
        for(int k=fixed;k<10;k++){
            int x=picks[k],value=sum[x]-overlap(g[x],g[x]);
            for(int j=0;j<L;j++)if(!used[j]){
                int delta=sum[j]-overlap(g[j],g[x])-value;
                if(delta<best){best=delta;next=j;slot=k;}
            }
        }
        if(slot<0)break;
        int old=picks[slot];used[old]=false;used[next]=true;picks[slot]=next;
        for(int j=0;j<L;j++)sum[j]+=overlap(g[j],g[next])-overlap(g[j],g[old]);
    }
    for(int k=0;k<fixed;k++)assert(picks[k]==prior[k]);
    return picks;
}
