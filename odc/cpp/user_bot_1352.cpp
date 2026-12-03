#pragma GCC optimize("O3")
#include <bits/stdc++.h>
using namespace std;
using Clock = chrono::steady_clock;

static const int MAXN = 100;
static const int MAXDEG = 100;

static const double W_THREAT = 0.2, W_TOL = 0.05, SPREAD_MIN_GAIN = 0.5;
static const int ROOT_SPREADS = 10;
static const double W_UNITS = 0.3;
static const double W_MIN = 0.8;
static const double W_BLEED = 0.6;

int N, E;
int ADJ[MAXN][MAXDEG];
int DEG[MAXN];

struct Ctx {
    int turn;
    int my[MAXN], op[MAXN], myTol[MAXN], opTol[MAXN];
    bool can[MAXN];
};

Clock::time_point T0;
double BUDGET = 25.0;
bool TIME_UP = false;

static inline double elapsed() { return chrono::duration<double, milli>(Clock::now() - T0).count(); }

static inline int sgn(int v) { return (v > 0) - (v < 0); }

bool opReach(const Ctx& s, int q, const int* my) {
    if (s.opTol[q] <= 0) return false;
    if (s.op[q] > 0) return true;
    for (int i = 0; i < DEG[q]; i++) {
        int r = ADJ[q][i];
        if (s.op[r] > my[r]) return true;
    }
    return false;
}

double nodeValue(const Ctx& s, int q, const int* my) {
    int m = my[q], o = s.op[q];
    int mineNb = 0, oppNb = 0;
    for (int i = 0; i < DEG[q]; i++) {
        int r = ADJ[q][i];
        int d = my[r] - s.op[r];
        if (d > 0) mineNb++; else if (d < 0) oppNb++;
    }
    double bleed = 0.0;
    if (m > 0 && oppNb > mineNb) { m--; bleed -= W_BLEED; }
    if (o > 0 && mineNb > oppNb) { o--; bleed += W_BLEED; }
    int own = sgn(m - o);
    double v = own + bleed;
    if (own > 0) {
        int margin = m - o;
        if (margin <= 5 && opReach(s, q, my)) v -= W_THREAT * (6 - margin) / 6.0;
    }
    return v;
}

double regionValue(const Ctx& s, const int* region, int rsize, const int* my) {
    double v = 0;
    for (int i = 0; i < rsize; i++) v += nodeValue(s, region[i], my);
    return v;
}

int SPREAD_REGIONS[MAXN][MAXN];
int SPREAD_SIZE[MAXN];

void initSpreadRegions() {
    for (int p = 0; p < N; p++) {
        bool in[MAXN] = {false};
        int sz = 0;
        auto add = [&](int x) { if (!in[x]) { in[x] = true; SPREAD_REGIONS[p][sz++] = x; } };
        add(p);
        for (int i = 0; i < DEG[p]; i++) {
            int q = ADJ[p][i];
            add(q);
            for (int j = 0; j < DEG[q]; j++) add(ADJ[q][j]);
        }
        SPREAD_SIZE[p] = sz;
    }
}

double allocate(const Ctx& s, int* my, int left, bool* used, const int* cands, int csize, int* plan, int& planSize) {
    double total = 0;
    int region[MAXN];
    while (left > 0 && csize > 0) {
        if (TIME_UP) break;
        int best = -1, bestK = 0;
        double bestRatio = 0.0;
        for (int ci = 0; ci < csize; ci++) {
            int p = cands[ci];
            int rsize = 0;
            region[rsize++] = p;
            for (int i = 0; i < DEG[p]; i++) region[rsize++] = ADJ[p][i];
            
            double before = regionValue(s, region, rsize, my);
            double tc = used[p] ? 0.0 : W_TOL;
            bool held = s.op[p] > my[p];
            for (int k = 1; k <= left; k++) {
                if (held && my[p] + k <= s.op[p]) continue;
                my[p] += k;
                double gain = regionValue(s, region, rsize, my) - before - tc;
                my[p] -= k;
                double ratio = gain / k;
                if (ratio > bestRatio + 1e-9) { best = p; bestRatio = ratio; bestK = k; }
            }
        }
        if (best < 0) break;
        my[best] += bestK;
        used[best] = true;
        for (int i = 0; i < bestK; i++) plan[planSize++] = best;
        total += bestRatio * bestK;
        left -= bestK;
    }
    if (left > 0 && !TIME_UP) {
        int p = -1;
        for (int ci = 0; ci < csize; ci++) {
            int q = cands[ci];
            if (!used[q]) continue;
            if (p < 0 || my[q] - s.op[q] < my[p] - s.op[p]) p = q;
        }
        if (p < 0 && csize > 0) p = cands[0];
        if (p >= 0) {
            my[p] += left;
            for (int i = 0; i < left; i++) plan[planSize++] = p;
        } else {
            for (int i = 0; i < left; i++) plan[planSize++] = 0;
        }
    }
    return total;
}

