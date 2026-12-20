#pragma once
#include "FrostRules.h"

// Two open-air workshops on the north quay. All measurements use map metres,
// east/north axes. The server validates a player's primary interaction range.
// Check the partner's position separately for handoffs and bracing the drum.
namespace Frost::Cargo
{
constexpr int Claims = 256, Lines = 512;
enum Index
{
    Rack = 136, Chest = 141, Hand = 146, Names = 148, ExchangeDelay = 153, Mirror = 154, Moving = 155,
    Gust = 156, Need = 159, Lane = 162, Phase, Aim, Drum, Bracer, BraceTime,
    Flight, Impact, Strength, Hits, LastShot, ReportTime, Bolt, Lamps
};
enum Reply
{
    Quiet, Done, Carrying, NotHere, Unsigned, BringPartner, Witnessed, NoParcel,
    Filed, Mismatch, HallClear, Released, ClaimsHint, PaperTrail, NeedBrace, Braced,
    Beyond, Fired, InFlight
};
enum Shot { Caught = 1, TooLow, TooHigh, PastWest, PastEast };

inline int magnitude(int n) { return n < 0 ? -n : n; }

inline const char* article(int n)
{
    static constexpr const char* names[] = {"empty","Violin","Chalice","Locket","Letter","Doll"};
    return names[magnitude(n)];
}

inline void reset(int* s, int seed)
{
    Detail::Draw random{static_cast<unsigned>(seed) ^ 0x6ecd215u};
    for (int i = 0; i < 5; ++i)
    {
        s[Rack+i] = i+1;
        const int index = Names + random.next(i+1);
        s[Names+i] = s[index];
        s[index] = i+1;
    }
    s[Mirror] = random.next(2);
    for (int i = 0; i < 3; ++i)
    {
        const int index = Need + random.next(i+1);
        s[Need+i] = s[index];
        s[index] = i+1;
        const int sign = random.next(2) ? 1 : -1;
        s[Gust+i] = sign * (i == 0 ? 1 : 2);
    }
    // The last line must cross the wind in the opposite direction.
    s[Gust+2] = -s[Gust+1];
    s[Lane] = s[Drum] = 1;
    s[Aim] = 3;
}

inline bool near(const float* xy, int slot, float x, float y)
{
    if (!xy) return false;
    const float dx = xy[slot*2]-x, dy = xy[slot*2+1]-y;
    return dx*dx + dy*dy <= 2.65f*2.65f;
}

inline void putBack(int* s, int slot)
{
    const int item = magnitude(s[Hand+slot]);
    if (item) s[Rack+item-1] = item;
    s[Hand+slot] = 0;
}

inline void release(int* s) { s[Bracer] = s[BraceTime] = 0; }

inline void leave(int* s, int slot)
{
    if (slot < 0 || slot > 1) return;
    putBack(s, slot);
    release(s);
    s[Flight] = s[Bolt] = s[ExchangeDelay] = 0;
}

// One hook glides through five numbered bays and reverses at each end.
// A shot always travels for TWO whole bay periods, even after a reversal.
inline int stepTicks(const int* s) { return 16 - 2*s[Hits]; }
inline int hook(int step) { return 5 - magnitude(4 - step % 8); }

inline void tick(int* s, const float* xy)
{
    if (s[ExchangeDelay]) --s[ExchangeDelay];
    if (!s[Moving] || (s[0] & Lines)) return;
    if (s[Bracer] && (!--s[BraceTime] || !near(xy,s[Bracer]-1,24,28))) release(s);
    if (s[ReportTime]) --s[ReportTime];
    const int ticks = stepTicks(s);
    s[Phase] = (s[Phase]+1) % (8*ticks);
    s[Lane] = hook(s[Phase]/ticks);
    if (!s[Flight]) return;
    if (--s[Flight])
    {
        // One state word places the bright shuttle at successive points
        // on the arc. Coordinates for the same five lanes live in cargo.py.
        const int frame = (2*ticks-s[Flight])*3/(2*ticks);
        s[Bolt] = s[Impact]*10 + frame;
        return;
    }
    s[Bolt] = 0;
    s[ReportTime] = 34;
    const int pull = s[Need+s[Hits]];
    if (s[Strength] != pull) s[LastShot] = s[Strength] < pull ? TooLow : TooHigh;
    else if (s[Impact] != s[Lane]) s[LastShot] = s[Impact] < s[Lane] ? PastWest : PastEast;
    else
    {
        s[LastShot] = Caught;
        s[Lamps] |= 1 << s[Hits];
        if (++s[Hits] == 3) s[0] |= Lines;
        else
        {
            s[Phase] = 0;
            s[Lane] = 1;
        }
    }
}

// Test exactly the statements on the two lecterns. No answer table.
// Witnesses read from opposite ends for the reflected variant.
inline bool matches(const int* s)
{
    int position[6] = {};
    for (int i = 0; i < 5; ++i)
    {
        if (!s[Chest+i]) return false;
        position[s[Chest+i]] = s[Mirror] ? 4-i : i;
    }
    const int a = position[s[Names]], b = position[s[Names+1]], c = position[s[Names+2]];
    const int d = position[s[Names+3]], e = position[s[Names+4]];
    return magnitude(a-b) == 2 && d+1 == a && c != 0 && c != 4 &&
        b < e && magnitude(c-e) != 1;
}

inline int transfer(int* s, int slot, int id, int dir, const float* xy)
{
    if (s[0] & Claims) return Done;
    int& hand = s[Hand+slot];
    int& other = s[Hand+1-slot];
    if (id == 111 || id == 112) return dir > 0 ? ClaimsHint : PaperTrail;
    if (id == 110)
    {
        if (s[ExchangeDelay]) return Quiet; // Both partners may tap at once.
        if (dir < 0)
        {
            if (!hand) return NoParcel;
            putBack(s,slot);
            return Released;
        }
        if (!near(xy,1-slot,-19,32) || !near(xy,slot,-19,32)) return BringPartner;
        if (!hand && !other) return NoParcel;
        const int old = hand;
        hand = magnitude(other);
        other = magnitude(old);
        s[ExchangeDelay] = 8;
        return Witnessed;
    }
    if (dir < 0) return ClaimsHint;
    if (id < 105)
    {
        int& rack = s[Rack+id-100];
        if (hand) return Carrying;
        if (!rack) return NotHere;
        hand = -rack; // Only transfer to the other player can countersign it.
        rack = 0;
        return Quiet;
    }
    if (hand < 0) return Unsigned;
    int& chest = s[Chest+id-105];
    if (!hand && !chest) return NoParcel;
    const int previous = chest;
    chest = hand;
    hand = previous;
    for (int i = 0; i < 5; ++i) if (!s[Chest+i]) return Filed;
    if (!matches(s)) return Mismatch;
    s[0] |= Claims;
    return HallClear;
}

inline int act(int* s, int slot, int id, int dir, const float* xy)
{
    if (slot < 0 || slot > 1 || (dir != 1 && dir != -1)) return Quiet;
    if (id >= 100 && id <= 112) return transfer(s, slot, id, dir, xy);
    if (id != 120 && id != 121) return Quiet;
    if (s[0] & Lines) return Done;
    if (s[Flight]) return InFlight;
    s[Moving] = 1;
    if (id == 121)
    {
        if (dir < 0)
        {
            release(s);
            s[Drum] = 1 + s[Drum]%3;
            return Quiet;
        }
        s[Bracer] = slot+1;
        s[BraceTime] = 100;
        return Braced;
    }
    if (dir < 0)
    {
        s[Aim] = 1+s[Aim]%5;
        return Quiet;
    }
    if (s[Bracer] != 2-slot || !near(xy,1-slot,24,28)) return NeedBrace;
    const int lane = s[Aim]+s[Gust+s[Hits]];
    if (lane < 1 || lane > 5) return Beyond;
    s[Flight] = 2*stepTicks(s);
    s[Impact] = lane;
    s[Bolt] = lane*10;
    s[Strength] = s[Drum];
    s[ReportTime] = 0;
    release(s);
    return Fired;
}

inline const char* feedback(int result)
{
    switch (result)
    {
        case Done: return "This work is complete.";
        case Carrying: return "One parcel per person. Take yours to the central scales.";
        case NotHere: return "This parcel has already been taken.";
        case Unsigned: return "Pass it to your partner at the scales for a witness seal.";
        case BringPartner: return "Both stand by the central scales to exchange.";
        case Witnessed: return "Exchange witnessed. Check what you now carry.";
        case Released: return "Returned to its original stand.";
        case NoParcel: return "Take an heirloom from the south stands first.";
        case Filed: return "Chest updated.";
        case Mismatch: return "The witnesses disagree. Swap parcels in the chests.";
        case HallClear: return "The Letter proves the Duke abandoned car three.";
        case ClaimsHint: return "Compare both books. Chest 1 is west, chest 5 east.";
        case PaperTrail: return "Someone seized their goods while the families were still aboard.";
        case NeedBrace: return "Have your partner brace the windlass and stay there.";
        case Braced: return "Braced for ten seconds. Keep your feet at the windlass.";
        case Beyond: return "That wind would carry the bolt beyond the rack.";
        case Fired: return "Line away!";
        case InFlight: return "Wait for the line to land.";
        default: return "";
    }
}

inline const char* describe(const int* s, int slot, int id)
{
    if (slot < 0 || slot > 1) return "";
    static char buffer[271];
    buffer[0] = 0;
    Detail::Card out{buffer,0};
    const int held = s[Hand+slot];
    if (id == -3)
    {
        if (held)
            out.add("Carrying ").add(article(held))
               .add(held < 0 ? "  /  Exchange at Claims Hall scales" : "  /  Witnessed. Place in a north chest.");
        return buffer;
    }
    if (id >= 100 && id <= 112 && (s[0] & Claims))
        return "Five heirlooms returned. In the Letter,\n"
               "the Duke's order to abandon car three.\n"
               "Nico was right. The families have proof.";
    if (id == 111 || id == 112)
    {
        const char* a = article(s[Names]);
        const char* b = article(s[Names+1]);
        const char* c = article(s[Names+2]);
        const char* d = article(s[Names+3]);
        const char* e = article(s[Names+4]);
        if (id == 111)
        {
            out.add("One chest between ").add(a).add(" and ").add(b).add(".\n")
               .add(d).add(" immediately ").add(s[Mirror] ? "east" : "west").add(" of ").add(a).add(".\n")
               .add(c).add(" was never at either end.");
        }
        else
        {
            out.add(b).add(" somewhere ").add(s[Mirror] ? "east" : "west").add(" of ").add(e).add(".\n")
               .add(e).add(" was NOT next to ").add(c).add(".\n")
               .add("Both statements apply to the north row.");
        }
        out.add("\nCompare both books. West 1 to east 5.\nE   Hint     Q   Ask about the seizure");
    }
    else if (id >= 100 && id < 105)
    {
        out.add("South stand   /   ").add(article(s[Rack+id-100]))
           .add("\nE   Collect to return a seized heirloom.\n")
           .add("Trade at scales, then fill north chests.\n")
           .add("Read both books to find their order.\n")
           .add("Carrying   ").add(article(held));
    }
    else if (id >= 105 && id < 110)
    {
        out.add("Chest ").number(id-104).add("   /   ").add(article(s[Chest+id-105]))
           .add("\nYour hands   /   ").add(article(held)).add("\n")
           .add(held < 0 ? "Needs a witness at the central scales." :
                held ? "E   Place or swap your parcel" : "E   Lift a parcel to move it")
           .add("\nRead both books. West 1 to east 5.\nQ   Hint");
    }
    else if (id == 110)
    {
        out.add("You   ").add(article(held)).add("     Partner   ").add(article(s[Hand+1-slot]))
           .add("\nCollect from south. Both stand here.\n")
           .add("E   Exchange and witness both parcels\n")
           .add("Q   Return yours to its south stand\n")
           .add("Fill north chests using both books.");
    }
    else if (id == 120 || id == 121)
    {
        if (s[0] & Lines) return "Three guide lines caught. The cars can\nride the gusts without striking the quay.";
        const int speed = stepTicks(s);
        const int step = s[Phase]/speed;
        const int wind = s[Gust+s[Hits]];
        out.add("Line ").number(s[Hits]+1).add("/3   Hook ").number(s[Lane])
           .add(step < 4 ? " east" : " west").add("   Bounces at 1, 5\n");
        if (id == 120)
            out.add("Call drum ").number(s[Need+s[Hits]]).add("   /   Aim ").number(s[Aim])
               .add("\nAim + wind must meet hook 2 steps on.\nQ   Cycle aim    E   Shoot once braced\n");
        else
            out.add("Call wind ").add(wind > 0 ? "+" : "").number(wind).add("   /   Drum ").number(s[Drum])
               .add("\nSet drum as called. Stay by the crank.\nQ   Cycle drum    E   Brace for 10 s\n");
        if (s[Flight]) out.add("In flight to bay ").number(s[Impact]);
        else if (s[Bracer]) out.add("Braced    ").seconds(s[BraceTime]);
        else if (!s[ReportTime]) out.add(s[Moving] ? "Waiting for windlass" : "Touch either control to start the hook");
        else
        {
            static constexpr const char* reports[] = {
                "", "Caught! New line, new wind.", "Too low. Increase drum.", "Too high. Lower drum.",
                "Missed west of the hook.", "Missed east of the hook."
            };
            out.add(reports[s[LastShot]]);
        }
    }
    return buffer;
}
}
