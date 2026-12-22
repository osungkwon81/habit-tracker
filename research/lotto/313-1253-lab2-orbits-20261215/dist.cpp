#include "pool.hpp"
using Hist=array<vector<int>,7>;
void run(string name,string folder){
    V v=getpool(name,folder);
    Hist freq,hist;
    long long duos[7]{};
    long double variance[7]{};
    stringstream info;
    info<<name;
    for(int k=1;k<=6;k++)freq[k].resize(C[45][k]);
    for(auto x:v)visit(x,[&](int k,int j){freq[k][j]++;});
    duos[0]=12000LL*11999/2;
    for(int k=1;k<=6;k++){
        for(long long x:freq[k])duos[k]+=x*(x-1)/2;
        auto pr=minmax_element(freq[k].begin(),freq[k].end());
        info<<'\t'<<*pr.first<<'\t'<<*pr.second;
    }
    for(int t=3;t<=5;t++){
        hist[t].resize(12001);
        long double sum=0;
        for(int k=0;k<=6;k++)for(int j=0;j<=k;j++){
            long double coef=(k-j)%2?-1:1;
            sum+=coef*C[k][j]*both(t,j)*duos[k];
        }
        long double mean=12000.L*both(t,6)/C[45][6];
        variance[t]=(2*sum/C[45][6]+mean)-mean*mean;
    }
    long long tests=0;
    for(M x=63;x<=full;x=next6(x)){
        int a[7]{};
        visit(x,[&](int k,int i){if(k>=3)a[k]+=freq[k][i];});
        int z[7]={0,0,0,a[3]-3*a[4]+6*a[5]-10*a[6],a[4]-4*a[5]+10*a[6],a[5]-5*a[6],a[6]};
        if(tests%99991==0){
            int q[7]{};
            for(M y:v){int c=bits(x&y);for(int k=3;k<=6;k++)q[k]+=c>=k;}
            for(int k=3;k<=6;k++)assert(q[k]==z[k]);
        }
        assert(z[3]>=z[4]&&z[4]>=z[5]&&z[5]>=z[6]&&z[3]<=12000);
        for(int k=3;k<=5;k++)hist[k][z[k]]++;
        tests++;
    }
    assert(tests==C[45][6]);
    ofstream f("hist-"+name+".tsv");f<<"k\tgames\tcount\n";
    for(int k=3;k<=5;k++){
        long long n=0,s=0,s2=0;
        for(int i=0;i<=12000;i++)if(hist[k][i]){
            f<<k<<'\t'<<i<<'\t'<<hist[k][i]<<'\n';
            long long val=hist[k][i];s+=i*val;s2+=i*i*val;n+=val;
        }
        assert(n==tests&&s==12000*both(k,6));
        long double var=(long double)s2/n-((long double)s/n)*((long double)s/n);
        assert(abs(var-variance[k])<1.e-7);
        info<<'\t'<<setprecision(12)<<sqrt(var);
    }
    f.close();assert(f);
    {lock_guard<mutex> guard(printGuard);cout<<info.str()<<endl;}
}
int main(int argc,char**argv){
    assert(argc>=3);setup();
    for(int i=2;i<argc;i++)run(argv[i],argv[1]);
}
