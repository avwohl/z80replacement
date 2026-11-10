/* SPDX-License-Identifier: CERN-OHL-S-2.0
 * Copyright (C) 2026 Aaron Wohl
 *
 * sigroute.c: the grid router of route_signals.py.
 *
 * A negotiated-congestion router (PathFinder) on a raster: 6 routing
 * layers (0 F.Cu, 1 to 4 In2.Cu to In5.Cu (the core), 5 B.Cu) of NX x NY
 * cells.
 * route_signals.py makes the fixed obstacles (with exact geometry), the
 * via sites and the terminals of each net, and calls sr_route() through
 * ctypes.
 *
 * Layer changes:
 *   V4   through via, same cell, an outer layer and any other layer.  It
 *        goes through all layers, also L2 and L7.
 *   V3   buried via L3-L6, same cell, two core layers.  It goes through
 *        all four core layers.
 *   hop  a staggered laser via pair: V1 at cell c (F-L2, or B-L7), a stub
 *        on L2 (L7) and V2 at c + offset (L2-L3, or L7-L6).  Layer 0 to 1
 *        (top hop) or layer 5 to 4 (bottom hop).  8 offsets of 0.35 mm.
 *
 * Cell value of the fixed grids (block, v4, v3, hop):
 *   0   free for each net
 *   n>0 free only for net n (the copper of net n is near, no other net)
 *  -1   blocked
 *
 * A route of a net "claims" the cells near its tracks and vias for the
 * other nets (track_claim: for a track centre, via_claim: for a via
 * centre, hop_claim: for a hop land centre, aux_claim and aux4_claim: on
 * L2/L7, for a hop and for a V4).  A via claims on each layer that it
 * goes through.  A claimed cell is
 * not blocked: it costs the present congestion factor for each claim.
 * After each iteration the claimed cells that a route uses get a history
 * cost.  The iterations stop when no route uses a cell that another net
 * claims.
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

#define NL 6
#define CORE(l) ((l) >= 1 && (l) <= NL - 2)
static const int HDX[8] = {7, -7, 0, 0, 5, 5, -5, -5};
static const int HDY[8] = {0, 0, 7, -7, 5, -5, 5, -5};

typedef struct {
    int nx, ny, ncell;
    const int32_t *block;       /* NL * ncell */
    const int32_t *v4, *v3;     /* ncell */
    const int32_t *hop_t, *hop_b;   /* 8 * ncell: the hop from cell c in direction d */
    const uint8_t *region;      /* ncell: 1 = BGA area (fine rules) */
    const uint8_t *domain;      /* NL * ncell: 1 USB, 2 main, 0 gap */
    float res;
    float lcost[NL];
    float viacost4, viacost3, hopcost;
    float r_tt[2][NL], r_tv[2][NL], r_vt[2][NL], r_vv, r_ut[2][NL], r_aux, r_a4, r_uv, r_uu;
    int32_t *track_claim, *via_claim;   /* NL * ncell */
    int32_t *hop_claim;                 /* NL * ncell: for a hop land centre */
    int32_t *aux_claim;                 /* 2 * ncell: L2, L7; for a hop land or stub */
    int32_t *aux4_claim;                /* 2 * ncell: L2, L7; for a V4 centre */
    float *hist;                        /* NL * ncell */
    int32_t *stamp, stampno;            /* (NL + 4) * ncell */
    float *dist;
    int32_t *prev, *seen, searchno;
    uint8_t *target;                    /* NL * ncell: 1 target, 2 tree */
    int32_t *owner;                     /* NL * ncell: the net index + 1 of a terminal cell */
    int32_t *own_c; int8_t *own_k; int nown;   /* the holes of the net being routed: cell, kind (0 laser, 1 V3, 2 V4) */
    int cur;                            /* the net index + 1 of the search */
    int hard;                           /* 1: a claimed cell is blocked (the final pass) */
} R;

/* ------------------------------------------------------------------ heap */
typedef struct { float f; int32_t node; } HE;
static HE *heap; static int hn, hcap;
static void hpush(float f, int32_t node) {
    if (hn == hcap) { hcap = hcap ? hcap * 2 : 1 << 16; heap = realloc(heap, hcap * sizeof(HE)); }
    int i = hn++;
    while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= f) break; heap[i] = heap[p]; i = p; }
    heap[i].f = f; heap[i].node = node;
}
static HE hpop(void) {
    HE top = heap[0], last = heap[--hn];
    int i = 0;
    for (;;) {
        int c = 2 * i + 1;
        if (c >= hn) break;
        if (c + 1 < hn && heap[c + 1].f < heap[c].f) c++;
        if (heap[c].f >= last.f) break;
        heap[i] = heap[c]; i = c;
    }
    if (hn) heap[i] = last;
    return top;
}

