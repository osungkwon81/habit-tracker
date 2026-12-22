#define main fixedIssuance
#include "issue.cpp"
#undef main
int main(int argc,char**argv){
    auto x=loadFeatures("roll",94,282);
    auto z=loadFeatures("train",2,282);labels(z,"train");
    vector<int> pos;
    for(int j=0;j<189;j++){
        auto& d=x[j];auto& old=z[j+92];assert(old.r==d.r&&old.prev==d.prev);
        for(int k=0;k<4;k++)assert(old.t[k].x[0]==d.t[k].x[0]);
        if(old.slot<0)continue;
        pos.push_back(j);
        d.y=old.y;d.slot=old.slot;d.base=old.base;
    }
    if(ifstream("fold.raw"))return 1;
    ofstream out("fold.raw",ios::binary);
    ifstream recipes("fixed.lst");Rule u;
    int n=0;
    while(recipes>>u.id>>u.f>>u.a>>u.b>>u.c>>u.d>>u.e>>u.bits){
        if(u.f==6||u.f==9)continue;
        if(u.bits!="-")u.bits=unstamp(u.bits);
        int32_t row[40]={};row[0]=u.id;
        for(int j:pos){
            auto& d=x[j];int idx=1+13*(j/63);
            int v=predict(d.t[d.slot],u);
            int score=level(v,d.y);assert(score>0);
            for(int p=0;p<score;p++){
                row[idx+6+p]++;
                if(d.slot<2)row[idx+p]++;
            }
            if(score<6&&d.base==6)row[idx+12]++;
        }
        out.write((const char*)row,sizeof(row));n++;
    }
    out.close();assert(out&&recipes.eof());
    cout<<n<<" rules, "<<pos.size()<<" eligible draws in internal splits"<<endl;
}
