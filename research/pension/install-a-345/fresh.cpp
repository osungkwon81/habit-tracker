#include "vote_core.hpp"
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    History actual{};
    ifstream input("history.dat");
    for(int r=1;r<=282;r++){int j;input>>j>>actual[r];assert(r==j&&input);}
    History avail{};avail[1]=actual[1];
    vector<Elect> saved;
    for(int i=0;i<32;i++)for(int type:{0,3})saved.emplace_back(root+10000019ULL*i,type);
    Draw d;
    for(int r=2;r<=282;r++){
        d.prepare(avail,r);
        for(auto& m:saved){
            auto p=m.issue(r,d);
            m.add(r,d,p,actual[r]);
        }
        avail[r]=actual[r];
    }
    ofstream out("negative.csv"),log("negative-progress.csv"),check("negative-first.csv");
    log<<"epoch,blocks\n"<<time(nullptr)<<",0"<<endl;
    check<<"block,mode,round,s1,s2,s3,s4,draw\n";
    out<<"block,mode,gapOK,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n";
    int w=0,id,r;int64_t next=time(nullptr)+30;
    while(cin>>id>>r){
        assert(r==283&&id==w);
        auto past=actual;
        auto single=saved[2*(w%32)],committee=saved[2*(w%32)+1];
        mt19937_64 rng(mix(root+1024101ULL+w));
        Counts count[4];
        int valid=0;
        for(int j=283;j<=345;j++){
            if(j!=283){cin>>id>>r;assert(cin&&r==j&&id==w);}
            Batch b[4];for(int& x:b[0])cin>>x;
            int ok;cin>>ok;valid+=ok;
            d.prepare(past,r);
            auto predicted=single.issue(r,d),vote=committee.issue(r,d);
            b[1]=predicted.issued;b[2]=vote.issued;
            int pool[10];iota(pool,pool+10,0);
            shuffle(pool,pool+10,rng);sort(pool,pool+4);
            for(int k=0;k<4;k++)b[3][k]=10*uniform_int_distribution<int>(0,99999)(rng)+pool[k];
            // Consume the target only after all four predictions have been made.
            int y;cin>>y;assert(cin&&y>=0&&y<1000000);
            for(int i=0;i<4;i++){
                if(w<32&&r==283){
                    check<<w<<','<<i<<','<<r;
                    for(int x:b[i])check<<','<<x;
                    check<<','<<y<<'\n';
                }
                count[i].record(b[i],y);
            }
            past[r]=y;single.add(r,d,predicted,y);committee.add(r,d,vote,y);
        }
        for(int i=0;i<4;i++){out<<w<<','<<i<<','<<valid;count[i].write(out);out<<'\n';}
        w++;
        if(time(nullptr)>=next){out.flush();check.flush();log<<time(nullptr)<<','<<w<<endl;next=time(nullptr)+30;}
    }
    assert(cin.eof()&&w>0);
    log<<time(nullptr)<<','<<w<<endl;
    out.close();assert(out);cout<<w<<" uniform blocks\n";
}
