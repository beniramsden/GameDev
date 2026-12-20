#pragma once
#include "FrostRules.h"

namespace Frost { namespace Ice {
// The icehouse. A brass sounding drum reveals thickness, but cannot detect
// surface fractures. The warden carrying the line can see those on the ice.
// 96-97 guide and runner (one-based), 98 anchor+1, 99 thickness mask,
// 100 anchors placed, 101 uncracked mask, 102-104 incident report,
// 105 soundings seed. 106/107: each warden's current district.
// 108/109: anchored east-west and north-south lengths of lifeline.
// The slip. A capstan pulls both rescue litters until a stop, or each other.
// 112/113 live positions, 114/115 starting berths, 116 pressed plates,
// 117/118 plates by warden, 119 latched pair, 120 hold, 121/122 velocity,
// 123 movement delay, 124 haul count.
constexpr int Pond = 64, Slip = 128;
constexpr int posts = (1<<5) | (1<<9) | (1<<12);
constexpr int heading[4] = {5,1,-5,-1};
constexpr const char* compass[4] = {"N","E","S","W"};

inline bool nearPoint(float x,float y,float cx,float cy,float radius)
{
    const float dx=x-cx, dy=y-cy;
    return dx*dx+dy*dy <= radius*radius;
}

inline int adjacent(int cell, int delta)
{
    const int next=cell+delta;
    if (next<0 || next>=25 || (delta==1 && cell%5==4) || (delta==-1 && cell%5==0)) return -1;
    return next;
}

inline void rewindSlip(int* s)
{
    s[112]=s[114]; s[113]=s[115];
    for (int i=116;i<=124;++i) s[i]=0;
}

inline void reset(int* s,int seed)
{
    for (int i=96;i<=135;++i) s[i]=0;
    Detail::Draw rng{static_cast<unsigned>(seed)^0xeca71u};
    // Survey charts, row-major from the southwest. Each has a route with
    // branches and calls for at least ten cardinal steps. Split the hazards
    // anew between fractured ice and hidden thin patches on each play.
    static constexpr int charts[] = {0x178bf5c,0xd4fe2f,0x1c53e2f,0xf8bd3c,0x174fd7c,
                                      0x1d97a6f,0xddbe2f,0x1dc7c3f,0x1f0fd2c,0x1ec7e27};
    const int chart=charts[rng.next(10)];
    const int mirror=rng.next(2), flip=rng.next(2), first=rng.next(2);
    int count=0;
    for (int i=0;i<25;++i)
    {
        const int j=(flip ? 4-i/5 : i/5)*5 + (mirror ? 4-i%5 : i%5);
        if (chart & (1<<j))
        {
            s[99]|=1<<i;
            s[101]|=1<<i;
        }
        else s[((count++ + first)&1) ? 99 : 101]|=1<<i;
    }
    s[105]=rng.next(7);
    static constexpr int pairs[8][2] = {{22,4},{22,0},{21,0},{17,4},{17,0},{16,0},{4,23},{4,22}};
    const int start=rng.next(8);
    s[114]=pairs[start][0]; s[115]=pairs[start][1];
    rewindSlip(s);
}

inline void release(int* s,int problem)
{
    if (s[97] && problem)
    {
        s[102]=55; s[103]=s[97]; s[104]=problem;
    }
    s[97]=s[98]=0;
    if (!(s[0]&Pond)) s[100]=s[108]=s[109]=0;
}

inline void leave(int* s,int)
{
    release(s,0);
    s[96]=s[102]=s[106]=s[107]=0;
    // A haul already in motion can safely finish on reconnect.
    for (int i=116;i<=120;++i) s[i]=0;
}

inline int thickness(const int* s,int cell)
{
    return ((s[99]&(1<<cell)) ? 12 : 4) + (cell*3+s[105])%7;
}

inline void pondTick(int* s,const float* xy)
{
    if (s[102]) --s[102];
    if (s[0]&Pond) return;
    if (s[96])
    {
        const int i=(s[96]-1)*2;
        if (!nearPoint(xy[i],xy[i+1],-37.65f,0.f,2.95f))
        {
            s[96]=0;
            release(s,4);
        }
    }
    if (!s[97]) return;
    const int r=(s[97]-1)*2;
    const float x=xy[r]+32.f, y=xy[r+1];
    if (x < -3.75f || x > 3.75f || y>3.75f || y<(s[98] ? -3.75f : -7.5f))
    {
        release(s,3);
        return;
    }
    if (y < -3.75f || !s[96]) return;

    // A seam is neutral, avoiding false steps from position quantisation.
    // Running at 6 m/s samples at most 0.6 m apart on a 1.5 m floe.
    const int col=int((x+3.75f)/1.5f), row=int((y+3.75f)/1.5f);
    if (row>=5 || col>=5) return;
    const float dx=x-(col-2)*1.5f, dy=y-(row-2)*1.5f;
    if (dx<-.62f || dx>.62f || dy<-.62f || dy>.62f) return;
    const int cell=row*5+col;
    if (cell+1==s[98]) return;
    const int prev=s[98]-1;
    const bool straight = prev<0 ? cell==2 :
        (cell/5==prev/5 && (cell==prev-1 || cell==prev+1)) || cell==prev-5 || cell==prev+5;
    if (!straight) { release(s,2); return; }
    if (!(s[99]&s[101]&(1<<cell))) { release(s,1); return; }
    if (prev>=0)
    {
        const int lower=prev<cell ? prev : cell;
        if (prev/5==row) s[108]|=1<<(row*4+lower%5);
        else s[109]|=1<<lower;
    }
    s[98]=cell+1;
    s[100]|=1<<cell;
    if (cell==22)
    {
        s[0]|=Pond;
        s[96]=s[97]=0;
        s[102]=0;
    }
}

inline float padX(int id)
{
    return id<=84 ? 28.1f+2.6f*(id-81) : id==85 ? 30.f : 34.f;
}
inline float padY(int id) { return id<=84 ? -5.4f : 5.4f; }

inline int destination(int cell,int delta)
{
    const int next=adjacent(cell,delta);
    return next<0 || (posts&(1<<next)) ? cell : next;
}

// A stopped litter stays stopped until the next pull. A moving pair can
// follow through one another's vacated spaces, never swap or share a berth.
inline void advance(int* s)
{
    const int a=s[112], b=s[113];
    const int nextA=destination(a,s[121]), nextB=destination(b,s[122]);
    if (nextA==nextB || (nextA==b && nextB==a)) s[121]=s[122]=0;
    else
    {
        if (nextA==a) s[121]=0;
        if (nextB==b) s[122]=0;
        s[112]=nextA; s[113]=nextB;
    }
    if (!s[121] && !s[122] && s[112]==20 && s[113]==24) s[0]|=Slip;
}

inline void tick(int* s,const float* xy)
{
    if (!xy) return;
    pondTick(s,xy);
    s[116]=0;
    for (int i=0;i<2;++i)
    {
        const float x=xy[i*2], y=xy[i*2+1];
        s[106+i]=nearPoint(x,y,-32.f,0.f,7.3f) ? Pond : nearPoint(x,y,32.f,0.f,7.3f) ? Slip : 0;
        s[117+i]=0;
        for (int p=81;p<=86;++p)
        {
            if (nearPoint(x,y,padX(p),padY(p),.95f))
            {
                s[117+i]=p;
                s[116]|=1<<(p-81);
            }
        }
    }
    if (s[0]&Slip) return;
    if (s[121] || s[122])
    {
        if (--s[123]<=0) { advance(s); s[123]=2; }
        return;
    }
    int arrow=s[117], gear=s[118];
    if (arrow>84) { arrow=s[118]; gear=s[117]; }
    if (arrow<81 || arrow>84 || gear<85 || gear>86)
    {
        s[119]=s[120]=0;
        return;
    }
    const int pair=arrow+4*(gear-85);
    if (pair!=s[119]) { s[119]=pair; s[120]=7; }
    if (s[120] && --s[120]==0)
    {
        s[121]=heading[arrow-81];
        s[122]=gear==85 ? s[121] : -s[121];
        s[123]=1;
        ++s[124];
    }
}

enum Response { None, Done, Guide, Clipped, Busy, Released, ResetSlip, Weigh, AtBank };

inline int act(int* s,int slot,int id,int dir,const float* xy)
{
    if ((slot!=0 && slot!=1) || (dir!=1 && dir!=-1)) return None;
    const int hand=slot+1;
    if (id==71 || id==72)
    {
        if (s[0]&Pond) return Done;
        const int i=id==71 ? 97 : 96;
        if (s[i] && s[i]!=hand) return Busy;
        if (dir<0)
        {
            if (!s[i]) return None;
            release(s,0); s[i]=0;
            return Released;
        }
        if (s[id==71 ? 96 : 97]==hand) return Busy;
        if (id==71 && (!xy || xy[slot*2+1]>-3.75f)) return AtBank;
        s[i]=hand;
        if (id==71) { s[98]=s[100]=s[102]=s[108]=s[109]=0; return Clipped; }
        return Guide;
    }
    if (id>=81 && id<=86)
    {
        if (s[0]&Slip) return Done;
        if (dir<0) { rewindSlip(s); return ResetSlip; }
        return Weigh;
    }
    return None;
}

inline const char* feedback(int result)
{
    switch (result)
    {
        case Done: return "Already secured.";
        case Guide: return "Stay by the drum. Call the thick directions.";
        case Clipped: return "Line clipped. Start on the gold south tile.";
        case Busy: return "Each warden takes one end of the line.";
        case Released: return "Line released. Clip back in at the south reel.";
        case ResetSlip: return "The litters are back at their starting berths.";
        case Weigh: return "Stand on the plates. Hold still together for a beat.";
        case AtBank: return "Return to the south bank before clipping in.";
        default: return "";
    }
}

inline void address(Detail::Card& out,int cell)
{
    char name[3]={char('A'+cell%5),char('1'+cell/5),0};
    out.add(name);
}

inline void survey(Detail::Card& out,const int* s,bool guide)
{
    address(out,s[98]-1);
    out.add(guide ? "    Drum (cm)" : "    Uncracked");
    const int cell=s[98]-1;
    for (int i=0;i<4;++i)
    {
        const int to=adjacent(cell,heading[i]);
        if (to<0 || (!guide && !(s[101]&(1<<to)))) continue;
        out.add("  ").add(compass[i]);
        if (guide) out.number(thickness(s,to));
    }
    out.add(guide ? "\nCall 12+ cm. Avoid black cracks. Aim for C5."
                  : "\nAsk for 12+ cm. One step at a time to C5.");
}

inline void pondCard(Detail::Card& out,const int* s,int hand,int id)
{
    const bool passive=id==-3;
    if (s[0]&Pond) { out.add("Safety rope anchored across the meltwater."); return; }
    if (s[102] && s[103]==hand)
    {
        switch (s[104])
        {
            case 1: out.add("Ice gave way."); break;
            case 2: out.add("Missed a hook. No diagonals."); break;
            case 3: out.add("Off the ice."); break;
            default: out.add("Your guide left the drum."); break;
        }
        out.add("\nReturn to the south reel. E to clip back in.");
        return;
    }
    if (s[96]==hand || s[97]==hand)
    {
        if (s[96] && s[97] && s[98]) survey(out,s,s[96]==hand);
        else if (!s[96]) out.add("Clipped. Wait for your guide at the west drum.");
        else if (!s[97]) out.add("Stay here. Guide needed.\nPartner clips in at the south reel.");
        else out.add("Walk onto the gold tile C1 on the south bank.\nThe blue arch marks north.");
        if (!passive) out.add("\nQ   Release the line");
        return;
    }
    if (passive) { out.add("Millpond   /   Reel south, sounding drum west"); return; }
    out.add("Rig a lifeline over the thawing millpond.\n")
       .add(id==71 ? "Walk gold C1 to blue C5, one tile at a time.\nAvoid black cracks. Ask for 12+ cm of ice.\nYour guide takes the west sounding drum.\nE   Clip in from the south bank"
                   : "Read ice thickness. The drum misses cracks.\nCall 12+ cm. Backtrack at dead ends.\nYour partner clips in at the south reel.\nE   Take the drum and stay nearby");
}

inline void slipCard(Detail::Card& out,const int* s,int slot,int id)
{
    if (s[0]&Slip) { out.add("Both rescue litters are ready for casualties."); return; }
    const int pad=s[117+slot], other=s[118-slot];
    out.add("Gold ");
    address(out,s[112]);
    out.add(" to A5    Blue ");
    address(out,s[113]);
    out.add(" to E5");
    if (s[121]||s[122]) out.add("\nHauling...");
    else if (s[120]) out.add("\nHold both plates...");
    else if (pad && other && ((pad<=84)!=(other<=84)))
        out.add("\nPull complete. Change one of the plates.");
    else if (pad)
        out.add("\nOn ").add(pad<=84 ? compass[pad-81] : pad==85 ? "SAME" : "OPPOSITE")
           .add(pad<=84 ? "    Partner picks north clutch" : "    Partner picks south arrow");
    else if (other)
        out.add("\nPartner on ").add(other<=84 ? compass[other-81] : other==85 ? "SAME" : "OPPOSITE")
           .add(other<=84 ? "    Take a north clutch" : "    Take a south arrow");
    else out.add("\nStand on one arrow and one clutch.");
    if (id==-3) return;
    out.add("\nGold follows arrow. Blue goes same or opposite.\nSlide until blocked. Change pads to pull again.\n")
       .add(id<=84 ? "Arrow " : "Clutch ")
       .add(id<=84 ? compass[id-81] : id==85 ? "SAME" : "OPPOSITE")
       .add("   E   Help   Q   Reset");
}

inline const char* describe(const int* s,int slot,int id)
{
    static char buffer[271];
    buffer[0]=0;
    Detail::Card out{buffer,0};
    if (slot<0 || slot>1) return "";
    if (id==71 || id==72 || (id==-3 && s[106+slot]==Pond))
        pondCard(out,s,slot+1,id);
    else if ((id>=81 && id<=86) || (id==-3 && s[106+slot]==Slip))
        slipCard(out,s,slot,id);
    return buffer;
}
} }