void applySpread(int* my, int p, int sign_) {
    my[p] -= 5 * sign_;
    for (int i = 0; i < DEG[p]; i++) my[ADJ[p][i]] += sign_;
}

pair<int, double> bestSpread(const Ctx& s, int* my) {
    int best = -1;
    double bestGain = SPREAD_MIN_GAIN;
    for (int p = 0; p < N; p++) {
        if (my[p] < 5 || DEG[p] == 0) continue;
        double before = regionValue(s, SPREAD_REGIONS[p], SPREAD_SIZE[p], my);
        applySpread(my, p, 1);
        double gain = regionValue(s, SPREAD_REGIONS[p], SPREAD_SIZE[p], my) - before;
        applySpread(my, p, -1);
        if (gain > bestGain) { best = p; bestGain = gain; }
        if (TIME_UP) break;
    }
    return {best, bestGain};
}

struct Out { int t[5]; int tsize; int sp; };

Out decideCore(const Ctx& s) {
    int cands[MAXN], csize = 0;
    for (int p = 0; p < N; p++) if (s.can[p]) cands[csize++] = p;
    
    int my[MAXN];
    memcpy(my, s.my, sizeof(int) * N);
    bool used[MAXN] = {false};
    int plan[5], planSize = 0;
    
    double gain = allocate(s, my, 5, used, cands, csize, plan, planSize);
    auto [sp, spGain] = bestSpread(s, my);
    double bestTotal = gain + (sp >= 0 ? spGain : 0.0);
    Out best;
    best.tsize = planSize;
    for (int i = 0; i < planSize; i++) best.t[i] = plan[i];
    best.sp = sp;

    int sc[MAXN], scSize = 0;
    for (int c = 0; c < N; c++) {
        if (DEG[c] == 0) continue;
        if (s.my[c] >= 5 || s.can[c]) sc[scSize++] = c;
    }
    
    for (int i = 0; i < scSize && !TIME_UP; i++) {
        int best_j = i;
        int best_f = -1;
        int fa = 0;
        for (int k = 0; k < DEG[sc[i]]; k++) if (s.my[ADJ[sc[i]][k]] <= s.op[ADJ[sc[i]][k]]) fa++;
        best_f = fa;
        for (int j = i + 1; j < scSize; j++) {
            int fj = 0;
            for (int k = 0; k < DEG[sc[j]]; k++) if (s.my[ADJ[sc[j]][k]] <= s.op[ADJ[sc[j]][k]]) fj++;
            if (fj > best_f) { best_f = fj; best_j = j; }
        }
        swap(sc[i], sc[best_j]);
    }

    for (int i = 0; i < scSize && i < ROOT_SPREADS; i++) {
        if (TIME_UP) break;
        int c = sc[i];
        int frontier = 0;
        for (int j = 0; j < DEG[c]; j++) if (s.my[ADJ[c][j]] <= s.op[ADJ[c][j]]) frontier++;
        if (frontier < 2) break;
        
        int need = max(0, 5 - s.my[c]);
        memcpy(my, s.my, sizeof(int) * N);
        double before = regionValue(s, SPREAD_REGIONS[c], SPREAD_SIZE[c], my);
        bool used2[MAXN] = {false};
        int forced[5], fsize = 0;
        if (need) { my[c] += need; used2[c] = true; for (int k = 0; k < need; k++) forced[fsize++] = c; }
        applySpread(my, c, 1);
        double g = regionValue(s, SPREAD_REGIONS[c], SPREAD_SIZE[c], my) - before - (need ? W_TOL : 0.0);
        
        int plan2[5], psize2 = 0;
        double g2 = allocate(s, my, 5 - need, used2, cands, csize, plan2, psize2);
        
        if (g + g2 > bestTotal + 1e-9) {
            bestTotal = g + g2;
            best.tsize = 0;
            for (int k = 0; k < fsize; k++) best.t[best.tsize++] = forced[k];
            for (int k = 0; k < psize2; k++) best.t[best.tsize++] = plan2[k];
            best.sp = c;
        }
    }
    
    while (best.tsize < 5) {
        best.t[best.tsize] = (best.tsize > 0 ? best.t[0] : 0);
        best.tsize++;
    }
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
        if (!ok && t.myTol[p] > 0) {
            for (int i = 0; i < DEG[p]; i++) {
                int q = ADJ[p][i];
                if (s.op[q] > s.my[q]) { ok = true; break; }
            }
        }
        t.can[p] = ok;
    }
    return t;
}

