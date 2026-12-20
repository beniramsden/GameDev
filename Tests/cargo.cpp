// c++ -std=c++17 -O2 -Wall -Wextra -Werror Tests/cargo.cpp -o cargo
// ./cargo --trace 42 emits slot,id,dir,x0,y0,x1,y1. One tick follows each row.
#include "../Source/Frostwake/FrostCargo.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <set>
#include <string>

namespace C = Frost::Cargo;
using Order = std::array<int,5>;

struct Run
{
    int s[Frost::Size]{};
    float xy[4] = {-20.7f,32,-17.3f,32};
    bool trace;
    explicit Run(int seed, bool output = false) : trace(output)
    {
        Frost::reset(s,seed);
        C::reset(s,seed);
    }
    void checkParcels()
    {
        int count[6]{};
        for (int i = C::Rack; i <= C::Hand+1; ++i)
        {
            const int item = std::abs(s[i]);
            assert(item <= 5);
            ++count[item];
        }
        for (int i=1;i<=5;++i) assert(count[i] == 1);
    }
    int step(int slot=-1,int id=-1,int dir=0)
    {
        if (trace)
            std::printf("%d,%d,%d,%.2f,%.2f,%.2f,%.2f\n", slot,id,dir,xy[0],xy[1],xy[2],xy[3]);
        const int old=s[0];
        const int result = C::act(s,slot,id,dir,xy);
        C::tick(s,xy);
        assert((old & s[0]) == old);
        checkParcels();
        assert((result==0) == (C::feedback(result)[0]==0));
        return result;
    }
    void wait(int k) { for (int i=0;i<k;++i) step(); }
    void stand(int slot, float x, float y) { xy[slot*2]=x; xy[slot*2+1]=y; }
    std::string read(int slot, int id)
    {
        std::string value=C::describe(s,slot,id);
        assert(value.size() < (id == -3 ? 110u : 270u));
        assert(std::count(value.begin(),value.end(),'\n') <= 4);
        int column=0;
        for (char ch : value)
        {
            column = ch=='\n' ? 0 : column+1;
            assert(column<=55);
        }
        return value;
    }

    // Reconstruct the only order consistent with the five statements.
    // Also prove that dropping ANY one statement admits at least two orders.
    Order deduce()
    {
        std::string west=read(0,111), east=read(1,112);
        auto locate = [](const std::string& text, size_t offset) {
            for (int i=1;i<=5;++i) if (text.find(C::article(i),offset)==offset) return i;
            std::abort();
        };
        const int a=locate(west,18), b=locate(west,west.find(" and ")+5);
        const int c=locate(west,west.find('\n',west.find('\n')+1)+1);
        const int d=locate(west,west.find('\n')+1), e=locate(east,east.find('\n')+1);
        assert(locate(east,0)==b);
        const int dir=west.find("immediately east")!=std::string::npos ? 1 : -1;
        assert((east.find("somewhere east")!=std::string::npos)==(dir==1));
        Order possible={1,2,3,4,5}, answer{};
        int n=0, ambiguous[5]{};
        do {
            int pos[6]{};
            for (int i=0;i<5;++i) pos[possible[i]]=i;
            bool facts[] = {std::abs(pos[a]-pos[b])==2, pos[d]-pos[a]==dir,
                            pos[c]>0 && pos[c]<4, (pos[b]-pos[e])*dir>0,
                            std::abs(pos[e]-pos[c])>1};
            const int correct=int(std::count(facts,facts+5,true));
            if (correct==5) { answer=possible; ++n; }
            if (correct==4) for (int i=0;i<5;++i) if (!facts[i]) ++ambiguous[i];
        } while (std::next_permutation(possible.begin(),possible.end()));
        assert(n==1);
        for (int k:ambiguous) assert(k>0);
        return answer;
    }

