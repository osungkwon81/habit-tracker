#pragma once
#include "../1105-1254-lab1-pool-20261218/bank.hpp"
#include <cstring>
using Baselines=array<Game,5>;
const string last="../1105-1254-lab1-pool-20261218/";
struct Data{
    string p;
    ifstream f,g;
    Data(string a):p(a),f(last+"state/"+a+".in",ios::binary),g("state/"+a+".ref",ios::binary){assert(f&&g);}
    void read(Source& s,Baselines& b,int t){
        assert(f.read((char*)&s,sizeof(s))&&g.read((char*)&b,sizeof(b)));
        assert(s.round==t&&s.ref[0].g==b[0].g&&s.ref[3].g==b[1].g);
        assert(s.seed==((0x4449524543543235ULL+U(stoi(p))*0x1D2BA63ULL)^(U(t)*1000003ULL)));
    }
};
struct Basis{
    array<U,2> hash;
    long long total,usage;
    int count,keep;
};
static_assert(sizeof(Basis)==40);
Basis scoreRaw(const Pool& cards,const Source& s,int keep,bool full=false){
    assert(cards.size()==L);
    static unsigned short a[45],b[990],c[14190],d[148995],e[1221759];
    memset(a,0,sizeof(a));memset(b,0,sizeof(b));memset(c,0,sizeof(c));memset(d,0,sizeof(d));memset(e,0,sizeof(e));
    long long q1=0,q2=0,q3=0,q4=0,q5=0;
    seen.reset();for(U x:s.fixed)assert(seen.add(x));
    for(U x:cards){
        assert(bits(x)==6&&x<=FULL&&seen.add(x));
        int y[6];
        for(int i=0;i<6;i++){y[i]=low(x);x&=x-1;}
        for(int i=0;i<6;i++){
            int u=y[i];q1+=a[u]++;
            for(int j=i+1;j<6;j++){
                int v=u+C[y[j]][2];q2+=b[v]++;
                for(int k=j+1;k<6;k++){
                    int w=v+C[y[k]][3];q3+=c[w]++;
                    for(int l=k+1;l<6;l++){
                        int z=w+C[y[l]][4];q4+=d[z]++;
                        for(int m=l+1;m<6;m++)q5+=e[z+C[y[m]][5]]++;
                    }
                }
            }
        }
    }
    long long pairs=400LL*L*(L-1)/2+3300*q1+6900*q2+470*q3+3606*q4+1140*q5;
    if(full){
        long long correct=0;
        for(int i=0;i<L;i++)for(int j=0;j<i;j++)correct+=cost[bits(cards[i]&cards[j])];
        assert(correct==pairs);
    }
    return {hashCodes(cards),pairs*2+1LL*L*SINGLE,2*q1+6*L-45LL*1600*1600,L,keep};
}
void verifyGames(const vector<Game>& v){
    for(auto& y:v){
        assert(linearArea(y.g)==y.v.a);
        for(int i=0;i<10;i++){
            assert(seen.present(y.g[i]));
            for(int j=0;j<i;j++)assert(bits(y.g[i]&y.g[j])<2);
        }
    }
}
void deliver(const Pool& cards){cout.write((char*)cards.data(),8*L);assert(cout);}
void oldY(Bag& b,const Baselines& r){
    for(int i:{1,2,3,4})for(U x:r[i].g)b.put(x);
    b.reserved=b.cards.size();
    Ten g=graph(b.rng,true);
    while(b.cards.size()+10<=L){
        auto p=b.rng.perm();Ten a;
        for(int j=0;j<10;j++)a[j]=relabel(g[j],p);
        b.append(a);
    }
    b.fill(-1);
}
