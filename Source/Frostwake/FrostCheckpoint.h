#pragma once
#include "FrostCampaign.h"

// Only the host writes a checkpoint. Rebuild the day's variant from its
// original seed. Import permanent results after checking their ranges and
// consistency, never a controller, carried object, running clock or input.
namespace Frost::Checkpoint
{
constexpr int Format = 1;

inline bool copyFinished(int* dest, const int* source, int seed)
{
    const int done = source[0], cars = source[6];
    if (seed < 1 || seed > 1000000 || done <= 0 || done > 4095) return false;
    // Migrate older saves only if every restored site was accessible.
    if (!Campaign::validProgress(done,cars)) return false;

    int s[Size];
    Campaign::start(s, seed);
    s[0] = done;
    s[6] = cars;
    if (cars)
    {
        // Each winch keeps its place in the book after the car is safe.
        // Continue on those pages just as in uninterrupted play, without
        // restoring a filed accusation, its owner or a pending brake pull.
        for (int i = 88; i <= 89; ++i)
        {
            if (source[i] < 0 || source[i] >= 6) return false;
            s[i] = source[i];
        }
    }
    if (done & Foundry)
    {
        for (int i = 10; i <= 18; ++i)
        {
            int mask = source[i];
            if (mask!=3 && mask!=5 && mask!=6 && mask!=9 && mask!=10 && mask!=12) return false;
            s[i] = mask;
        }
        s[9] = Detail::steam(s);
        if (s[9] != 511 || !(s[18]&2)) return false;
        if (source[19]<0 || source[19]>8 || source[20]<0 || source[20]>8) return false;
        s[19] = source[19];
        s[20] = source[20];
    }
    if (done & Belfry)
    {
        s[25] = 6;
        for (int i = 0; i < 3; ++i)
        {
            s[70+2*i] = 20+s[21+i];
            s[71+2*i] = s[70+2*i] + Detail::rise(s,i);
        }
        s[3] = s[75];
    }
    if (done & Yard)
    {
        for (int i = 31; i <= 33; ++i)
        {
            if (source[i] < -3 || source[i] > 3) return false;
            s[i] = source[i];
        }
        if (Detail::chain(s) != s[34] || Detail::moment(s) != s[35]) return false;
    }
    if (done & Survey)
    {
        s[41] = s[43];
        s[42] = s[44];
        s[7] = 3;
    }
    if (done & Relay) { s[2] = 63; s[50] = 6; }
    if (done & Ice::Pond)
    {
        s[100] = source[100] & s[99] & s[101];
        s[108] = source[108] & 0xfffff;
        s[109] = source[109] & 0xfffff;
    }
    if (done & Ice::Slip) { s[112] = 20; s[113] = 24; }
    if (done & Cargo::Claims)
    {
        int seen = 0;
        for (int i = 0; i < 5; ++i)
        {
            const int item = source[Cargo::Chest+i];
            if (item < 1 || item > 5 || (seen & (1<<item))) return false;
            seen |= 1<<item;
            s[Cargo::Chest+i] = item;
            s[Cargo::Rack+i] = 0;
        }
        if (!Cargo::matches(s)) return false;
    }
    if (done & Cargo::Lines)
    {
        s[Cargo::Hits] = 3;
        s[Cargo::Lamps] = 7;
        if (source[Cargo::Aim]<1 || source[Cargo::Aim]>5 ||
            source[Cargo::Lane]<1 || source[Cargo::Lane]>5) return false;
        s[Cargo::Aim] = source[Cargo::Aim];
        s[Cargo::Lane] = source[Cargo::Lane];
        s[Cargo::Drum] = s[Cargo::Need+2];
    }
    if (done & Flame::Cloister)
    {
        for (int i = Flame::Glass; i < Flame::Glass+9; ++i)
        {
            if (source[i] < 0 || source[i] > 2) return false;
            s[i] = source[i];
        }
        Flame::refresh(s);
        if (s[Flame::Hits] != 3 || s[Flame::Lamps] != 511) return false;
    }
    if (done & Flame::Glassworks)
    {
        s[Flame::Step] = 6;
        s[Flame::Panes] = 7;
        for (int i = Flame::Fuel; i <= Flame::Draft; ++i)
        {
            if (source[i] < 0 || source[i] > 3) return false;
            s[i] = source[i];
        }
    }
    if (done & Rescue) { s[1] = 150; s[5] = 3; }
    Campaign::refresh(s);
    for (int i = 0; i < Size; ++i) dest[i] = s[i];
    return true;
}
}
