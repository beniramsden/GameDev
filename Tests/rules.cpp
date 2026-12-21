// From the repository root:
// c++ -std=c++17 -O2 -Wall -Wextra -Werror Tests/rules.cpp -o rules
// ./rules              # suite
// ./rules --trace 42   # successful inputs as CSV: slot,id,dir
#include "../Source/Frostwake/FrostRules.h"
#include <algorithm>
#include <array>
#include <climits>
#include <cstdlib>
#include <iostream>
#include <set>
#include <sstream>
#include <string>

namespace
{
int currentSeed;
#define REQUIRE(expr) do { if (!(expr)) { std::cerr << "Seed " << currentSeed << " failed at line " \
    << __LINE__ << ": " #expr "\n"; std::abort(); } } while (false)
using State = std::array<int, Frost::Size>;
using Coil = std::array<int, 9>;
using Melody = std::array<int, 6>;

void checkCard(const std::string& card)
{
    REQUIRE(card.size() < 270);
    REQUIRE(std::count(card.begin(), card.end(), '\n') <= 4);
    int column = 0;
    for (unsigned char c : card)
    {
        REQUIRE(c == '\n' || (c >= 32 && c < 127));
        column = c == '\n' ? 0 : column + 1;
        if (column > 55) std::cerr << card << "\n";
        REQUIRE(column <= 55);
    }
}

struct Run
{
    State s;
    bool trace;
    explicit Run(int seed, bool print = false) : trace(print)
    {
        currentSeed = seed;
        s.fill(-1);
        Frost::reset(s.data(), seed);
        State copy{};
        Frost::reset(copy.data(), seed);
        REQUIRE(copy == s);
        REQUIRE(!s[0]);
    }
    std::string read(int slot, int id) const
    {
        std::string value(Frost::describe(s.data(),slot,id));
        checkCard(value);
        return value;
    }
    void allCards() const
    {
        for (int slot = 0; slot < 2; ++slot)
            for (int id = -2; id <= 62; ++id)
            {
                auto card = read(slot,id);
                if (id < 0 || (id >= 1 && id <= 7)) REQUIRE(!card.empty());
            }
    }
    int action(int slot,int id,int dir = 1)
    {
        const int was = s[0];
        const int code = Frost::act(s.data(),slot,id,dir);
        REQUIRE((s[0] & was) == was);
        std::string message(Frost::feedback(code));
        checkCard(message);
        REQUIRE(message.empty() == (code == 0));
        if (trace) std::cout << slot << ',' << id << ',' << dir << '\n';
        return code;
    }
    void blocked(int slot,int id,int dir = 1)
    {
        if (trace) return;
        auto saved = s;
        action(slot,id,dir);
        REQUIRE(saved == s);
    }
    void wait(int ticks) { while (ticks-- > 0) Frost::tick(s.data()); }
    void disconnect() { Frost::leave(s.data(),1); }
};

// Independent geometric search. Check every orientation of each fitting,
// prune dangling joints as soon as both neighbours are placed, then follow
// the pipe from inlet to outlet. Never use the game's steam computation.
void routes(const State& s, Coil& board, int tile, std::set<Coil>& paths)
{
    if (tile == 9)
    {
        int visited = 0, pos = 0, from = 8;
        while (pos != 9)
        {
            if (visited & (1 << pos)) return;
            visited |= 1 << pos;
            const int to = board[pos] ^ from;
            switch (to)
            {
                case 1: pos -= 3; from = 4; break;
                case 2: pos += 1; from = 8; break;
                case 4: pos += 3; from = 1; break;
                case 8: pos -= 1; from = 2; break;
                default: REQUIRE(false);
            }
        }
        if (visited == 511) paths.insert(board);
        return;
    }
    const int mask = s[10+tile];
    const bool straight = mask == 5 || mask == 10;
    for (int piece : {3,5,6,9,10,12})
    {
        if (straight != (piece == 5 || piece == 10)) continue;
        if (bool(piece & 8) != (tile%3 ? bool(board[tile-1] & 2) : tile == 0)) continue;
        if (bool(piece & 1) != (tile >= 3 && (board[tile-3] & 4))) continue;
        if (tile%3 == 2 && bool(piece & 2) != (tile == 8)) continue;
        if (tile >= 6 && (piece & 4)) continue;
        board[tile] = piece;
        routes(s,board,tile+1,paths);
    }
}

std::set<Coil> seenCoils;
void foundry(Run& g)
{
    Coil scratch{};
    std::set<Coil> valid;
    routes(g.s,scratch,0,valid);
    REQUIRE(valid.size() == 1);
    const auto& goal = *valid.begin();
    seenCoils.insert(goal);
    for (int player = 0; player < 2; ++player)
    {
        std::set<int> visited;
        for (int j = 0; j < 6; ++j)
        {
            int cursor = g.s[19+player];
            REQUIRE(cursor%3 != (player ? 0 : 2));
            REQUIRE(visited.insert(cursor).second);
            REQUIRE(!g.read(player,10+player).empty());
            for (int k = 0; g.s[cursor+10] != goal[cursor]; ++k)
            {
                REQUIRE(k < 3);
                g.action(player,10+player);
            }
            if (g.s[0] & Frost::Foundry) break;
            g.action(player,10+player,-1);
        }
    }
    REQUIRE(g.s[0] & Frost::Foundry);
    REQUIRE(g.s[9] == 511);
    g.blocked(0,10);
    g.blocked(1,11,-1);
}

std::set<Melody> seenSongs;
void belfry(Run& g)
{
    // Deduce the only playable sequence from the two written clues.
    const auto low = g.read(0,21), high = g.read(1,24);
    const auto pair = low.find("Calls ");
    const auto intervals = high.find("pair: ");
    REQUIRE(pair != std::string::npos && intervals != std::string::npos);
    const int a = low[pair+6]-'1', b = low[pair+10]-'1', other = 3-a-b;
    REQUIRE(a >= 0 && a < b && b < 3 && other >= 0 && other < 3);
    int rise[3] = {};
    std::istringstream numbers(high.substr(intervals+6));
    REQUIRE(numbers >> rise[0] >> rise[1] >> rise[2]);
    std::set<Melody> possible;
    for (int attempt = 0; attempt < 64; ++attempt)
    {
        Melody tones{};
        for (int i = 0; i < 6; ++i) tones[i] = 21 + 2*(i%2) + ((attempt >> i)&1);
        if (tones[2*a] != tones[2*b] || tones[2*a] == tones[2*other]) continue;
        bool fits = true;
        for (int n = 0; n < 3; ++n) if (tones[2*n+1]-tones[2*n] != rise[n]) fits = false;
        if (fits) possible.insert(tones);
    }
    REQUIRE(possible.size() == 1);
    const auto& melody = *possible.begin();
    seenSongs.insert(melody);
    if (!g.trace)
    {
        g.blocked(1,24);
        g.action(0,21);
        g.blocked(0,23);
        g.blocked(1,22);
        g.action(1,24,-1);
        REQUIRE(g.s[25] == 0);
        g.action(0,22);
        g.disconnect();
        REQUIRE(g.s[25] == 0);
        for (int i = 0; i < 6; ++i) g.action(i%2, i ? melody[i] : 43-melody[0]);
        REQUIRE(g.s[25] == 0 && !(g.s[0] & Frost::Belfry));
    }
    for (int i = 0; i < 6; ++i)
    {
        g.action(i%2,melody[i]);
        REQUIRE(g.s[25] == i+1 && g.s[70+i] == melody[i]);
        REQUIRE(g.s[3] == melody[i]);
        REQUIRE(!g.read(i%2,melody[i]).empty());
    }
    REQUIRE(g.s[0] & Frost::Belfry);
    g.blocked(0,21,-1);
}

std::set<std::array<int,3>> seenManifests;
void ballast(Run& g)
{
    int goals[2];
    for (int player = 0; player < 2; ++player)
    {
        auto text = g.read(player,32);
        auto marker = text.find("Target: ");
        REQUIRE(marker != std::string::npos);
        goals[player] = std::stoi(text.substr(marker+8));
    }
    std::set<std::array<int,3>> solutions;
    for (int a = -3; a <= 3; ++a)
        for (int b = -3; b <= 3; ++b)
            for (int c = -3; c <= 3; ++c)
                if (a+b+c == goals[0] && 2*a+3*b+5*c == goals[1]) solutions.insert({a,b,c});
    REQUIRE(solutions.size() == 1);
    const auto& trucks = *solutions.begin();
    seenManifests.insert(trucks);
    if (!g.trace)
    {
        for (int i = 0; i < 3; ++i) g.action(0,31);
        g.blocked(0,31);
        for (int i = 0; i < 6; ++i) g.action(0,31,-1);
        g.blocked(0,31,-1);
    }
    for (int i = 0; i < 3; ++i)
        for (int steps = 0; g.s[31+i] != trucks[i]; ++steps)
        {
            REQUIRE(steps < 6);
            g.action(i%2,31+i,g.s[31+i] < trucks[i] ? 1 : -1);
            REQUIRE(!g.read(1,31+i).empty());
        }
    REQUIRE(g.s[0] & Frost::Yard);
    g.blocked(0,32,-1);
}

std::set<std::pair<int,int>> seenBearings;
void survey(Run& g)
{
    std::string words[2][8];
    for (int side = 0; side < 2; ++side)
    {
        for (int i = 0; i < 8; ++i)
        {
            const auto text = g.read(side,41+side);
            std::string heading, bearing, first, middle, last, separator;
            std::istringstream row(text);
            REQUIRE(row >> heading >> bearing >> first >> separator >> middle >> separator >> last);
            if (side) std::swap(first,last);
            words[side][i] = first + middle + last;
            g.action(side,41+side,1);
        }
    }
    std::set<std::pair<int,int>> valid;
    for (int i = 0; i < 8; ++i)
        for (int j = 0; j < 8; ++j)
            if (words[0][i] == words[1][j]) valid.insert({i,j});
    REQUIRE(valid.size() == 1);
    if (!g.trace)
    {
        g.action(0,41,-1);
        g.blocked(0,42,-1);
        g.action(1,42,-1);
        REQUIRE(!g.s[7] && !(g.s[0] & Frost::Survey));
        g.action(0,41,-1);
        g.action(0,41,-1);
        REQUIRE(!g.s[7]);
        g.action(0,41,-1);
        g.wait(80);
        REQUIRE(!g.s[7] && !g.s[48]);
        g.action(0,41,-1);
        g.disconnect();
        REQUIRE(!g.s[7]);
    }
    for (int k = 0; k < valid.begin()->first; ++k) g.action(0,41);
    for (int k = 0; k < valid.begin()->second; ++k) g.action(1,42);
    seenBearings.insert({g.s[41],g.s[42]});
    g.action(0,41,-1);
    g.wait(79);
    REQUIRE(g.s[48] == 1);
    REQUIRE(g.read(1,42).find("1 s") != std::string::npos);
    g.action(1,42,-1);
    REQUIRE((g.s[0] & Frost::Survey) && g.s[7] == 3);
    g.blocked(1,42);
}

std::set<Melody> seenOrders;
void relays(Run& g)
{
    const std::string symbols[6] = {"Fir", "Mill", "Fox", "Sun", "Star", "Crow"};
    std::set<int> done;
    Melody order{};
    for (int step = 0; step < 6; ++step)
    {
        const auto dispatch = g.read(0,50);
        int post = -1;
        for (int j = 0; j < 6; ++j)
            if (dispatch.find("Call " + symbols[j]) != std::string::npos) post = 51+j;
        REQUIRE(post >= 51 && post <= 56);
        REQUIRE(done.insert(post).second);
        order[step] = post;
        const auto plate = g.read(1,post);
        const auto inletPos = plate.find("Inlet ");
        REQUIRE(inletPos != std::string::npos);
        const int inlet = plate[inletPos+6]-'0';
        REQUIRE(inlet >= 1 && inlet <= 3);
        for (int changes = 0; changes < 3; ++changes)
        {
            const auto console = g.read(0,50);
            const auto dial = console.find("Feed ");
            REQUIRE(dial != std::string::npos);
            if (console[dial+5]-'0' == inlet) break;
            if (!g.trace) g.blocked(0,50);
            g.action(0,50,-1);
        }
        if (!g.trace)
        {
            g.blocked(1,post);
            g.action(0,50);
            g.wait(120);
            REQUIRE(!g.s[57]);
            g.action(0,50);
            g.disconnect();
            REQUIRE(!g.s[57] && g.s[50] == step);
        }
        g.action(0,50);
        auto orders = g.read(0,50);
        REQUIRE(g.read(1,50) != orders);
        auto start = orders.find("aloud:");
        REQUIRE(start != std::string::npos);
        std::istringstream calls(orders.substr(start+6));
        std::string word;
        int strokes[3]{};
        const int n = 1 + step/2;
        for (int i = 0; i < n; ++i)
        {
            REQUIRE(calls >> word);
            REQUIRE(word == "ADD" || word == "CUT");
            strokes[i] = word == "ADD" ? 1 : -1;
        }
        if (!g.trace)
        {
            g.blocked(0,post);
            g.blocked(1,post == 56 ? 51 : post+1);
            g.blocked(0,50,-1);
            for (int i = 0; i < n-1; ++i) g.action(1,post,strokes[i]);
            g.action(1,post,-strokes[n-1]);
            REQUIRE(!g.s[57] && !g.s[60] && g.s[50] == step);
            g.action(0,50);
        }
        g.wait(119);
        REQUIRE(g.s[57] == 1);
        for (int i = 0; i < n; ++i)
        {
            REQUIRE(g.read(1,post).find("1 s") != std::string::npos);
            g.action(1,post,strokes[i]);
        }
        REQUIRE(g.s[50] == step+1);
        REQUIRE(g.s[2] & (1 << (post-51)));
        REQUIRE(!g.s[57]);
    }
    seenOrders.insert(order);
    REQUIRE(g.s[2] == 63 && (g.s[0] & Frost::Relay));
    g.blocked(0,50);
}

std::set<Melody> seenBrakes;
void rescue(Run& g)
{
    REQUIRE(g.s[0] == Frost::CoreSystems);
    if (!g.trace) g.blocked(0,61);
    // The other six systems have their own standalone suites.
    g.s[0] |= Frost::Ready ^ Frost::CoreSystems;
    Melody moves{};
    for (int car = 0; car < 3; ++car)
    {
        // Read both records from the winches, as the two wardens do.
        constexpr const char* matches[3][2] = {
            {"Five grooves", "Brass in five teeth"},
            {"90 tolls", "35 toll crowns"},
            {"Cut car III", "Duke's ring"}
        };
        if (!g.trace)
        {
            g.action(0,61);
            g.blocked(0,62);
            g.disconnect();
            REQUIRE(g.s[90]==0);
            g.action(0,61);
            g.action(1,62);
            REQUIRE(!g.s[90] && g.s[92]);
        }
        for (int side=0;side<2;++side)
        {
            for (int tries=0; ;++tries)
            {
                REQUIRE(tries<6);
                auto text = g.read(side,61+side);
                REQUIRE(text.find("Ohnepixel")!=std::string::npos);
                if (text.find(matches[car][side])!=std::string::npos) break;
                g.action(side,61+side,-1);
            }
            g.action(side,61+side);
        }
        REQUIRE(g.s[90]==3);
        const int west = g.read(1,62).find("SLACK") != std::string::npos ? 1 : -1;
        const int east = g.read(0,61).find("SLACK") != std::string::npos ? 1 : -1;
        moves[car*2] = west;
        moves[car*2+1] = east;
        if (!g.trace)
        {
            g.action(0,61,west);
            g.blocked(0,62,east);
            g.wait(60);
            REQUIRE(!g.s[5] && !g.s[68]);
            g.action(0,61,west);
            g.action(1,62,-east);
            REQUIRE(!g.s[5] && g.s[6] == car);
            g.action(0,61,west);
            g.disconnect();
            REQUIRE(!g.s[5] && g.s[6] == car);
        }
        g.action(1,62,east);
        g.wait(59);
        REQUIRE(g.s[68] == 1);
        g.action(0,61,west);
        REQUIRE(g.s[6] == car+1);
    }
    seenBrakes.insert(moves);
    REQUIRE(g.s[0] == 4095 && g.s[5] == 3 && g.s[1] == 0);
    g.wait(280);
    REQUIRE(g.s[1] == 150);
    State won = g.s;
    g.disconnect();
    REQUIRE(g.s == won);
    g.blocked(1,62);
}

void complete(int seed, bool print = false)
{
    Run g(seed,print);
    using Puzzle = void(*)(Run&);
    Puzzle tasks[5] = {foundry,belfry,ballast,survey,relays};
    // Repeat across arbitrary restoration orders. The north gate must stay
    // closed until every one of the independent systems is live.
    unsigned order = unsigned(seed);
    for (int left = 5; left > 0; --left)
    {
        if (!print)
        {
            g.allCards();
            g.blocked(0,61);
            g.blocked(1,62,-1);
        }
        int selected = int(order % unsigned(left));
        order /= unsigned(left);
        tasks[selected](g);
        std::swap(tasks[selected],tasks[left-1]);
    }
    rescue(g);
    g.allCards();
}

void badInputs()
{
    Run g(0);
    for (int id : {INT_MIN,-3,-1,0,8,9,12,20,25,30,34,40,43,49,57,60,63,INT_MAX})
        g.blocked(0,id);
    for (int id : {10,21,31,41,50,51,61})
    {
        g.blocked(-1,id);
        g.blocked(2,id);
        g.blocked(1,id,0);
        g.blocked(1,id,INT_MIN);
    }
    for (int id = 1; id <= 7; ++id) g.blocked(1,id);
    REQUIRE(!*Frost::feedback(INT_MIN));
}
} // namespace

int main(int argc,char** argv)
{
    if (argc == 3 && std::string(argv[1]) == "--trace")
    {
        complete(std::stoi(argv[2]),true);
        return 0;
    }
    badInputs();
    complete(INT_MIN);
    complete(INT_MAX);
    for (int seed = 0; seed < 4096; ++seed) complete(seed);
    REQUIRE(seenCoils.size() == 2);
    REQUIRE(seenSongs.size() == 18);
    REQUIRE(seenManifests.size() == 16);
    REQUIRE(seenBearings.size() == 64);
    REQUIRE(seenOrders.size() > 600);
    REQUIRE(seenBrakes.size() == 36);
    std::cout << "PASS 4098 base rescues across 120 orders (other six systems simulated). Variants covered:\n"
              << seenCoils.size() << " pipe layouts, " << seenSongs.size() << " melodies, "
              << seenManifests.size() << " manifests, " << seenBearings.size() << " bearing pairs, "
              << seenOrders.size() << " relay routes, " << seenBrakes.size() << " brake patterns.\n";
}
