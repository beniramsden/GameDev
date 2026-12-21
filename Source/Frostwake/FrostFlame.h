#pragma once
#include "FrostRules.h"

// Mirror Cloister and Glassworks. Distances in metres. act() is only called
// after the host has checked the interactive target's range and view angle.
namespace Frost::Flame
{
constexpr int Cloister = 1024, Glassworks = 2048;
enum Index
{
    Glass = 176, // 9 vanes: /, backslash, clear. SW first, then east, then north.
    Amber = 185, Azure, Lamps, GoldGate, BlueGate, Hits, Iris, Signaller, FlashClock,
    Fuel, Draft, Fireman, Blower, Heat, Step, Countdown, Rich, Strong, Panes, Failure
};
enum Reply
{
    Quiet, Done, Turn, Linked, Miss, Dark, Hold, Other, Sent, Join, Fire, Valve, Abort, Partner
};

inline int horizontal(int x, int y) { return y*4+x; }
inline int vertical(int x, int y) { return 12+x*4+y; }

// A 3x3 floor has 24 links, including the outside stubs. Each ray has its own
// mask. A two-sided mirror can carry both rays without changing either one.
inline int traceRay(int* s, int ray)
{
    int x = ray ? 2 : 0, y = x, direction = ray ? 2 : 0;
    int& path = s[Amber+ray];
    path = 1 << (ray ? 11 : 0);
    for (int bounce = 0; bounce < 36; ++bounce)
    {
        const int pane = 3*y+x;
        s[Lamps] |= 1<<pane;
        const int orientation = s[Glass+pane];
        if (orientation == 0) direction ^= 1;
        if (orientation == 1) direction = 3-direction;
        int edge;
        if (direction == 0) { ++x; edge = horizontal(x,y); }
        else if (direction == 1) { ++y; edge = vertical(x,y); }
        else if (direction == 2) { edge = horizontal(x,y); --x; }
        else { edge = vertical(x,y); --y; }
        path |= 1 << edge;
        if (x < 0 || x > 2 || y < 0 || y > 2) return edge;
    }
    return -1;
}

inline void refresh(int* s)
{
    s[Lamps] = s[Hits] = 0;
    for (int i=0; i<2; ++i)
        if (traceRay(s,i) == s[GoldGate+i]) s[Hits] |= 1<<i;
}

inline void reset(int* s, int seed)
{
    Detail::Draw rng{static_cast<unsigned>(seed)^0x9D71C1u};
    // These pairs have 2-6 solutions out of 3^9 positions. The light from
    // both beams together has to reach every watch lamp in the cloister.
    static constexpr int gates[4][2] = {{19,16},{15,3},{7,4},{3,23}};
    const int variant = rng.next(4);
    s[GoldGate] = gates[variant][0];
    s[BlueGate] = gates[variant][1];
    for (int i=0; i<9; ++i) s[Glass+i] = rng.next(3);
    s[Glass] = s[Glass+8] = 1; // start with both rays missing the floor
    refresh(s);
    s[Heat] = 5;
    s[Rich] = rng.next(64);
    s[Strong] = 1 + rng.next(6);
    s[Fuel] = s[Draft] = 1;
}

inline void dropIris(int* s) { s[Iris]=s[Signaller]=s[FlashClock]=0; }
inline void rest(int* s) { s[Fireman]=s[Blower]=s[Countdown]=0; }

inline void leave(int* s, int slot)
{
    if (slot < 0 || slot > 1) return;
    dropIris(s);
    rest(s);
}

inline bool within(const float* xy, int slot, float x, float y)
{
    if (!xy || slot < 0 || slot > 1) return false;
    const float dx = xy[slot*2]-x, dy = xy[slot*2+1]-y;
    return dx*dx + dy*dy <= 2.75f*2.75f;
}

inline bool atIris(const float* xy, int slot, int side)
{
    return side == 1 ? within(xy,slot,-101,-3) : within(xy,slot,-89,3);
}

inline int goal(const int* s)
{
    if (s[Step] & 1) return 5;
    return (s[Strong] & (1 << (s[Step]/2))) ? 7 : 6;
}

inline bool needsFuel(const int* s) { return (s[Rich] & (1<<s[Step])) != 0; }

inline void tick(int* s, const float* xy)
{
    if (s[FlashClock] && (!--s[FlashClock] || !atIris(xy,s[Signaller]-1,s[Iris]))) dropIris(s);
    if (s[0] & Glassworks) return;
    if ((s[Fireman] && !within(xy,s[Fireman]-1,91,-1)) ||
        (s[Blower] && !within(xy,s[Blower]-1,99,-1)))
    {
        rest(s);
        s[Failure]=3;
        return;
    }
    if (!s[Countdown] || --s[Countdown]) return;
    const int nextHeat = s[Heat] + s[Fuel] + s[Draft] - 3;
    const bool rightAir = needsFuel(s) ? s[Fuel]>s[Draft] : s[Draft]>s[Fuel];
    if (nextHeat != goal(s) || !rightAir)
    {
        s[Failure] = nextHeat != goal(s) ? 1 : 2;
        rest(s); // Close both stops. The previous temper is preserved.
        return;
    }
    s[Heat] = nextHeat;
    ++s[Step];
    s[Panes] = (1<<(s[Step]/2))-1;
    if (s[Step]==6)
    {
        s[0] |= Glassworks;
        rest(s);
    }
    else s[Countdown]=90;
}

inline int act(int* s, int slot, int id, int dir, const float* xy)
{
    if (slot<0 || slot>1 || (dir!=1 && dir!=-1) || id<130 || id>142) return Quiet;
    if (id<=140)
    {
        if (s[0]&Cloister) return Done;
        if (id<=138)
        {
            int& pane = s[Glass+id-130];
            pane = (pane+3+dir)%3;
            dropIris(s);
            refresh(s);
            return s[Hits]==3 && s[Lamps]==511 ? Linked : Turn;
        }
        if (dir<0) { dropIris(s); return Abort; }
        if (s[Hits]!=3) return Miss;
        if (s[Lamps]!=511) return Dark;
        const int side = id-138;
        if (s[Iris] && s[Iris]!=side && atIris(xy,s[Signaller]-1,s[Iris]))
        {
            if (s[Signaller]==slot+1) return Other;
            dropIris(s);
            s[0] |= Cloister;
            return Sent;
        }
        s[Iris]=side;
        s[Signaller]=slot+1;
        s[FlashClock]=100;
        return Hold;
    }
    if (s[0]&Glassworks) return Done;
    const int which = id-141;
    int& hand = s[Fireman+which];
    if ((hand && hand!=slot+1) || s[Blower-which]==slot+1) return Partner;
    if (!hand)
    {
        hand=slot+1;
        if (!s[Blower-which]) return Join;
        s[Countdown]=90;
        s[Failure]=0;
        return Fire;
    }
    int& setting = s[Fuel+which];
    setting = (setting+dir+4)%4;
    return Valve;
}

inline const char* feedback(int result)
{
    switch (result)
    {
        case Done: return "This signal is ready.";
        case Linked: return "All nine lamps lit. Open both source irises.";
        case Miss: return "Guide each beam into its matching receiver.";
        case Dark: return "Both receivers lit. Route light through all nine lamps.";
        case Hold: return "Stay beside this iris. Open the other within 10 s.";
        case Other: return "Your partner must open the other iris.";
        case Sent: return "Light crosses the gorge. They can see the track.";
        case Join: return "Call your partner to the other valve.";
        case Fire: return "Glass on the fire. Check the flame and the heat!";
        case Abort: return "Iris released.";
        case Partner: return "One person at each valve. Step away to release.";
        default: return "";
    }
}

inline const char* describe(const int* s, int slot, int id)
{
    static char text[271];
    text[0]=0;
    Detail::Card c{text,0};
    if (id==-3)
    {
        if (s[Signaller]==slot+1) c.add("Stay at the iris. Partner has ").seconds(s[FlashClock]);
        if (s[Fireman]==slot+1 || s[Blower]==slot+1)
            c.add("Glassworks: face your valve. Step away to pause.");
        return text;
    }
    if (id<130 || id>142) return "";
    if (id<=140)
    {
        if (s[0]&Cloister) return "Two beams guide the cars through the mist.";
        int lit=0;
        for (int k=0; k<9; ++k) if (s[Lamps] & (1<<k)) ++lit;
        c.add("Guide gold and blue light to matching gates.\n")
         .add("Lamps ").number(lit).add("/9    Gold ").add(s[Hits]&1 ? "on" : "off")
         .add("    Blue ").add(s[Hits]&2 ? "on" : "off").add("\n");
        if (id<=138)
        {
            const int pane=s[Glass+id-130];
            c.add("Light all nine, then open both source irises.\n")
             .add(pane==0 ? "Mirror /" : pane==1 ? "Mirror \\" : "Clear glass")
             .add("     Q / E   Tilt or pass straight");
        }
        else
        {
            c.add("Turn the mirrors on the floor to light all 9.\n")
             .add("Stay here. Partner takes the other iris.\n")
             .add("E   Open     Q   Release    ");
            if (s[FlashClock]) c.seconds(s[FlashClock]);
        }
        return text;
    }
    if (s[0]&Glassworks) return "Three lamp lenses cooled. One for each car.";
    c.add("Lens ").number(1+s[Step]/2).add(s[Step]&1 ? "   Cool" : "   Fire")
     .add("     Fuel ").number(s[Fuel]).add("    Air ").number(s[Draft]).add("\n");
    if (id==141)
        c.add("Heat ").number(s[Heat]).add("   Target ").number(goal(s))
         .add("    Next ").number(s[Heat]+s[Fuel]+s[Draft]-3).add("\n")
         .add("Heat changes by fuel + air - 3. Ask for tint.\n");
    else
        c.add(needsFuel(s) ? "Ruby tint needs MORE FUEL than air.\n" : "Pearl tint needs MORE AIR than fuel.\n")
         .add("Call the tint. Ask for the heat change.\n");
    if (s[Countdown]) c.add("Next firing in ").seconds(s[Countdown]).add(". Walk off to pause.");
    else if (s[Failure]==1) c.add("Heat missed. Set the sum before retrying.");
    else if (s[Failure]==2) c.add("Wrong tint. Check which setting is higher.");
    else c.add("Both take a valve to start 9 s firings.");
    c.add("\n").add(s[Fireman+id-141] ? "Q / E   Adjust 0-3 (wraps)" : "E   Take this valve");
    return text;
}
} // namespace Frost::Flame
