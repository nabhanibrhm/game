/* Search for Number Match: plays the level to its end in memory thousands of times (a search tree at the top, quick
   lucky play below it) and answers with the best matches found. planner.py talks to it over stdin and stdout:
   in:  milliseconds, most matches, slimes to come (plus 100 * stars, see Board, plus 1000 * matches since the slime came), seed, rows, number of banned pairs, 4 numbers for each, the cells
   out: playouts, wins, 1 if nothing was left to luck, number of matches, 4 numbers for each match (row, column, twice)
   Build commands: see the top of planner.py. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

enum { C = 9, MAXR = 30, N = MAXR * C, MAXP = 1100, NODES = 60000 };
enum { BLANK = 0, ROCK = -1, NONE = -2, ICE = -3, HIDDEN = -4, PAD = -9, RING = 120 };
/* ICE is a lotus flower: under it is a number that is a goal too (PAD: a goal whose number is not known yet).
   HAT - n is a green hat that wants n more numbers next to it and then throws THROW new grass; MAGIC - n one that throws nothing. */
enum { HAT = -100, MAGIC = -110, THROW = 5 };

typedef struct { int rows, goals, slimes, age, stars; /* starfish around the slime: 0 none, 1 diagonal, 2 straight, 3 none now but later */ signed char v[N]; short id[N]; } Board;
typedef struct { short a, b; } Pair;
typedef struct { int kid, sib, n; float sum; Pair p; } Node;  /* first child, next sibling, visits, score */

static unsigned seed = 1;
static unsigned rnd(void) { seed = seed * 1664525u + 1013904223u; return seed >> 8; }
static float frnd(void) { return (rnd() & 0xffff) / 65536.0f; }
static int number(void) { static const char k[9] = {1, 1, 2, 2, 3, 3, 4, 4, 5}; return k[rnd() % 9]; }

/* -10 * layers - number is ice with a number that shines through: each number matched next to it takes a layer away. */
/* RING + 1 to 5 is a number in a ring: it can be matched, and a new number takes its place, for ever. */
/* no target box asks for ice. Only grass or a wanted number below it (5 less) is a goal, and ice that could not be read */
static int is_goal(int v) { return (v > 10 && v < RING) || (v < 0 && v >= ICE) || v < HAT || (v < -10 && (-v - 1) % 10 > 4) || v == PAD; }

static int count_goals(const Board *b) {
    int g = 0;
    for (int i = 0; i < b->rows * C; i++) g += is_goal(b->v[i]) + (b->v[i] < HAT && b->v[i] > MAGIC ? THROW : 0);  /* the grass to come counts from the start */
    return g;
}

/* How many numbers the hats still want. */
static int wanted(const Board *b) {
    int g = 0;
    for (int i = 0; i < b->rows * C; i++) if (b->v[i] < HAT) g += b->v[i] > MAGIC ? HAT - b->v[i] : MAGIC - b->v[i];
    return g;
}

static void new_slime(Board *b) {
    if (b->stars) b->stars = 1 + rnd() % 2;
    for (int k = 0; k < 40; k++) {
        int i = rnd() % (b->rows * C);
        if (b->v[i] > 0 && b->v[i] < 10) { b->v[i] += 20; b->goals++; b->age = 0; return; }
    }
    b->goals++;  /* no room: this level cannot be finished */
}