/* ------------------------------------------------------------------ claims */
/* grid layer gl of a claim grid; stamp layer sl: 0 .. NL-1 the routing
 * layers, NL + 0/1 aux_claim, NL + 2/3 aux4_claim */
static void claim_disc(R *r, int32_t *grid, int gl, int sl, int cx, int cy, float radf, int delta) {
    int rad = (int)radf;
    float r2 = radf * radf - 1e-4f;
    for (int dy = -rad; dy <= rad; dy++) {
        int y = cy + dy;
        if (y < 0 || y >= r->ny) continue;
        for (int dx = -rad; dx <= rad; dx++) {
            int x = cx + dx;
            if (x < 0 || x >= r->nx || dx * dx + dy * dy > r2) continue;
            int64_t c = (int64_t)y * r->nx + x;
            int64_t ks = (int64_t)sl * r->ncell + c;
            if (r->stamp[ks] == r->stampno) continue;   /* once for each net */
            r->stamp[ks] = r->stampno;
            grid[(int64_t)gl * r->ncell + c] += delta;
        }
    }
}

/* the kind of node i of a route (with -1 separators): 0 track, 1 via
 * (V3/V4: a neighbour on the same cell), 2 hop end (a neighbour on another
 * layer and another cell) */
static int kind(R *r, const int32_t *nodes, int n, int i, int *other) {
    int32_t k = nodes[i];
    int l = k / r->ncell, c = k % r->ncell;
    for (int s = -1; s <= 1; s += 2) {
        int j = i + s;
        if (j < 0 || j >= n || nodes[j] < 0) continue;
        int lj = nodes[j] / r->ncell, cj = nodes[j] % r->ncell;
        if (lj == l) continue;
        if (other) *other = nodes[j];
        return cj == c ? 1 : 2;
    }
    return 0;
}

/* the layers lo .. hi of a via between layers la and lb: V3 between two
 * core layers, else V4 */
static void vspan(int la, int lb, int *lo, int *hi) {
    if (CORE(la) && CORE(lb)) { *lo = 1; *hi = NL - 2; }
    else { *lo = 0; *hi = NL - 1; }
}

/* the side of a hop node: 0 top (L2), 1 bottom (L7) */
static inline int hop_aux(int l) { return (l == 0 || l == 1) ? 0 : 1; }

/* The spacing of the holes of one net (the dru: hole to hole 0.25 mm; no
 * hole on another hole).  A V3 or V4 on a hole of the same kind is one via
 * that two paths share. */
#define HOLE_GAP 0.25f      /* the least distance from hole edge to hole edge, mm */
#define HOLE_BIG 0.15f      /* the drill of a V3 and a V4 (V_HOLE), mm */
#define HOLE_LASER 0.10f    /* the drill of a laser via, mm */
#define CHAIN 12            /* the nodes of the search path that are tested */
static int pair_bad(R *r, int ca, int ka, int cb, int kb) {
    if (ka > 0 && ka == kb && ca == cb) return 0;      /* the same via, shared */
    int dx = ca % r->nx - cb % r->nx, dy = ca / r->nx - cb / r->nx;
    float need = (HOLE_GAP + ((ka ? HOLE_BIG : HOLE_LASER) + (kb ? HOLE_BIG : HOLE_LASER)) / 2) / r->res;
    return (float)(dx * dx + dy * dy) < need * need - 1e-3f;
}
/* the holes of the via or hop between node j and its predecessor p */
static int holes_of(R *r, int32_t j, int32_t p, int *hc, int *hk) {
    int lj = j / r->ncell, lp = p / r->ncell, cj = j % r->ncell, cp = p % r->ncell;
    if (lj == lp) return 0;
    if (cj == cp) {
        int lo, hi;
        vspan(lj, lp, &lo, &hi);
        hc[0] = cj; hk[0] = (lo == 0 || hi == NL - 1) ? 2 : 1;
        return 1;
    }
    hc[0] = cj; hk[0] = 0; hc[1] = cp; hk[1] = 0;
    return 2;
}
/* 1 if a new hole (cell cc[b], kind ck[b]) is too near a hole of this net:
 * the holes of the paths that are made and of the search path to node k */
