// cx16 = cx15 (Codex) + pas d'attaque sans capture (règle de c14a)
// ODC Champions 2026 — c15 : expansion c14 + candidat racine de consolidation.
#pragma GCC optimize("O3")
#include <bits/stdc++.h>
using namespace std;
using Clock = chrono::steady_clock;

static const int MAXN = 96;
static const double W_THREAT = 0.15, W_TOL = 0.05, SPREAD_MIN_GAIN = 0.5;
static const int ROOT_SPREADS = 16;
int SPREAD_CANDIDATES = 4;  // 16 pour nos candidats racine, 4 ailleurs (temps)
static const double W_UNITS = 0.25;
static const double W_EXPANSION = 0.65;
bool EXPANSION_MODE = false;
static const double W_MIN = 0.7;  // poids du pire cas dans le choix (prudence)  // réserve d'unités dans l'évaluation de fin de rollout

int N, E;
vector<int> ADJ[MAXN];

struct Ctx {
    int turn;
    int my[MAXN], op[MAXN], myTol[MAXN], opTol[MAXN];
    bool can[MAXN];
};

static inline int sgn(int v) { return (v > 0) - (v < 0); }

bool opReach(const Ctx& s, int q, const int* my) {
    if (s.opTol[q] <= 0) return false;
    if (s.op[q] > 0) return true;
    for (int r : ADJ[q]) if (s.op[r] > my[r]) return true;
    return false;
}

double nodeValue(const Ctx& s, int q, const int* my) {
    int m = my[q], o = s.op[q];
    int mineNb = 0, oppNb = 0;
    for (int r : ADJ[q]) {
        int d = my[r] - s.op[r];
        if (d > 0) mineNb++; else if (d < 0) oppNb++;
    }
    if (m > 0 && oppNb > mineNb) m--;
    if (o > 0 && mineNb > oppNb) o--;
    int own = sgn(m - o);
    double v = own;
    if (own > 0) {
        int margin = m - o;
        if (margin <= 5 && opReach(s, q, my)) v -= W_THREAT * (6 - margin) / 6.0;
    }
    return v;
}

template <class C>
double regionValue(const Ctx& s, const C& region, const int* my) {
    double v = 0;
    for (int q : region) v += nodeValue(s, q, my);
    return v;
}

// Valeur d'expansion : neutres accessibles depuis une frontière à nous seule.
double expansionFrontierValue(const Ctx& s, const int* my) {
    double v = 0.0;
    for (int p = 0; p < N; ++p) {
        if (my[p] != s.op[p]) continue;
        bool mine = false, opp = false;
        for (int q : ADJ[p]) {
            if (my[q] > s.op[q]) mine = true;
            else if (my[q] < s.op[q]) opp = true;
        }
        if (mine != opp) {
            double value = 0.20 + 0.04 * ADJ[p].size();
            v += mine ? value : -value;
        }
    }
    return v;
}

// Glouton par unité. Modifie my et used. Renvoie le gain ; plan rempli.
double allocate(const Ctx& s, int* my, int left, vector<char>& used, const vector<int>& cands, vector<int>& plan) {
    double total = 0;
    vector<int> region;
    while (left > 0 && !cands.empty()) {
        int best = -1, bestK = 0;
        double bestRatio = 0.0;
        for (int p : cands) {
            region.clear();
            region.push_back(p);
            for (int r : ADJ[p]) region.push_back(r);
            double before = regionValue(s, region, my);
            double tc = used[p] ? 0.0 : W_TOL;
            bool held = s.op[p] > my[p];  // planète tenue par l'adversaire
            for (int k = 1; k <= left; k++) {
                if (held && my[p] + k <= s.op[p]) continue;  // attaque qui ne capture pas : interdite
                my[p] += k;
                double gain = regionValue(s, region, my) - before - tc;
                my[p] -= k;
                double ratio = gain / k;
                if (ratio > bestRatio + 1e-9) { best = p; bestRatio = ratio; bestK = k; }
            }
        }
        if (best < 0) break;
        my[best] += bestK;
        used[best] = 1;
        for (int i = 0; i < bestK; i++) plan.push_back(best);
        total += bestRatio * bestK;
        left -= bestK;
    }
    if (left > 0) {
        vector<int> pool;
        for (int p = 0; p < N; p++) if (used[p]) pool.push_back(p);
        if (pool.empty()) pool = cands;
        if (!pool.empty()) {
            int p = pool[0];
            for (int q : pool) if (my[q] - s.op[q] < my[p] - s.op[p]) p = q;
            my[p] += left;
            for (int i = 0; i < left; i++) plan.push_back(p);
        } else {
            for (int i = 0; i < left; i++) plan.push_back(0);
        }
    }
    return total;
}

