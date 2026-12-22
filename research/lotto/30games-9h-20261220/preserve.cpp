#define main ordinary_comparison
#include "blind.cpp"
#undef main
vector<array<int,5>> choices;
Pack chooseFive(const Pack& def,const Pack& b){
   int cur[30];Pack src=def;
   for(int i=0;i<15;i++)cur[i]=10*(i/5)+i%5;
   U u[45];for(int i=0;i<30;i++)u[i]=def[i];
   for(int i=15;i<30;i++){u[i+15]=b[i];cur[i]=i+15;}
   int pen[45][45];
   for(int i=0;i<45;i++)for(int j=0;j<45;j++)pen[i][j]=(u[i]==u[j])?100000000:cost[bits(u[i]&u[j])]-400;
   for(int pass=0;pass<8;pass++){
       bool improved=false;
       for(int k=0;k<3;k++){
           int ext[10]{};for(int p=0;p<10;p++)for(int j=0;j<30;j++)if(j/5!=k)ext[p]+=pen[10*k+p][cur[j]];
           auto rating=[&](const array<int,5>& v){
              long long c=0;
              for(int j=0;j<5;j++){
                c+=ext[v[j]];for(int h=0;h<j;h++)c+=pen[10*k+v[j]][10*k+v[h]];
              }
              return c;
           };
           array<int,5> best{};for(int j=0;j<5;j++)best[j]=cur[5*k+j]-10*k;
           long long val=rating(best);
           for(const auto& q:choices){
              auto s=rating(q);if(s<val)improved=true,best=q,val=s;
           }
           for(int j=0;j<5;j++)cur[5*k+j]=10*k+best[j];
       }
       if(!improved)break;
   }
   Pack r;for(int j=0;j<30;j++)r[j]=u[cur[j]];assert(validPack(r));return r;
}
int main(int argc,char**argv){
   for(int m=0;m<1024;m++)if(bits(m)==5){array<int,5> s{};int a=0;for(int k=0;k<10;k++)if(m&(1<<k))s[a++]=k;choices.push_back(s);}
   assert(choices.size()==252);
   loadData();int first=stoi(argv[1]),p0=stoi(argv[2]),n=stoi(argv[3]);
   Spec spec=parseSpec(argv[4]);auto context=contexts(first);
   for(int p=p0;p<p0+n;p++){
       auto rows=inputs(p,1,first);string name="results/extras/I"+to_string(p)+".raw";
       if(filesystem::exists(name))continue;
       ofstream f(name+".part",ios::binary);assert(f);
       for(int i=0;i<150;i++){
           auto b=six(rows[i],spec,context[i]);
           auto g=chooseFive(rows[i].a,b);
           for(int j=0;j<15;j++){
               auto start=rows[i].a.begin()+10*(j/5);
               assert(find(start,start+10,g[j])!=start+10&&b[j+15]==g[j+15]);
           }
           Totals d{area30(g),upperArea(g,4),upperArea(g,5)};
           if(i==(p%150))assert(d==census(g));
           emit(f,g);emit(f,d);
       }
       f.close();assert(f);filesystem::rename(name+".part",name);cout<<p<<' '<<time(nullptr)<<endl;
   }
}