static int own_clash(R *r, int32_t k, const int *cc, const int *ck, int n) {
    for (int a = 0; a < r->nown; a++)
        for (int b = 0; b < n; b++)
            if (pair_bad(r, r->own_c[a], r->own_k[a], cc[b], ck[b])) return 1;
    int32_t j = k;
    for (int s = 0; s < CHAIN && j >= 0 && r->prev[j] >= 0; s++) {
        int hc[2], hk[2], nh = holes_of(r, j, r->prev[j], hc, hk);
        for (int a = 0; a < nh; a++)
            for (int b = 0; b < n; b++)
                if (pair_bad(r, hc[a], hk[a], cc[b], ck[b])) return 1;
        j = r->prev[j];
    }
    return 0;
}

static void claims(R *r, const int32_t *nodes, int n, int delta) {
    /* four passes, each with its own stamp: track, via, aux, hop claims */
    for (int pass = 0; pass < 4; pass++) {
        r->stampno++;
        for (int i = 0; i < n; i++) {
            if (nodes[i] < 0) continue;
            int l = nodes[i] / r->ncell, c = nodes[i] % r->ncell, x = c % r->nx, y = c / r->nx;
            int rg = r->region[c], other = -1;
            int kd = kind(r, nodes, n, i, &other);
            int lo = l, hi = l;
            if (kd == 1) vspan(l, other / r->ncell, &lo, &hi);
            if (pass == 0) {
                for (int q = lo; q <= hi; q++) {
                    float rad = kd == 1 ? r->r_vt[rg][q] : kd == 2 ? r->r_ut[rg][q] : r->r_tt[rg][q];
                    claim_disc(r, r->track_claim, q, q, x, y, rad, delta);
                }
            } else if (pass == 1) {
                float rad = kd == 0 ? r->r_tv[rg][l] : kd == 1 ? r->r_vv : r->r_uv;
                for (int q = lo; q <= hi; q++)
                    claim_disc(r, r->via_claim, q, q, x, y, rad, delta);
            } else if (pass == 2) {
                if (kd == 2) {
                    /* the land and the middle of the stub */
                    int aux = hop_aux(l), oc = other % r->ncell;
                    int mx = (x + oc % r->nx) / 2, my = (y + oc / r->nx) / 2;
                    claim_disc(r, r->aux_claim, aux, NL + aux, x, y, r->r_aux, delta);
                    claim_disc(r, r->aux_claim, aux, NL + aux, mx, my, r->r_aux, delta);
                    claim_disc(r, r->aux4_claim, aux, NL + 2 + aux, x, y, r->r_a4, delta);
                    claim_disc(r, r->aux4_claim, aux, NL + 2 + aux, mx, my, r->r_a4, delta);
                } else if (kd == 1 && lo == 0) {
                    /* a V4 goes through L2 and L7 */
                    for (int aux = 0; aux < 2; aux++)
                        claim_disc(r, r->aux_claim, aux, NL + aux, x, y, r->r_a4, delta);
                }
            } else {
                /* the claims for a hop land: a track r_ut, a via r_uv, a hop r_uu */
                for (int q = lo; q <= hi; q++) {
                    float rad = kd == 0 ? r->r_ut[rg][q] : kd == 1 ? r->r_uv : r->r_uu;
                    claim_disc(r, r->hop_claim, q, q, x, y, rad, delta);
                }
            }
        }
    }
}

/* ------------------------------------------------------------------ search */
static const int DX[8] = {1, -1, 0, 0, 1, 1, -1, -1};
static const int DY[8] = {0, 0, 1, -1, 1, -1, 1, -1};

static inline int usable(R *r, int l, int c, int net, int dom) {
    int32_t b = r->block[(int64_t)l * r->ncell + c];
    if (b != 0 && b != net) return 0;
    return r->domain[(int64_t)l * r->ncell + c] == dom;
}

static inline int site_ok(const int32_t *site, int64_t k, int net) {
    int32_t s = site[k];
    return s == 0 || s == net;
}

