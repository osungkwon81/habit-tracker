#include "base.hpp"
using Data=array<int,54>;
array<Data,1256> prior{};
array<int,1256> countsD{};
void logResults(const Input& z,const Pack& d){
    int t=z.t;if(t==1255)return;
    int bestA=0,bestD=0,score[6]{};
    auto& stats=prior[t];countsD[t]++;
    for(int i=0;i<30;i++){
        int xa=bits(z.a[i]&draws[t].win),xd=bits(d[i]&draws[t].win);
        bestA=max(bestA,xa);bestD=max(bestD,xd);
        if(xd>=3)score[i/5]=1;
    }
    stats[0]+=(bestD>=3)-(bestA>=3);stats[1]+=(bestD>=4)-(bestA>=4);stats[2]+=bestD>=3;
    for(int j=0;j<6;j++)stats[3+j]+=score[j];
    for(int i=0;i<30;i++)if(bits(d[i]&draws[t].win)>=3){
        int hit=bits(d[i]&draws[t].win);
        for(U x=d[i]&draws[t].win;x;x&=x-1)stats[9+low(x)]+=hit==3?1:3;
    }
}
void saveHistory(){
    ofstream out("data/past.bin",ios::binary);assert(out);
    for(int t=655;t<=1255;t++){
        Trend past{};
        for(int w=0;w<6;w++){
            auto& m=past[w];int n=windowsD[w];
            for(int h=1;h<=n;h++){
                assert(countsD[t-h]==16&&t-h<t);
                auto& stat=prior[t-h];m.delta+=stat[0];m.upper+=stat[1];m.absolute+=stat[2];
                m.momentum+=(h<=n/2?1:-1)*stat[2];
                for(int j=0;j<6;j++)m.byGroup[j]+=stat[3+j];
                for(int i=0;i<45;i++)m.byNumber[i]+=stat[9+i];
            }
        }
        emit(out,past);
    }
    out.close();assert(out);
}
int main(){
    loadData();
    ifstream f("base/config.txt");Spec b,d,h,j;
    for(auto ptr:{&b,&d,&h,&j})for(int& x:*ptr)f>>x;assert(f);
    for(auto r:vector<array<int,4>>{{505,3301,16,-1},{655,3321,16,-1},{805,3341,16,0},{955,2001,16,16},{1106,2101,100,32},{1106,3001,10,132}}){
        int first=r[0],q=r[1],n=r[2],offset=r[3];
        auto ctx=contexts(first);
        for(int p=q;p<q+n;p++){
            ifstream a("data/"+to_string(p)+".origin",ios::binary);
            ifstream x("base/X"+to_string(p)+".raw",ios::binary);
            ifstream y("base/H27.raw",ios::binary),z("base/H29.raw",ios::binary);
            if(offset>=0){auto pos=(offset+p-q)*150*256;y.seekg(pos);z.seekg(pos);}
            ofstream out("data/"+to_string(p)+".sample",ios::binary);assert(out&&a);
            for(int u=0;u<150;u++){
                RowHD w{};assert(a.read((char*)&w.orig,sizeof(Record)));
                auto& row=w.orig.row;
                assert(row.t==first+u&&row.p==p&&row.seed==experimentSeed(p,row.t)&&validPack(row.a));
                if(u==p%150)assert(cover(row.a)==w.orig.a);
                if(first>=1106){
                    Hand old;readHand(x,old,false);assert(old.g==row.a&&old.area==w.orig.a);
                    x.seekg(2*252,ios::cur);readHand(x,w.d,false);x.seekg(3*252,ios::cur);
                }
                if(first<1106||u==p%150){
                    auto hand=coordinate(six(row,b,ctx[u]),5,d,row.seed);
                    if(first>=1106)assert(w.d.g==hand&&cover(hand)==w.d.area);
                    else w.d={hand,cover(hand)};
                }
                if(p<q+16&&q!=3001)logResults(row,w.d.g);
                if(first==505)continue;
                if(offset>=0){readHand(y,w.h27,true);readHand(z,w.h29,true);}
                if(offset<0||u==p%150){
                    auto a1=combine(w.orig,27,h),a2=combine(w.orig,29,j);
                    if(offset<0){w.h27={a1.g,a1.areas};w.h29={a2.g,a2.areas};}
                    else assert(a1.g==w.h27.g&&a2.g==w.h29.g);
                }
                assert(shared(row.a,w.h27.g)==27&&shared(row.a,w.h29.g)==29);
                emit(out,w);
            }
            out.close();assert(out);cout<<p<<" "<<time(nullptr)<<endl;
        }
    }
    Context ctx(1105);
    for(int p=2101;p<=2116;p++){
        ifstream in("base/pre"+to_string(p)+".tsv");
        Input z{};in>>z.t>>z.p>>z.seed;for(U& v:z.a)in>>v;
        assert(in&&z.t==1105&&z.p==p&&z.seed==experimentSeed(p,1105)&&validPack(z.a));
        logResults(z,coordinate(six(z,b,ctx),5,d,z.seed));
    }
    saveHistory();
}
