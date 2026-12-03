// ODC Champions 2026 — bot C++ c1 : recherche par simulation (rollouts).
// Règles du simulateur validées sur 95/95 transitions serveur (voir sim.py).
#pragma GCC optimize("O3")
#include <bits/stdc++.h>
using namespace std;
using Clock = chrono::steady_clock;

static const int MAXN = 96;
int N, E;
vector<int> ADJ[MAXN];

struct St {
    int u[2][MAXN];
    int tol[2][MAXN];
    int turn;  // tours déjà joués
};

struct Move {
    int t[5];
    int sp;  // -1 = NONE
};

static inline int owner(const St& s, int p) {
    int a = s.u[0][p], b = s.u[1][p];
    return a > b ? 0 : (b > a ? 1 : -1);
}

static inline bool canAssign(const St& s, int k, int p, const int* own) {
    if (s.tol[k][p] <= 0) return false;
    if (s.u[k][p] > 0) return true;
    for (int q : ADJ[p]) if (own[q] == k) return true;
    return false;
}

// Un tour complet, identique à sim.py (TIE_KEEPS = False).
void step(St& s, const Move* mv) {
    int own[MAXN];
    for (int p = 0; p < N; p++) own[p] = owner(s, p);
    bool can[2][MAXN];
    for (int k = 0; k < 2; k++)
        for (int p = 0; p < N; p++) can[k][p] = canAssign(s, k, p, own);
    for (int k = 0; k < 2; k++) {
        bool used[MAXN] = {false};
        for (int i = 0; i < 5; i++) {
            int p = mv[k].t[i];
            if (p >= 0 && p < N && can[k][p]) { s.u[k][p]++; used[p] = true; }
        }
        for (int p = 0; p < N; p++) if (used[p]) s.tol[k][p]--;
    }
    for (int k = 0; k < 2; k++) {
        int sp = mv[k].sp;
        if (sp >= 0 && sp < N && s.u[k][sp] >= 5) {
            s.u[k][sp] -= 5;
            for (int q : ADJ[sp]) s.u[k][q]++;
        }
    }
    for (int p = 0; p < N; p++) own[p] = owner(s, p);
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

// ------------------------------------------------------------ politique rapide

struct Pol {
    double wFree = 0.2;    // bonus par voisin non contrôlé (expansion)
    double wCapture = 2.0; // valeur d'une planète prise à l'adversaire
    double wDefend = 1.0;
    double noise = 0.0;
};

mt19937 RNG(12345);

Move fastPolicy(const St& s, int k, const Pol& pol, int forceSpread = -2) {
    int o = 1 - k;
    int own[MAXN];
    for (int p = 0; p < N; p++) own[p] = owner(s, p);
    struct C { double r; int p, need; };
    C cs[MAXN];
    int nc = 0;
    uniform_real_distribution<double> U(0.0, 1.0);
    for (int p = 0; p < N; p++) {
        if (!canAssign(s, k, p, own)) continue;
        int fr = 0;
        for (int q : ADJ[p]) if (own[q] != k) fr++;
        double val; int need;
        if (own[p] != k) {
            need = s.u[o][p] - s.u[k][p] + 1;
            if (need > 5) continue;
            val = (own[p] == o ? pol.wCapture : 1.0) + pol.wFree * fr;
        } else {
            int margin = s.u[k][p] - s.u[o][p];
            bool opReach = s.tol[o][p] > 0;
            if (!opReach || margin > 3) continue;
            need = 4 - margin;
            val = pol.wDefend * (s.u[o][p] > 0 ? 1.0 : 0.5);
        }
        double r = val / need;
        if (pol.noise > 0) r *= 1.0 + pol.noise * (U(RNG) - 0.5);
        cs[nc++] = {r, p, need};
    }
    sort(cs, cs + nc, [](const C& a, const C& b) { return a.r > b.r; });
    Move m; m.sp = -1;
    int left = 5, i = 0;
    int add[MAXN] = {0};
    for (int c = 0; c < nc && left > 0; c++) {
        int take = min(left, cs[c].need);
        for (int j = 0; j < take; j++) m.t[i++] = cs[c].p;
        add[cs[c].p] += take;
        left -= take;
    }
    int fill = nc ? cs[0].p : 0;
    if (nc == 0) {  // rien d'atteignable avec gain : n'importe quelle planète valide
        for (int p = 0; p < N; p++) if (canAssign(s, k, p, own)) { fill = p; break; }
    }
    while (left > 0) { m.t[i++] = fill; add[fill]++; left--; }
    if (forceSpread >= -1) { m.sp = forceSpread; return m; }
    int best = -1, bestFr = 1;
    for (int p = 0; p < N; p++) {
        int after = s.u[k][p] + (canAssign(s, k, p, own) ? add[p] : 0);
        if (after < 5) continue;
        if (after - 5 <= s.u[o][p]) continue;  // garder la source
        int fr = 0;
        for (int q : ADJ[p]) if (own[q] != k) fr++;
        if (fr > bestFr) { bestFr = fr; best = p; }
    }
    m.sp = best;
    return m;
}

// Empiler sur c (jusqu'à 5 unités) puis propager c, le reste par la politique.
bool stackSpread(const St& s, int k, int c, Move& m, const Pol& pol) {
    int own[MAXN];
    for (int p = 0; p < N; p++) own[p] = owner(s, p);
    int need = max(0, 5 - s.u[k][c]);
    if (need > 0 && !canAssign(s, k, c, own)) return false;
    if (need > 5) return false;
    Move base = fastPolicy(s, k, pol, -1);
    for (int i = 0; i < need; i++) base.t[i] = c;  // remplace les premières assignations
    base.sp = c;
    m = base;
    return true;
}

double evalState(const St& s, int me) {
    int c[2] = {0, 0}, un[2] = {0, 0};
    for (int p = 0; p < N; p++) {
        int w = owner(s, p);
        if (w >= 0) c[w]++;
        un[0] += s.u[0][p];
        un[1] += s.u[1][p];
    }
    int o = 1 - me;
    if (s.turn >= N) return (c[me] - c[o]) * 10.0 + (c[me] > c[o] ? 1000 : (c[me] < c[o] ? -1000 : 0));
    return (c[me] - c[o]) + 0.08 * (un[me] - un[o]);
}

double rollout(St s, int me, int depth, const Pol& pm, const Pol& po) {
    for (int d = 0; d < depth && s.turn < N; d++) {
        Move mv[2];
        mv[me] = fastPolicy(s, me, pm);
        mv[1 - me] = fastPolicy(s, 1 - me, po);
        step(s, mv);
    }
    return evalState(s, me);
}

// ------------------------------------------------------------------ main

int main() {
    ios::sync_with_stdio(false);
    cin >> N >> E;
    for (int i = 0; i < E; i++) {
        int a, b; cin >> a >> b;
        ADJ[a].push_back(b); ADJ[b].push_back(a);
    }
    St s{};
    s.turn = 0;
    for (int turn = 1;; turn++) {
        int can[MAXN];
        for (int p = 0; p < N; p++) {
            if (!(cin >> s.u[0][p] >> s.tol[0][p] >> s.u[1][p] >> s.tol[1][p] >> can[p])) return 0;
        }
        auto t0 = Clock::now();
        double budgetMs = (turn == 1) ? 600.0 : 38.0;
        s.turn = turn - 1;
        const int ME = 0, OP = 1;

        // candidats
        vector<Move> cands;
        Pol base;
        cands.push_back(fastPolicy(s, ME, base));
        for (double wf : {0.0, 0.5, 1.0}) { Pol p = base; p.wFree = wf; cands.push_back(fastPolicy(s, ME, p)); }
        { Pol p = base; p.wDefend = 3.0; cands.push_back(fastPolicy(s, ME, p)); }
        { Pol p = base; p.wCapture = 1.0; cands.push_back(fastPolicy(s, ME, p)); }
        cands.push_back(fastPolicy(s, ME, base, -1));  // sans propagation
        {
            int own[MAXN];
            for (int p = 0; p < N; p++) own[p] = owner(s, p);
            vector<pair<int,int>> srcs;
            for (int c = 0; c < N; c++) {
                int fr = 0;
                for (int q : ADJ[c]) if (own[q] != ME) fr++;
                if (fr >= 2 && (s.u[ME][c] >= 5 || can[c])) srcs.push_back({-fr, c});
            }
            sort(srcs.begin(), srcs.end());
            for (int i = 0; i < (int)srcs.size() && i < 8; i++) {
                Move m;
                if (stackSpread(s, ME, srcs[i].second, m, base)) cands.push_back(m);
            }
        }
        for (int i = 0; i < 10; i++) { Pol p = base; p.noise = 0.6; cands.push_back(fastPolicy(s, ME, p)); }

        // réponses adverses plausibles
        vector<Move> resp;
        resp.push_back(fastPolicy(s, OP, base));
        { Pol p = base; p.wFree = 0.6; resp.push_back(fastPolicy(s, OP, p)); }
        { Pol p = base; p.noise = 0.6; resp.push_back(fastPolicy(s, OP, p)); }

        int nC = cands.size(), nR = resp.size();
        vector<double> sum(nC, 0.0);
        vector<int> cnt(nC, 0);
        int depth = 8;
        Pol pm = base, po = base;
        pm.noise = 0.3; po.noise = 0.3;
        long iter = 0;
        while (true) {
            double el = chrono::duration<double, milli>(Clock::now() - t0).count();
            if (el > budgetMs) break;
            int c = iter % nC, r = (iter / nC) % nR;
            St s2 = s;
            Move mv[2]; mv[ME] = cands[c]; mv[OP] = resp[r];
            step(s2, mv);
            sum[c] += rollout(s2, ME, depth, pm, po);
            cnt[c]++;
            iter++;
        }
        int best = 0; double bv = -1e18;
        for (int c = 0; c < nC; c++) {
            if (!cnt[c]) continue;
            double v = sum[c] / cnt[c];
            if (v > bv) { bv = v; best = c; }
        }
        Move m = cands[best];
        double el = chrono::duration<double, milli>(Clock::now() - t0).count();
        cerr << "tour " << turn << " | " << el << " ms | iters " << iter << " | best " << best << " v=" << bv << "\n";
        for (int i = 0; i < 5; i++) cout << m.t[i] << "\n";
        if (m.sp < 0) cout << "NONE\n"; else cout << m.sp << "\n";
        cout.flush();
    }
}
