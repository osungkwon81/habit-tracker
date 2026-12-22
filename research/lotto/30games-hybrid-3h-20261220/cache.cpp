#include "core.hpp"
int main(){
    setup();
    for(auto [base,t,count]:vector<array<int,3>>{{3301,505,16},{3321,655,16},{3341,805,16},{2001,955,16},{2101,1106,100},{3001,1106,10}})
        for(int p=base;p<base+count;p++)cache(p,t);
}
