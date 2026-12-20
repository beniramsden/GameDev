// g++ -std=c++17 -O2 Tests/ice.cpp -o ice && ./ice
// ./ice --trace 42 emits slot,id,dir,x0,y0,x1,y1. One tick follows each row.
// A slot of -1 denotes movement without an interaction.
#include "../Source/Frostwake/FrostIce.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <queue>
#include <vector>

namespace I=Frost::Ice;
using Steps=std::vector<int>;
static constexpr int start=2, finish=22;
static constexpr int berth=20*25+24;

static Steps crossing(const int* s)
{
    int before[25];
    std::fill_n(before,25,-1);
    std::queue<int> q;
    q.push(start);
    before[start]=start;
    while (!q.empty())
    {
        int v=q.front(); q.pop();
        for (int d:I::heading)
        {
            int w=I::adjacent(v,d);
            if (w<0 || before[w]>=0 || !(s[101]&(1<<w)) || I::thickness(s,w)<12) continue;
            before[w]=v;
            q.push(w);
        }
    }
    assert(before[finish]>=0);
    Steps route;
    for (int i=finish;i!=start;i=before[i]) route.push_back(i);
    route.push_back(start);
    std::reverse(route.begin(),route.end());
    assert(route.size()>=11);
    return route;
}

struct SlipSolutions
{
    int choice[625]{};
    int distance[625]{};
    static int push(int state,int action)
    {
        int s[Frost::Size]={};
        s[112]=state/25; s[113]=state%25;
        s[121]=I::heading[action%4];
        s[122]=action<4 ? s[121] : -s[121];
        for (int t=0;t<6 && (s[121]||s[122]);++t)
        {
            I::advance(s);
            assert(s[112]!=s[113]);
            assert(!(I::posts & ((1<<s[112])|(1<<s[113]))));
        }
        assert(!s[121] && !s[122]);
        return s[112]*25+s[113];
    }

    SlipSolutions()
    {
        // Exhaustive reverse graph: every legal arrangement must have a
        // sequence of paired pulls to the docks, even after a wrong move.
        std::vector<int> inbound[625];
        for (int a=0;a<25;++a)
        for (int b=0;b<25;++b)
        {
            if (a==b || (I::posts & ((1<<a)|(1<<b)))) continue;
            for (int j=0;j<8;++j) inbound[push(25*a+b,j)].push_back(8*(25*a+b)+j);
        }
        std::queue<int> q;
        q.push(berth);
        int count=0;
        while (!q.empty())
        {
            const int st=q.front(); q.pop();
            ++count;
            for (int entry:inbound[st])
            {
                const int v=entry/8;
                if (v==berth || distance[v]) continue;
                distance[v]=distance[st]+1; choice[v]=entry%8;
                q.push(v);
            }
        }
        assert(count==22*21);
    }
};

struct Session
{
    int s[Frost::Size]{};
    float xy[4]={-36.12f,0.f,-32.f,-5.7f};
    bool trace;
    Session(int seed,bool verbose) : trace(verbose)
    {
        Frost::reset(s,seed);
        I::reset(s,seed);
        assert(s[99]!=(s[99]&s[101]));
        assert(s[101]!=(s[99]&s[101]));
    }
    int frame(int slot=-1,int id=-1,int dir=0)
    {
        if (trace) std::printf("%d,%d,%d,%.3f,%.3f,%.3f,%.3f\n",slot,id,dir,xy[0],xy[1],xy[2],xy[3]);
        const int feedback=slot<0 ? 0 : I::act(s,slot,id,dir,xy);
        I::tick(s,xy);
        for (int i=0;i<2;++i)
        {
            const char* passive=I::describe(s,i,-3);
            assert(std::strlen(passive)<=110);
            assert(std::count(passive,passive+std::strlen(passive),'\n')<=1);
        }
        return feedback;
    }
    void set(int i,float x,float y) { xy[2*i]=x; xy[2*i+1]=y; }
    void pad(int i,int p) { set(i,I::padX(p),I::padY(p)); }

    void solve(const SlipSolutions& routes)
    {
        assert(frame(0,72,1)==I::Guide);
        assert(frame(1,71,1)==I::Clipped);
        const auto walk=crossing(s);
        for (int v:walk)
        {
            const float xx=-32.f+(v%5-2)*1.5f, yy=(v/5-2)*1.5f;
            const float x0=xy[2], y0=xy[3];
            const int samples=v==2 ? 6 : 3;
            for (int k=1;k<=samples;++k)
            {
                set(1,x0+(xx-x0)*k/samples,y0+(yy-y0)*k/samples);
                frame();
            }
            assert(s[100]&(1<<v));
            assert(bool(s[0]&I::Pond)==(v==finish));
        }
        assert(I::act(s,1,71,-1,xy)==I::Done);

        int state=s[112]*25+s[113];
        assert(routes.distance[state]>=8);
        while (state!=berth)
        {
            int action=routes.choice[state];
            pad(0,81+action%4);
            pad(1,action<4 ? 85 : 86);
            for (int tick=0;tick<18;++tick) frame();
            const int next=SlipSolutions::push(state,action);
            assert(s[112]*25+s[113]==next);
            assert(routes.distance[next]+1==routes.distance[state]);
            state=next;
        }
        assert((s[0]&I::Slip)!=0);
        I::leave(s,1);
        assert((s[0]&192)==192);
        assert(I::act(s,1,85,-1,xy)==I::Done);
    }
};

static void recovery()
{
    Session test(19,false);
    auto* s=test.s;
    assert(test.frame(0,72,1)==I::Guide);
    assert(test.frame(0,71,1)==I::Busy);
    assert(test.frame(1,71,1)==I::Clipped);
    test.set(1,-32,-3); test.frame();
    assert(s[98]==3);
    test.set(1,-30.5f,-1.5f); test.frame();
    assert(!s[97] && s[104]==2 && !s[100]);
    test.set(1,-32,-5.7f);
    assert(test.frame(1,71,1)==I::Clipped);
    test.set(0,-41,0); test.frame();
    assert(!s[96] && !s[97] && s[104]==4);
    I::leave(s,0);
    assert(!s[102]);

    test.pad(0,81);
    for (int i=0;i<15;++i) test.frame();
    assert(!s[124]);
    test.pad(1,85);
    for (int i=0;i<5;++i) test.frame();
    assert(!s[124]);
    I::leave(s,0);
    assert(!s[120]);
    for (int i=0;i<40;++i) test.frame();
    assert(s[124]==1);
    assert(test.frame(1,85,-1)==I::ResetSlip);
    assert(!s[124] && s[112]==s[114] && s[113]==s[115]);
}

int main(int argc,char** argv)
{
    SlipSolutions routes;
    if (argc>=2 && !std::strcmp(argv[1],"--trace"))
    {
        Session game(argc>2 ? std::atoi(argv[2]) : 42,true);
        game.solve(routes);
        return 0;
    }
    recovery();
    for (int seed=0;seed<2048;++seed)
    {
        Session game(seed,false);
        game.solve(routes);
    }
    std::puts("Millpond + Twin Slip: 2048 cooperative runs, all 462 legal litter arrangements and recovery passed.");
}
