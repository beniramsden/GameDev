#include "../Source/Frostwake/FrostCampaign.h"

namespace C = Frost::Campaign;
static int run[Frost::Size];
static float loc[4];
extern "C"
{
int* words() { return run; }
int wordCount() { return Frost::Size; }
int chapter() { return C::chapter(run); }
const char* chapterName(int ch) { return C::chapterName(ch); }
const char* story(int ch) { return C::story(ch); }
const char* closed(int gate) { return C::closed(gate); }
int targetGate(int id) { return C::targetGate(id); }
int required(int bit) { return C::required(bit); }
int validProgress(int mask,int cars) { return C::validProgress(mask,cars); }
void refreshGates() { C::refresh(run); }
void begin(int seed) { C::start(run,seed); }
void positions(float x, float y, float a, float b) { loc[0]=x;loc[1]=y;loc[2]=a;loc[3]=b; }
void step() { C::advance(run,loc); }
void left(int who) { C::disconnect(run,who); }
const char* input(int who,int hot,int dir) { return C::operate(run,who,hot,dir,loc); }
const char* readCard(int who,int hot) { return C::card(run,who,hot); }
const char* district(int n,int field)
{
    const auto& d = C::Sites[n];
    return field==0?d.name:field==1?d.mission:d.evidence;
}
int point(int n,int field)
{
    const auto& d = C::Sites[n];
    return field==0?d.bit:field==1?d.east:d.north;
}
void* memset(void* dst,int val,unsigned long n)
{
    auto* d=static_cast<unsigned char*>(dst);
    for (unsigned long i=0;i<n;++i) d[i]=static_cast<unsigned char>(val);
    return dst;
}
void* memcpy(void* dst,const void* src,unsigned long n)
{
    auto* d=static_cast<unsigned char*>(dst);
    const auto* s=static_cast<const unsigned char*>(src);
    for (unsigned long i=0;i<n;++i) d[i]=s[i];
    return dst;
}
}
