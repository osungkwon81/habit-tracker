#define main original_probability_main
#include "../1105-1254-lab1-ws-20261219/check.cpp"
#undef main
#include <cstring>
void upper(Field& a,U m) {
    auto put=[&](U x){
        int pos=0;
        for(int i=1;i<=6;i++){pos+=choose_[__builtin_ctzll(x)][i];x&=x-1;}
        a[pos>>6]|=U(1)<<(pos&63);
    };
    combinations<4>(m,0,[&](U x){combinations<2>(full^m,x,put);});
    combinations<5>(m,0,[&](U x){combinations<1>(full^m,x,put);});
    put(m);
}
void draw(Field& low,Field& hi,const Ten& g) {
    memset(low.data(),0,words*8);memset(hi.data(),0,words*8);
    for(U x:g){mark(low,x);upper(hi,x);}
}
int main(){
    for(int i=0;i<=45;i++){
        choose_[i][0]=1;
        if(i)for(int j=1;j<=6;j++)choose_[i][j]=choose_[i-1][j]+choose_[i-1][j-1];
    }
    assert(choose_[45][6]==total);
    Field a(words),b(words),c(words),d(words);
    int count;Ten h,j,x;
    while(fread(&count,4,1,stdin)){
        assert(count>=1&&count<=30);
        pull(h);pull(j);
        draw(a,b,h);draw(c,d,j);
        int parent[6]={};
        for(int i=0;i<words;i++){
            parent[0]+=__builtin_popcountll(a[i]);parent[1]+=__builtin_popcountll(b[i]);
            parent[2]+=__builtin_popcountll(c[i]);parent[3]+=__builtin_popcountll(d[i]);
            a[i]|=c[i];b[i]|=d[i];
            parent[4]+=__builtin_popcountll(a[i]);parent[5]+=__builtin_popcountll(b[i]);
        }
        assert(parent[1]==113500&&parent[3]==113500);
        assert(fwrite(parent,sizeof(parent),1,stdout)==1);
        for(int r=0;r<count;r++){
            pull(x);draw(c,d,x);
            int result[5]={};
            for(int i=0;i<words;i++){
                result[0]+=__builtin_popcountll(c[i]);
                result[1]+=__builtin_popcountll(d[i]);
                result[2]+=__builtin_popcountll(c[i]&~a[i]);
                result[3]+=__builtin_popcountll(d[i]&~a[i]);
                result[4]+=__builtin_popcountll(d[i]&~b[i]);
            }
            assert(result[0]>=result[1]&&result[1]<=113500&&result[2]>=result[3]);
            assert(fwrite(result,sizeof(result),1,stdout)==1);
        }
    }
    assert(feof(stdin)&&!ferror(stdin));
}
