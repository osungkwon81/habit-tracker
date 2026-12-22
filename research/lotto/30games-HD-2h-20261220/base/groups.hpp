#pragma once
#include "../1106-1255-lab3-20261219/arms.hpp"
#include <climits>
using Pack=array<U,30>;
using Spec=array<int,12>;
using Card5=array<U,5>;
struct Input{int t,p;U seed;Pack a;};
using Signals=array<array<int,45>,24>;
vector<Signals> model;
void loadData(){
 tables();readHistory();
 model.resize(751);
 ifstream f("signals.bin",ios::binary);
 assert(f.read((char*)model.data(),model.size()*sizeof(Signals))&&f.peek()==EOF);
}
bool validPack(const Pack& g){
 for(int i=0;i<30;i++){
    if(bits(g[i])!=6||(g[i]&~FULL))return false;
    for(int j=0;j<i;j++)if(g[i]==g[j])return false;
 }
 return true;
}
vector<Input> inputs(int startp,int size,int first){
 vector<Input> v;
 for(int p=startp;p<startp+size;p++){
    ifstream f("input/"+to_string(p)+".tsv");assert(f);
    for(int i=0;i<150;i++){
       Input x;
       f>>x.t>>x.p>>x.seed;for(U& z:x.a)f>>z;
       assert(f&&x.t==first+i&&x.p==p&&x.seed==experimentSeed(p,x.t)&&validPack(x.a));
       v.push_back(x);
    }
    string tmp;assert(!(f>>tmp));
 }
 return v;
}
int area30(const Pack& v){
    Exclusion x;x.attach(v);return x.exact();
}
Pack random30(U seed){
    Rng r{seed^0xbe4baafd13be45dbULL};Pack v{};
    for(int i=0;i<30;i++)do{v[i]=r.draw();}while(find(v.begin(),v.begin()+i,v[i])!=v.begin()+i);
    return v;
}
Spec parseSpec(const string& s){
   Spec a{};string t=s;replace(t.begin(),t.end(),',',' ');istringstream in(t);for(int& k:a)in>>k;
   assert(in);return a;
}
struct Context{
    int t;
    array<array<int,45>,24> ranks{};
    array<array<int,45>,32> ord{};
    Past prior;
    explicit Context(int t):t(t),prior(t){
       for(int j=0;j<24;j++){
            auto& s=model.at(t-505)[j];
            for(int i=0;i<45;i++)for(int k=0;k<45;k++)ranks[j][i]+=(s[k]<s[i])-(s[k]>s[i]);
       }
       for(int j=0;j<32;j++){
            auto& pr=prior.at(j/8);auto& a=ord[j];
            for(int i=0;i<45;i++)for(int k=0;k<45;k++)
               a[i]+=(pr.trend(i,j%8)>pr.trend(k,j%8))-(pr.trend(i,j%8)<pr.trend(k,j%8));
       }
    }
};
vector<Context> contexts(int first){
    vector<Context> a;a.reserve(150);for(int t=first;t<first+150;t++)a.emplace_back(t);return a;
}
template<size_t K>void shufflePrefix(array<U,K>& a,int begin,int count,Rng& r){
    for(int i=count-1;i>0;i--)swap(a[begin+i],a[begin+r.roll(i+1)]);
}
U unite(const Map45& a,int j,int m){U b=0;while(m-->0)b|=a[j++];return b;}
// New group 1: ticket incidence (random, stratified, modular, partial sharing).
Card5 structure(Rng& r,int kind,int w,int bias,int mix,const Context& x){
    Card5 y{};auto perm=r.perm();
    const auto& a=x.ord.at(w);
    if(bias){
        int v[45];for(int j=0;j<45;j++)v[j]=bias*a[j]+r.roll(130);
        stable_sort(perm.begin(),perm.end(),[&](U j,U k){return v[low(j)]>v[low(k)];});
    }
    if(kind==0){for(int i=0;i<5;i++)y[i]=unite(perm,i*6,6);}
    if(kind==1){for(int i=0;i<30;i++)y[(i%5)]|=perm[i];}
    if(kind==2){
        int j=0;for(int i=0;i<5;i++){y[i]|=perm[j];y[(i+1)%5]|=perm[j++];}
        for(U& g:y){g|=unite(perm,j,4);j+=4;}
    }
    if(kind==3){
        int j=0;for(int s=0;s<5;s++)for(int k=0;k<s;k++)y[s]|=perm[j],y[k]|=perm[j++];
        for(auto& g:y){g|=unite(perm,j,2);j+=2;}
    }
    if(kind==4){
        for(int i=0;i<5;i++)for(int j=0;j<6;j++)y[i]|=perm[7*j+(i+j*(1+mix%6))%7];
    }
    if(kind==5){
        for(int i=0;i<5;i++)y[i]=pull(unite(perm,0,30+mix%16),6,r);
    }
    if(kind==6){
        int lim=2+mix%7;int n=0;
        for(int i=0;i<5;i++)for(int j=0;j<i;j++)if(n<lim)y[i]|=perm[n],y[j]|=perm[n++];
        for(U& g:y)while(bits(g)<6)g|=perm[n++];
    }
    if(kind==7){
        for(int i=0;i<5;i++)for(int j=0;j<6;j++)y[i]|=perm[5*j+(i+(mix+2)*j)%5];
    }
    return y;
}
// New group 2: fit on previous draws, compare the order and reverse order; sample by rank strata.
Card5 ranked(Rng& r,int modelNo,int style,int gain,int kind,const Context& x){
    Card5 out{};auto& s=x.ranks[modelNo%24];auto& a=x.ord[kind%32];auto p=r.perm();
    int v[45]{};
    for(int n=0;n<45;n++)v[n]=(modelNo<24?1:-1)*gain*s[n]+((kind%5)-2)*a[n]+int(r.roll(81));
    stable_sort(p.begin(),p.end(),[&](U j,U k){return v[low(j)]>v[low(k)];});
    if(style<4){
        int keep=30+(kind%16);
        if(style==0)shufflePrefix(p,0,keep,r);
        for(int i=0;i<30;i++){
           int j=style==1?(i/5%2?4-i%5:i%5):style==2?i/6:i%5;
           out[j]|=p[style==3?i*45/30:i];
        }
    } else if(style==4){
        for(int i=0;i<5;i++)out[i]=pull(unite(p,0,10),2,r)|pull(unite(p,10,35),4,r);
    } else if(style==5){
        for(int i=0;i<5;i++)out[i]=p[i]|p[9-i]|p[10+i]|p[19-i]|p[20+i]|p[29-i];
    } else if(style==6){
        for(int i=0;i<5;i++)out[i]=unite(p,5*i,6);
    } else {
        auto v=permuteAll(direct(1),p);
        for(int i=0;i<5;i++)out[i]=v[i<3?i:i+3];
    }
    return out;
}
// New group 3: construct six numbers sequentially using pairs, gaps and transitions.
Card5 relatedFive(Rng& r,int w,int policy,int depth,int style,const Context& x){
    const auto& pr=x.prior.at(w);Card5 out{};U used=0;
    for(int i=0;i<5;i++){
       U g=0;
       for(int j=0;j<6;j++){
          U choices=FULL^g;
          if(style%4==0|| (style%4==1&&j<4)|| (style%4==2&&j<2))choices&=~used;
          int best=INT_MIN;U pick=0;
          int depth0=2+depth%8;
          U recent=draws[x.t-1].win;
          if(policy==2 || policy==3)recent=draws[pr.follow[r.roll(8)]].win;
          for(int h=0;h<depth0;h++){
             U b=sampleOne(choices,r);int n=low(b);
             int v=0;for(U u=g;u;u&=u-1)v+=pr.pair[n][low(u)];
             int score=0;
             switch(policy){
              case 0:score=20*v;break;
              case 1:score=-20*v;break;
              case 2:score=40*!!(recent&b)+v*3;break;
              case 3:score=-40*!!(recent&b)-v*3;break;
              case 4:score=x.ord[w*8+6][n]-v;break;
              case 5:score=x.ord[w*8+3][n]+v;break;
              case 6:score=x.ord[w*8+2][n]-v;break;
              default:score=int(pr.repeat3(g|b))*(-24)+4*v;break;
             }
             score+=int(r.roll(4+style/4*12));
             if(score>best)best=score,pick=b;
          }
          g|=pick;
       }
       used|=g;out[i]=g;
    }
    return out;
}
Pack six(const Input& z,const Spec& s,const Context& x){
    Pack g{};
    for(int i=0;i<3;i++)copy_n(z.a.begin()+10*i,5,g.begin()+5*i);
    Rng u{z.seed^0xb5dee36fea88bb79ULL},v{z.seed^0x2ea6252714783fdfULL},w{z.seed^0x7a3e590107926667ULL};
    auto a=structure(u,s[0],s[1],s[2],s[3],x);
    auto b=ranked(v,s[4],s[5],s[6],s[7],x);
    auto c=relatedFive(w,s[8],s[9],s[10],s[11],x);
    for(int j=0;j<15;j++){
        U m=j<5?a[j]:j<10?b[j-5]:c[j-10];assert(bits(m)==6);
        while(find(g.begin(),g.begin()+15+j,m)!=g.begin()+15+j)m=w.draw();
        g[15+j]=m;
    }
    assert(validPack(g));return g;
}
