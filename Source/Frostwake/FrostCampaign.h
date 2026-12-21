#pragma once
#include "FrostRules.h"
#include "FrostIce.h"
#include "FrostCargo.h"
#include "FrostFlame.h"

// The listen host and the WebAssembly host use exactly this progression.
// A site bit is permanent evidence. Word 216 is a derived door mask only.
namespace Frost::Campaign
{
struct District
{
    int bit;
    int east;
    int north;
    const char* name;
    const char* mission;
    const char* evidence;
};
inline constexpr District Sites[] = {
    {1,-32,-90,"The Foundry","Route steam through nine fittings to lift the Southgate bolt.",
    "The bolt rises. Iva brings the broken brass brake pin out of the steam. Five parallel grooves cross the fresh cut."},
    {2,32,-90,"The Belfry","Sound three calls to summon the bell guard to Southgate.",
    "The guard takes down the chain. His pay book lists 20 crowns from the canal fund for the choir. A fourth knock answers from car three."},
    {4,-32,20,"Ballast Yard","Trim the cars and raise the toll chest out of the lift pit.",
    "The cars clear the rocks. Arno weighs the chest twice. The receipts show 90 crowns in tolls. Only 55 reached the till."},
    {8,32,20,"The Lookout","Find the pilot lamp and signal the guard above the crossing.",
    "The guard cuts the signal cord. In the answering flash Fen sees a black sun on Ohnepixel's signet. One ray is split."},
    {16,0,0,"Signal Court","Prime six water relays to power both canal gates.",
    "Water presses against both gates. Pip checks the canal fund. Of the 60 crowns collected, 40 remain. Where did the other 20 go?"},
    {64,-32,0,"Millpond","Run a safety line across the pond to free the west sluice.",
    "A miller hauls the sluice open from the far bank. Her spare pin has three rusty cuts. It has been underwater for months."},
    {128,32,0,"Twin Slip","Move the two rescue litters off the east lock track.",
    "The east lock can turn. Beneath a litter lies a saw stamped with the Duke's crest. Five teeth still hold flakes of brass."},
    {256,-19,32,"Claims Hall","Return the seized heirlooms and find the missing order.",
    "Inside the Letter is an order to cut loose car three. In the seal, a black sun with one split ray. The paper names no author."},
    {512,19,32,"Line Thrower","Land three guide lines so the passengers can send down proof.",
    "Nico sends a hoist permit down the last line. The white rose is the guild's seal. It matches the rescue order in Mara's ledger."},
    {1024,-95,0,"Mirror Cloister","Direct the west beam through all nine lamps to the High Ward.",
    "The west watch answers. A miller holds her three-tooth saw in the light. Rust on every tooth. She hasn't used it since winter."},
    {2048,95,0,"Glassworks","Temper three lenses to light the eastern half of the watch.",
    "The east watch lights up. Behind the last pane is a deposit slip for 35 toll crowns, paid into Ohnepixel's private vault."},
    {32,0,40,"The Last Crossing","Challenge the Duke with paired records. Work the brakes together.",
    "The watch sees the cut, the missing tolls and the seal. Ohnepixel loses his crown. Nico steps ashore with the other twenty-six."}
};
inline int count(int mask)
{
    int total=0;
    for (const auto& d: Sites) if (mask & d.bit) ++total;
    return total;
}

constexpr int South = Foundry | Belfry;
constexpr int West = South | Relay | Ice::Pond;
constexpr int East = South | Relay | Ice::Slip;
constexpr int North = West | East | Flame::Cloister | Flame::Glassworks;
constexpr int DoorWord = 216;

inline int gates(int mask)
{
    int open = 0;
    if ((mask & South) == South) open |= 1;
    if ((mask & West) == West) open |= 2;
    if ((mask & East) == East) open |= 4;
    if ((mask & North) == North) open |= 8;
    if ((mask & Ready) == Ready) open |= 16;
    return open;
}

inline void refresh(int* s) { s[DoorWord] = gates(s[0]); }

inline int required(int siteBit)
{
    switch (siteBit)
    {
        case Relay: case Ice::Pond: case Ice::Slip: return 1;
        case Flame::Cloister: return 2;
        case Flame::Glassworks: return 4;
        case Yard: case Survey: case Cargo::Claims: case Cargo::Lines: return 8;
        case Rescue: return 16;
        default: return 0;
    }
}

inline bool validProgress(int mask, int cars)
{
    if (mask < 0 || mask > (Ready | Rescue) || cars < 0 || cars > 3) return false;
    const int open = gates(mask);
    if ((cars == 3) != bool(mask & Rescue) || (cars && !(open & 16))) return false;
    for (const auto& d: Sites)
    {
        int gate = required(d.bit);
        if ((mask & d.bit) && gate && !(open & gate)) return false;
    }
    return true;
}

inline int chapter(const int* s)
{
    const int open = gates(s[0]);
    if (s[0] & Rescue) return 6;
    if (open & 16) return 5;
    if (open & 8) return 4;
    if (open & 6) return 3;
    if (open & 1) return 2;
    return 1;
}

inline const char* chapterName(int ch)
{
    static constexpr const char* names[] = {
        "", "Southgate", "The Commons", "The Canal Wards", "The High Ward",
        "The Last Crossing", "Vespera Unbound"
    };
    return ch>=1 && ch<=6 ? names[ch] : "";
}

inline const char* story(int ch)
{
    switch (ch)
    {
        case 1: return "Three cars hang over the pass. Duke Ohnepixel blames the avalanche and locks the town. Wake the Foundry and the Belfry to open Southgate. Mara is waiting up the road.";
        case 2: return "The chain drops. Signal Court powers both canal locks. Rig the Millpond line for the west gate and clear Twin Slip for the east. The Duke's guards are searching the cars.";
        case 3: return "Follow each open canal. Light the Mirror Cloister in the west and fire the Glassworks in the east. Both beams must reach the High Ward. Finish the Commons to reach either closed wing.";
        case 4: return "The High Ward opens. Balance the cars, sight the signal, restore the seized goods and fire three guide lines. The passengers can send down what the Duke tried to bury.";
        case 5: return "Ohnepixel takes the stand above the crossing. One warden at each winch. Answer each denial with two matching records, then work the brakes. The town is listening.";
        case 6: return "The watch takes Ohnepixel's crown. Three cars come home. Nico opens his ledger on the dock and reads every name. This time Mara hears twenty-seven.";
        default: return "";
    }
}

// IDs 1..7 are the keepers. Their home district also controls access to
// their conversations. Unknown IDs have no action, even on a direct call.
inline int targetGate(int id)
{
    if (id >= 1 && id <= 3) return 0;
    if (id == 4 || id == 5) return 8;
    if (id == 6) return 1;
    if (id == 7) return 16;
    if (id == 10 || id == 11 || (id >= 21 && id <= 24)) return 0;
    if ((id >= 31 && id <= 33) || id == 41 || id == 42) return 8;
    if (id >= 50 && id <= 56) return 1;
    if (id == 61 || id == 62) return 16;
    if (id == 71 || id == 72 || (id >= 81 && id <= 86)) return 1;
    if ((id >= 100 && id <= 112) || id == 120 || id == 121) return 8;
    if (id >= 130 && id <= 140) return 2;
    if (id == 141 || id == 142) return 4;
    return -1;
}

inline const char* closed(int gate)
{
    switch (gate)
    {
        case 1: return "Open Southgate at the Foundry and Belfry.";
        case 2: return "West lock needs Signal Court and Millpond.";
        case 4: return "East lock needs Signal Court and Twin Slip.";
        case 8: return "Light both Canal Wards to enter the High Ward.";
        case 16: return "Finish the four sites in the High Ward first.";
        default: return "";
    }
}

inline void start(int* s, int seed)
{
    Frost::reset(s,seed);
    Ice::reset(s,seed);
    Cargo::reset(s,seed);
    Flame::reset(s,seed);
    refresh(s);
}
inline void advance(int* s,const float* xy)
{
    Frost::tick(s);
    refresh(s);
    if (s[0]&Rescue) return;
    // Plate and rope puzzles respond to body position without a key press.
    // A closed door suppresses their simulation as well as direct input.
    if (s[DoorWord]&1) Ice::tick(s,xy);
    if (s[DoorWord]&8) Cargo::tick(s,xy);
    if (s[DoorWord]&6) Flame::tick(s,xy);
    refresh(s);
}
inline void disconnect(int* s,int slot)
{
    if (slot != 0 && slot != 1) return;
    Frost::leave(s,slot);
    Ice::leave(s,slot);
    Cargo::leave(s,slot);
    Flame::leave(s,slot);
    refresh(s);
}
inline const char* operate(int* s,int slot,int id,int dir,const float* xy)
{
    refresh(s);
    const int gate = targetGate(id);
    if (slot<0 || slot>1 || (dir!=-1 && dir!=1) || gate<0) return "";
    if (gate && !(s[DoorWord] & gate)) return closed(gate);
    const char* result;
    if (id>=130) result = Flame::feedback(Flame::act(s,slot,id,dir,xy));
    else if (id>=100) result = Cargo::feedback(Cargo::act(s,slot,id,dir,xy));
    else if (id>=71) result = Ice::feedback(Ice::act(s,slot,id,dir,xy));
    else result = Frost::feedback(Frost::act(s,slot,id,dir));
    refresh(s);
    return result;
}
inline const char* card(const int* s,int slot,int id)
{
    if (slot<0 || slot>1) return "";
    const int open = gates(s[0]);
    if (id==-3)
    {
        if (open&1)
        {
            const char* ice=Ice::describe(s,slot,id);
            if (*ice) return ice;
        }
        if (open&6)
        {
            const char* fire=Flame::describe(s,slot,id);
            if (*fire) return fire;
        }
        return (open&8) ? Cargo::describe(s,slot,id) : "";
    }
    if (id>0)
    {
        const int gate = targetGate(id);
        if (gate<0) return "";
        if (gate && !(open&gate)) return closed(gate);
    }
    if (id>=130) return Flame::describe(s,slot,id);
    if (id>=100) return Cargo::describe(s,slot,id);
    if (id>=71) return Ice::describe(s,slot,id);
    return Frost::describe(s,slot,id);
}
}
