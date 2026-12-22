#include "engine.hpp"
struct SlotMove {
    Work& w;Env env;
    SlotMove(Work& work,const Preview& p):w(work),env(p){}
    Game proposal(int keep,int mode,int step){
        auto& rng=w.rng;auto& ref=w.ref[4];
        State st(ref,env);
        array<int,10> ord;iota(ord.begin(),ord.end(),0);rng.shuffle(ord);
        int affinity[45][45]{};
        if(mode==1||mode==2){
            U h=w.past.past[w.past.upto];
            stable_sort(ord.begin(),ord.end(),[&](int j,int k){return mode==1?bits(h&ref.g[j])<bits(h&ref.g[k]):bits(h&ref.g[j])>bits(h&ref.g[k]);});
        }
        int wa[]={10,20,10,9,40,14,10,10};
        int wj[]={32,10,26,48,6,30,30,30};
        int tilt[]={0,120,120,40,25,50,50,45};
        int width=10-keep;Ten optimal=ref.g;int best=INT32_MIN;bool moved=false;
        int a=0,j=0;
        auto feature=[&](U card){return w.past.feature(card,mode);};
        int value=0;
        for(int trial=0;trial<step;trial++){
            int slot=ord[rng.roll(width)];
            U old=st.g[slot];int n=State::sample(old,rng);U h=old^(1ULL<<n);
            st.attach(old,-1);
            U allowed=st.allowed(h)&~old;
            if(!allowed){st.attach(old,1);continue;}
            int m=State::sample(allowed,rng);
            U next=h|(1ULL<<m);
            Score x=st.estimate(h,n),y=st.estimate(h,m);
            int da=y.a-x.a,dj=y.j-x.j;
            int v=wa[mode]*da+wj[mode]*dj+tilt[mode]*10*(feature(next)-feature(old));
            if(mode==0||mode==3){
                int oldDef=min(a,0)+min(j,0),newDef=min(a+da,0)+min(j+dj,0);
                v+=(mode==0?15:8)*(newDef-oldDef);
            }
            double u=1.-double(trial)/step;
            if(v>=0||rng.roll(1000000)<1e6*exp(v/(1000+115000*u*u))){
                st.g[slot]=next;value+=v;a+=da;j+=dj;
                if(value>best&&st.g!=ref.g){best=value;optimal=st.g;moved=true;}
            }
            st.attach(st.g[slot],1);
        }
        if(!moved)return ref;
        auto answer=w.exact(optimal);
        assert(retain(answer.g,ref.g)>=keep);
        return answer;
    }
};
int main(int argc,char**argv){
 return generate(argc,argv,WIDTH,0x5612FD51A6A9B20DULL,[](Work& w){
    Preview p(w.bag);SlotMove search(w,p);
    for(int keep:{9,8,7,5,3,0})for(int mode=0;mode<8;mode++){
       Game a=search.proposal(keep,mode,(10-keep)*430+480);
       w.append(a);
    }
 });
}
