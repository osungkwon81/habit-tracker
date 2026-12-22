#include <cstdint>
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <cassert>
#include <vector>
#include <cstdlib>
using namespace std;
using U=uint64_t;
using Hand=array<U,10>;
struct Input{U salt;Hand x,y;array<U,20> fixed;U menu[32][24];};
struct Rule{int left,right,want,lead,merit,first,depth,pick;};
U shuffle64(U x){x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;return x^(x>>31);}
struct Set{
    int n=0;Hand games{};U once=0,twice=0;
    bool accept(U x)const{
        for(int j=0;j<n;j++)if(popcount(x&games[j])>1)return false;
        return true;
    }
    void put(U x){assert(n<10);games[n++]=x;twice|=once&x;once|=x;}
};
struct Prep{
    const Input& row;U p[20]{};int tie[20]{},joint[20]{},freq[20]{},strength[20]{},extra[20]{};
    int order[8][2][10];
    Prep(const Input& t):row(t){
        for(int i=0;i<20;i++){
            U x=p[i]=i<10?t.x[i]:t.y[i-10];tie[i]=shuffle64(x^t.salt)%101;
            for(U y:t.fixed){int c=popcount(x&y);freq[i]+=c;extra[i]+=c*(c-1)/2;}
            for(U y:i<10?t.y:t.x){int c=popcount(x&y);joint[i]+=(x==y);strength[i]+=c+c*(c-1);}
        }
        int value[8][20];
        for(int i=0;i<20;i++){
            int score[]={tie[i],joint[i]*60+strength[i],-strength[i],freq[i]+3*extra[i],-freq[i]-3*extra[i],
              20*joint[i]-extra[i],-abs(freq[i]-16),strength[i]-4*extra[i]};
            for(int j=0;j<8;j++)value[j][i]=score[j]*128+tie[i];
        }
        for(int j=0;j<8;j++)for(int bank=0;bank<2;bank++){
            auto first=order[j][bank];
            for(int i=0;i<10;i++)first[i]=i+10*bank;
            sort(first,first+10,[&](int a,int b){return value[j][a]>value[j][b];});
        }
    }
    Hand form(const Rule& r) const{
        const int side=r.lead&1;
        for(int attempt=0;attempt<12;attempt++){
            Set deck;
            if(r.first){
                int n0=r.first==2?min(2,r.want):1;
                for(int i=0;i<24&&deck.n<n0;i++){
                    U x=row.menu[((i&1)?r.right:r.left)][(r.depth+i+attempt)%24];
                    if(deck.accept(x))deck.put(x);
                }
            }
            int init=deck.n;
            int a=0,b=0;
            auto insert=[&](int bank,int& cur){
                while(cur<10){
                    U x=p[order[r.merit][bank][(cur++ + attempt)%10]];
                    if(deck.accept(x)){deck.put(x);return true;}
                }
                return false;
            };
            if(!insert(side,a)||!insert(1-side,b))continue;
            int stop=10-r.want+init;
            while(deck.n<stop){
                int i=deck.n-init;
                bool first=r.lead<2?(i%2==0):r.lead<4?(i<6):(i%3!=1);
                if(first){
                    if(!insert(side,a)&&!insert(1-side,b))break;
                }else if(!insert(1-side,b)&&!insert(side,a))break;
            }
            auto slot=[&](int idx){
                int source=(idx&1)?r.right:r.left;
                int j=r.left==r.right?idx:idx/2;
                return row.menu[source][(r.depth+attempt+j)%24];
            };
            int step=r.left==r.right?24:48;
            if(r.pick){
                while(deck.n<10){
                    int high=-100000000;U elected=0;
                    for(int j=0;j<step;j++){
                        U x=slot(j);
                        if(!deck.accept(x))continue;
                        int num=popcount(x&deck.once),rep=popcount(x&deck.twice);
                        int points[]={0,-num*4-3*rep,-abs(num-3)*3-rep,num-4*rep,-rep*8-num,rep*2+num};
                        int score=60*points[r.pick]-j;
                        if(score>high){elected=x;high=score;}
                    }
                    if(!elected)break;
                    deck.put(elected);
                }
            }
            for(int j=0;j<step && deck.n<10;j++){
                U x=slot(j);if(deck.accept(x))deck.put(x);
            }
            for(int p0=0;p0<32 && deck.n<10;p0++){
                int slot0=(p0*13+r.left+attempt)%32;
                for(int j=0;j<24&&deck.n<10;j++){
                    U x=row.menu[slot0][(j+r.depth)%24];
                    if(deck.accept(x))deck.put(x);
                }
            }
            if(deck.n==10)return deck.games;
        }
        assert(false);return {};
    }
};
int main(){
    int n=0;assert(fread(&n,4,1,stdin)==1&&n>0&&n<=1024);
    vector<Rule> rules(n);
    assert(fread(rules.data(),sizeof(Rule),n,stdin)==size_t(n));
    for(auto r:rules)assert(r.left>=0&&r.left<32&&r.right>=0&&r.right<32&&r.want>=1&&r.want<=8&&r.merit>=0&&r.merit<8&&r.pick>=0&&r.pick<6);
    Input t;
    vector<Hand> output(n);
    while(fread(&t,sizeof(t),1,stdin)){
        Prep src(t);
        for(int i=0;i<n;i++)output[i]=src.form(rules[i]);
        assert(fwrite(output.data(),sizeof(Hand),n,stdout)==size_t(n));
    }
    assert(feof(stdin)&&!ferror(stdin));
}