vector<int> spreadRegion(int p) {
    vector<char> in(N, 0);
    vector<int> r;
    auto add = [&](int x) { if (!in[x]) { in[x] = 1; r.push_back(x); } };
    add(p);
    for (int q : ADJ[p]) { add(q); for (int z : ADJ[q]) add(z); }
    return r;
}

void applySpread(int* my, int p, int sign_) {
    my[p] -= 5 * sign_;
    for (int r : ADJ[p]) my[r] += sign_;
}

pair<int, double> bestSpread(const Ctx& s, int* my) {
    int best = -1;
    double bestGain = SPREAD_MIN_GAIN;
    for (int p = 0; p < N; p++) {
        if (my[p] < 5 || ADJ[p].empty()) continue;
        vector<int> region = spreadRegion(p);
        double before = regionValue(s, region, my);
        applySpread(my, p, 1);
        double gain = regionValue(s, region, my) - before;
        applySpread(my, p, -1);
        if (gain > bestGain) { best = p; bestGain = gain; }
    }
    return {best, bestGain};
}

struct Out { vector<int> t; int sp; };

Out decideCore(const Ctx& s) {
    vector<int> cands;
    for (int p = 0; p < N; p++) if (s.can[p]) cands.push_back(p);
    int my[MAXN];
    memcpy(my, s.my, sizeof(int) * N);
    vector<char> used(N, 0);
    vector<int> plan;
    double gain = allocate(s, my, 5, used, cands, plan);
    double baseFrontier = expansionFrontierValue(s, s.my);
    auto [sp, spGain] = bestSpread(s, my);
    double bestTotal = gain + (sp >= 0 ? spGain : 0.0);
    if (EXPANSION_MODE)
        bestTotal += W_EXPANSION * (expansionFrontierValue(s, my) - baseFrontier);
    Out best{plan, sp};

    auto frontier = [&](int c) {
        int f = 0;
        for (int r : ADJ[c]) if (s.my[r] <= s.op[r]) f++;
        return f;
    };
    vector<int> sc;
    for (int c = 0; c < N; c++)
        if (!ADJ[c].empty() && (s.my[c] >= 5 || s.can[c])) sc.push_back(c);
    if (EXPANSION_MODE) {
        double relayScore[MAXN] = {};
        for (int c : sc) {
            bool seen[MAXN] = {};
            int open = 0, hostile = 0;
            for (int q : ADJ[c]) {
                int d = s.my[q] - s.op[q];
                if (d == 0) {
                    ++open;
                    for (int z : ADJ[q]) if (z != c && s.my[z] == s.op[z]) seen[z] = true;
                } else if (d < 0) {
                    ++hostile;
                }
            }
            double second = 0.0;
            for (int q = 0; q < N; ++q)
                if (seen[q]) second += 0.20 + 0.04 * ADJ[q].size();
            relayScore[c] = 0.25 * ADJ[c].size() + 0.55 * open + 0.10 * second - 0.25 * hostile;
        }
        stable_sort(sc.begin(), sc.end(), [&](int a, int b) { return relayScore[a] > relayScore[b]; });
    } else {
        stable_sort(sc.begin(), sc.end(), [&](int a, int b) { return frontier(a) > frontier(b); });
    }
    for (int i = 0; i < (int)sc.size() && i < SPREAD_CANDIDATES; i++) {
        int c = sc[i];
        if (frontier(c) < 2) break;
        int need = max(0, 5 - s.my[c]);
        memcpy(my, s.my, sizeof(int) * N);
        vector<int> region = spreadRegion(c);
        double before = regionValue(s, region, my);
        vector<char> used2(N, 0);
        vector<int> forced;
        if (need) { my[c] += need; used2[c] = 1; forced.assign(need, c); }
        applySpread(my, c, 1);
        double g = regionValue(s, region, my) - before - (need ? W_TOL : 0.0);
        vector<int> plan2;
        double g2 = allocate(s, my, 5 - need, used2, cands, plan2);
        double total = g + g2;
        if (EXPANSION_MODE)
            total += W_EXPANSION * (expansionFrontierValue(s, my) - baseFrontier);
        if (total > bestTotal + 1e-9) {
            bestTotal = total;
            forced.insert(forced.end(), plan2.begin(), plan2.end());
            best = {forced, c};
        }
    }
    while ((int)best.t.size() < 5) best.t.push_back(best.t.empty() ? 0 : best.t[0]);
    best.t.resize(5);
    return best;
}

