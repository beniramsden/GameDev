// c++ -std=c++17 -O2 Tests/checkpoint.cpp -o checkpoint
// Run without arguments for gate and validation tests. The campaign Node
// test also streams complete chapter-ordered CSV inputs for save replay.
#include "../Source/Frostwake/FrostCheckpoint.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <string>

namespace
{
using State = std::array<int,Frost::Size>;
using Frost::Checkpoint::copyFinished;

void validation()
{
    State source{}, output{};
    Frost::Campaign::start(source.data(),1);
    assert(!copyFinished(output.data(),source.data(),1));
    // A valid v0.1 save has no door word. Recompute it on import.
    source[0] = Frost::Belfry;
    source[57] = 42;
    source[Frost::Flame::Countdown] = 9;
    source[Frost::Cargo::Hand] = -2;
    source[96] = 1;
    source[121] = 5;
    source[25] = 3;
    assert(copyFinished(output.data(),source.data(),1));
    assert(output[0] == Frost::Belfry && !output[216]);
    assert(!output[57] && !output[96] && !output[121] && output[25]==6);
    assert(!output[Frost::Flame::Countdown] && !output[Frost::Cargo::Hand]);
    const State saved = output;
    for (int invalid : {-1, 0, 1000001}) assert(!copyFinished(output.data(),source.data(),invalid));
    for (int mask : {0, -1, 4096, 64, 16, 8, 1024, 2048, int(Frost::Rescue), int(Frost::Yard), Frost::Cargo::Claims,
                     Frost::Flame::Cloister, int(Frost::Foundry)})
    {
        source[0] = mask;
        assert(!copyFinished(output.data(),source.data(),1));
        assert(saved == output);
    }
}

void gates()
{
    namespace C = Frost::Campaign;
    State s{};
    C::start(s.data(),42);
    const float xy[4] = {28.1f,-5.4f,30.f,5.4f};
    const State start=s;
    for (int id : {4,5,6,7,31,41,50,51,61,62,71,72,81,85,100,110,120,121,130,139,141,142})
    {
        // Door bits are derived even after a stale or forged refresh.
        s[216]=31;
        assert(*C::operate(s.data(),0,id,1,xy));
        assert(s==start);
    }
    for (int i=0;i<40;++i) C::advance(s.data(),xy);
    assert(s==start);
    for (int mask=0;mask<4096;++mask)
    {
        const bool commons=(mask&3)==3;
        const bool west=commons && (mask&80)==80;
        const bool east=commons && (mask&144)==144;
        const bool high=west && east && (mask&3072)==3072;
        const bool finale=high && (mask&780)==780;
        bool valid=(!(mask&208)||commons) && (!(mask&1024)||west) &&
            (!(mask&2048)||east) && (!(mask&780)||high) && (!(mask&32)||finale);
        s[0]=mask;
        C::refresh(s.data());
        assert(s[216]==int(commons)+2*int(west)+4*int(east)+8*int(high)+16*int(finale));
        assert(C::validProgress(mask,mask&32 ? 3:0)==valid);
        if (valid)
        {
            int ch=C::chapter(s.data());
            assert(ch>=1 && ch<=6 && *C::chapterName(ch));
            assert(std::char_traits<char>::length(C::story(ch))<=210);
        }
    }
}

// Physically restore the checkpoint after every completion and continue
// with the native puzzle solvers' original input. No timer or role should
// leak across saves. Every completed mechanism keeps its final state.
void replay(int seed)
{
    State live{};
    Frost::Campaign::start(live.data(),seed);
    char line[256];
    int checkpoints = 0;
    while (std::fgets(line,sizeof(line),stdin))
    {
        int who=0,id=0,dir=0;
        float xy[4] = {-1.f,-110.f,1.f,-110.f};
        const int fields = std::sscanf(line,"%d,%d,%d,%f,%f,%f,%f",&who,&id,&dir,
                                      xy,xy+1,xy+2,xy+3);
        assert(fields == 3 || fields == 7);
        int mask = live[0], cars = live[6];
        if (who >= 0) Frost::Campaign::operate(live.data(),who,id,dir,xy);
        Frost::Campaign::advance(live.data(),xy);
        if (live[0] == mask && live[6] == cars) continue;
        State written{}, restored{};
        int opened=live[216];
        live[216]=0; // v0.1 saved geometry predates the gates
        assert(copyFinished(written.data(),live.data(),seed));
        assert(copyFinished(restored.data(),written.data(),seed));
        assert(written == restored);
        assert(restored[216]==opened && !restored[90]);
        assert(restored[0] == live[0] && restored[6] == live[6]);
        if (restored[6])
        {
            for (int i : {88,89})
            {
                assert(restored[i] == live[i]);
                for (int bad : {-1,6})
                {
                    State corrupt = written;
                    corrupt[i] = bad;
                    assert(!copyFinished(restored.data(),corrupt.data(),seed));
                    assert(restored == written);
                }
            }
        }
        assert(!restored[48] && !restored[57] && !restored[68]);
        assert(!restored[96] && !restored[97] && !restored[121] && !restored[122]);
        assert(!restored[Frost::Cargo::Flight] && !restored[Frost::Cargo::Hand]);
        assert(!restored[Frost::Flame::FlashClock] && !restored[Frost::Flame::Countdown]);
        live = restored;
        ++checkpoints;
    }
    assert(checkpoints == 14);
    assert(live[0] == 4095 && live[1] == 150 && live[6] == 3);
    assert(live[9] == 511 && live[7] == 3 && live[25] == 6 && live[2] == 63);
    assert(live[112] == 20 && live[113] == 24 && live[100] != 0);
    assert(Frost::Cargo::matches(live.data()) && live[Frost::Cargo::Lamps] == 7);
    assert(live[Frost::Flame::Lamps] == 511 && live[Frost::Flame::Panes] == 7);
}
}

int main(int argc,char** argv)
{
    validation();
    gates();
    if (argc == 2) replay(std::atoi(argv[1]));
    std::puts("PASS host checkpoint");
}
