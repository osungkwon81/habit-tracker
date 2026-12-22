#include "models.hpp"
struct Exact {
    vector<M> win;
    vector<uint16_t> occ[6];
    long long same[7]{};
    Exact(){
        win.resize((C[45][6]+63)/64);
        for(int t=1;t<=5;t++)occ[t].resize(C[45][t]);
        same[0]=12000LL*11999/2;
    }
    void game(M x){
        visit(x,[&](int t,int i){if(t<6)same[t]+=occ[t][i]++;});
        int vals[6];int n=0;
        for(M v=x;v;v&=v-1)vals[n++]=low(v);
        for(int skip=0;skip<6;skip++){
            int z[6];int c=0;
            for(int i=0;i<5;i++){z[i]=vals[i+(i>=skip)];c+=C[z[i]][i+2];}
            z[5]=45;int lower=0;
            for(int pos=0;pos<6;pos++){
                for(int u=lower;u<z[pos];u++){
                    int addr=c+C[u][pos+1];
                    win[addr>>6]|=M(1)<<(addr&63);
                }
                if(pos<5)c+=C[z[pos]][pos+1]-C[z[pos]][pos+2];
                lower=z[pos]+1;
            }
        }
    }
    void compute(ostream& out){
        int hits=0;for(M x:win)hits+=bits(x);
        out<<'\t'<<hits;
        for(int t=3;t<=5;t++){
            long double count=0;
            for(int k=0;k<=5;k++)for(int j=0;j<=k;j++){
                long double mu=(k-j)%2?-1:1;
                count+=mu*C[k][j]*both(t,j)*same[k];
            }
            long double mean=both(t,6)*12000.L/C[45][6];
            long double var=(2*count/C[45][6]+mean)-mean*mean;
            assert(var>=0);
            out<<'\t'<<setprecision(14)<<sqrt(var);
        }
    }
};
int main(int argc,char**argv){
    string work=argv[1];loadModel(work);initBank(work);
    int p=stoi(argv[2]);
    auto suite=make_unique<Suite>();
    for(int a=1001;a<=1253;a+=50){
        int b=min(1253,a+49);
        string tag=to_string(p)+"-"+to_string(a)+"-"+to_string(b);
        ifstream src(work+"/../raw-"+tag+".dat",ios::binary);
        for(int t=a;t<=b;t++){
            Input d;
            assert(src.read((char*)&d,108452)&&d.panel==p&&d.round==t);
            populate(*suite,d);
            auto& h=(*suite)[10];
            Exact half;
            bool used[12000]{};
            for(int k:d.origin){used[k]=true;half.game(d.pool[k]);}
            Exact current=half;
            for(int j=0;j<12000;j++)if(!used[j])current.game(d.pool[j]);
            for(int j=6000;j<12000;j++)half.game(h[j]);
            cout<<p<<'\t'<<t;current.compute(cout);half.compute(cout);cout<<'\n';
        }
        assert(src.peek()==EOF);
    }
}