void applyOut(const Ctx& s, int* units, const bool* can, const Out& o) {
    for (int i = 0; i < o.tsize; i++) {
        int p = o.t[i];
        if (p >= 0 && p < N && can[p]) units[p]++;
    }
    if (o.sp >= 0 && units[o.sp] >= 5) {
        units[o.sp] -= 5;
        for (int i = 0; i < DEG[o.sp]; i++) units[ADJ[o.sp][i]]++;
    }
}

struct St { int u[2][MAXN]; int tol[2][MAXN]; int turn; };

static inline int ownerSt(const St& s, int p) {
    int a = s.u[0][p], b = s.u[1][p];
    return a > b ? 0 : (b > a ? 1 : -1);
}

void stepSt(St& s, const Out* mv) {
    int own[MAXN];
    for (int p = 0; p < N; p++) own[p] = ownerSt(s, p);
    bool can[2][MAXN];
    for (int k = 0; k < 2; k++) {
        for (int p = 0; p < N; p++) {
            bool ok = s.tol[k][p] > 0 && s.u[k][p] > 0;
            if (!ok && s.tol[k][p] > 0) {
                for (int i = 0; i < DEG[p]; i++) {
                    if (own[ADJ[p][i]] == k) { ok = true; break; }
                }
            }
            can[k][p] = ok;
        }
    }
    for (int k = 0; k < 2; k++) {
        bool used[MAXN] = {false};
        for (int i = 0; i < mv[k].tsize; i++) {
            int p = mv[k].t[i];
            if (p >= 0 && p < N && can[k][p]) { s.u[k][p]++; used[p] = true; }
        }
        for (int p = 0; p < N; p++) if (used[p]) s.tol[k][p]--;
    }
    for (int k = 0; k < 2; k++) {
        int sp = mv[k].sp;
        if (sp >= 0 && sp < N && s.u[k][sp] >= 5) {
            s.u[k][sp] -= 5;
            for (int i = 0; i < DEG[sp]; i++) s.u[k][ADJ[sp][i]]++;
        }
    }
    for (int p = 0; p < N; p++) own[p] = ownerSt(s, p);
    int loss[2][MAXN];
    for (int p = 0; p < N; p++) {
        int c0 = 0, c1 = 0;
        for (int i = 0; i < DEG[p]; i++) {
            int q = ADJ[p][i];
            if (own[q] == 0) c0++; else if (own[q] == 1) c1++;
        }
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
        if (!ok && c.myTol[p] > 0) {
            for (int i = 0; i < DEG[p]; i++) {
                int q = ADJ[p][i];
                if (c.my[q] > c.op[q]) { ok = true; break; }
            }
        }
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
    double v = (c[me] - c[o]) * 1.5 + W_UNITS * (un[me] - un[o]);
    if (un[me] == 0) v -= 5000;
    if (un[o] == 0) v += 5000;
    if (s.turn >= N) v += (c[me] > c[o] ? 1000 : (c[me] < c[o] ? -1000 : 0));
    return v;
}

Out brTo(const Ctx& s, const Out& oppMove, const bool* oppCan) {
    Ctx c = s;
    int pred[MAXN];
    memcpy(pred, s.op, sizeof(int) * N);
    applyOut(s, pred, oppCan, oppMove);
    memcpy(c.op, pred, sizeof(int) * N);
    return decideCore(c);
}

Out decideSearch(const Ctx& s) {
    St root;
    root.turn = s.turn - 1;
    for (int p = 0; p < N; p++) {
        root.u[0][p] = s.my[p]; root.u[1][p] = s.op[p];
        root.tol[0][p] = s.myTol[p]; root.tol[1][p] = s.opTol[p];
    }
    Ctx t = swapped(s);
    
    Out opNaive = decideCore(t);
    Out myNaive = decideCore(s);
    Out opBR = brTo(t, myNaive, s.can);
    Out myBR1 = brTo(s, opNaive, t.can);
    Out myBR2 = brTo(s, opBR, t.can);
    Out opBR2 = brTo(t, myBR1, s.can);
    
    Out C[3] = {myBR1, myBR2, myNaive};
    int nC = 3;
    Out R[4] = {opNaive, opBR, opBR2};
    int nR = 3;

    int weak[MAXN], wsize = 0;
    for (int p = 0; p < N; p++) {
        if (!(t.my[p] > t.op[p]) || !t.can[p]) continue;
        if (!s.can[p]) continue;
        int margin = t.my[p] - t.op[p];
        if (margin <= 5) weak[wsize++] = p;
    }
    
    if (wsize > 0) {
        for (int i = 0; i < wsize; i++) {
            for (int j = i + 1; j < wsize; j++) {
                if ((t.my[weak[j]] - t.op[weak[j]]) < (t.my[weak[i]] - t.op[weak[i]])) {
                    swap(weak[i], weak[j]);
                }
            }
        }
        
        Out d;
        d.sp = -1;
        d.tsize = 0;
        int left = 5;
        for (int i = 0; i < wsize && left > 0; i++) {
            int p = weak[i];
            int add = min(left, 6 - (t.my[p] - t.op[p]));
            for (int k = 0; k < add; k++) d.t[d.tsize++] = p;
            left -= add;
        }
        while (d.tsize < 5) d.t[d.tsize++] = weak[0];
        R[nR++] = d;
    }

    double val[3][4];
    for (int i = 0; i < 3; i++) for (int j = 0; j < 4; j++) val[i][j] = -1e18;

    int max_depth = 10;
    for (int depth = 0; depth <= max_depth; depth += 2) {
        bool complete = true;
        double cur[3][4];
        for (int c = 0; c < nC && complete; c++) {
            for (int r = 0; r < nR; r++) {
                if (elapsed() > BUDGET) { TIME_UP = true; complete = false; break; }
                St s2 = root;
                Out mv[2] = {C[c], R[r]};
                stepSt(s2, mv);
                for (int d = 0; d < depth && s2.turn < N; d++) {
                    if (elapsed() > BUDGET) { TIME_UP = true; complete = false; break; }
                    Out m2[2] = {decideCore(ctxOf(s2, 0)), decideCore(ctxOf(s2, 1))};
                    stepSt(s2, m2);
                }
                if (!complete) break;
                cur[c][r] = evalSt(s2, 0);
            }
        }
        if (!complete) break;
        for (int i = 0; i < 3; i++) for (int j = 0; j < 4; j++) val[i][j] = cur[i][j];
        if (root.turn + 1 + depth >= N) break;
    }

    int best = 0;
    double bv = -1e18;
    for (int c = 0; c < nC; c++) {
        double mn = 1e18, sm = 0;
        for (int r = 0; r < nR; r++) {
            double v = val[c][r];
            if (v > -1e17) {
                mn = min(mn, v);
                sm += v;
            }
        }
        if (mn == 1e18) continue;
        double v = (1.0 - W_MIN) * sm / nR + W_MIN * mn;
        if (v > bv + 1e-9) { bv = v; best = c; }
    }
    return C[best];
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    
    if (!(cin >> N >> E)) return 0;
    for (int i = 0; i < E; i++) {
        int a, b; cin >> a >> b;
        ADJ[a][DEG[a]++] = b;
        ADJ[b][DEG[b]++] = a;
    }
    
    initSpreadRegions();

    for (int turn = 1;; turn++) {
        Ctx s;
        s.turn = turn;
        for (int p = 0; p < N; p++) {
            int c;
            if (!(cin >> s.my[p] >> s.myTol[p] >> s.op[p] >> s.opTol[p] >> c)) return 0;
            s.can[p] = c == 1;
        }
        T0 = Clock::now();
        TIME_UP = false;
        BUDGET = (turn == 1) ? 800.0 : 24.5;
        
        Out o = decideSearch(s);
        
        for (int i = 0; i < 5; i++) cout << o.t[i] << "\n";
        if (o.sp < 0) cout << "NONE\n"; else cout << o.sp << "\n";
        cout.flush();
    }
    return 0;
}