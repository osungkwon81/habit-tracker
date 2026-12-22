#include "walking.hpp"
const int sizes[]={64,256,512};
const int spans[]={0,63,126};
void write(ostream& f,int r,const Pick& x){
    f<<r;for(int u:x.issued)f<<','<<u;
    for(int i:x.selected)f<<','<<i;
    f<<'\n';
}
void check(const History& y,const vector<Pick>& path){
    ofstream log("causality.csv");log<<"through,check,rows,sets,parameters\n";
    for(int end:{2,30,93,156,219,282,345})for(int pass=0;pass<2;pass++){
        Online audit(root,256,0);History prior{};prior[1]=y[1];
        for(int r=2;r<=end;r++){
            // Inject unrelated values from the target on, or remove all future rows.
            if(pass)for(int j=r;j<N;j++)prior[j]=mix(r*100000+j+root)%1000000;
            Draw frame;frame.prepare(prior,r);
            auto pred=audit.predict(frame);
            assert(path[r].selected==pred.selected&&path[r].issued==pred.issued);
            prior[r]=y[r];audit.reveal(frame,r,pred,y[r]);
        }
        log<<end<<','<<(pass?"poison":"truncate")<<','<<end-1<<','<<4*(end-1)<<','<<6*(end-1)<<'\n';
    }
}
int main(int argc,char** argv){
    assert(argc==2);
    int64_t stop=stoll(argv[1]);assert(stop>time(nullptr));
    const auto y=load();
    vector<Draw> frames(N);
    vector<Pick> path(N);
    ofstream main("reselected.csv");main<<"round,set1,set2,set3,set4,rule1,rule2,rule3,rule4,rule5,rule6\n";
    Online study(root,256,0);History seen{};seen[1]=y[1];
    for(int r=2;r<N;r++){
        frames[r].prepare(seen,r);path[r]=study.predict(frames[r]);
        write(main,r,path[r]);
        seen[r]=y[r];study.reveal(frames[r],r,path[r],y[r]);
    }
    main.close();assert(main);
    check(y,path);
    ofstream audit("sensitivity.csv"),log("walk-progress.csv");
    audit<<"seed,width,lookback,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,laterP7,laterP6,laterP5,laterP4,laterP3,laterP1,laterF7,laterF6,laterF5,laterF4,laterF3,laterF1\n";
    log<<"time,panels\n"<<time(nullptr)<<",0"<<endl;
    int64_t next=time(nullptr)+30;
    int loop=0;
    do{
        uint64_t seed=root+loop*10000019ULL;
        for(int count:sizes)for(int len:spans){
            Online o(seed,count,len);
            Counts all,late;
            for(int r=2;r<N;r++){
                auto x=o.predict(frames[r]);
                if(!loop&&count==256&&!len)assert(path[r].issued==x.issued&&path[r].selected==x.selected);
                all.record(x.issued,y[r]);if(r>282)late.record(x.issued,y[r]);
                o.reveal(frames[r],r,x,y[r]);
            }
            audit<<seed<<','<<count<<','<<len;
            all.write(audit);late.write(audit);audit<<'\n';
        }
        loop++;
        if(time(nullptr)>=next){audit.flush();log<<time(nullptr)<<','<<loop*9<<endl;next=time(nullptr)+30;}
    }while(time(nullptr)<stop);
    log<<time(nullptr)<<','<<loop*9<<endl;
    cout<<"panels "<<loop*9<<endl;
}
