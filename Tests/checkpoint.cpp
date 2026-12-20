// Build with c++ -std=c++17 -O2 Tests/checkpoint.cpp -o checkpoint.
// Running with no arguments tests validation. Optional replay checks a
// complete playthrough. With all five test executables in the same folder:
// { ./rules --trace 42 | head -n -6; ./ice --trace 42; ./cargo --trace 42;
//   ./flame --trace 42; ./rules --trace 42 | tail -6; } | ./checkpoint 42
#include "../Source/Frostwake/FrostCheckpoint.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>

namespace
{
using State = std::array<int,Frost::Size>;
using Frost::Checkpoint::copyFinished;

void validation()
{
    State source{}, output{};
    Frost::Campaign::start(source.data(),1);
    assert(!copyFinished(output.data(),source.data(),1));
    source[0] = Frost::Survey;
    source[7] = 3;
    source[57] = 42;
    source[Frost::Flame::Countdown] = 9;
    source[Frost::Cargo::Hand] = -2;
    source[96] = 1;
    source[121] = 5;
    source[25] = 3;
    assert(copyFinished(output.data(),source.data(),1));
    assert(output[0] == Frost::Survey && output[7] == 3);
    assert(output[41] == source[43] && output[42] == source[44]);
    assert(!output[57] && !output[96] && !output[121] && !output[25]);
    assert(!output[Frost::Flame::Countdown] && !output[Frost::Cargo::Hand]);
    const State saved = output;
    for (int invalid : {-1, 0, 1000001}) assert(!copyFinished(output.data(),source.data(),invalid));
    for (int mask : {0, -1, 4096, int(Frost::Rescue), int(Frost::Yard), Frost::Cargo::Claims,
                     Frost::Flame::Cloister, int(Frost::Foundry)})
    {
        source[0] = mask;
        assert(!copyFinished(output.data(),source.data(),1));
        assert(saved == output);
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
        float xy[4] = {-1.f,-40.f,1.f,-40.f};
        const int fields = std::sscanf(line,"%d,%d,%d,%f,%f,%f,%f",&who,&id,&dir,
                                      xy,xy+1,xy+2,xy+3);
        assert(fields == 3 || fields == 7);
        int mask = live[0], cars = live[6];
        if (who >= 0) Frost::Campaign::operate(live.data(),who,id,dir,xy);
        Frost::Campaign::advance(live.data(),xy);
        if (live[0] == mask && live[6] == cars) continue;
        State written{}, restored{};
        assert(copyFinished(written.data(),live.data(),seed));
        assert(copyFinished(restored.data(),written.data(),seed));
        assert(written == restored);
        assert(restored[0] == live[0] && restored[6] == live[6]);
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
    if (argc == 2) replay(std::atoi(argv[1]));
    std::puts("PASS host checkpoint");
}
