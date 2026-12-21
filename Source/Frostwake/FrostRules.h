#pragma once

// The exact same rules run on the UE listen server and the browser host.
// No engine, headers, heap, wall clock or platform PRNG. Replicate all Size
// native 32-bit integers as a single snapshot. Only trusted hosts call act()
// after validating distance, line of sight and the connection's player slot.
namespace Frost
{
constexpr int Size = 224;
static_assert(sizeof(int) == 4, "Frostwake needs 32-bit words");

// Presentation contract:
//   0 restored systems bitmask; 1 docking animation clock in tenths
//   2 lit relays; 3 last bell ID; 4 bell event serial; 5 armed brakes
//   6 cars secured; 7 closed shutters; 9 hot pipes (all masks start at bit 0)
//   10..18 pipe masks NESW = 1/2/4/8, 19..20 cursors (top-left is 0)
//   25 song length; 31..33 signed truck positions; 41,42 compass octants
//   48 shutter clock; 50 relays done; 57 dispatch clock; 68 brake clock
//   59 selected feed; 60 pulse progress; 70..75 bell log in order.
//   76..81 post inlets; 82..87 valve strokes. All clocks use a fixed 10 Hz.
enum System { Foundry = 1, Belfry = 2, Yard = 4, Survey = 8, Relay = 16, Rescue = 32 };
constexpr int CoreSystems = Foundry | Belfry | Yard | Survey | Relay;
constexpr int Ready = 4063; // all eleven systems, excluding the brake bit

namespace Detail
{
struct Draw
{
    unsigned state;
    int next(int range)
    {
        state = state * 1664525u + 1013904223u;
        return int((state >> 8) % unsigned(range));
    }
};

inline int turnPipe(int mask) { return ((mask << 1) & 15) | (mask >> 3); }

// Traverse only matched joints from the boiler. Every tile has precisely two
// ports, so reaching all nine plus the outlet proves one leak-free coil.
inline int steam(const int* s)
{
    if (!(s[10] & 8)) return 0;
    int wet = 1;
    for (int pass = 0; pass < 9; ++pass)
    {
        const int old = wet;
        for (int k = 0; k < 9; ++k)
        {
            if (!(wet & (1 << k))) continue;
            const int ports = s[10+k];
            if (k >= 3 && (ports & 1) && (s[10+k-3] & 4)) wet |= 1 << (k-3);
            if (k%3 < 2 && (ports & 2) && (s[10+k+1] & 8)) wet |= 1 << (k+1);
            if (k < 6 && (ports & 4) && (s[10+k+3] & 1)) wet |= 1 << (k+3);
            if (k%3 > 0 && (ports & 8) && (s[10+k-1] & 2)) wet |= 1 << (k-1);
        }
        if (wet == old) break;
    }
    return wet;
}

inline int rise(const int* s, int pair)
{
    // Only the unique interval (1 or 3) fixes an absolute note. Relay
    // that deduction to the reader of the low bells' repetition pattern.
    return pair != s[24] ? 2 : (s[21+pair] == 1 ? 3 : 1);
}

inline int chain(const int* s) { return s[31] + s[32] + s[33]; }
inline int moment(const int* s) { return 2*s[31] + 3*s[32] + 5*s[33]; }

// Of the 27 three-colour signal words, use the 18 non-palindromes.
// The stride is coprime to 18. Sixteen distinct impressions, with exactly
// one substituted by the opposite station's mirrored rescue flash.
inline int flash(const int* s, int station, int octant)
{
    const bool east = station == 42;
    const int address = !east ? octant : (octant == s[44] ? s[43] : octant+8);
    const int code = (s[45] + s[46]*address) % 18;
    const int first = code/6, middle = (code/2)%3, last = (first+1+code%2)%3;
    return east ? 9*last + 3*middle + first : 9*first + 3*middle + last;
}

inline void clearSong(int* s)
{
    s[25] = s[26] = 0;
    for (int i = 70; i <= 75; ++i) s[i] = 0;
}
inline void releaseScopes(int* s) { s[7] = s[47] = s[48] = 0; }
inline void releaseDispatch(int* s) { s[57] = s[58] = s[60] = 0; }
inline int pulseLength(const int* s) { return 1+s[50]/2; }
inline int valve(const int* s, int step) { return (s[82+s[50]] & (1 << step)) ? 1 : -1; }
// 88 and 89 are the two evidence cursors. 90 is the submitted pair
// mask, 91 the first signer's seat, and 92 a shared rejection notice.
inline void clearCase(int* s) { s[90]=s[91]=s[92]=0; }
inline void releaseBrakes(int* s) { s[5] = s[67] = s[68] = s[69] = 0; }

enum Response
{
    Quiet = 0, Locked, HeatOn, BellOn, BalanceOn, SightOn, LineOn, Home,
    ClearMusic, FirstLow, NowHigh, SwapHand, Dissonance, StopRail,
    ShutterSet, NeedMate, Glare, Dropped, SendRunner, LineCold, WrongPost,
    NextPost, Safety, BrakeSet, TooTight, CarHeld, WrongFeed, PulseLive, LostPressure,
    MaraTip, IvaTip, SolTip, ArnoTip, FenTip, PipTip, VesaTip,
    Filed, Disputed, Proven, Retracted
};
} // namespace Detail

inline void reset(int* s, int seed)
{
    for (int k = 0; k < Size; ++k) s[k] = 0;
    Detail::Draw rng{static_cast<unsigned>(seed)};
    // Two genuinely different routings, then scramble the fittings.
    static constexpr int coils[2][9] = {
        {10,10,12, 6,10,9, 3,10,10},
        {12,6,12, 5,5,5, 3,9,3}
    };
    const int layout = rng.next(2);
    for (int i = 0; i < 9; ++i)
    {
        int pipe = coils[layout][i];
        // Scramble both outer consoles and keep at least six turns to go.
        const int turns = (i%3 == 1) ? rng.next(4) : ((pipe == 5 || pipe == 10) ? 1 : 1+rng.next(3));
        for (int j = 0; j < turns; ++j) pipe = Detail::turnPipe(pipe);
        s[10+i] = pipe;
    }
    s[9] = Detail::steam(s);
    s[19] = 0;
    s[20] = 2;

    // The three two-note responses use exactly two equal low notes.
    const int odd = rng.next(3), repeat = 1 + rng.next(2);
    for (int i = 0; i < 3; ++i) s[21+i] = (i == odd) ? 3-repeat : repeat;
    s[24] = rng.next(3);

    // Preselected (chain, torque) pairs with unique solutions on -3..3.
    // Mirroring the load preserves uniqueness. See Tests/rules.cpp.
    static constexpr int manifests[8][2] = {
        {-4,-7}, {-3,-2}, {-2,3}, {-3,-4},
        {-2,1}, {-1,6}, {1,12}, {2,15}
    };
    const int load = rng.next(8), sign = rng.next(2) ? 1 : -1;
    s[34] = sign * manifests[load][0];
    s[35] = sign * manifests[load][1];

    static constexpr int strides[6] = {1,5,7,11,13,17};
    s[43] = rng.next(8);
    s[44] = rng.next(8);
    s[45] = rng.next(18);
    s[46] = strides[rng.next(6)];
    s[41] = (s[43]+1+rng.next(7))%8;
    s[42] = (s[44]+1+rng.next(7))%8;

    for (int k = 0; k < 6; ++k)
    {
        const int j = 51 + rng.next(k+1);
        s[51+k] = s[j];
        s[j] = 51+k;
    }

    // No two consecutive cars have the same cable loads.
    int last = -1;
    for (int car = 0; car < 3; ++car)
    {
        int pair = rng.next(car ? 3 : 4);
        if (car && pair >= last) ++pair;
        last = pair;
        s[61+car*2] = (pair & 1) ? 1 : -1;
        s[62+car*2] = (pair & 2) ? 1 : -1;
    }
    // The runner sees each tap's inlet. Only dispatch sees how to bleed the
    // spring pressure after connecting the correct feed. Later lines demand
    // two and then three strokes before the relief valve seals.
    s[59] = 1;
    for (int j = 0; j < 6; ++j)
    {
        s[76+j] = 1 + rng.next(3);
        s[82+j] = rng.next(8);
    }
}

inline void tick(int* s)
{
    if (s[0] & Rescue)
    {
        if (s[1] < 150) ++s[1];
        return;
    }
    if (s[48] && !--s[48]) Detail::releaseScopes(s);
    if (s[57] && !--s[57]) Detail::releaseDispatch(s);
    if (s[68] && !--s[68]) Detail::releaseBrakes(s);
}

inline void leave(int* s, int slot)
{
    if (slot != 0 && slot != 1) return;
    // Save mechanical positions and permanently secured cars on reconnect.
    if (!(s[0] & Belfry)) Detail::clearSong(s);
    if (!(s[0] & Survey)) Detail::releaseScopes(s);
    Detail::releaseDispatch(s);
    if (!(s[0] & Rescue)) Detail::releaseBrakes(s);
    if (s[90]!=3) Detail::clearCase(s);
}

inline int act(int* s, int slot, int id, int dir)
{
    using namespace Detail;
    if ((slot != 0 && slot != 1) || (dir != 1 && dir != -1)) return Quiet;
    const int hand = slot+1;
    if (id >= 1 && id <= 7) return MaraTip + id - 1;
    if (id == 10 || id == 11)
    {
        if (s[0] & Foundry) return Locked;
        const int side = id-10;
        int& cursor = s[19+side];
        if (dir < 0)
        {
            do { cursor = (cursor+1)%9; } while (cursor%3 == (side ? 0 : 2));
            return Quiet;
        }
        int& pipe = s[10+cursor];
        pipe = turnPipe(pipe);
        s[9] = steam(s);
        if (s[9] == 511 && (s[18] & 2)) { s[0] |= Foundry; return HeatOn; }
        return Quiet;
    }
    if (id >= 21 && id <= 24)
    {
        if (s[0] & Belfry) return Locked;
        if (dir < 0) { clearSong(s); return ClearMusic; }
        const bool high = (s[25] & 1) != 0;
        if (high != (id > 22)) return high ? NowHigh : FirstLow;
        if (!s[25]) s[26] = hand;
        if ((s[26] == hand) == high) return SwapHand;
        s[3] = id;
        s[4] = s[4] == 2147483647 ? 1 : s[4]+1;
        s[70+s[25]++] = id;
        if (s[25] == 6)
        {
            for (int i = 0; i < 3; ++i)
            {
                const int low = 20+s[21+i];
                if (s[70+2*i] != low || s[71+2*i] != low+rise(s,i))
                {
                    clearSong(s);
                    return Dissonance;
                }
            }
            s[0] |= Belfry;
            return BellOn;
        }
        return Quiet;
    }
    if (id >= 31 && id <= 33)
    {
        if (s[0] & Yard) return Locked;
        if (s[id] == dir*3) return StopRail;
        s[id] += dir;
        if (chain(s) == s[34] && moment(s) == s[35]) { s[0] |= Yard; return BalanceOn; }
        return Quiet;
    }
    if (id == 41 || id == 42)
    {
        if (s[0] & Survey) return Locked;
        const int bit = 1 << (id-41);
        if (dir > 0)
        {
            if (s[7] == bit) releaseScopes(s);
            s[id] = (s[id]+1)%8;
            return Quiet;
        }
        if (!s[7]) { s[7] = bit; s[47] = hand; s[48] = 80; return ShutterSet; }
        if (s[7] == bit) { releaseScopes(s); return Dropped; }
        if (hand == s[47]) return NeedMate;
        releaseScopes(s);
        if (s[41] != s[43] || s[42] != s[44]) return Glare;
        s[7] = 3;
        s[0] |= Survey;
        return SightOn;
    }
    if (id >= 50 && id <= 56)
    {
        if (s[0] & Relay) return Locked;
        const int post = s[51+s[50]];
        if (id == 50)
        {
            if (s[57]) return PulseLive;
            if (dir < 0) { s[59] = 1+s[59]%3; return Quiet; }
            if (s[59] != s[76+post-51]) return WrongFeed;
            s[57] = 120; s[58] = hand;
            return SendRunner;
        }
        if (!s[57]) return LineCold;
        if (hand == s[58]) return NeedMate;
        if (post != id) return WrongPost;
        if (dir != valve(s,s[60])) { releaseDispatch(s); return LostPressure; }
        if (++s[60] < pulseLength(s)) return Quiet;
        releaseDispatch(s);
        s[2] |= 1 << (id-51);
        if (++s[50] == 6) { s[0] |= Relay; return LineOn; }
        return NextPost;
    }
    if (id == 61 || id == 62)
    {
        if (s[0] & Rescue) return Locked;
        if ((s[0] & Ready) != Ready) return Safety;
        const int bit = 1 << (id-61);
        // Both wardens must put a matching pair of records before the
        // watch. A failed brake pull never erases an accepted allegation.
        if (s[90] != 3)
        {
            const int cursor = 88 + id-61;
            if (dir < 0)
            {
                if (s[90]==bit) clearCase(s);
                s[92]=0;
                s[cursor]=(s[cursor]+1)%6;
                return Quiet;
            }
            if (!s[90]) { s[90]=bit; s[91]=hand; s[92]=0; return Filed; }
            if (s[90]==bit) { clearCase(s); return Retracted; }
            if (s[91]==hand) return NeedMate;
            static constexpr int west[] = {2,5,1}, east[] = {4,1,3};
            clearCase(s);
            if (s[88]!=west[s[6]] || s[89]!=east[s[6]])
            {
                s[92]=1;
                return Disputed;
            }
            s[90]=3;
            return Proven;
        }
        if (!s[5] || s[5] == bit)
        {
            s[5] = bit; s[67] = hand; s[68] = 60; s[69] = dir;
            return BrakeSet;
        }
        if (hand == s[67]) return NeedMate;
        const int car = s[6];
        const bool safe = dir == s[id+car*2] && s[69] == s[123-id+car*2];
        releaseBrakes(s);
        if (!safe) return TooTight;
        clearCase(s);
        if (++s[6] != 3) return CarHeld;
        s[5] = 3;
        s[0] |= Rescue;
        return Home;
    }
    return Quiet;
}

inline const char* feedback(int result)
{
    using namespace Detail;
    switch (result)
    {
        case Locked: return "Already secured.";
        case HeatOn: return "Steam is flowing. The drive drums turn.";
        case BellOn: return "Three answering lamps. They heard the call!";
        case BalanceOn: return "The load lifts clear of the ravine.";
        case SightOn: return "Signal found. The pass lights up.";
        case LineOn: return "All six water lines feed the lift.";
        case Home: return "The watch arrests Ohnepixel. All three cars return.";
        case ClearMusic: return "Bells reset. Begin with a low note.";
        case FirstLow: return "Strike a low bell first (1 or 2).";
        case NowHigh: return "Waiting for a high reply (3 or 4).";
        case SwapHand: return "Your partner must play this part.";
        case Dissonance: return "No reply. Check the intervals and start again.";
        case StopRail: return "At the end of the track.";
        case ShutterSet: return "Shutter closed. Your partner has 8 seconds.";
        case NeedMate: return "Your partner must work the other end.";
        case Glare: return "Stray glints. Reverse the east flash order.";
        case Dropped: return "Shutter reopened.";
        case SendRunner: return "Valve open for 12 seconds. Call the strokes!";
        case LineCold: return "Tell dispatch your inlet and wait for pressure.";
        case WrongPost: return "No pressure here. Try the called post.";
        case NextPost: return "Connected. Ask dispatch for the next post.";
        case Safety: return "Restore all eleven systems first.";
        case BrakeSet: return "Brake held. Your partner has 6 seconds.";
        case TooTight: return "Load slipped. Read each other's gauges aloud.";
        case CarHeld: return "Car secured. Answer the next denial.";
        case WrongFeed: return "Wrong feed. Ask the runner for the inlet number.";
        case PulseLive: return "Valve already open. Call the strokes in order.";
        case LostPressure: return "Pressure lost. Ask dispatch to send again.";
        case Filed: return "Filed. Your partner must supply the other record.";
        case Retracted: return "Record withdrawn.";
        case Disputed: return "The watch needs a matching pair. Try again.";
        case Proven: return "The watch accepts your proof. Take the brakes!";
        case MaraTip: return "Foundry west, Belfry east. Both open Southgate.";
        case IvaTip: return "Follow the hot pipe. No loop can heat the drums.";
        case SolTip: return "A rise of 1 means 2 to 3. A rise of 3 means 1 to 4.";
        case ArnoTip: return "Move 2 t right and 5 t left: same chain, 3 less pull.";
        case FenTip: return "Keep a list. Red-Blue-Gold pairs with Gold-Blue-Red.";
        case PipTip: return "The runner reads the inlet. Dispatch reads strokes.";
        case VesaTip: return "Match the teeth, missing tolls and private seal.";
        default: return "";
    }
}

namespace Detail
{
// ASCII text for both HUDs. Avoid printf/locale dependencies in the WASM build.
struct Card
{
    char* text;
    int length;
    Card& add(const char* line)
    {
        while (*line && length < 270) text[length++] = *line++;
        text[length] = 0;
        return *this;
    }
    Card& number(int value)
    {
        if (value < 0) { add("-"); value = -value; }
        if (value >= 10) number(value / 10);
        char digit[2] = {char('0' + (value%10)), 0};
        return add(digit);
    }
    Card& seconds(int ticks) { return number((ticks+9)/10).add(" s"); }
};

inline const char* keeper(int id, int done)
{
    const char* speech = "";
    switch (id)
    {
        case 1:
            if (done & Rescue)
                return "Nico always comes home for the spring fair.\n"
                       "His testimony cost Ohnepixel his crown.";
            if ((done & Ready) == Ready)
                return "All eleven lamps are green. Hurry north.\n"
                       "Vesa needs a hand on each brake.";
            return "Duke Ohnepixel locked us in after the slide.\n"
                   "Three cars stranded. My Nico is missing.\n"
                   "My rescue order bears the guild's white rose.\n"
                   "Wake the Foundry and the Belfry to open up.\n"
                   "E   Ask where to start";
        case 2:
            if (done & Foundry)
                return "Hear it? Even the oil is moving again.\n"
                       "Those five grooves on the pin look deliberate.";
            speech = "The return line burst. I cut nine good pieces.\n"
                     "Heat every fitting from the upper left feed\n"
                     "to the lower right drain. No loops, no leaks.\n"
                     "Both consoles can turn the middle column.";
            break;
        case 3:
            if (done & Belfry)
                return "They flashed their lanterns back. All three!\n"
                       "Nico knocks like that. He's still alive.";
            speech = "One call per car. Three low and high pairs.\n"
                     "One of you plays lows, the other replies.\n"
                     "Read the marks on BOTH halves of the rack.\n"
                     "Rise means high bell number minus low.";
            break;
        case 4:
            if (done & Yard)
                return "The deck just rose a finger's breadth.\n"
                       "I counted 55 crowns. The receipts show 90!";
            speech = "The load slipped downhill. Right is positive.\n"
                     "Your gauges are different. One reads chain,\n"
                     "one reads pull. Call out BOTH targets.\n"
                     "A heavier truck gives more pull per notch.";
            break;
        case 5:
            if (done & Survey)
                return "That's the pilot lamp! I'll keep the beam\n"
                       "on them until they reach the platform.";
            speech = "Glass on the ridge throws back false lights.\n"
                     "There's one signal both scopes can see.\n"
                     "My east lens is mirrored. Read its three\n"
                     "colours backwards, then compare with west.";
            break;
        case 6:
            if (done & Relay)
                return "All six singing. Hear that? I used to run\n"
                       "these lines with Nico after market day.";
            speech = "Dispatch calls the next post in the square.\n"
                     "Run there. Read the inlet number back.\n"
                     "Dispatch sends water down that feed and\n"
                     "calls the strokes. Work your valve in order.";
            break;
        case 7:
            if (done & Rescue)
                return "He climbed aboard to save the third car.\n"
                       "We took the Duke alive. Nico can testify.";
            speech = "Expose each lie with two matching records.\n"
                     "Then read the OTHER cable to your partner.\n"
                     "Haul in slack. Ease a tight cable.\n"
                     "Catch each car with both brakes within 6 s.";
            break;
        default: break;
    }
    return speech;
}

inline const char* objective(const int* s)
{
    if (s[0] & Rescue) return "The convoy is safe. Return to Steward Mara.";
    if ((s[0] & Ready) == Ready)
        return "All systems ready. Take both brakes north\n"
               "of the court and speak to Engineer Vesa.";
    return "Bring three stranded cars back to Vespera.\n"
           "Restore eleven systems across the town.\n"
           "Begin at the Southgate Foundry and Belfry.\n"
           "Keep every record. Expose the Duke at the\n"
           "north brakes to bring the cars down.";
}

inline void board(Card& out, const int* s, int id)
{
    const int cell = s[19+id-10];
    static constexpr const char* ports[16] = {
        "", "", "", "up + right", "", "up + down", "right + down", "",
        "", "left + up", "left + right", "", "down + left", "", "", ""
    };
    int hot = 0;
    for (int i = 0; i < 9; ++i) if (s[9] & (1<<i)) ++hot;
    out.add("Heat all 9 from upper left to lower right.\n")
       .add(id == 10 ? "Left and centre" : "Centre and right")
       .add(" columns    Hot: ").number(hot).add("/9\n")
       .add("Row ").number(1+cell/3).add("   Column ").number(1+cell%3)
       .add("    ").add(ports[s[10+cell]]).add("\n")
       .add("Q   Next fitting     E   Turn clockwise");
}

inline void bells(Card& out, const int* s, int id)
{
    out.add("Bell ").number(id-20).add(id < 23 ? "  LOW" : "  HIGH")
       .add("     Three calls: low then high\n");
    if (id < 23)
    {
        out.add("Calls ").add(s[21] == s[22] ? "1 & 2" : s[21] == s[23] ? "1 & 3" : "2 & 3")
           .add(" share a low. The other differs.");
    }
    else
    {
        out.add("High minus low for each pair: ");
        for (int i = 0; i < 3; ++i) out.add("  ").number(rise(s,i));
    }
    out.add("\nOne plays lows (1,2), one replies (3,4).\nLog: ");
    for (int i = 0; i < 6; ++i)
    {
        if (i) out.add(i%2 ? " " : "   /   ");
        if (i < s[25]) out.number(s[70+i]-20);
        else out.add("_");
    }
    out.add("\nE   Strike     Q   Erase all six");
}

inline void trucks(Card& out, const int* s, int slot)
{
    out.add("2 t: ").number(s[31]).add("     3 t: ").number(s[32]).add("     5 t: ").number(s[33]);
    if (slot == 0)
        out.add("\nChain = sum of the three positions\nChain: ").number(chain(s))
           .add("     Target: ").number(s[34]);
    else
        out.add("\nPull = sum of (mass x position)\nPull: ").number(moment(s))
           .add("     Target: ").number(s[35]);
    out.add("\nMatch your partner's gauge AND yours.\n")
       .add("Q   Left (-)     E   Right (+)     Range -3 to 3");
}

inline void scopes(Card& out, const int* s, int id)
{
    static constexpr const char* bearings[8] = {"N","NE","E","SE","S","SW","W","NW"};
    static constexpr const char* colours[3] = {"Red", "Gold", "Blue"};
    const int code = flash(s,id,s[id]);
    out.add("Bearing ").add(bearings[s[id]]).add("     ").add(colours[code/9])
       .add(" - ").add(colours[code/3%3]).add(" - ").add(colours[code%3])
       .add("\nMatch WEST to EAST read backwards.\n")
       .add("Search eight bearings on each scope.\n");
    if (s[7])
        out.add(s[7] == 1 ? "West" : "East").add(" shutter set for ").seconds(s[48]);
    else out.add("Both wardens close shutters within 8 s.");
    out.add("\nE   Turn 45 degrees     Q   Toggle shutter");
}

inline void posts(Card& out, const int* s, int slot, int id)
{
    static constexpr const char* names[6] = {"Fir", "Mill", "Fox", "Sun", "Star", "Crow"};
    static constexpr const char* points[6] = {"SW", "S", "SE", "NE", "N", "NW"};
    const int j = s[51+s[50]] - 51;
    out.add("Water relays    ").number(s[50]).add(" / 6 live");
    if (id == 50)
    {
        out.add("\nCall ").add(names[j]).add("  /  ").add(points[j]).add("  to the runner.\n");
        if (s[57] && s[58] == slot+1)
        {
            out.add("Read these strokes aloud:");
            for (int k = 0; k < pulseLength(s); ++k)
                out.add(valve(s,k) > 0 ? "  ADD" : "  CUT");
            out.add("\nRunner: ").number(s[60]).add(" / ").number(pulseLength(s))
               .add("     Remaining: ").seconds(s[57]);
        }
        else if (s[57]) out.add("Run to the post. Follow dispatch's calls.");
        else
            out.add("Ask for the inlet. Match your feed.\n")
               .add("Feed ").number(s[59]).add("   Q   Change feed     E   Send for 12 s\n")
               .add("Read strokes aloud once the valve opens.");
    }
    else
    {
        if (s[2] & (1 << (id-51))) { out.add("\nValve sealed. Run to the next post."); return; }
        out.add("\nInlet ").number(s[76+id-51]).add("     Tell dispatch this number.\n");
        if (s[57] && j == id-51)
            out.add("Follow the called strokes.   ").seconds(s[57])
               .add("\nStrokes: ").number(s[60]).add(" / ").number(pulseLength(s))
               .add("\nE   ADD flow     Q   CUT flow");
        else out.add("Wait here if this is the called post.\n")
                .add("Dispatch sends water from the centre table.");
    }
}

inline void brakes(Card& out, const int* s, int id)
{
    if ((s[0] & Ready) != Ready)
    {
        out.add("Interlock closed. Still needed:\n");
        if (!(s[0] & Foundry)) out.add("SW Foundry   ");
        if (!(s[0] & Belfry)) out.add("SE Belfry   ");
        if (!(s[0] & Relay)) out.add("Centre Relays");
        out.add("\n");
        if (!(s[0] & Yard)) out.add("NW Ballast   ");
        if (!(s[0] & Survey)) out.add("NE Survey");
        if ((s[0] & 4032) != 4032) out.add("\nOther workshops around the town. Check map.");
        return;
    }
    if (s[90]!=3)
    {
        static constexpr const char* claims[] = {
            "Ohnepixel: The slide broke the brake pin.",
            "Ohnepixel: Every toll coin reached the till.",
            "Ohnepixel: I never ordered car three cut."
        };
        static constexpr const char* goals[] = {
            "Match the fresh cut to the Duke's tool.",
            "Match the missing tolls to his deposit.",
            "Match the cut order to his personal seal."
        };
        static constexpr const char* papers[2][6] = {
            {"Canal fund / 60 raised, 40 left.",
             "Claims / Cut car III. Black sun, split ray.",
             "Foundry / Fresh brake cut. Five grooves.",
             "Millpond / Spare pin. Three rusty cuts.",
             "Mara / Rescue all three. White rose seal.",
             "Ballast / 90 tolls due. 55 in the till."},
            {"Line / The guild uses a white rose.",
             "Glass / 35 toll crowns in the Duke's vault.",
             "Mirror / Miller's saw. Three rusty teeth.",
             "Lookout / Duke's ring. Black sun, split ray.",
             "Slip / Duke's saw. Brass in five teeth.",
             "Belfry / Choir paid 20 from canal fund."}
        };
        const int side=id-61, index=s[88+side];
        const bool filed=s[90]==(1<<side);
        out.add(claims[s[6]]).add("\n").add(goals[s[6]]).add("\n")
           .add(papers[side][index]).add("\n")
           .number(index+1).add("/6    ")
           .add(filed ? "Filed. Waiting for partner." :
                s[90] ? "Partner filed. Add yours." :
                s[92] ? "Rejected. Compare both records." : "Read your record aloud.")
           .add("\nQ   Next record     E   ").add(filed?"Withdraw":"File record");
        return;
    }
    const int other = 123-id;
    out.add("Proven! Car ").number(s[6]+1).add("/3    ").add(id == 61 ? "EAST" : "WEST")
       .add(" cable: ").add(s[other+s[6]*2] > 0 ? "SLACK" : "TIGHT")
       .add("\nCall this reading to your partner.\n")
       .add("Act on the reading THEY give you.\n");
    if (s[5])
        out.add(s[5] == 1 ? "West" : "East").add(" brake set for ").seconds(s[68]);
    else out.add("Catch together within 6 seconds.");
    out.add("\nE   Haul if slack     Q   Ease if tight");
}
} // namespace Detail

// Copy the result before calling again. Use from the game thread only.
inline const char* describe(const int* s, int slot, int id)
{
    using namespace Detail;
    static char buffer[271];
    Card out{buffer,0};
    buffer[0] = 0;
    if (id == -1) return objective(s);
    if (id == -2)
        return "You proved Ohnepixel cut the brake pin.\n"
               "His stolen tolls paid for the guards who\n"
               "now take his crown. Nico opens the car door.\n"
               "Mara counts twenty-seven voices. Her son\n"
               "is the last to answer.";
    if (id >= 1 && id <= 7)
    {
        out.add(keeper(id,s[0]));
        if (id > 1 && !(s[0] & (1 << (id-2)))) out.add("\nE   Ask for a hint");
    }
    else if (id == 10 || id == 11)
    {
        if (s[0] & Foundry) return "All nine fittings hot. The drums turn again.";
        board(out,s,id);
    }
    else if (id >= 21 && id <= 24)
    {
        if (s[0] & Belfry) return "The convoy answered. They know we're coming.";
        bells(out,s,id);
    }
    else if (id >= 31 && id <= 33)
    {
        if (s[0] & Yard) return "Chain and pull are balanced. The cars are level.";
        trucks(out,s,slot);
    }
    else if (id == 41 || id == 42)
    {
        if (s[0] & Survey) return "Both beams track the pilot light through the fog.";
        scopes(out,s,id);
    }
    else if (id >= 50 && id <= 56)
    {
        if (s[0] & Relay) return "All six lines supply water to the drive.";
        posts(out,s,slot,id);
    }
    else if (id == 61 || id == 62)
    {
        if (s[0] & Rescue) return "The last brake holds. All three cars are safe.";
        brakes(out,s,id);
    }
    return buffer;
}

} // namespace Frost