static inline void relax(R *r, int32_t from, int64_t nk, float nd) {
    if (r->seen[nk] != r->searchno || nd < r->dist[nk]) {
        r->seen[nk] = r->searchno; r->dist[nk] = nd; r->prev[nk] = from;
        hpush(nd, (int32_t)nk);
    }
}

static int search(R *r, int net, int dom, float pres, int x0, int y0, int x1, int y1,
                  const int32_t *tree, int ntree) {
    r->searchno++;
    hn = 0;
    for (int i = 0; i < ntree; i++) {
        int32_t k = tree[i];
        r->seen[k] = r->searchno; r->dist[k] = 0; r->prev[k] = -1;
        hpush(0, k);
    }
    while (hn) {
        HE e = hpop();
        int32_t k = e.node;
        if (e.f > r->dist[k]) continue;
        if (r->target[k] == 1) return k;
        int l = k / r->ncell, c = k % r->ncell, x = c % r->nx, y = c / r->nx;
        float d = r->dist[k];
        for (int dir = 0; dir < 8; dir++) {
            int nx = x + DX[dir], ny = y + DY[dir];
            if (nx < x0 || nx > x1 || ny < y0 || ny > y1) continue;
            int nc = ny * r->nx + nx;
            if (!usable(r, l, nc, net, dom)) continue;
            if (dir >= 4 && !usable(r, l, y * r->nx + nx, net, dom) && !usable(r, l, ny * r->nx + x, net, dom))
                continue;
            int64_t nk = (int64_t)l * r->ncell + nc;
            float step = (dir < 4 ? 1.0f : 1.41421356f) * r->res * r->lcost[l];
            /* a terminal cell is copper of the net: no congestion there */
            int own = r->owner[nk] == r->cur;
            if (r->hard && !own && r->track_claim[nk] > 0) continue;
            float cl = own ? 0 : pres * r->track_claim[nk];
            relax(r, k, nk, d + step * (1.0f + r->hist[nk] + cl));
        }
        /* V3 between two core layers, V4 between an outer layer and any
         * other layer */
        int v4ok = site_ok(r->v4, c, net);
        int v3ok = site_ok(r->v3, c, net) && CORE(l);
        if (v4ok || v3ok) {
            for (int nl = 0; nl < NL; nl++) {
                if (nl == l) continue;
                int is3 = CORE(l) && CORE(nl);
                if (is3 ? !v3ok : !v4ok) continue;
                if (!usable(r, nl, c, net, dom)) continue;
                int lo, hi;
                vspan(l, nl, &lo, &hi);
                int all = 1;
                for (int q = lo; q <= hi; q++)
                    if (r->domain[(int64_t)q * r->ncell + c] != dom) { all = 0; break; }
                if (!all) continue;
                { int cc = c, ck = (lo == 0 || hi == NL - 1) ? 2 : 1; if (own_clash(r, k, &cc, &ck, 1)) continue; }
                float vc = 0, hc = 0;
                for (int q = lo; q <= hi; q++) {
                    vc += r->via_claim[(int64_t)q * r->ncell + c];
                    hc += r->hist[(int64_t)q * r->ncell + c];
                }
                if (!is3) vc += r->aux4_claim[c] + r->aux4_claim[r->ncell + c];
                if (r->hard && vc > 0) continue;
                vc += hc;
                relax(r, k, (int64_t)nl * r->ncell + c, d + (is3 ? r->viacost3 : r->viacost4) * (1.0f + pres * vc));
            }
        }
        /* hops: F (0) <-> L3 (1) with hop_t, B (NL-1) <-> L6 (NL-2) with hop_b */
        if (!(l == 0 || l == 1 || l == NL - 2 || l == NL - 1)) continue;
        const int32_t *hs = (l == 0 || l == 1) ? r->hop_t : r->hop_b;
        int far = (l == 0) ? 1 : (l == 1) ? 0 : (l == NL - 1) ? NL - 2 : NL - 1;
        int from_v1 = (l == 0 || l == NL - 1);     /* this node is the V1 end */
        int aux = hop_aux(l);
        for (int dd = 0; dd < 8; dd++) {
            int sx = from_v1 ? HDX[dd] : -HDX[dd], sy = from_v1 ? HDY[dd] : -HDY[dd];
            int ox = x + sx, oy = y + sy;
            if (ox < x0 || ox > x1 || oy < y0 || oy > y1) continue;
            int oc = oy * r->nx + ox;
            int v1c = from_v1 ? c : oc;            /* the cell of V1 */
            if (!site_ok(hs, (int64_t)dd * r->ncell + v1c, net)) continue;
            if (!usable(r, far, oc, net, dom)) continue;
            { int cc[2] = {c, oc}, ck[2] = {0, 0}; if (own_clash(r, k, cc, ck, 2)) continue; }
            int mc = ((y + oy) / 2) * r->nx + (x + ox) / 2;    /* the middle of the stub */
            float vc = r->hop_claim[(int64_t)l * r->ncell + c] + r->hop_claim[(int64_t)far * r->ncell + oc]
                     + r->aux_claim[(int64_t)aux * r->ncell + c] + r->aux_claim[(int64_t)aux * r->ncell + oc]
                     + r->aux_claim[(int64_t)aux * r->ncell + mc];
            if (r->hard && vc > 0) continue;
            vc += r->hist[(int64_t)l * r->ncell + c] + r->hist[(int64_t)far * r->ncell + oc];
            relax(r, k, (int64_t)far * r->ncell + oc, d + r->hopcost * (1.0f + pres * vc));
        }
    }
    return -1;
}