Ctx swapped(const Ctx& s) {
    Ctx t;
    t.turn = s.turn;
    memcpy(t.my, s.op, sizeof(int) * N);
    memcpy(t.op, s.my, sizeof(int) * N);
    memcpy(t.myTol, s.opTol, sizeof(int) * N);
    memcpy(t.opTol, s.myTol, sizeof(int) * N);
    for (int p = 0; p < N; p++) {
        bool ok = t.myTol[p] > 0 && t.my[p] > 0;
        if (!ok && t.myTol[p] > 0)
            for (int q : ADJ[p]) if (s.op[q] > s.my[q]) { ok = true; break; }
        t.can[p] = ok;
    }
    return t;
}

void applyOut(const Ctx& s, int* units, const bool* can, const Out& o) {
    for (int p : o.t) if (p >= 0 && p < N && can[p]) units[p]++;
    if (o.sp >= 0 && units[o.sp] >= 5) {
        units[o.sp] -= 5;
        for (int q : ADJ[o.sp]) units[q]++;
    }
}

Out decideV5(Ctx s) {
    Ctx t = swapped(s);
    Out lo = decideCore(t);
    int pred[MAXN];
    memcpy(pred, s.op, sizeof(int) * N);
    applyOut(s, pred, t.can, lo);
    memcpy(s.op, pred, sizeof(int) * N);
    return decideCore(s);
}

// ------------------------------------------------------------ simulation exacte

struct St { int u[2][MAXN]; int tol[2][MAXN]; int turn; };

static inline int ownerSt(const St& s, int p) {
    int a = s.u[0][p], b = s.u[1][p];
    return a > b ? 0 : (b > a ? 1 : -1);
}

void stepSt(St& s, const Out* mv) {
    int own[MAXN];
    for (int p = 0; p < N; p++) own[p] = ownerSt(s, p);
    bool can[2][MAXN];
    for (int k = 0; k < 2; k++)
        for (int p = 0; p < N; p++) {
            bool ok = s.tol[k][p] > 0 && s.u[k][p] > 0;
            if (!ok && s.tol[k][p] > 0) for (int q : ADJ[p]) if (own[q] == k) { ok = true; break; }
            can[k][p] = ok;
        }
    for (int k = 0; k < 2; k++) {
        bool used[MAXN] = {false};
        for (int p : mv[k].t) if (p >= 0 && p < N && can[k][p]) { s.u[k][p]++; used[p] = true; }
        for (int p = 0; p < N; p++) if (used[p]) s.tol[k][p]--;
    }
    for (int k = 0; k < 2; k++) {
        int sp = mv[k].sp;
        if (sp >= 0 && sp < N && s.u[k][sp] >= 5) {
            s.u[k][sp] -= 5;
            for (int q : ADJ[sp]) s.u[k][q]++;
        }
    }
    for (int p = 0; p < N; p++) own[p] = ownerSt(s, p);
    int loss[2][MAXN];
    for (int p = 0; p < N; p++) {
        int c0 = 0, c1 = 0;
        for (int q : ADJ[p]) { if (own[q] == 0) c0++; else if (own[q] == 1) c1++; }
        loss[0][p] = (s.u[0][p] > 0 && c1 > c0);
        loss[1][p] = (s.u[1][p] > 0 && c0 > c1);
    }
    for (int k = 0; k < 2; k++) for (int p = 0; p < N; p++) s.u[k][p] -= loss[k][p];
    s.turn++;
}

