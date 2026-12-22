Output pack(const Ten& x,int area){
    Output u{};std::copy_n(x.begin(),10,u.pick);u.covered=area;return u;
}
int main(int argc,char** argv){
    if(argc!=6)return 2;
    tables();
    for(int i=0;i<=6;i++){
        legacy::cohit4[i]=legacy::joint(i,4);
        legacy::cohit5[i]=legacy::joint(i,5);
    }
    std::ifstream hist(argv[1]),file(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);
    int lo=std::stoi(argv[4]),hi=std::stoi(argv[5]);
    std::vector<Mask> past;
    for(int r=lo;r<=hi;r++){
        while(int(past.size())<r-1){
            int k,v;hist>>k;assert(int(past.size())+1==k);
            Mask g=0;for(int i=0;i<6;i++){hist>>v;g|=Mask(1)<<(v-1);}
            hist>>v;assert(hist && bits(g)==6);past.push_back(g);
        }
        legacy::Input data;file.read((char*)&data,sizeof(data));assert(file);
        auto prior=std::make_unique<legacy::Solve>(data,past);
        prior->generate();
        Input in{}; in.seed=data.seed;
        std::copy_n(data.g.begin(),260,in.game);
        std::copy_n(prior->out[96].begin(),10,in.c096);
        std::copy_n(prior->out[260].begin(),10,in.c260);
        in.coverage=prior->exact[4];
        Engine e(in);e.baseMethods();e.guard();
        Exchange x(e,e.field[128],e.exact[128]);
        for(int k=2;k<=4;k++)x.sweep(k);
        r1::Rare y(e,pack(x.best.t,x.best.fair),pack(x.mc2.t,x.mc2.fair));y.find();
        r2::Rare z(e,pack(y.best.y,y.best.area),pack(y.model.y,y.model.area));z.find();
        auto m=pack(e.field[21],Layout(e.masks(e.field[21])).covered),a=pack(z.best.y,z.best.area);
        out.write((char*)&m,sizeof(m));out.write((char*)&a,sizeof(a));
    }
    out.close();return out?0:3;
}