/* Route net i: a tree that joins its components.  The route (with -1
 * between the paths) goes to *route, and its claims are made.  Returns 1 if
 * all components are joined. */
static int route_net(R *r, int i, const int32_t *net_id, const int32_t *net_dom, const int32_t *net_comp,
                     const int32_t *comp_off, const int32_t *term, float pres, float bbox_margin,
                     int32_t *tree, int32_t *path, int32_t **route, int *rlen) {
    int nx = r->nx, ny = r->ny;
    float res = r->res;
    int net = net_id[i], dom = net_dom[i];
    r->cur = i + 1;
    r->nown = 0;
    int c0 = net_comp[i], c1 = net_comp[i + 1];
    int x0 = nx, y0 = ny, x1 = -1, y1 = -1;
    for (int j = comp_off[c0]; j < comp_off[c1]; j++) {
        int c = term[j] % r->ncell, x = c % nx, y = c / nx;
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
    }
    int m = (int)(bbox_margin / res);
    x0 = x0 - m < 0 ? 0 : x0 - m; y0 = y0 - m < 0 ? 0 : y0 - m;
    x1 = x1 + m >= nx ? nx - 1 : x1 + m; y1 = y1 + m >= ny ? ny - 1 : y1 + m;
    int ntree = 0;
    for (int j = comp_off[c0]; j < comp_off[c0 + 1]; j++) { tree[ntree++] = term[j]; r->target[term[j]] = 2; }
    for (int cc = c0 + 1; cc < c1; cc++)
        for (int j = comp_off[cc]; j < comp_off[cc + 1]; j++) if (r->target[term[j]] != 2) r->target[term[j]] = 1;
    int npath = 0, left = c1 - c0 - 1, ok = 1;
    while (left > 0) {
        int end = search(r, net, dom, pres, x0, y0, x1, y1, tree, ntree);
        if (end < 0) { ok = 0; break; }
        int start = npath;
        for (int32_t k = end; k >= 0; k = r->prev[k]) {
            path[npath++] = k;
            if (r->target[k] == 2) break;
        }
        for (int a = start, b = npath - 1; a < b; a++, b--) { int32_t t = path[a]; path[a] = path[b]; path[b] = t; }
        for (int a = start; a + 1 < npath; a++) {
            int hc[2], hk[2], nh = holes_of(r, path[a + 1], path[a], hc, hk);
            for (int h = 0; h < nh && r->nown < 4096; h++) { r->own_c[r->nown] = hc[h]; r->own_k[r->nown++] = (int8_t)hk[h]; }
        }
        path[npath++] = -1;
        for (int a = start; a < npath - 1; a++) if (r->target[path[a]] != 2) { r->target[path[a]] = 2; tree[ntree++] = path[a]; }
        for (int cc = c0 + 1; cc < c1; cc++) {
            int hit = 0;
            for (int j = comp_off[cc]; j < comp_off[cc + 1] && !hit; j++) if (term[j] == end) hit = 1;
            if (!hit) continue;
            for (int j = comp_off[cc]; j < comp_off[cc + 1]; j++)
                if (r->target[term[j]] != 2) { r->target[term[j]] = 2; tree[ntree++] = term[j]; }
            left--;
        }
    }
    for (int j = 0; j < ntree; j++) r->target[tree[j]] = 0;
    for (int j = comp_off[c0]; j < comp_off[c1]; j++) r->target[term[j]] = 0;
    *route = NULL; *rlen = 0;
    if (npath) {
        *route = malloc(npath * 4); memcpy(*route, path, npath * 4); *rlen = npath;
        claims(r, *route, npath, +1);
    }
    return ok;
}