Ctx ctxOf(const St& s, int k) {
    Ctx c;
    c.turn = s.turn + 1;
    int o = 1 - k;
    for (int p = 0; p < N; p++) {
        c.my[p] = s.u[k][p]; c.op[p] = s.u[o][p];
        c.myTol[p] = s.tol[k][p]; c.opTol[p] = s.tol[o][p];
    }
    for (int p = 0; p < N; p++) {
        bool ok = c.myTol[p] > 0 && c.my[p] > 0;
        if (!ok && c.myTol[p] > 0) for (int q : ADJ[p]) if (c.my[q] > c.op[q]) { ok = true; break; }
        c.can[p] = ok;
    }
    return c;
}

double evalSt(const St& s, int me) {
    int c[2] = {0, 0}, un[2] = {0, 0};
    for (int p = 0; p < N; p++) {
        int w = ownerSt(s, p);
        if (w >= 0) c[w]++;
        un[0] += s.u[0][p]; un[1] += s.u[1][p];
    }
    int o = 1 - me;
    double v = (c[me] - c[o]) + W_UNITS * (un[me] - un[o]);
    if (un[me] == 0) v -= 1000;  // plus d'unités = défaite immédiate
    if (un[o] == 0) v += 1000;
    if (s.turn >= N) v += (c[me] > c[o] ? 100 : (c[me] < c[o] ? -100 : 0));
    return v;
}

// BR d'un joueur à un coup adverse donné (appliqué à ses unités prédites)
Out brTo(const Ctx& s, const Out& oppMove, const bool* oppCan) {
    Ctx c = s;
    int pred[MAXN];
    memcpy(pred, s.op, sizeof(int) * N);
    applyOut(s, pred, oppCan, oppMove);
    memcpy(c.op, pred, sizeof(int) * N);
    return decideCore(c);
}

Clock::time_point T0;
double BUDGET;
double HARD_MS = 40.0;  // aucun pas ne doit faire dépasser ce temps (limite 50 ms ; 1000 au tour 1)
static inline double elapsed() { return chrono::duration<double, milli>(Clock::now() - T0).count(); }

