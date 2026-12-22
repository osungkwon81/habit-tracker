// Fingerprints of the complete ordered issues are merged across blocks without keeping every path.
struct Unique{
    using Key=array<uint64_t,2>;
    vector<Key> block;vector<FILE*> parts;
    static constexpr int cap=2000000;
    Unique(){block.reserve(cap);}
    void flush(){
        sort(block.begin(),block.end());
        auto last=unique(block.begin(),block.end());size_t n=last-block.begin();
        FILE* f=tmpfile();if(!f)throw runtime_error("scratch");
        if(fwrite(block.data(),sizeof(Key),n,f)!=n)throw runtime_error("scratch write");
        rewind(f);parts.push_back(f);block.clear();
    }
    void addMark(const Mark& m){
        block.push_back({m.left,m.right});
        if(block.size()>=cap)flush();
    }
    int finish(){
        if(!block.empty())flush();
        using Entry=pair<Key,int>;
        priority_queue<Entry,vector<Entry>,greater<Entry>> heap;
        auto take=[&](int i){
            Key v;if(fread(&v,sizeof(Key),1,parts[i])==1)heap.emplace(v,i);
            else if(ferror(parts[i]))throw runtime_error("scratch read");
        };
        for(int i=0;i<(int)parts.size();i++)take(i);
        int n=0;Key last{};
        while(!heap.empty()){
            auto item=heap.top();heap.pop();
            n+=!n||last!=item.first;last=item.first;take(item.second);
        }
        for(auto x:parts)fclose(x);
        return n;
    }
};