/* ------------------------------------------------------------------ API */
/*
 * Terminals: for net i (0 .. nnets-1), its components are net_comp[i] ..
 * net_comp[i+1] - 1; component j has the nodes term[comp_off[j] .. comp_off[j+1]-1].
 * net_id[i] is the value of the net in the grids, net_dom[i] its domain.
 * Radii in cells, [region][layer].
 * Output: out_nodes (capacity out_cap, -1 between the paths), out_net_off[nnets+1];
 * return: the number of nets with conflicts (0 = success), or -1 if out_cap
 * is too small.  fail[i] = 1 if net i has an unconnected component.
 */
EXPORT int sr_route(int nx, int ny, float res,
                    const int32_t *block, const int32_t *v4, const int32_t *v3,
                    const int32_t *hop_t, const int32_t *hop_b,
                    const uint8_t *region, const uint8_t *domain,
                    const float *lcost, float viacost4, float viacost3, float hopcost,
                    const float *r_tt, const float *r_tv, const float *r_vt, float r_vv,
                    const float *r_ut, float r_aux, float r_a4, float r_uv, float r_uu,
                    int nnets, const int32_t *net_id, const int32_t *net_dom, const int32_t *net_comp,
                    const int32_t *comp_off, const int32_t *term,
                    int maxit, float pres0, float pres_mul, float hist_add, float bbox_margin,
                    int32_t *out_nodes, int out_cap, int32_t *out_net_off, int32_t *fail,
                    int32_t *log_conflicts, int32_t *conf_out, int conf_cap)
{
    R rr, *r = &rr;
    memset(r, 0, sizeof *r);
    r->nx = nx; r->ny = ny; r->ncell = nx * ny; r->res = res;
    r->block = block; r->v4 = v4; r->v3 = v3; r->hop_t = hop_t; r->hop_b = hop_b;
    r->region = region; r->domain = domain;
    for (int l = 0; l < NL; l++) r->lcost[l] = lcost[l];
    r->viacost4 = viacost4; r->viacost3 = viacost3; r->hopcost = hopcost;
    for (int g = 0; g < 2; g++)
        for (int l = 0; l < NL; l++) {
            r->r_tt[g][l] = r_tt[g * NL + l]; r->r_tv[g][l] = r_tv[g * NL + l];
            r->r_vt[g][l] = r_vt[g * NL + l]; r->r_ut[g][l] = r_ut[g * NL + l];
        }
    r->r_vv = r_vv; r->r_aux = r_aux; r->r_a4 = r_a4; r->r_uv = r_uv; r->r_uu = r_uu;
    size_t N = (size_t)NL * r->ncell;
    r->track_claim = calloc(N, 4); r->via_claim = calloc(N, 4); r->hop_claim = calloc(N, 4); r->aux_claim = calloc(2 * (size_t)r->ncell, 4);
    r->aux4_claim = calloc(2 * (size_t)r->ncell, 4);
    r->hist = calloc(N, 4); r->stamp = calloc(N + 4 * (size_t)r->ncell, 4);
    r->dist = calloc(N, 4); r->prev = calloc(N, 4); r->seen = calloc(N, 4);
    r->target = calloc(N, 1);
    r->owner = calloc(N, 4);
    r->own_c = malloc(4096 * 4); r->own_k = malloc(4096);
    for (int i = 0; i < nnets; i++)
        for (int j = comp_off[net_comp[i]]; j < comp_off[net_comp[i + 1]]; j++) r->owner[term[j]] = i + 1;

    int32_t **route = calloc(nnets, sizeof *route);
    int *rlen = calloc(nnets, sizeof *rlen);
    int *conf = calloc(nnets, sizeof *conf);
    int32_t *tree = malloc(N * 4);
    int32_t *path = malloc((size_t)1 << 24);
    int conflicts = 0;
    float pres = pres0;

    for (int it = 0; it < maxit; it++) {
        for (int i = 0; i < nnets; i++) {
            /* PathFinder: each net, also a net without a conflict, so that it
             * can move out of the way */
            if (route[i]) { claims(r, route[i], rlen[i], -1); free(route[i]); route[i] = NULL; rlen[i] = 0; }
            fail[i] = !route_net(r, i, net_id, net_dom, net_comp, comp_off, term, pres, bbox_margin,
                                 tree, path, &route[i], &rlen[i]);
        }
        /* conflicts: a route node that another net claims */
        conflicts = 0;
        int nco = 0;
        for (int i = 0; i < nnets; i++) {
            conf[i] = 0;
            if (!route[i]) continue;
            claims(r, route[i], rlen[i], -1);
            for (int a = 0; a < rlen[i]; a++) {
                int32_t k = route[i][a];
                if (k < 0 || r->owner[k] == i + 1) continue;     /* own terminal copper */
                int l = k / r->ncell, c = k % r->ncell, other = -1;
                int kd = kind(r, route[i], rlen[i], a, &other);
                int bad = 0;
                if (kd == 0) bad = r->track_claim[k] > 0;
                else if (kd == 1) {
                    int lo, hi;
                    vspan(l, other / r->ncell, &lo, &hi);
                    for (int q = lo; q <= hi; q++) bad |= r->via_claim[(int64_t)q * r->ncell + c] > 0;
                    if (lo == 0) bad |= r->aux4_claim[c] > 0 || r->aux4_claim[r->ncell + c] > 0;
                } else {
                    int aux = hop_aux(l), oc = other % r->ncell;
                    int mc = ((c / r->nx + oc / r->nx) / 2) * r->nx + (c % r->nx + oc % r->nx) / 2;
                    bad = r->hop_claim[k] > 0 || r->aux_claim[(int64_t)aux * r->ncell + c] > 0
                          || r->aux_claim[(int64_t)aux * r->ncell + mc] > 0;
                }
                if (bad) {
                    conf[i]++; r->hist[k] += hist_add;
                    if (nco < conf_cap) { conf_out[3 * nco] = i; conf_out[3 * nco + 1] = k; conf_out[3 * nco + 2] = kd; nco++; }
                }
            }
            claims(r, route[i], rlen[i], +1);
            if (conf[i]) conflicts++;
        }
        int nfail = 0;
        for (int i = 0; i < nnets; i++) nfail += fail[i];
        log_conflicts[2 * it] = conflicts; log_conflicts[2 * it + 1] = nfail * 1000000 + nco;
        if (nco < conf_cap) conf_out[3 * nco] = -1;
        if (conflicts == 0 && nfail == 0) break;
        pres *= pres_mul;
    }
    /* The final pass: each net with a conflict again, with the cells that
     * another net claims blocked.  A net then has a legal route, or it is
     * open (fail). */
    if (conflicts) {
        for (int i = 0; i < nnets; i++)
            if (conf[i] && route[i]) { claims(r, route[i], rlen[i], -1); free(route[i]); route[i] = NULL; rlen[i] = 0; }
        r->hard = 1;
        for (int i = 0; i < nnets; i++) {
            if (!conf[i]) continue;
            int ok = route_net(r, i, net_id, net_dom, net_comp, comp_off, term, pres, bbox_margin,
                               tree, path, &route[i], &rlen[i]);
            if (!ok && route[i]) { claims(r, route[i], rlen[i], -1); free(route[i]); route[i] = NULL; rlen[i] = 0; }
            fail[i] = !ok;
        }
        r->hard = 0;
        conflicts = 0;
    }
    int n = 0, over = 0;
    for (int i = 0; i < nnets; i++) {
        out_net_off[i] = n;
        for (int a = 0; a < rlen[i]; a++) { if (n < out_cap) out_nodes[n] = route[i][a]; else over = 1; n++; }
    }
    out_net_off[nnets] = n;
    for (int i = 0; i < nnets; i++) free(route[i]);
    free(route); free(rlen); free(conf); free(tree); free(path);
    free(r->track_claim); free(r->via_claim); free(r->hop_claim); free(r->aux_claim); free(r->aux4_claim); free(r->hist); free(r->stamp);
    free(r->dist); free(r->prev); free(r->seen); free(r->target); free(r->owner); free(r->own_c); free(r->own_k);
    return over ? -1 : conflicts;
}
