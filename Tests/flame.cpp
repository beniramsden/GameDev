#include "../Source/Frostwake/FrostFlame.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace FL = Frost::Flame;

struct Trial
{
    int state[Frost::Size] = {};
    float xy[4] = {-101,-4.5f,-89,4.5f};
    bool trace;
    Trial(int seed, bool log=false) : trace(log)
    {
        Frost::reset(state,seed);
        FL::reset(state,seed);
    }
    int step(int slot=-1,int id=-1,int dir=0)
    {
        if (trace) std::printf("%d,%d,%d,%.2f,%.2f,%.2f,%.2f\n",slot,id,dir,xy[0],xy[1],xy[2],xy[3]);
        int response=FL::act(state,slot,id,dir,xy);
        FL::tick(state,xy);
        return response;
    }
    void solveCloister(int answer)
    {
        for(int i=0;i<9;++i)
        {
            int which=i%2;
            xy[2*which]=-98.f+3*(i%3);
            xy[2*which+1]=-4.37f+3*(i/3);
            const int turn=(answer%3+3-state[FL::Glass+i])%3;
            if (turn) step(which,130+i,turn==1?1:-1);
            answer/=3;
        }
        xy[0]=-101;xy[1]=-4.5f;xy[2]=-89;xy[3]=4.5f;
        assert(step(0,139,1)==FL::Hold);
        assert(step(1,140,1)==FL::Sent);
        assert(state[0]&FL::Cloister);
    }
    void solveGlass()
    {
        xy[0]=91;xy[1]=-2.4f;xy[2]=99;xy[3]=-2.4f;
        assert(step(0,141,1)==FL::Join);
        assert(step(1,142,1)==FL::Fire);
        for (int i=0;i<6;++i)
        {
            assert(state[FL::Step]==i);
            const int total=FL::goal(state)-state[FL::Heat]+3;
            int fuel=-1;
            for(int f=0;f<4;++f)
                for(int a=0;a<4;++a)
                    if(f+a==total && (FL::needsFuel(state) ? f>a : a>f))
                    {
                        assert(fuel==-1);
                        fuel=f;
                    }
            assert(fuel>=0);
            for(int j=0;j<2;++j)
            {
                int target=j ? total-fuel : fuel;
                while(state[FL::Fuel+j]!=target)
                    assert(step(j,141+j,1)==FL::Valve);
            }
            for(int k=0;k<90 && state[FL::Step]==i;++k) step();
            assert(state[FL::Step]==i+1);
        }
        assert(state[FL::Panes]==7);
        assert(state[0]&FL::Glassworks);
    }
};

int solve(const int* state)
{
    int temp[Frost::Size]={};
    int answer=-1,count=0;
    for(int conf=0;conf<19683;++conf)
    {
        int code=conf;
        temp[FL::BlueGate]=state[FL::BlueGate];
        temp[FL::GoldGate]=state[FL::GoldGate];
        for(int k=0;k<9;++k) { temp[FL::Glass+k]=code%3; code/=3; }
        FL::refresh(temp);
        if(temp[FL::Hits]==3 && temp[FL::Lamps]==511) { answer=conf; ++count; }
    }
    assert(count>=2 && count<=6);
    return answer;
}

int main(int argc,char** argv)
{
    if(argc==3 && !std::strcmp(argv[1],"--trace"))
    {
        Trial session(std::atoi(argv[2]),true);
        session.solveCloister(solve(session.state));
        session.solveGlass();
        return 0;
    }
    int cache[24]={}, variants=0;
    for(int seed=0;seed<1024;++seed)
    {
        Trial t(seed);
        int& answer=cache[t.state[FL::GoldGate]];
        if(!answer){ answer=solve(t.state); ++variants; }
        assert(t.step(0,139,1)==FL::Miss);
        t.solveCloister(answer);
        assert(t.step(0,130,1)==FL::Done);
        t.solveGlass();
        assert(t.step(1,142,1)==FL::Done);
        for(int k=0;k<2;++k) FL::leave(t.state,k);
        assert((t.state[0]&(FL::Glassworks|FL::Cloister))==(FL::Glassworks|FL::Cloister));
    }
    assert(variants==4);
    Trial t(4);
    int* s=t.state;
    t.xy[0]=91;t.xy[1]=-2;t.xy[2]=99;t.xy[3]=-2;
    assert(t.step(0,141,1)==FL::Join);
    assert(t.step(0,142,1)==FL::Partner);
    assert(t.step(1,142,1)==FL::Fire);
    for(int k=0;k<90;++k)t.step();
    assert(s[FL::Failure]==1 && !s[FL::Step]);
    assert(t.step(0,141,1)==FL::Join);
    assert(t.step(1,142,1)==FL::Fire);
    t.xy[0]=97;t.step();
    assert(s[FL::Failure]==3 && !s[FL::Countdown]);
    t.solveGlass();
    t.solveCloister(cache[s[FL::GoldGate]]);
    s[0]&=~FL::Cloister;
    assert(t.step(0,139,1)==FL::Hold);
    for(int k=0;k<100;++k)t.step();
    assert(!s[FL::Iris] && t.step(1,140,1)==FL::Hold);
    FL::leave(s,1);
    assert(!s[FL::FlashClock]);
    for(int id=130;id<=142;++id)
    {
        const char* msg=FL::describe(s,0,id);
        assert(*msg && std::strlen(msg)<270);
    }
    puts("Mirror Cloister: all 19,683 configurations x 4. Glassworks and optics: 1,024 seed pairs, retries and reconnects passed.");
}
