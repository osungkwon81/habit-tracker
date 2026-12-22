#include "common.hpp"
#include "suite.hpp"
Spec orderSpec{};
Params spec[2][4];
using Sample=array<Batch,10>;
Sample draws[346];
bool finalStage=false;
template<class M> Batch generateOne(const History& past, DataRow& row, const Params& s) {
    M candidate{};
    candidate.prepare(past,row);
    Batch b=candidate.pick(s);assert(row.legal(past,b));return b;
}
Sample issue(const History& past,int r,Batch a,Sample now={}){
    if(finalStage){
        for(int k=0;k<2;k++){
            trained=k==0;int off=2+4*k;
            DataRow row{r,a,now[1],now[off+2]};
            now[off+3]=generateOne<Layer4>(past,row,spec[k][3]);
        }
        return now;
    }
    Order o{};o.prepare(past,r,a);o.begin(orderSpec);
    now[0]=a;now[1]=o.issue(orderSpec,0);
    for(int k=0;k<2;k++){
        trained=k==0;int off=2+4*k;
        DataRow row{r,a,now[1],{}};
        now[off]=row.prior=generateOne<Layer1>(past,row,spec[k][0]);
        now[off+1]=row.prior=generateOne<Layer2>(past,row,spec[k][1]);
        now[off+2]=row.prior=generateOne<Layer3>(past,row,spec[k][2]);
    }
    return now;
}
int main(int argc,char** argv){
    assert(argc==4);finalStage=string(argv[3])=="final";
    ifstream ord("../adaptive-six-345/chosen3.dat");string line;
    getline(ord,line);for(int& x:orderSpec)ord>>x;
    assert(ord&&orderSpec.back()<=0);
    for(int k=0;k<2;k++)for(int j=0;j<(finalStage?4:3);j++){
        string trackName=string(k?"H":"T")+to_string(j+1);
        ifstream f("locked-"+trackName+".dat"),truth("issued-"+trackName+".dat");
        getline(f,line);long long skip;
        for(int z=0;z<32;z++)f>>skip;
        for(int& x:spec[k][j])f>>x;
        assert(f);
        for(int r=2;r<=345;r++){
            int a;truth>>a;assert(a==r);
            for(int& x:draws[r][2+4*k+j])truth>>x;
            assert(truth);
        }
    }
    Data data;data.load(345);History past{};past[1]=data.y[1];
    for(int r=2;r<=345;r++){
        auto &row=data.rows[r];
        draws[r][0]=row.a;draws[r][1]=row.p;
        auto roll=issue(past,r,row.a,finalStage?draws[r]:Sample{});
        assert(roll==draws[r]);past[r]=data.y[r];
    }
    cout<<"replayed 344 x "<<(finalStage?2:8)<<endl;
    ifstream f(argv[1]),pre;ofstream tmp,out;
    if(finalStage){pre.open(argv[2]);out.open("control.csv");}else tmp.open(argv[2]);
    out<<"run,model,first7,first6,first5,first4,first3,first1,all7,all6,all5,all4,all3,all1\n";
    for(int rep=0;rep<1024;rep++){
        fill(past.begin()+283,past.end(),0);
        Stats stats[10]{};
        for(int r=283;r<=345;r++){
            int i,rd,y;Batch a;
            f>>i>>rd;assert(i==rep&&rd==r);
            for(int& x:a)f>>x;
            if(r==283)assert(a==data.rows[283].a);
            Sample seedBatch{};
            if(finalStage){
                for(int k=0;k<10;k++)if(k!=5&&k!=9)for(auto &x:seedBatch[k])pre>>x;
                assert(pre&&seedBatch[0]==a);
            }
            auto issued=issue(past,r,a,seedBatch);
            if(!finalStage){
                for(int k=0;k<10;k++)if(k!=5&&k!=9)for(int x:issued[k])tmp<<x<<' ';
                tmp<<'\n';
                assert(tmp);
            }
            f>>y;assert(f);past[r]=y;
            if(finalStage)for(int k=0;k<10;k++)add(stats[k],y,issued[k]);
        }
        if(finalStage)for(int k=0;k<10;k++){
            out<<rep<<','<<(k==0?"A":k==1?"P":string(k<6?"T":"H")+to_string((k-2)%4+1));
            for(int v:stats[k])out<<','<<v;
            out<<'\n';
        }
    }
    cout<<"virtual 64512 x "<<(finalStage?2:8)<<endl;
}
