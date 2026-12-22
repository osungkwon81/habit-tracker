#include "common.hpp"
struct Exposure {
    vector<int> freq[6];
    Exposure(){for(int i=1;i<=5;i++)freq[i].resize(C[45][i]);}
    template<bool put> long penalty(U m,int mode){
        static const int w[2][6]={{0,1,250,130,0,0},{0,1,4,90,2000,50000}};
        int v[6],j=0;for(U y=m;y;y&=y-1)v[j++]=low(y);assert(j==6);
        int n[6]{};
        for(int a=0;a<6;a++){
            int ia=v[a];n[1]+=freq[1][ia];if(put)++freq[1][ia];
            for(int b=a+1;b<6;b++){
                int ib=ia+C[v[b]][2];n[2]+=freq[2][ib];if(put)++freq[2][ib];
                for(int c=b+1;c<6;c++){
                    int ic=ib+C[v[c]][3];n[3]+=freq[3][ic];if(put)++freq[3][ic];
                    if(!put&&!mode)continue;
                    for(int d=c+1;d<6;d++){
                        int id=ic+C[v[d]][4];n[4]+=freq[4][id];if(put)++freq[4][id];
                        for(int e=d+1;e<6;e++){
                            int ie=id+C[v[e]][5];n[5]+=freq[5][ie];if(put)++freq[5][ie];
                        }
                    }
                }
            }
        }
        long cost=0;for(int i=1;i<=5;i++)cost+=long(n[i])*w[mode][i];return cost;
    }
    void report(){
        for(int j=1;j<=5;j++){
            auto& v=freq[j];double avg=accumulate(v.begin(),v.end(),0.)/v.size(),sd=0.;
            for(int a:v)sd+=(a-avg)*(a-avg);
            cout<<j<<' '<<*min_element(v.begin(),v.end())<<' '<<*max_element(v.begin(),v.end())<<' '<<sqrt(sd/v.size())<<' '<<count(v.begin(),v.end(),0)<<endl;
        }
    }
};
int main(){
    tables();Index mem;
    for(int i=0;i<2;i++){
        Rng rng{0x431790e496525a4aULL+i};Exposure x;mem.reset();
        string name=i?"Q":"P";cout<<name<<endl;ofstream out("template-"+name+".tsv");
        for(int k=0;k<L;k++){
            long best=1L<<40;U pick=0;
            for(int j=0;j<160;j++){
                U m=rng.draw();long v=x.penalty<false>(m,i);
                if(v<best&&!mem.present(m)){best=v;pick=m;}
            }
            assert(pick&&mem.add(pick));x.penalty<true>(pick,i);out<<pick<<'\n';
        }
        x.report();
    }
}
