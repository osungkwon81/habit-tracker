#define main previous_audit
#include "../1105-1254-lab1-hybrid-20261217/audit.cpp"
#undef main
constexpr int k=3;
using Ten=array<U,10>;
struct Forecast {array<U,20> fixed;array<Ten,k+1> picks;};
static_assert(sizeof(Forecast)==480);
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    for(int n=0;n<=45;n++){choose[n][0]=1;if(n)for(int j=1;j<=6;j++)choose[n][j]=choose[n-1][j]+choose[n-1][j-1];}
    int n;assert(cin.read((char*)&n,4)&&n==71);
    array<vector<int8_t>,k> count;for(auto& z:count)z.resize(total);
    Field fixed(words),original(words),other(words);
    for(int i=0;i<n;i++){
        Forecast f;assert(cin.read((char*)&f,sizeof(f)));
        auto& base=f.picks[0];
        if(base==f.picks[1]&&base==f.picks[2]&&base==f.picks[3])continue;
        fill(fixed.begin(),fixed.end(),0);fill(original.begin(),original.end(),0);
        for(U m:f.fixed)mark(fixed,m);
        for(U m:base)mark(original,m);
        for(int j=0;j<k;j++){
            auto& alt=f.picks[j+1];if(alt==base)continue;
            fill(other.begin(),other.end(),0);
            for(U m:alt)mark(other,m);
            for(int w=0;w<words;w++){
                U v=(original[w]^other[w])&~fixed[w];
                while(v){
                    int r=__builtin_ctzll(v);v&=v-1;
                    count[j][w*64+r]+=((other[w]>>r)&1)?1:-1;
                }
            }
        }
    }
    assert(cin.peek()==EOF);
    for(auto& q:count){
        int hist[143]{};
        for(auto v:q)hist[71+v]++;
        cout.write((char*)hist,sizeof(hist));
    }
}
