#include "../1105-1254-lab1-coverage-20261217/common.hpp"
int freq3[14190],freq4[148995],freq5[1221759];
uint8_t freq6[ALL];
int hist[L+1],v[6];
template<int cur,int n>inline int total(int prefix,int offset){
    if constexpr(cur==n){
        if constexpr(n==3)return freq3[prefix];
        if constexpr(n==4)return freq4[prefix];
        if constexpr(n==5)return freq5[prefix];
        return freq6[prefix];
    }else{
        int s=0;
        for(int j=offset;j<=6-(n-cur);j++)s+=total<cur+1,n>(prefix+C[v[j]][cur+1],j+1);
        return s;
    }
}
int main(){
    tables();ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;assert(cin.read((char*)&n,4));
    for(int k=0;k<n;k++){
        fill_n(freq3,14190,0);fill_n(freq4,148995,0);fill_n(freq5,1221759,0);fill_n(freq6,ALL,0);fill_n(hist,L+1,0);
        for(int q=0;q<L;q++){
            U x;assert(cin.read((char*)&x,8)&&bits(x)==6&&x<=FULL);
            int id=rank6(x);assert(!freq6[id]);freq6[id]=1;
            for(U a=x;a;a&=a-1)for(U b=a&(a-1);b;b&=b-1)for(U c=b&(b-1);c;c&=c-1){
                int p=low(a)+C[low(b)][2]+C[low(c)][3];freq3[p]++;
                for(U d=c&(c-1);d;d&=d-1){
                    int h=p+C[low(d)][4];freq4[h]++;
                    for(U e=d&(d-1);e;e&=e-1)freq5[h+C[low(e)][5]]++;
                }
            }
        }
        int counter=0;
        for(v[5]=5;v[5]<45;v[5]++)for(v[4]=4;v[4]<v[5];v[4]++)
        for(v[3]=3;v[3]<v[4];v[3]++)for(v[2]=2;v[2]<v[3];v[2]++)
        for(v[1]=1;v[1]<v[2];v[1]++)for(v[0]=0;v[0]<v[1];v[0]++){
            int y=total<0,3>(0,0)-3*total<0,4>(0,0)+6*total<0,5>(0,0)-10*freq6[counter++];
            assert(y>=0&&y<=L);hist[y]++;
        }
        assert(counter==ALL);
        cout.write((char*)hist,sizeof(hist));
    }
    assert(cin.peek()==EOF);cout.flush();assert(cout);
}