/* Takes a pair away. With open = 0, what comes to light stays HIDDEN; 2 is the same, but everything else goes on. */
static void apply(Board *b, Pair p, int open) {
    int cell[2] = {p.a, p.b}, hit = 0;
    for (int k = 0; k < 2; k++) {
        int r = cell[k] / C, c = cell[k] % C;
        for (int y = r ? r - 1 : 0; y <= r + 1 && y < b->rows; y++)
            for (int x = c ? c - 1 : 0; x <= c + 1 && x < C; x++) {
                signed char *v = &b->v[y * C + x];
                if (*v < HAT) {  /* MAGIC itself is a full magic hat, MAGIC + 1 to HAT - 1 are green ones */
                    if (++*v == HAT || *v == MAGIC) {
                        int grass = *v == HAT ? THROW : 0;
                        *v = BLANK; b->goals -= 1 + grass;
                        for (int t = 0; open && grass && t < 80; t++) {
                            int i = rnd() % (b->rows * C);
                            if (b->v[i] > 0 && b->v[i] < 10 && i != p.a && i != p.b) { b->v[i] += 10; b->goals++; grass--; }
                        }
                    }
                }
                else if (*v < -20) *v += 10;
                else if (*v < -15) *v = -5 - *v;  /* with grass under it: still a goal */
                else if (*v < -10) *v = -10 - *v;
                else if (*v == ICE) { *v = open == 1 ? number() : HIDDEN; b->goals--; }
                else if (*v == ROCK) { *v = open == 1 ? number() : HIDDEN; b->goals--; }
                else if (*v == NONE) { *v = BLANK; b->goals--; }
            }
    }
    for (int k = 0; k < 2; k++) {
        signed char *v = &b->v[cell[k]];
        if (*v > RING) *v = open == 1 ? RING + number() : HIDDEN;
        else if (*v > 60) *v = open == 1 ? *v / 30 * 30 - 30 + number() : HIDDEN;
        else {
            if (*v > 10) b->goals--;
            if (*v > 20 && *v < 30) hit = 1;
            *v = BLANK;
        }
    }
    int lo = (cell[0] < cell[1] ? cell[0] : cell[1]) / C - 1, hi = (cell[0] > cell[1] ? cell[0] : cell[1]) / C + 1;
    for (int r = hi < b->rows ? hi : b->rows - 1; r >= 0 && r >= lo; r--) {
        int c = 0;
        while (c < C && !b->v[r * C + c]) c++;
        if (c == C) {
            int rest = (b->rows - r - 1) * C;
            memmove(b->v + r * C, b->v + (r + 1) * C, rest);
            memmove(b->id + r * C, b->id + (r + 1) * C, rest * sizeof(short));
            b->rows--;
        }
    }
    if (open && b->slimes && b->rows) {
        if (hit) { if (--b->slimes) new_slime(b); }
        else if (++b->age >= 5) {
            for (int i = 0; i < b->rows * C; i++) if (b->v[i] > 20 && b->v[i] < 30) { b->v[i] -= 20; b->goals--; new_slime(b); break; }
        }
    }
}

static float P_NOISE = 0.4f, P_FLAT = 0.2f, P_UCB = 0.02f, P_AMAF = 400, P_PRIOR = 0.02f, P_SCARCE = 3, P_KEY = 1.5f, P_GRASS = 2, P_BOX = 6,
             P_SLIME = 6, P_OPEN = 0.5f, P_FAR = 0.7f, P_MANY = 3, P_LEN = 0.2f, P_LOSS = 0.3f, P_HAT = 1.0f, P_REST = 0.3f, P_STAR = 1, P_COME = 0;  /* P_REST: how much what is left after the hats counts, against how soon they are full */

/* Every pair that can be matched, and how good it looks: what it collects and opens, whether it uncovers a partner for
   a goal, and whether it uses up numbers of a color that goals still need. */