    void claims(Order order, bool swap=false)
    {
        if (swap) std::swap(order[0],order[1]);
        for (int i=0;i<5;i+=2)
        {
            const int count=std::min(2,5-i);
            for (int slot=0;slot<count;++slot)
            {
                const int item=order[i+slot];
                stand(slot,-19+2.4f*(item-3),29);
                assert(step(slot,99+item,1)==C::Quiet);
                assert(s[C::Hand+slot]==-item);
                assert(!read(slot,-3).empty());
            }
            stand(0,-20.68f,32);
            stand(1,-17.32f,32);
            while (s[C::ExchangeDelay]) step();
            assert(step(0,110,1)==C::Witnessed);
            assert(step(1,110,1)==C::Quiet);
            for (int q=0;q<count;++q)
            {
                int slot=1-q;
                assert(s[C::Hand+slot]==order[i+q]);
                stand(slot,-19+2.4f*(i+q-2),34.86f);
                const int result=step(slot,105+i+q,1);
                assert(result==(i+q==4 ? (swap?C::Mismatch:C::HallClear):C::Filed));
            }
        }
        if (swap)
        {
            assert(!(s[0] & C::Claims));
            step(0,105,1);
            step(0,106,1);
            assert(step(0,105,1)==C::HallClear);
        }
        assert(s[0] & C::Claims);
        if (!trace) assert(step(0,105,1)==C::Done);
        assert(read(1,-3).empty());
    }

    void gunPositions()
    {
        stand(0,19,25.97f);
        stand(1,24,26.53f);
    }
    void shoot()
    {
        gunPositions();
        for (int i=0;i<3;++i)
        {
            const auto caller=read(0,120), crank=read(1,121);
            const int tension=std::stoi(caller.substr(caller.find("Call drum ")+10));
            const int wind=std::stoi(crank.substr(crank.find("Call wind ")+10));
            // Choose a landing bay, then lead the moving hook by two bays.
            int goal=(wind>0 ? 5 : 1);
            for (int k=0;s[C::Drum]!=tension;++k) { assert(k<3); step(1,121,-1); }
            for (int k=0;s[C::Aim]!=goal-wind;++k) { assert(k<5); step(0,120,-1); }
            // Start motion even when both settings already match.
            if (!s[C::Moving]) step(1,121,1);
            for (int k=0;;++k)
            {
                assert(k<140);
                const std::string hint=read(0,120);
                if (hint.find(wind>0 ? "Hook 3 east" : "Hook 3 west")!=std::string::npos) break;
                step();
            }
            assert(step(1,121,1)==C::Braced);
            assert(step(0,120,1)==C::Fired);
            while (s[C::Flight]) step();
            assert(s[C::Hits]==i+1 && s[C::LastShot]==C::Caught);
        }
        assert(s[0]&C::Lines);
        assert(s[C::Lamps]==7);
    }

    void mistakes()
    {
        for(int id=100;id<=112;++id) assert(!read(0,id).empty());
        step(0,100,1);
        assert(step(1,100,1)==C::NotHere);
        assert(step(0,101,1)==C::Carrying);
        assert(step(0,105,1)==C::Unsigned);
        stand(1,-15,32);
        assert(step(0,110,1)==C::BringPartner);
        C::leave(s,0);
        assert(s[C::Rack]==1);
        step(1,100,1);
        assert(step(1,110,-1)==C::Released);
        gunPositions();
        assert(step(0,120,1)==C::NeedBrace);
        step(1,121,1);
        stand(1,19,26);
        step();
        assert(!s[C::Bracer]);
        gunPositions();
        step(1,121,1); wait(100);
        assert(!s[C::Bracer]);
        if(s[C::Drum]==s[C::Need]) step(1,121,-1);
        step(1,121,1);
        assert(step(0,120,1)==C::Fired);
        assert(step(0,120,1)==C::InFlight);
        wait(33);
        assert(!s[C::Hits]);
        assert(s[C::LastShot]==C::TooLow || s[C::LastShot]==C::TooHigh);
        step(1,121,1);
        assert(step(0,120,1)==C::Fired);
        C::leave(s,1);
        assert(!s[C::Flight] && !s[C::Bolt] && !s[C::Bracer]);
        checkParcels();
    }
};

int main(int argc, char** argv)
{
    if (argc==3 && !std::strcmp(argv[1],"--trace"))
    {
        Run game(std::atoi(argv[2]),true);
        game.claims(game.deduce());
        game.shoot();
        return 0;
    }
    std::set<Order> layouts;
    for (int seed=0;seed<2048;++seed)
    {
        Run game(seed);
        const auto solution=game.deduce();
        layouts.insert(solution);
        if (seed%2) game.mistakes();
        game.claims(solution,seed%3==0);
        game.shoot();
        assert((game.s[0]&(C::Claims|C::Lines))==(C::Claims|C::Lines));
    }
    std::printf("Cargo: 2048 seeds, %zu layouts, every testimony necessary, all shots recovered.\n",layouts.size());
    assert(layouts.size()==120);
}
