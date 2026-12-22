#include <algorithm>
#include <array>
#include <cstdint>
#include <bit>
#include <cassert>
#include <cstdio>
#include <vector>
using namespace std;
using U=uint64_t;
using Hand=array<U,10>;
struct Input {array<U,20> previous,anchor;U source[32][24];};
struct Rule {int objective,rounds,mode,offset;};
struct Value {int pair=0,close=0,fixed=0,overlap=0,similar=0;};
Value lookup(const Input& in,U x){
    Value v{};
    for(U p:in.previous){
        int g=popcount(p&x);v.pair+=g*(g-1)/2;v.close=max(v.close,g);v.similar+=g>=3;
    }
    for(U p:in.anchor){
        int g=popcount(p&x);v.fixed+=g*(g-1)/2;v.overlap+=g;
    }
    return v;
}
int prior(const Value& v,int tag){
    switch(tag){
        case 0:return 0;
        case 1:return -4*v.pair-8*v.similar;
        case 2:return -6*v.fixed-2*v.overlap;
        case 3:return -2*v.pair-3*v.fixed;
        case 4:return 3*v.pair+6*v.similar;
        case 5:return -12*abs(v.close-3)-v.pair;
        case 6:return v.overlap+3*v.fixed-3*v.pair;
        case 7:return -6*abs(v.pair-4)-4*abs(v.fixed-3);
        default:assert(false);return 0;
    }
}
struct Limit{
    U one=0,two=0;
    void push(U x){two|=one&x;one|=x;}
    int gain(U x,int mode)const{
        int used=popcount(one&x),multi=popcount(two&x);
        int score[]={-30*used-9*multi,-10*used-28*multi,-8*used-4*multi,-12*abs(used-3)-8*multi};
        return score[mode];
    }
};
void improve(const Input& row,Hand& hand, Rule r,const Value menu[32][24]){
    int weight[10];bool hold[10]{};
    for(int i=0;i<10;i++){
        U x=hand[i];hold[i]=find(row.previous.begin(),row.previous.end(),x)!=row.previous.end();
        weight[i]=prior(lookup(row,x),r.objective);
    }
    for(int t=0;t<r.rounds;t++){
        Limit remaining[10];int current[10];
        for(int i=0;i<10;i++){
            if(hold[i])continue;
            for(int j=0;j<10;j++)if(j!=i)remaining[i].push(hand[j]);
            current[i]=weight[i]+remaining[i].gain(hand[i],r.mode);
        }
        int slot=-1,change=0,points=0;U next=0;
        for(int a=0;a<32;a++)for(int z=0;z<3;z++){
            int rank=(r.offset+z*7+t*3)%24;
            U x=row.source[a][rank];
            int conflict=-1;
            for(int i=0;i<10;i++)if(popcount(x&hand[i])>1){
                if(conflict!=-1||hold[i]){conflict=-2;break;}
                conflict=i;
            }
            if(conflict==-2)continue;
            int p=prior(menu[a][rank],r.objective);
            for(int i=(conflict<0?0:conflict);i<(conflict<0?10:conflict+1);i++){
                if(hold[i])continue;
                int gain=p+remaining[i].gain(x,r.mode)-current[i];
                if(gain>change){slot=i;next=x;change=gain;points=p;}
            }
        }
        if(slot<0)break;
        hand[slot]=next;weight[slot]=points;
    }
}
int main(){
    int n=0;assert(fread(&n,sizeof(n),1,stdin)&&n>0&&n<=480);
    vector<Rule> rules(n);assert(fread(rules.data(),sizeof(Rule),n,stdin)==size_t(n));
    Input in;vector<Hand> games(n);
    while(fread(&in,sizeof(in),1,stdin)){
        assert(fread(games.data(),sizeof(Hand),n,stdin)==size_t(n));
        Value table[32][24];
        for(int j=0;j<32;j++)for(int i=0;i<24;i++)table[j][i]=lookup(in,in.source[j][i]);
        for(int j=0;j<n;j++)improve(in,games[j],rules[j],table);
        assert(fwrite(games.data(),sizeof(Hand),n,stdout)==size_t(n));
    }
    assert(feof(stdin)&&!ferror(stdin));
}
