// ODC Champions 2026 — c5 : portage C++ fidèle de v5 (meilleure réponse au coup
// adverse prédit), sans coupure de temps. Base pour ajouter de la recherche.
#pragma GCC optimize("O3")
#include <bits/stdc++.h>
using namespace std;
using Clock = chrono::steady_clock;

static const int MAXN = 96;
static const double W_THREAT = 0.15, W_TOL = 0.05, SPREAD_MIN_GAIN = 0.5;
static const int SPREAD_CANDIDATES = 4;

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
            for (int k = 1; k <= left; k++) {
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
    auto [sp, spGain] = bestSpread(s, my);
    double bestTotal = gain + (sp >= 0 ? spGain : 0.0);
    Out best{plan, sp};

    auto frontier = [&](int c) {
        int f = 0;
        for (int r : ADJ[c]) if (s.my[r] <= s.op[r]) f++;
        return f;
    };
    vector<int> sc;
    for (int c = 0; c < N; c++)
        if (!ADJ[c].empty() && (s.my[c] >= 5 || s.can[c])) sc.push_back(c);
    stable_sort(sc.begin(), sc.end(), [&](int a, int b) { return frontier(a) > frontier(b); });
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
        if (g + g2 > bestTotal + 1e-9) {
            bestTotal = g + g2;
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
        auto t0 = Clock::now();
        Out o = decideV5(s);
        double el = chrono::duration<double, milli>(Clock::now() - t0).count();
        cerr << "tour " << turn << " | " << el << " ms\n";
        for (int p : o.t) cout << p << "\n";
        if (o.sp < 0) cout << "NONE\n"; else cout << o.sp << "\n";
        cout.flush();
    }
}
