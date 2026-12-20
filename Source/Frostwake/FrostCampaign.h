#pragma once
#include "FrostRules.h"
#include "FrostIce.h"
#include "FrostCargo.h"
#include "FrostFlame.h"

// The rules are identical for the two renderers. A single host owns this state.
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
    {1,-32,-20,"The Foundry","Rebuild the steam coil with the two brass consoles.",
    "Someone thawed the drive before the avalanche. Iva found fresh oil and an apprentice's thumbprint on the brass."},
    {2,32,-20,"The Belfry","One of you plays the calls, the other answers.",
    "Three knocks came back from the last car. Mara goes quiet. Her son used to knock that way when he came in after curfew."},
    {4,-32,20,"Ballast Yard","Balance the three loads using both gauges.",
    "Arno weighed every crate himself. The unexplained weight is roughly that of a young man with a tool bag."},
    {8,32,20,"The Lookout","Compare flashes across the two telescopes.",
    "Fen catches a face in the glass. The copper pin on his collar belongs to the watch. Nobody on the watch admits to going aboard."},
    {16,0,0,"Signal Court","Call the six stations from the dispatch table.",
    "The cable log records a fourth voice after the three conductors signed off. Someone was still on the roof."},
    {64,-32,0,"Millpond","Sound the ice and lead your partner across it.",
    "The throat of the sounding drum holds a wet coil of red thread. It matches the patch on Mara's sleeve."},
    {128,32,0,"Twin Slip","Use your weight on two plates to move the litters.",
    "A stretcher has been made up in advance. Someone knew there would be one more casualty than the register allows."},
    {256,-19,32,"Claims Hall","Compare testimony and return five seized heirlooms.",
    "An order under the Duke's seal. If the drive stalls, cut the third car loose. Someone stole a copy and folded it into a child's letter."},
    {512,19,32,"Line Thrower","Brace the windlass. Lead the hook against the wind.",
    "The last line catches a hand-tied loop. Whoever climbed out there knew the cut was coming and secured a second anchor."},
    {1024,-50,0,"Mirror Cloister","Trace the light and bring the mirrors into alignment.",
    "A reflection moves against the light. A figure on the third car, working the release by hand. The shadow has been there for hours."},
    {2048,50,0,"Glassworks","Work together to temper the signal glass.",
    "A strip of vellum under the glass bears one more name. Nico. Mara's son signed on to guard the last car, then had himself struck from the list."},
    {32,0,40,"The Crossing","Restore all eleven stations. Take the twin brakes.",
    "Nico comes home with a torn sleeve and a copy of the order. Mara reads the names aloud in the square. This time, all twenty-seven."}
};
inline int count(int mask)
{
    int total=0;
    for (const auto& d: Sites) if (mask & d.bit) ++total;
    return total;
}
inline void start(int* s, int seed)
{
    Frost::reset(s,seed);
    Ice::reset(s,seed);
    Cargo::reset(s,seed);
    Flame::reset(s,seed);
}
inline void advance(int* s,const float* xy)
{
    Frost::tick(s);
    if (s[0]&Rescue) return;
    Ice::tick(s,xy);
    Cargo::tick(s,xy);
    Flame::tick(s,xy);
}
inline void disconnect(int* s,int slot)
{
    Frost::leave(s,slot);
    Ice::leave(s,slot);
    Cargo::leave(s,slot);
    Flame::leave(s,slot);
}
inline const char* operate(int* s,int slot,int id,int dir,const float* xy)
{
    if (slot<0 || slot>1 || (dir!=-1 && dir!=1) || id<=0 || id>=160) return "";
    if (id>=130) return Flame::feedback(Flame::act(s,slot,id,dir,xy));
    if (id>=100) return Cargo::feedback(Cargo::act(s,slot,id,dir,xy));
    if (id>=71) return Ice::feedback(Ice::act(s,slot,id,dir,xy));
    return Frost::feedback(Frost::act(s,slot,id,dir));
}
inline const char* card(const int* s,int slot,int id)
{
    if (slot<0 || slot>1) return "";
    if (id==-3)
    {
        const char* ice=Ice::describe(s,slot,id);
        if (*ice) return ice;
        const char* fire=Flame::describe(s,slot,id);
        if (*fire) return fire;
        return Cargo::describe(s,slot,id);
    }
    if (id>=130) return Flame::describe(s,slot,id);
    if (id>=100) return Cargo::describe(s,slot,id);
    if (id>=71) return Ice::describe(s,slot,id);
    return Frost::describe(s,slot,id);
}
}
