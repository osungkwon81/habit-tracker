#include "geometry.hpp"
#include <array>
// Verify intersection counts directly for a canonical triple of each feasible type.
int main(){
    tables();
    ofstream out("result/triple-space.tsv");assert(out);
    for(int c=0;c<=3;c++)for(int b=0;b<=min(c,2);b++)for(int a=0;a<=b;a++)for(int h=0;h<=a;h++){
        int sz[]={45-18+a+b+c-h,6-a-b+h,6-a-c+h,a-h,6-b-c+h,b-h,c-h,h};
        if(*min_element(sz,sz+8)<0) continue;
        U g[3]={};int pos=0;
        for(int x=0;x<8;x++)for(int i=0;i<sz[x];i++){
            for(int j=0;j<3;j++)if(x&(1<<j))g[j]|=1ULL<<pos;
            pos++;
        }
        assert(pos==45&&bits(g[0])==6&&bits(g[1])==6&&bits(g[2])==6);
        assert(bits(g[0]&g[1])==a&&bits(g[0]&g[2])==b&&bits(g[1]&g[2])==c&&bits(g[0]&g[1]&g[2])==h);
        int n=0,three=0,pair=0;
        for(int i=0;i<40;i++)for(int j=i+1;j<41;j++)for(int k=j+1;k<42;k++)
        for(int l=k+1;l<43;l++)for(int m=l+1;m<44;m++)for(int r=m+1;r<45;r++){
            U x=(1ULL<<i)|(1ULL<<j)|(1ULL<<k)|(1ULL<<l)|(1ULL<<m)|(1ULL<<r);
            bool p=bits(x&g[1])>=3&&bits(x&g[2])>=3;
            pair+=p;three+=p&&bits(x&g[0])>=3;n++;
        }
        assert(n==ALL&&pair==cost[c]);
        out<<a<<'\t'<<b<<'\t'<<c<<'\t'<<h<<'\t'<<three<<endl;
    }
    out.close();assert(out);
    // Exhaustively tabulate how many of the ten games pay for each draw.
    Ten g=direct(1);long long payouts[11]{},upper=0,total=0;
    int pairs[7]={};
    for(int i=0;i<10;i++)for(int j=0;j<i;j++)pairs[bits(g[i]&g[j])]++;
    assert(pairs[0]==30&&pairs[1]==15);
    for(U x=63;x<=FULL;){
        int paid=0,atleast4=0;
        for(auto entry:g){
            paid+=bits(x&entry)>=3;
            atleast4+=bits(x&entry)>=4;
        }
        ++payouts[paid];upper+=atleast4>0;++total;
        U bit=x&-x;U next=x+bit;x=next|(((x^next)>>2)/bit);
    }
    assert(total==ALL&&ALL-payouts[0]==1875065&&payouts[4]==15&&upper==113500);
    ofstream checks("result/multiplicity.tsv");assert(checks);
    for(int n=0;n<=10;n++)checks<<n<<'\t'<<payouts[n]<<'\n';
    for(auto v:cost)cout<<v<<" ";
    cout<<endl;
    cout<<total<<' '<<total-payouts[0]<<' '<<upper<<endl;
}