static int scan(const Board *b, Pair *p, float *w) {
    static short next[N + 1][8];  /* the first cell that is not blank in each direction; N is none. d + 4 is the way back of d */
    static float near[N], cell[N + 1];
    short above[C], slope[MAXR + C], other[MAXR + C], last = N, full[N], aim[N];
    int n = b->rows * C, m = 0, f = 0, g = 0, blockers = 0, plain[10] = {0}, want[10] = {0};
    static char by[N];  /* next to a hat: while there is one, only these are aimed at, then the rest */
    int hats = 0;
    for (int i = 0; i < n; i++) if (b->v[i] < HAT) {
        if (!hats++) memset(by, 0, n);
        int r = i / C, c = i % C;
        for (int y = r ? r - 1 : 0; y <= r + 1 && y < b->rows; y++) for (int x = c ? c - 1 : 0; x <= c + 1 && x < C; x++) by[y * C + x] = 1;
    }
    static char star[N];  /* four of the cells next to a slime are under starfish until it goes */
    int stars = P_STAR > 0 && b->stars < 3 ? b->stars : 0;
    if (stars) {
        memset(star, 0, n);
        for (int i = 0; i < n; i++) if (b->v[i] > 20 && b->v[i] < 30)
            for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++)
                if ((stars == 1 ? y && x : !y != !x) && i / C + y >= 0 && i / C + y < b->rows && i % C + x >= 0 && i % C + x < C) star[i + y * C + x] = 1;
    }
    for (int i = 0; i < C; i++) above[i] = N;
    for (int i = 0; i < b->rows + C; i++) slope[i] = other[i] = N;
    memset(near, 0, sizeof(float) * n);
    for (int r = 0, i = 0; r < b->rows; r++)
        for (int c = 0; c < C; c++, i++) {
            int v = b->v[i];
            if (stars && star[i] && v > -10 && v != ICE) v = -6;
            if (!v) continue;
            short *back[4] = {&last, &above[c], &slope[r - c + C - 1], &other[r + c]}, *nx = next[i];
            for (int d = 0; d < 4; d++) {
                int j = *back[d];
                *back[d] = i;
                nx[d] = N; nx[d + 4] = j; next[j][d] = i;
                if (v > 0 && j < N && b->v[j] > 0 && !(stars && star[j]) && (v == b->v[j] || v % 10 == b->v[j] % 10)) { p[m].a = j; p[m++].b = i; }
            }
            cell[i] = 0;
            if (hats ? v > 0 && v < RING && (by[i] || (v > 20 && v < 30)) : v > 10 && v < RING) aim[g++] = i;
            else if (v > 0) plain[v % 10]++;
            else if ((v >= ICE || v < -10) && (!hats || by[i])) full[f++] = i;
        }
    for (int k = 0; k < f; k++) {
        int i = full[k], v = b->v[i], r = i / C, c = i % C;
        float worth = v < HAT ? P_HAT : P_OPEN * (v == NONE ? 1.5f : v == ROCK ? 1.0f : v < -20 ? 0.5f : 0.8f);
        for (int y = r ? r - 1 : 0; y <= r + 1 && y < b->rows; y++)
            for (int x = c ? c - 1 : 0; x <= c + 1 && x < C; x++) near[y * C + x] += worth;
        blockers = 1;
    }
    for (int k = 0; k < g; k++) {
        int i = aim[k], v = b->v[i], q = v % 10;
        want[q]++;
        cell[i] += v > 30 ? P_BOX : v > 20 ? P_SLIME : P_GRASS;
        for (int d = 0; d < 8; d++) {
            int x = next[i][d];
            if (x == N || b->v[x] < 1 || b->v[x] % 10 == q) continue;
            int y = next[x][d];
            if (y == N || b->v[y] < 1) continue;
            if (b->v[y] % 10 == q) cell[x] += v > 20 ? 2 * P_KEY : P_KEY;
            else {
                int z = next[y][d];
                if (z != N && b->v[z] > 0 && b->v[z] % 10 == q) { cell[x] += P_FAR; cell[y] += P_FAR; }
            }
        }
    }
    for (int k = 0; k < m; k++) {
        int v = b->v[p[k].a], u = b->v[p[k].b], q = v % 10;
        w[k] = cell[p[k].a] + cell[p[k].b] + (blockers ? near[p[k].a] + near[p[k].b] : 0);
        if (hats ? !by[p[k].a] && !by[p[k].b] && want[q] && plain[q] > 1 : v < 10 && u < 10 && want[q]) w[k] -= P_SCARCE * want[q] / (plain[q] - 1.0f);
    }
    return m;
}

static Node node[NODES];
static int nodes;
static float am_sum[N][N];  /* how well games went in which this pair was matched at some point */
static int am_n[N][N];

static int banned(const Board *b, Pair p, const Pair *ban, int bans) {
    for (int i = 0; i < bans; i++) if (b->id[p.a] == ban[i].a && b->id[p.b] == ban[i].b) return 1;
    return 0;
}

static void expand(Node *at, const Board *d, const Pair *ban, int bans) {
    Pair p[MAXP];
    float w[MAXP];
    int m = scan(d, p, w);
    if (nodes + m >= NODES) return;
    for (int k = 0; k < m; k++) {
        if (banned(d, p[k], ban, bans)) continue;
        Node *x = &node[nodes];
        x->kid = 0; x->n = 0; x->p = p[k];
        x->sum = w[k];  /* kept as a hint until the first visit */
        x->sib = at->kid;
        at->kid = nodes++;
    }
}