Out decideSearch(const Ctx& s) {
    St root;
    root.turn = s.turn - 1;
    for (int p = 0; p < N; p++) {
        root.u[0][p] = s.my[p]; root.u[1][p] = s.op[p];
        root.tol[0][p] = s.myTol[p]; root.tol[1][p] = s.opTol[p];
    }
    Ctx t = swapped(s);
    // candidats (moi) et réponses (adversaire)
    SPREAD_CANDIDATES = 4;
    Out opNaive = decideCore(t);
    Out myNaive4 = decideCore(s);
    Out opBR = brTo(t, myNaive4, s.can);          // adversaire niveau 2
    SPREAD_CANDIDATES = ROOT_SPREADS;
    Out myNaive = decideCore(s);
    Out myBR1 = brTo(s, opNaive, t.can);          // v5
    Out myBR2 = brTo(s, opBR, t.can);             // v6
    EXPANSION_MODE = true;
    Out myExpand = decideCore(s);
    EXPANSION_MODE = false;
    Ctx safe = s;
    for (int p = 0; p < N; ++p)
        if (safe.op[p] > safe.my[p]) safe.can[p] = false;
    Out mySafe = decideCore(safe);
    SPREAD_CANDIDATES = 4;
    Out opBR2 = brTo(t, myBR1, s.can);            // adversaire qui anticipe v5
    vector<Out> C = {myBR1, myBR2, myNaive};
    bool duplicateExpand = false;
    for (const Out& a : C)
        if (a.sp == myExpand.sp && a.t == myExpand.t) duplicateExpand = true;
    if (!duplicateExpand) C.push_back(myExpand);
    bool duplicateSafe = false;
    for (const Out& a : C)
        if (a.sp == mySafe.sp && a.t == mySafe.t) duplicateSafe = true;
    if (!duplicateSafe) C.push_back(mySafe);
    vector<Out> R = {opNaive, opBR, opBR2};
    // réponse « défense » : l'adversaire renforce ses planètes que je peux prendre
    {
        vector<pair<int,int>> weak;  // (marge, planète)
        for (int p = 0; p < N; p++) {
            if (!(t.my[p] > t.op[p]) || !t.can[p]) continue;      // planète adverse, renforçable
            if (!s.can[p]) continue;                                // que je peux atteindre
            int margin = t.my[p] - t.op[p];
            if (margin <= 5) weak.push_back({margin, p});
        }
        sort(weak.begin(), weak.end());
        if (!weak.empty()) {
            Out d;
            d.sp = -1;
            int left = 5;
            for (auto& w : weak) {
                int add = min(left, 6 - w.first);
                for (int i = 0; i < add; i++) d.t.push_back(w.second);
                left -= add;
                if (!left) break;
            }
            while ((int)d.t.size() < 5) d.t.push_back(weak[0].second);
            R.push_back(d);
        }
    }
    int nC = C.size(), nR = R.size();
    vector<vector<double>> val(nC, vector<double>(nR, 0.0));
    vector<vector<double>> done(nC, vector<double>(nR, 0.0));
    // profondeur croissante tant qu'il reste du temps
    if (elapsed() > (HARD_MS > 100 ? 400.0 : 12.0)) {  // candidats déjà coûteux : pas de recherche
        cerr << "garde-temps : BR1 direct" << endl;
        return myBR1;
    }
    double stepCost = 0.0;  // pire coût observé d'un pas de rollout (ms)
    for (int depth = 0; depth <= 12; depth += (depth < 2 ? 1 : 2)) {
        bool complete = true;
        vector<vector<double>> cur(nC, vector<double>(nR, 0.0));
        for (int c = 0; c < nC && complete; c++)
            for (int r = 0; r < nR; r++) {
                if (elapsed() > BUDGET || elapsed() + stepCost > HARD_MS) { complete = false; break; }
                St s2 = root;
                Out mv[2] = {C[c], R[r]};
                stepSt(s2, mv);
                for (int d = 0; d < depth && s2.turn < N; d++) {
                    double e0 = elapsed();
                    if (e0 > BUDGET || e0 + stepCost > HARD_MS) { complete = false; break; }
                    Out m2[2] = {decideCore(ctxOf(s2, 0)), decideCore(ctxOf(s2, 1))};
                    stepSt(s2, m2);
                    stepCost = max(stepCost, elapsed() - e0);
                }
                if (!complete) break;
                cur[c][r] = evalSt(s2, 0);
            }
        if (!complete) break;
        val = cur;
        if (root.turn + 1 + depth >= N) break;
    }
    int best = 0;
    double bv = -1e18;
    for (int c = 0; c < nC; c++) {
        double mn = 1e18, sm = 0;
        for (int r = 0; r < nR; r++) { mn = min(mn, val[c][r]); sm += val[c][r]; }
        double v = (1.0 - W_MIN) * sm / nR + W_MIN * mn;
        if (v > bv + 1e-9) { bv = v; best = c; }
    }
    cerr << "choix " << best << " v=" << bv << "\n";
    return C[best];
}

int main() {
    ios::sync_with_stdio(false);
    cin >> N >> E;
    for (int i = 0; i < E; i++) {
        int a, b; cin >> a >> b;
        ADJ[a].push_back(b); ADJ[b].push_back(a);
    }
    for (int turn = 1;; turn++) {
        Ctx s;
        s.turn = turn;
        for (int p = 0; p < N; p++) {
            int c;
            if (!(cin >> s.my[p] >> s.myTol[p] >> s.op[p] >> s.opTol[p] >> c)) return 0;
            s.can[p] = c == 1;
        }
        T0 = Clock::now();
        BUDGET = (turn == 1) ? 400.0 : 30.0;
        HARD_MS = (turn == 1) ? 800.0 : 34.0;
        Out o = decideSearch(s);
        double el = elapsed();
        cerr << "tour " << turn << " | " << el << " ms\n";
        for (int p : o.t) cout << p << "\n";
        if (o.sp < 0) cout << "NONE\n"; else cout << o.sp << "\n";
        cout.flush();
    }
}
