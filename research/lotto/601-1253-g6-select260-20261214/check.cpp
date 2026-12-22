#include "frozen.hpp"
struct Record {uint16_t ix[260],slot[10];int area;};
struct Score {uint16_t sub[5],final[10];uint8_t grade[10];};
static_assert(sizeof(Record)==544 && sizeof(Score)==40);
int main(int argc,char** argv){
    if(argc!=7)return 1;
    tables();
    int lo=std::stoi(argv[4]),hi=std::stoi(argv[5]),n=std::stoi(argv[6]);
    std::ifstream draws(argv[1]),bank(argv[2],std::ios::binary),selection(argv[3],std::ios::binary);
    for(int r=1;r<=hi;r++){
        int round,ball;draws>>round;assert(round==r);
        Mask win=0;
        for(int k=0;k<6;k++){draws>>ball;win|=Mask(1)<<(ball-1);}
        draws>>ball;Mask bonus=Mask(1)<<(ball-1);
        assert(draws && bits(win)==6 && !(win&bonus));
        if(r<lo)continue;
        Deck d;bank.read((char*)d.data(),sizeof(d));assert(bank);
        uint8_t grades[L];int seen[L]{},all[2][L]{};
        for(int i=0;i<L;i++){
            int h=bits(d[i]&win);
            grades[i]=h==6?1:h==5?((d[i]&bonus)?2:3):h==4?4:h==3?5:0;
        }
        for(int t=0;t<n;t++){
            Record x;selection.read((char*)&x,sizeof(x));assert(selection);
            Score y{};Set games;
            for(int i:x.ix){
                assert(i>=0 && i<L && seen[i]!=t+1);seen[i]=t+1;
                if(grades[i])y.sub[5-grades[i]]++;
                if(n==504 && t>=410)++all[int(t>=457)][i];
            }
            for(int i=0;i<10;i++){
                assert(x.slot[i]<260);
                for(int j=0;j<i;j++)assert(x.slot[i]!=x.slot[j]);
                int id=x.ix[x.slot[i]];
                y.final[i]=id;y.grade[i]=grades[id];games[i]=d[id];
            }
            assert(x.area>0 && x.area<=1941300);
            if((r-lo)%89==0 || (t+17*r)%101==0 || y.sub[4])assert(Layout(games).covered==x.area);
            std::cout.write((char*)&y,sizeof(y));
        }
        if(n==504)for(auto& v:all)for(int q:v)assert(q==1 || q==2);
    }
    std::cout.flush();assert(selection.peek()==EOF && bank.peek()==EOF);
    return std::cout?0:5;
}