int main(int argc, char **argv) {
    static Board root, d, s;
    static Pair ban[MAXP], p[MAXP], best[N], line[N], seen[N];
    static float w[MAXP];
    float *knob[] = {&P_NOISE, &P_FLAT, &P_UCB, &P_AMAF, &P_PRIOR, &P_SCARCE, &P_KEY, &P_GRASS, &P_BOX, &P_SLIME, &P_OPEN, &P_FAR, &P_MANY, &P_LEN, &P_LOSS, &P_HAT, &P_REST, &P_STAR, &P_COME};
    for (int i = 1; i < argc && i <= 19; i++) *knob[i - 1] = atof(argv[i]);
    int ms, most, slimes, sd, rows, bans;
    while (scanf("%d %d %d %d %d %d", &ms, &most, &slimes, &sd, &rows, &bans) == 6) {
        clock_t start = clock();
        if (rows > MAXR || bans > MAXP) return 1;
        if (sd) seed = sd * 2654435761u;
        for (int i = 0; i < bans; i++) {
            int r, c, y, x;
            if (scanf("%d %d %d %d", &r, &c, &y, &x) != 4) return 1;
            ban[i].a = r * C + c; ban[i].b = y * C + x;
        }
        memset(&root, 0, sizeof root);
        root.rows = rows;
        int luck = 0, numbers = 0, slime = 0;
        for (int i = 0; i < rows * C; i++) {
            int v;
            if (scanf("%d", &v) != 1) return 1;
            root.v[i] = v; root.id[i] = i;
            luck |= v > 60 || v == ROCK || v == ICE || v == HIDDEN || v == PAD;
            slime |= v > 20 && v < 30;
            numbers += v > 0 || (v < -10 && v > HAT);
        }
        for (int r = rows - 1; r >= 0; r--) {  /* blank rows at the end are not there */
            int c = 0;
            while (c < C && !root.v[r * C + c]) c++;
            if (c < C) break;
            root.rows--;
        }
        root.goals = count_goals(&root);
        int hats = wanted(&root);
        root.slimes = slime ? slimes % 100 : 0;
        root.stars = slimes / 100 % 10;
        root.age = slimes / 1000;  /* matches since the slime came */
        luck |= slime;
        int hard = hats && !slime;  /* the way to the hats uses only numbers that are known now, so it can be played in one go */
        if (hard) luck = 0;
        memset(am_sum, 0, sizeof am_sum); memset(am_n, 0, sizeof am_n);
        nodes = 1;
        memset(node, 0, sizeof(Node));
        int games = 0, wins = 0, best_n = N, out = 0, path[N], top = 0;
        Pair answer[N];
        float best_v = 1e9f;
        d = root;  /* the board after the matches chosen so far */
        expand(&node[0], &d, ban, bans);
        for (int turn = 0; turn < most && node[top].kid; turn++) {
            /* the first match gets most of the time; the search below it is kept */
            double until = !luck ? ms : turn == 0 ? ms * (most > 1 ? 0.55 : 1.0) : ms * (0.55 + 0.45 * turn / (most - 1));
            do {
                for (int batch = 0; batch < 8; batch++) {
                    static Board t;
                    int at = top, len = 0, depth = 0, fast = hats ? -1 : 0, rest = 0;
                    s = d; t = d;
                    for (int i = 0; i < s.rows * C; i++) if (s.v[i] == HIDDEN) { if (!hard) s.v[i] = number(); } else if (s.v[i] == PAD) s.v[i] = 10 + number();
                    path[depth++] = at;
                    /* down the tree */
                    while (s.goals) {
                        if (!node[at].kid) {
                            if (node[at].n < 3) break;
                            expand(&node[at], &t, ban, bans);
                            if (!node[at].kid) break;
                        }
                        int pick = 0;
                        float high = -1e9f, lg = sqrtf(logf(node[at].n + 1.0f));
                        for (int k = node[at].kid; k; k = node[k].sib) {
                            int a = t.id[node[k].p.a], b = t.id[node[k].p.b], n = node[k].n, m = am_n[a][b];
                            float amaf = m ? am_sum[a][b] / m : 0.5f, beta = P_AMAF / (P_AMAF + n) * m / (m + 3.0f);
                            float mean = n ? node[k].sum / n : 0.5f;
                            float u = (1 - beta) * mean + beta * amaf + P_UCB * lg / sqrtf(n + 1.0f) + frnd() * 1e-3f;
                            if (!n) u += P_PRIOR * (node[k].sum > 6 ? 6 : node[k].sum);
                            if (u > high) { high = u; pick = k; }
                        }
                        Pair q = node[pick].p;
                        seen[len].a = t.id[q.a]; seen[len].b = t.id[q.b];
                        line[len++] = q;
                        apply(&s, q, hard ? 2 : 1);
                        apply(&t, q, 0);
                        if (fast < 0 && !wanted(&s)) { fast = len; rest = s.goals; }
                        at = pick;
                        path[depth++] = at;
                        if (!node[at].n) break;
                    }
                    /* quick play to the end */
                    while (s.goals && len < N / 2) {
                        int m = scan(&s, p, w), rows = s.rows;
                        for (int k = 0; bans && k < m; k++) if (banned(&s, p[k], ban, bans)) p[k--] = p[--m], w[k + 1] = w[m];
                        if (!m) break;
                        for (int k = 0; k < m; k++) w[k] = w[k] * (1 - P_NOISE / 2 + P_NOISE * frnd()) + P_FLAT * frnd();
                        for (int many = 0; many < P_MANY && s.rows == rows && s.goals; many++) {  /* more than one good pair at a time saves work */
                            int pick = -1;
                            float high = many ? P_GRASS * 0.8f : -1e9f;
                            for (int k = 0; k < m; k++) if (w[k] > high) { high = w[k]; pick = k; }
                            if (pick < 0) break;
                            Pair q = p[pick];
                            for (int k = 0; k < m; k++)
                                if (p[k].a == q.a || p[k].b == q.a || p[k].a == q.b || p[k].b == q.b) w[k] = -1e9f;
                            seen[len].a = s.id[q.a]; seen[len].b = s.id[q.b];
                            line[len++] = q;
                            apply(&s, q, hard ? 2 : 1);
                            if (fast < 0 && !wanted(&s)) { fast = len; rest = s.goals; }
                        }
                    }
                    int won = !s.goals;
                    float score = won ? 1.0f - P_LEN * len / (numbers / 2 + 1) : P_LOSS * (1 - (s.goals + P_COME * (s.slimes > 1 ? s.slimes - 1 : 0)) / (root.goals + 1 + P_COME * (root.slimes > 1 ? root.slimes - 1 : 0)));  /* also the slimes that did not even show up */
                    if (hats) { int k = won ? 0 : wanted(&s); score = k ? P_LOSS * (1 - (float)k / hats) : 1 - fast / (numbers / 2 + 1.0f) * 1.0f - P_REST * rest / (root.goals + 1.0f); }
                    games++; wins += won;
                    if (hats && !luck && fast > 0 && fast + P_REST * rest < best_v) {  /* the way to the last full hat */
                        best_v = fast + P_REST * rest; best_n = fast; memcpy(best, line, fast * sizeof(Pair));
                    }
                    if (won && !luck && !hats && len < best_n) { best_n = len; memcpy(best, line, len * sizeof(Pair)); }
                    for (int i = 0; i < depth; i++) {
                        Node *x = &node[path[i]];
                        if (!x->n) x->sum = 0;
                        x->n++; x->sum += score;
                    }
                    for (int i = 0; i < len; i++) { am_n[seen[i].a][seen[i].b]++; am_sum[seen[i].a][seen[i].b] += score; }
                }
            } while ((clock() - start) * 1000.0 / CLOCKS_PER_SEC < until);
            if (!luck && best_n < N) break;
            int pick = 0;
            for (int k = node[top].kid; k; k = node[k].sib) if (node[k].n && (!pick || node[k].n > node[pick].n)) pick = k;
            if (!pick || (turn && node[pick].n < 4)) break;
            answer[out++] = node[pick].p;
            apply(&d, node[pick].p, 0);
            top = pick;
            if (!node[top].kid) expand(&node[top], &d, ban, bans);
            if (!d.goals) break;
        }
        Pair *a = answer;
        if (!luck && best_n < N) { a = best; out = best_n; }
        printf("%d %d %d %d", games, wins, !luck && best_n < N, out);
        for (int i = 0; i < out; i++) printf(" %d %d %d %d", a[i].a / C, a[i].a % C, a[i].b / C, a[i].b % C);
        printf("\n");
        fflush(stdout);
    }
    return 0;
}
