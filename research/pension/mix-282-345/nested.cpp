#define main originalIssue
#include "issue.cpp"
#undef main
void learnPast(){
    auto rolling=loadFeatures("roll",94,282);
    auto train=loadFeatures("train",2,282);labels(train,"train");
    for(auto& d:rolling){
        auto& prior=train[d.r-2];
        int period=(d.r-94)/63;
        for(auto& t:d.t)for(int ctx=0;ctx<8;ctx++){
            int key=context(t,ctx);
            for(int h=0;h<3;h++){
                if(h!=0&&prior.slot!=t.k)continue;
                Response& v=rules[ctx][period][h][key];
                for(int p=1;p<=5;p++){
                    int actual=digit(prior.y,p);
                    for(int s=0;s<4;s++){
                        if(h==2&&level(t.x[s],prior.y)<p)continue;
                        Sample& l=v.set[p-1][s];l.n++;
                        l.res[adjust(actual-t.q[p][s])]++;
                    }
                }
            }
        }
    }
    if(ifstream("parts.bin")||ifstream("nested.lst"))throw runtime_error("Existing training model");
    ofstream f("parts.bin",ios::binary);
    f.write((char*)rules,sizeof rules);f.close();assert(f);
    ofstream out("nested.lst");
    for(int arm=16;arm<19;arm++){
        int n=810000000+arm*1000000;
        for(int ctx=0;ctx<8;ctx++)for(int variant=0;variant<4;variant++)for(int target=0;target<3;target++)
            for(int shrink:{1,8,32,96})for(int margin:{0,5,15,30,60})
                out<<n++<<" "<<arm<<" "<<ctx<<" "<<variant<<" "<<target<<" "<<shrink<<" "<<margin<<" -\n";
    }
    out.close();assert(out);
}
int infer(const Ticket& t,const Rule& u){
    int key=context(t,u.a);int out=t.x[0]%10;
    for(int p=1;p<=5;p++){
        auto& q=t.q[p];int orig=q[0];double combined[10]={};int votes[10]={};
        for(int per=0;per<3;per++){
            Response& v=rules[u.a][per][u.c][key];
            double scores[10]={};
            bool correction=u.f==17||(u.f==18&&u.b%2==1);
            for(int i=0;i<4;i++){
                Sample& sm=v.set[p-1][i];
                double z=(10.*(sm.n+u.d));
                if(!correction)scores[q[i]]+=(10.*sm.res[0]+u.d)/z;
                else for(int j=0;j<10;j++)scores[adjust(q[i]+j)]+=(10.*sm.res[j]+u.d)/z;
            }
            int best=orig;
            for(int i=0;i<10;i++){
                if(scores[i]>scores[best]+1.e-10)best=i;
                double confidence=scores[i]-scores[orig];
                if(u.b==3)combined[i]=per?min(combined[i],confidence):confidence;
                else combined[i]+=confidence*(u.b==2?(1<<per)/7.:u.b==1?(1+per)/6.:1./3.);
            }
            if(scores[best]-scores[orig]+1.e-10>=u.e/100.)votes[best]++;
        }
        int best=orig;
        for(int j=0;j<10;j++){
            if(u.f==18){
                if(votes[j]>=(u.b<2?2:3))best=j;
            }else if(combined[j]>combined[best]+1.e-10)best=j;
        }
        if(u.f!=18&&combined[best]+1.e-10<u.e/100.)best=orig;
        out+=best*TEN[p];
    }
    return out;
}
int main(int argc,char**argv){
    if(argc==2&&string(argv[1])=="fit"){learnPast();return 0;}
    assert(argc==3);
    ios::sync_with_stdio(false);
    ifstream in("parts.bin",ios::binary);in.read((char*)rules,sizeof rules);assert(in);
    bool train=string(argv[1])=="train";
    assert(train||string(argv[1])=="later");
    vector<Draw> inputs=loadFeatures(argv[1],train?2:283,train?282:345);
    ifstream specs(argv[2]);Rule u;
    vector<uint32_t> buf(4*inputs.size()+1);
    while(specs>>u.id>>u.f>>u.a>>u.b>>u.c>>u.d>>u.e>>u.bits){
        int idx=0;buf[idx++]=u.id;
        for(auto& d:inputs)for(auto& t:d.t){
            int x=infer(t,u);
            assert(x>=0&&x<1000000&&x%10==t.x[0]%10);
            buf[idx++]=x;
        }
        cout.write((char*)buf.data(),sizeof(uint32_t)*idx);
    }
    assert(specs.eof()&&cout);
}
