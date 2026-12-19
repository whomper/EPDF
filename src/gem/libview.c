/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * libview.c - the Library window (option B; its screens decided 3 Dec
 * 2026, every recommendation taken; docs/LIBRARY.md), in epdflib.ovl: Find
 * at the top (titles as typed; with "Titles and text" the pages' text on
 * Return), the folders at the left (All documents, Recent, the Library's
 * folder tree, Trash), the documents at the right in columns (Name, Pages,
 * Size, Added, State: listview.c), the status line at the foot. Its lists
 * come 50 rows at a time over the session's own stack in the main loop's
 * turns (libcli.c's lib_w_*): the window never waits on the Pi.
 *
 * A double click or Return opens the copy made for this Atari (EPDF's
 * lib_open_doc, as the file dialog's Library place); a find's line opens
 * the document at its page. The right button: Open, Open the original,
 * Make it for this Atari, Move to the Trash; in the Trash, Put back and
 * Empty the Trash. Store document... (^T, or a PDF dropped on the window)
 * asks for the name, the folder and the two ticks, and EPDF stores it.
 *
 * The folders are a tree (decided 13 Dec 2026): each folder under its
 * parent, indented, with an arrow that opens or closes it (a click on the
 * arrow, or Right and Left); at first the top level only. A folder's
 * sub-folders are asked of the Pi when it is first opened. The right button
 * on a folder: New folder..., Rename..., Move to..., Move to the Trash; a
 * folder dragged onto another moves into it.
 *
 * Everything here draws in the system font (font_sys_push), as the
 * family's dialogs and lists do, whatever font the documents are read in.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tos.h"
#include "gem.h"
#include "plat.h"
#include "ctime.h"
#include "gemui.h"
#include "panebar.h"
#include "popup.h"
#include "alert.h"
#include "field.h"
#include "dlgbuild.h"
#include "dialog.h"
#include "charset.h"
#include "libcli.h"
#include "libname.h"
#include "listview.h"
#include "winset.h"
#include "libview.h"

void log_event(const char *what, const char *a, const char *b);	/* (epdf.c's) */

#define KIND (NAME | CLOSER | FULLER | MOVER | INFO | SIZER)
#define FOLD_W 16		/* the folders' column at first, in cells */
#define FOLD_MIN 8		/* ... dragged no narrower */
#define LIST_MIN 30		/* ... nor the list narrower than this */
#define FIND_N 64

/* a row of the list */
enum { R_DOC, R_SNIP, R_TRASH };
typedef struct {
	char *path;		/* the dialog's form ("LIB:\Manuals\x.pdf"); a trash item's own name */
	char disp[48];		/* its name as shown (the Atari's set, reading order) */
	char *snip;		/* a find's words round its page (R_SNIP), the Atari's set */
	long size, id;
	CTIME added;
	short pages, state, kind, page, word;
} LROW;

static short wh = -1;			/* the window, -1 none */
static GRECT work;
static LISTVIEW lv;
static LROW *rows;
static long nrows, caprows, total, ready;
static int more;			/* rows still to come (total > nrows) */

/* the folders' rows: All documents, Recent, the tree's shown folders, Trash */
#define F_ALL 0
#define F_RECENT 1
#define FN_MOST 200		/* the tree's folders known at most */
#define FQ_MOST 24		/* folders waiting to be listed */
typedef struct {
	char *path;		/* from the top in the dialog's form, UTF-8 ("Projects\2026") */
	char disp[40];		/* its own name as shown (the Atari's set, reading order) */
	unsigned char depth;	/* 0 the top level */
	unsigned char open;	/* its sub-folders shown */
	unsigned char listed;	/* its sub-folders asked of the Pi */
	unsigned char kids;	/* ... and how many came (FN_MOST bounds them), or a peek's count */
	unsigned char peeked;	/* kids counted by a quiet listing, the sub-folders not taken in */
	unsigned char tried;	/* that quiet listing asked (once) */
	unsigned char stale;	/* the count to be had again (a change there) */
} FNODE;
static FNODE *fn;			/* the tree, each folder before its sub-folders */
static int nfn;
static short *fvis;			/* the shown folders (fn's indices), nfolds of them */
static int nfolds, fcur, ftop;
static char cur_fold[260];		/* the chosen folder's path, "" when it isn't a folder */
static char *fq[FQ_MOST];		/* folders to list ("" the top), the first next */
static int nfq;
static char *reo[64];			/* folders open before their parent was listed again */
static int nreo;
static char *pend[128];			/* a folder listing's sub-folders as they come */
static int npend;
static char listing[260];		/* the folder being listed */
static int listing_on, tree_first = 1;
static int peeking, peek_n;		/* the listing under way only counts a folder's sub-folders */
static PANEBAR fbar;			/* the folders' column's bar, while its rows don't all fit */
static int fold_w = FOLD_W;		/* the folders' column, in cells (its separator dragged: LIBFOLDERS=) */

static char find[FIND_N + 1], asked[FIND_N + 1];
static LFIELD ff;
static int find_text;			/* 0 Titles, 1 Titles and text */
static int searched;			/* the list is a text find's */
static unsigned long find_at;		/* the find to ask, 300 ms after the last key; 0 none */
static int sort_col = 0, sort_rev;
static int focus_folds;			/* the keys' pane: 0 the list, 1 the folders */

/* the request under way and the next one */
static LIBW req;
static int req_on, want_list, want_from;
#define want_folders (nfq > 0)
static char req_path[260], req_words[260];	/* (a find's words, at most 3 * FIND_N; RENAME's new path) */
static char renamed[96];		/* the status line once a rename or move is done */
/* a folder's own change under way (its end lists its parents again) */
enum { FO_NONE, FO_NEW, FO_MOVE, FO_TRASH };
static int fold_op, ask_dir;
static char op_from[260], op_to[260];
static char drop_from[260], drop_into[260];
static int drop_on, drop_to;	/* the folders' paths (from the top, "Projects\\2026") */

static char status[96];
static unsigned long status_at;
static int busy_shown;			/* the status line shows a job's progress */
static int loading_on;			/* the status line says what is being loaded */
static char loading_was[96];		/* ... and what it said before */
static char wait_path[260];		/* the folder opened whose sub-folders are coming */
static char stored_path[260];		/* a store under way (Store document...) */
static int store_later, store_drop_local;
static char store_local[200];

static void redraw(const GRECT *r);

/* ---- the parts' places (work area) ---- */

static short find_h(void)
{
	return ch + 8;
}

static short status_h(void)
{
	return ch + 5;
}

static void part_find(GRECT *r)
{
	r->x = work.x;
	r->y = work.y;
	r->w = work.w;
	r->h = find_h();
}

static void part_folds(GRECT *r)
{
	r->x = work.x;
	r->y = work.y + find_h();
	r->w = fold_w * cw + cw;
	r->h = work.h - find_h() - status_h();
}

static void part_list(GRECT *r)
{
	GRECT f;

	part_folds(&f);
	r->x = f.x + f.w + 1;
	r->y = f.y;
	r->w = work.x + work.w - r->x;
	r->h = f.h;
}

static void part_status(GRECT *r)
{
	r->x = work.x;
	r->y = work.y + work.h - status_h();
	r->w = work.w;
	r->h = status_h();
}

/* the find field's box and the mode button's */
static void find_box(GRECT *b)
{
	b->x = work.x + 6 * cw;
	b->y = work.y + 3;
	b->w = 26 * cw + 4;
	b->h = ch + 2;
}

static void mode_box(GRECT *b)
{
	GRECT f;

	find_box(&f);
	b->x = f.x + f.w + 2 * cw;
	b->y = f.y;
	b->w = 18 * cw;
	b->h = f.h;
}

static int inside(const GRECT *r, short x, short y)
{
	return x >= r->x && y >= r->y && x < r->x + r->w && y < r->y + r->h;
}

static int isect(GRECT *a, const GRECT *b)
{
	short x2 = a->x + a->w, y2 = a->y + a->h;

	if (a->x < b->x)
		a->x = b->x;
	if (a->y < b->y)
		a->y = b->y;
	if (x2 > b->x + b->w)
		x2 = b->x + b->w;
	if (y2 > b->y + b->h)
		y2 = b->y + b->h;
	a->w = x2 - a->x;
	a->h = y2 - a->y;
	return a->w > 0 && a->h > 0;
}

/* ---- the list's cells ---- */

static const LVCOL cols[] = {
	{ "Name", 0, 0, 0 }, { "Pages", 5, 1, 30 }, { "Size", 7, 1, 38 }, { "Added", 8, 0, 44 }, { "State", 12, 0, 50 }
};
static const short col_by[] = { REPO_BY_NAME, REPO_BY_PAGES, REPO_BY_SIZE, REPO_BY_ADDED, REPO_BY_STATE };

static void size_str(long n, char *out, int size)
{
	if (n < 0)
		out[0] = 0;
	else if (n < 1024L * 1024)
		snprintf(out, (size_t)size, "%ld KB", (n + 1023) / 1024);
	else if (n < 100L * 1024 * 1024)
		snprintf(out, (size_t)size, "%ld.%ld MB", n / (1024L * 1024), (n % (1024L * 1024)) * 10 / (1024L * 1024));
	else
		snprintf(out, (size_t)size, "%ld MB", (n + 512L * 1024) / (1024L * 1024));
}

static void cell(void *u, long i, int k, char *out, int n, short *fl)
{
	LROW *r = &rows[i];

	(void)u;
	if (r->kind == R_SNIP) {
		if (k == 0) {
			snprintf(out, (size_t)n, "p %d: \"%s\"", r->page, r->snip ? r->snip : "");
			*fl = LV_SPAN | LV_DIM;
		}
		return;
	}
	switch (k) {
	case 0:
		snprintf(out, (size_t)n, "%s", r->disp);
		break;
	case 1:
		if (r->pages > 0)
			snprintf(out, (size_t)n, "%d", r->pages);
		break;
	case 2:
		size_str(r->size, out, n);
		break;
	case 3:
		if (r->added != CT_NONE) {
			DT d;

			ct_split(r->added, &d);
			snprintf(out, (size_t)n, "%02d.%02d.%02d", d.day, d.mon, d.year % 100);
		}
		break;
	case 4:
		if (r->kind == R_TRASH)
			break;
		if (r->state == -1)
			snprintf(out, (size_t)n, "sending");
		else if (r->state == REPO_ST_READY)
			snprintf(out, (size_t)n, "ready");
		else if (r->state == REPO_ST_MAKING)
			snprintf(out, (size_t)n, "making");
		else if (r->state == REPO_ST_LOCKED)
			snprintf(out, (size_t)n, "locked");
		else if (r->word)
			snprintf(out, (size_t)n, "Word");
		else
			snprintf(out, (size_t)n, "not made yet");
		break;
	}
}

static void lv_redraw(void *u, const GRECT *r)
{
	(void)u;
	redraw(r);
}

/* ---- the rows ---- */

static void rows_free(void)
{
	long i;

	for (i = 0; i < nrows; i++) {
		free(rows[i].path);
		free(rows[i].snip);
	}
	nrows = 0;
}

/* a list asked from its start replaces the rows shown: they stay until its
   first row comes (no empty list while the Pi answers), or its end if none */
static int fresh;

static LROW *row_new(void)
{
	LROW *r;

	if (fresh) {
		fresh = 0;
		rows_free();
	}

	if (nrows >= caprows) {
		long c = caprows ? caprows * 2 : 64;
		LROW *n = realloc(rows, (size_t)c * sizeof *rows);

		if (!n)
			return NULL;
		rows = n;
		caprows = c;
	}
	r = &rows[nrows];
	memset(r, 0, sizeof *r);
	r->added = CT_NONE;
	return r;
}

/* the shown name: the last part, without ".pdf", in reading order */
static void shown(const char *utf8_path, char *out, int n)
{
	const char *b = strrchr(utf8_path, '/');
	char t[160];
	size_t k;

	snprintf(t, sizeof t, "%s", b ? b + 1 : utf8_path);
	k = strlen(t);
	if (k > 4 && !strcasecmp(t + k - 4, ".pdf"))
		t[k - 4] = 0;
	lib_name_shown(t, out, n);
}

/* the dialog's form of a path under the folder asked ("LIB:\Manuals\x.pdf") */
static char *dialog_path(const char *dir, const char *rel)
{
	size_t n = strlen(dir) + strlen(rel) + 8;
	char *p = malloc(n), *s;

	if (!p)
		return NULL;
	snprintf(p, n, "LIB:%s%s%s", dir, dir[0] && dir[strlen(dir) - 1] == '\\' ? "" : "\\", rel[0] == '/' ? rel + 1 : rel);
	for (s = p + 4; *s; s++)
		if (*s == '/')
			*s = '\\';
	return p;
}

static void got_ent(const REPO_ENT *e, void *u)
{
	LROW *r;

	(void)u;
	if (e->dir || e->id <= 0)
		return;
	if (!(r = row_new()))
		return;
	r->path = dialog_path(req_path, e->name);
	shown(e->name, r->disp, sizeof r->disp);
	r->size = e->size;
	r->id = e->id;
	r->pages = e->pages;
	r->added = e->added;
	r->state = e->locked && e->state != REPO_ST_READY ? REPO_ST_LOCKED : e->state;
	r->word = e->word;
	r->kind = R_DOC;
	if (r->path)
		nrows++;
}

/* a find's words round its page: the Atari's set, the STX and ETX marks out */
static char *snip_of(const char *utf8)
{
	char u[160], *a = malloc(120), *d = u;
	const char *t;

	if (!a)
		return NULL;
	/* (in its UTF-8: the Atari's set has no ellipsis and no marks, and
	   lib_name_shown would make each a '_') */
	for (t = utf8; *t && d < u + sizeof u - 4; t++)
		if (t[0] == '\xE2' && t[1] == '\x80' && t[2] == '\xA6') {
			memcpy(d, "...", 3);
			d += 3;
			t += 2;
		} else if (*t != 2 && *t != 3)
			*d++ = *t == '\t' || *t == '\r' || *t == '\n' ? ' ' : *t;
	*d = 0;
	lib_name_shown(u, a, 120);
	return a;
}

static void got_hit(const REPO_HIT *h, void *u)
{
	LROW *r;

	(void)u;
	if (!(r = row_new()))
		return;
	r->path = dialog_path("\\", h->path);
	shown(h->path, r->disp, sizeof r->disp);
	r->id = h->id;
	r->pages = h->pages;
	r->size = -1;
	r->state = REPO_ST_READY;	/* (indexed: its text was read, so it isn't protected) */
	r->kind = R_DOC;
	r->page = h->hit;
	if (!r->path)
		return;
	nrows++;
	if (h->snip && h->snip[0] && (r = row_new())) {
		r->kind = R_SNIP;
		r->page = h->hit;
		r->path = strdup(rows[nrows - 1].path);
		r->snip = snip_of(h->snip);
		if (r->path)
			nrows++;
	}
}

static void got_trash(const REPO_TRASH *t, void *u)
{
	LROW *r;

	(void)u;
	if (!(r = row_new()))
		return;
	r->path = strdup(t->name);
	shown(t->path, r->disp, sizeof r->disp);
	r->size = t->size;
	r->pages = t->pages;
	r->added = t->when;
	r->kind = R_TRASH;
	if (r->path)
		nrows++;
}

/* ---- the folder tree ---- */

/* a folder path's parent ("Projects\2026": "Projects"; "Projects": "") into out */
static void parent_of(const char *path, char *out, int n)
{
	const char *b = strrchr(path, '\\');

	snprintf(out, (size_t)n, "%.*s", b ? (int)(b - path) : 0, path);
}

/* 1 when path is under (or is) top */
static int under(const char *path, const char *top)
{
	size_t k = strlen(top);

	if (!top[0])
		return 1;
	return !strncmp(path, top, k) && (path[k] == 0 || path[k] == '\\');
}

static int node_of(const char *path)
{
	int i;

	for (i = 0; i < nfn; i++)
		if (!strcmp(fn[i].path, path))
			return i;
	return -1;
}

/* the folder shown in row i of the column, or -1 (All, Recent, Trash) */
static int row_node(int i)
{
	return i >= 2 && i < nfolds + 2 ? fvis[i - 2] : -1;
}

/* 1 when the folder may hold sub-folders: not asked yet, or some came */
static int node_may_open(int k)
{
	return !(fn[k].listed || fn[k].peeked) || fn[k].stale || fn[k].kids > 0;
}

/* 1 when it shows an arrow: it is known to hold sub-folders */
static int node_arrow(int k)
{
	return (fn[k].listed || fn[k].peeked) && fn[k].kids > 0;
}

static short fold_fit(void);

/* the next folder in view whose sub-folders aren't known yet, or -1 (those
   scrolled to are counted as they come into view) */
static int peek_next(void)
{
	int i, j, from = ftop > 2 ? ftop - 2 : 0, to = ftop + fold_fit() - 2;

	if (to > nfolds)
		to = nfolds;
	for (j = from; j < to; j++) {
		i = fvis[j];
		if (!fn[i].listed && (!fn[i].peeked || fn[i].stale) && !fn[i].tried && fn[i].path && fn[i].path[0])
			return i;
	}
	return -1;
}

/* the rows shown: each folder whose parents are all open */
static void tree_shown(void)
{
	int i, hide = 255;

	nfolds = 0;
	for (i = 0; i < nfn; i++) {
		if (fn[i].depth > hide)
			continue;
		hide = fn[i].open ? 255 : fn[i].depth;
		fvis[nfolds++] = (short)i;
	}
}

/* the chosen row found again after the tree changed: the chosen folder, or
   its nearest shown parent */
static void tree_refind(void)
{
	char p[260];
	int i;

	if (!cur_fold[0])
		return;
	snprintf(p, sizeof p, "%s", cur_fold);
	while (p[0]) {
		for (i = 0; i < nfolds; i++)
			if (!strcmp(fn[fvis[i]].path, p)) {
				fcur = i + 2;
				return;
			}
		parent_of(p, p, sizeof p);
	}
	fcur = F_ALL;
	cur_fold[0] = 0;
}

/* the folders' rows that fit in the column */
static short fold_fit(void)
{
	short fit = (short)((work.h - ch - 8 - ch - 5 - 2) / ch);	/* (part_folds' height) */

	return fit < 1 ? 1 : fit;
}

/* the column's first row kept within the rows there are */
static void tree_clamp(void)
{
	short fit = fold_fit();

	if (ftop > nfolds + 3 - fit)
		ftop = nfolds + 3 - fit;
	if (ftop < 0)
		ftop = 0;
}

/* the column scrolled so the chosen row shows */
static void tree_scroll(void)
{
	short fit = fold_fit();

	if (fcur < ftop)
		ftop = fcur;
	else if (fcur >= ftop + fit)
		ftop = fcur - fit + 1;
	if (ftop > nfolds + 3 - fit)
		ftop = nfolds + 3 - fit;
	if (ftop < 0)
		ftop = 0;
}

static void tree_changed(void)
{
	tree_shown();
	tree_refind();
	tree_scroll();
}

/* a folder's sub-folders asked of the Pi ("" the top), once in the queue */
static void tree_ask(const char *path)
{
	int i;

	for (i = 0; i < nfq; i++)
		if (!strcmp(fq[i], path))
			return;
	if (nfq < FQ_MOST && (fq[nfq] = strdup(path)) != NULL)
		nfq++;
}

/* a folder's sub-folders asked again where the tree knows them (after a
   change there): the top, or a folder already listed */
static void tree_again(const char *path)
{
	int k = path[0] ? node_of(path) : -1;

	if (!path[0] || (k >= 0 && fn[k].listed))
		tree_ask(path);
	else if (k >= 0 && fn[k].peeked) {	/* (only counted: counted again, its arrow as it comes) */
		fn[k].stale = 1;
		fn[k].tried = 0;
	}
}

static void reo_add(const char *path)
{
	if (nreo < 64 && (reo[nreo] = strdup(path)) != NULL)
		nreo++;
}

static int reo_take(const char *path)
{
	int i;

	for (i = 0; i < nreo; i++)
		if (!strcmp(reo[i], path)) {
			free(reo[i]);
			reo[i] = reo[--nreo];
			return 1;
		}
	return 0;
}

static void tree_free(void)
{
	int i;

	for (i = 0; i < nfn; i++)
		free(fn[i].path);
	nfn = nfolds = 0;
	for (i = 0; i < nfq; i++)
		free(fq[i]);
	nfq = 0;
	for (i = 0; i < nreo; i++)
		free(reo[i]);
	nreo = 0;
	for (i = 0; i < npend; i++)
		free(pend[i]);
	npend = 0;
	listing_on = 0;
}

/* a folder's listing ended: its sub-folders (pend) put in the tree in place
   of those it had; those that were open open again, and are listed */
static void tree_splice(const char *path)
{
	int p = path[0] ? node_of(path) : -1, from, to, i, j, n = npend, depth, nold;
	struct { char *path; unsigned char kids; } *old = NULL;

	if (path[0] && p < 0) {		/* (gone from the tree meanwhile) */
		for (i = 0; i < npend; i++)
			free(pend[i]);
		npend = 0;
		return;
	}
	from = p + 1;
	depth = p >= 0 ? fn[p].depth + 1 : 0;
	for (to = from; to < nfn && fn[to].depth >= depth; to++)
		if (fn[to].open)
			reo_add(fn[to].path);
	/* what was known of the sub-folders kept: those that held some keep their arrows */
	nold = 0;
	if (to > from && (old = malloc((size_t)(to - from) * sizeof *old)) != NULL)
		for (i = from; i < to; i++)
			if (fn[i].depth == depth && (fn[i].listed || fn[i].peeked)) {
				old[nold].path = fn[i].path;
				old[nold].kids = fn[i].kids;
				fn[i].path = NULL;
				nold++;
			}
	for (i = from; i < to; i++)
		free(fn[i].path);
	if (n > FN_MOST - (nfn - (to - from)))
		n = FN_MOST - (nfn - (to - from));
	if (n < 0)
		n = 0;
	memmove(fn + from + n, fn + to, (size_t)(nfn - to) * sizeof *fn);
	nfn += n - (to - from);
	for (i = 0; i < n; i++) {
		FNODE *f = &fn[from + i];
		size_t m = (p >= 0 ? strlen(fn[p].path) + 1 : 0) + strlen(pend[i]) + 1;

		memset(f, 0, sizeof *f);
		f->depth = (unsigned char)depth;
		f->path = malloc(m);
		if (f->path)
			snprintf(f->path, m, "%s%s%s", p >= 0 ? fn[p].path : "", p >= 0 ? "\\" : "", pend[i]);
		else
			f->path = strdup("");
		lib_name_shown(pend[i], f->disp, sizeof f->disp);
		for (j = 0; j < nold; j++)
			if (old[j].path && !strcmp(old[j].path, f->path)) {
				f->peeked = 1;
				f->kids = old[j].kids;
			}
		if (f->path && f->path[0] && reo_take(f->path)) {
			f->open = 1;
			tree_ask(f->path);
		}
	}
	for (i = 0; i < npend; i++)
		free(pend[i]);
	npend = 0;
	for (j = 0; j < nold; j++)
		free(old[j].path);
	free(old);
	if (p >= 0) {
		fn[p].listed = 1;
		fn[p].kids = (unsigned char)(n > 255 ? 255 : n);
	}
	tree_shown();		/* (the column stays where it was scrolled: a listing behind the user's back) */
	tree_refind();
	tree_clamp();
}

/* the folders' paths renamed: from (and what is under it) is to now */
static void tree_renamed(const char *from, const char *to)
{
	int i;
	size_t k = strlen(from);
	char *n;

	for (i = 0; i < nfn; i++)
		if (under(fn[i].path, from) && (n = malloc(strlen(to) + strlen(fn[i].path + k) + 1)) != NULL) {
			strcpy(n, to);
			strcat(n, fn[i].path + k);
			free(fn[i].path);
			fn[i].path = n;
		}
	if (under(cur_fold, from) && strlen(to) + strlen(cur_fold + k) < sizeof cur_fold) {
		char t[260];

		snprintf(t, sizeof t, "%s%s", to, cur_fold + k);
		snprintf(cur_fold, sizeof cur_fold, "%s", t);
	}
}

/* ---- the requests ---- */

static int is_trash(void)
{
	return fcur == nfolds + 2;
}

static void folder_dir(char *out, int n)
{
	int k = row_node(fcur);

	snprintf(out, (size_t)n, "\\%s", k >= 0 ? fn[k].path : "");
}

static void say(const char *s);
static void got_folder(const REPO_ENT *e, void *u);

static void begin_next(void)
{
	int r, folders = 0, peek = -1;

	if (req_on || wh < 0)
		return;
	memset(&req, 0, sizeof req);
	req.ent = got_ent;
	req.hit = got_hit;
	req.trash = got_trash;
	if (want_folders) {
		req.what = LW_FOLDERS;
		req.ent = got_folder;
		snprintf(listing, sizeof listing, "%s", fq[0]);
		snprintf(req_path, sizeof req_path, "\\%s", listing);
		req.path = req_path;
		folders = 1;
	} else if (want_list) {
		folder_dir(req_path, sizeof req_path);
		req.path = req_path;
		lib_typed(find, req_words, sizeof req_words);
		req.words = req_words;
		req.from = want_from;
		if (fcur == F_RECENT)
			req.what = LW_RECENT;
		else if (is_trash())
			req.what = LW_TRASH;
		else if (want_list == 2)
			req.what = LW_SEARCH;
		else {
			req.what = LW_TITLES;
			req.by = col_by[sort_col];
			req.desc = sort_rev;
		}
	} else if (!drop_on && !fold_op && (peek = peek_next()) >= 0) {
		/* quietly, while nothing else is asked: whether a folder holds sub-folders (its arrow) */
		fn[peek].tried = 1;
		req.what = LW_FOLDERS;
		req.ent = got_folder;
		snprintf(listing, sizeof listing, "%s", fn[peek].path);
		snprintf(req_path, sizeof req_path, "\\%s", listing);
		req.path = req_path;
	} else
		return;
	r = lib_w_begin(&req);
	if (r > 0 && peek >= 0) {
		req_on = 1;
		peeking = 1;
		peek_n = 0;
		listing_on = 1;
		fresh = 0;
		return;
	}
	if (r > 0) {
		req_on = 1;
		if (folders) {
			free(fq[0]);
			memmove(fq, fq + 1, (size_t)--nfq * sizeof *fq);
			listing_on = 1;
			npend = 0;
		}
		fresh = !folders && !want_from;
		if (!want_from && !folders)
			snprintf(asked, sizeof asked, "%s", find);
	} else if (r < 0) {
		int i;

		if (peek >= 0)
			return;		/* (no word for a quiet one) */
		want_list = 0;
		for (i = 0; i < nfq; i++)
			free(fq[i]);
		nfq = 0;
		say("The Library isn't answering: check that the Gateway is on");
	}
}

static int asked_again;		/* a list asked while another was on its way: that one's end keeps it */

static void list_asked(int text)
{
	asked_again = req_on;
	want_list = text ? 2 : 1;
	want_from = 0;
	searched = text;
}

/* the info line: "214 documents · 51 made for this Atari" */
static char info[80];

static void set_info(void)
{
	if (fcur == F_ALL && !find[0] && !searched)
		snprintf(info, sizeof info, " %ld document%s \xFA %ld made for this Atari", total, total == 1 ? "" : "s", ready);
	else if (is_trash())
		snprintf(info, sizeof info, " %ld in the Trash", total);
	else if (fcur == F_RECENT)
		snprintf(info, sizeof info, " %ld opened lately", total);
	else
		snprintf(info, sizeof info, " %ld document%s", total, total == 1 ? "" : "s");
	wind_set_str(wh, WF_INFO, info);
}

static void folder_done(int rc);

static void ended(void)
{
	char why[120];
	int what = req.what, rc;

	rc = lib_w_end(why, sizeof why);
	req_on = 0;
	if (fresh) {
		fresh = 0;
		if (rc == 1 && what != LW_FOLDERS)
			rows_free();	/* (none came: the list is empty now) */
	}
	if (wh < 0)
		return;
	switch (what) {
	case LW_FOLDERS: {
		GRECT f;

		listing_on = 0;
		if (peeking) {		/* (a quiet one: only its row, where its arrow came) */
			int k = node_of(listing), i, was;
			char n[16];

			peeking = 0;
			if (rc != 1 || k < 0)
				return;
			was = node_arrow(k);
			fn[k].peeked = 1;
			fn[k].stale = 0;
			fn[k].kids = (unsigned char)(peek_n > 255 ? 255 : peek_n);
			snprintf(n, sizeof n, "%d", peek_n);
			log_event("libwin-peek", listing, n);
			if (node_arrow(k) == was)
				return;
			for (i = 0; i < nfolds; i++)
				if (fvis[i] == k && i + 2 >= ftop && i + 2 < ftop + fold_fit()) {
					part_folds(&f);
					f.y += 2 + (short)(i + 2 - ftop) * ch;
					f.h = ch;
					redraw(&f);
				}
			return;
		}
		if (wait_path[0] && !strcmp(wait_path, listing)) {
			wait_path[0] = 0;
			if (loading_on)
				say(loading_was);
		}
		if (rc == 1) {
			tree_splice(listing);
			log_event("libwin-tree", listing[0] ? listing : "\\", NULL);
		} else {
			int i;

			for (i = 0; i < npend; i++)
				free(pend[i]);
			npend = 0;
		}
		part_folds(&f);
		f.w += 1;
		redraw(&f);
		if (tree_first && !listing[0]) {
			tree_first = 0;
			if (!want_list)
				list_asked(0);
		}
		break;
	}
	case LW_TITLES:
	case LW_RECENT:
	case LW_SEARCH:
	case LW_TRASH:
		if (asked_again)
			asked_again = 0;	/* (the next list asked: Return's text find while the typed one ran) */
		else
			want_list = 0;	/* (a refusal too: not asked again each turn) */
		if (rc != 1)
			break;
		total = req.total;
		ready = req.ready;
		more = what != LW_SEARCH ? nrows < total : nrows > 0 && req.total > want_from + 50;
		font_sys_push();
		lv_rows(&lv, nrows, want_from > 0);
		font_sys_pop();
		set_info();
		{
			char s[96], fw[40];

			snprintf(fw, sizeof fw, "%s", find);
			if (what == LW_SEARCH)
				snprintf(s, sizeof s, "%ld found for \"%s\" in titles and text \xFA on the Pi", total, fw);
			else if (find[0])
				snprintf(s, sizeof s, "%ld found for \"%s\"", total, fw);
			else if (is_trash())
				snprintf(s, sizeof s, "The Trash \xFA the right button puts one back");
			else
				snprintf(s, sizeof s, "Viewing %s \xFA Return opens it made for this Atari",
					 fcur == F_ALL ? "All documents" : fcur == F_RECENT ? "Recent" :
					 row_node(fcur) >= 0 ? fn[row_node(fcur)].disp : "");
			say(s);
		}
		{
			char n[48];

			snprintf(n, sizeof n, "%ld of %ld from %d", nrows, total, req.from);
			log_event("libwin-list", what == LW_SEARCH ? "search" : what == LW_TRASH ? "trash" :
				  what == LW_RECENT ? "recent" : "titles", n);
		}
		return;
	case LW_LATER:
		log_event("libwin-later", rc == 1 ? "queued" : "failed", why);
		if (rc == REPO_PASSWORD)
			say("Protected: it is made when it is opened with its password");
		list_asked(searched);
		want_from = 0;
		break;
	case LW_MKDIR:
		folder_done(rc);
		break;
	case LW_DELETE:
	case LW_RESTORE:
	case LW_EMPTY:
		if (fold_op) {
			folder_done(rc);
			break;
		}
		if (rc == 1 && what == LW_RESTORE)
			tree_again("");		/* (a folder put back shows in the tree) */
		log_event(what == LW_DELETE ? "libwin-delete" : what == LW_RESTORE ? "libwin-restore" : "libwin-empty",
			  rc == 1 ? "ok" : "failed", why);
		if (rc == 1 && what == LW_RESTORE && req.where[0]) {
			char s[96];

			snprintf(s, sizeof s, "Put back in %.60s", req.where);
			say(s);
		}
		list_asked(0);
		break;
	case LW_RENAME:
		if (fold_op) {
			folder_done(rc);
			break;
		}
		log_event("libwin-rename", rc == 1 ? "ok" : "failed", rc == 1 ? req_words : why);
		if (rc == 1)
			say(renamed);
		list_asked(searched);
		want_from = 0;
		break;
	}
	if (rc != 1) {
		log_event("libwin", "failed", why);
		if (lib_w_state() < 0)
			say("The Library isn't answering: check that the Gateway is on");
		else
			say(why[0] ? why : "The Library refused it");
	}
}

/* ---- drawing ---- */

static void say(const char *s)
{
	GRECT r;

	loading_on = 0;
	snprintf(status, sizeof status, "%s", s);
	status_at = tos_ms();
	if (wh >= 0) {
		part_status(&r);
		redraw(&r);
	}
}

/* the status line says what is being loaded; what it said comes back once
   that is done (where nothing else was said meanwhile) */
static void say_loading(const char *s)
{
	if (!loading_on)
		snprintf(loading_was, sizeof loading_was, "%s", status);
	say(s);
	loading_on = 1;
	log_event("libwin-loading", s, NULL);
}

/* the folders' column's bar set for its rows; 1 while it is shown */
static int fbar_set(void)
{
	GRECT r;
	short fit = fold_fit();

	tree_clamp();
	part_folds(&r);
	fbar.r.x = r.x + r.w - pb_width();
	fbar.r.y = r.y;
	fbar.r.w = pb_width();
	fbar.r.h = r.h;
	fbar.total = nfolds + 3;
	fbar.shown = fit;
	fbar.top = ftop;
	fbar.across = 0;
	return nfolds + 3 > fit;
}

static void draw_find(const GRECT *clip)
{
	GRECT r, b, m;
	static const char *const mode[] = { "Titles", "Titles and text" };
	char t[24];
	short n;

	part_find(&r);
	if (!isect(&r, clip))
		return;
	part_find(&r);
	text_at(r.x + cw, r.y + 4, "Find", 4, 4, 0);
	find_box(&b);
	frame(&b, 1);
	lf_view(&ff);
	text_at(b.x + 2, b.y + 1, ff.view, (long)strlen(ff.view), ff.show, 0);
	if (!focus_folds) {		/* the cursor */
		short x = b.x + 2 + (ff.cur - ff.off) * cw;

		line_col(x, b.y + 1, x, b.y + b.h - 2, 1);
	}
	mode_box(&m);
	frame(&m, 1);
	n = (short)snprintf(t, sizeof t, "%s", mode[find_text]);
	text_at(m.x + cw / 2, m.y + 1, t, n, 16, 0);
	text_at(m.x + m.w - cw - 2, m.y + 1, "\x02", 1, 1, 0);	/* (the pop-up's arrow) */
	hline(r.x, r.x + r.w - 1, r.y + r.h - 1);
}

static int scrolling;		/* 1: the folders' rows redrawn for a scroll: each row its own ground, no flash of the column */

static void draw_folds(const GRECT *clip)
{
	GRECT r, a, row;
	int i, n = nfolds + 3, bar = fbar_set();
	short tw = (short)fold_w, rw;

	part_folds(&r);
	a = r;
	if (!isect(&a, clip))
		return;
	rw = bar ? r.w - pb_width() : r.w;
	if (bar)
		tw = (short)((rw - cw / 2) / cw);
	line_col(r.x + r.w, r.y, r.x + r.w, r.y + r.h - 1, 1);
	for (i = ftop; i < n; i++) {
		char t[96];
		const char *s = i == F_ALL ? "All documents" : i == F_RECENT ? "Recent" : i == n - 1 ? "Trash" : t;
		short y = r.y + 2 + (short)(i - ftop) * ch;
		int k = row_node(i);

		if (k >= 0)	/* indented under its parent, the arrow if it may open */
			snprintf(t, sizeof t, "%*s%s %s", fn[k].depth * 2, "",
				 node_arrow(k) ? (fn[k].open ? "\x02" : "\x03") : " ", fn[k].disp);
		if (y + ch > r.y + r.h)
			break;
		row.x = r.x;
		row.y = y;
		row.w = rw;
		row.h = ch;
		if (i == fcur || scrolling)
			fill(&row, i == fcur ? 1 : 0);
		text_at(r.x + cw / 2, y, s, (long)strlen(s), tw, i == fcur ? TX_INVERSE : 0);
		if (i == fcur && focus_folds)
			frame(&row, 1);
	}
	if (scrolling) {	/* below the last row: the ground, once */
		short yb = r.y + 2 + (short)((i < n ? i : n) - ftop) * ch;

		if (yb < r.y + r.h) {
			row.x = r.x;
			row.y = yb;
			row.w = rw;
			row.h = r.y + r.h - yb;
			fill(&row, 0);
		}
	}
	if (bar)
		pb_draw(&fbar, clip);
}

static void draw_status(const GRECT *clip)
{
	GRECT r, a;

	part_status(&r);
	a = r;
	if (!isect(&a, clip))
		return;
	hline(r.x, r.x + r.w - 1, r.y);
	text_at(r.x + cw / 2, r.y + 3, status, (long)strlen(status), (short)(r.w / cw - 1), 0);
}

static void paint(const GRECT *clip)
{
	GRECT a = work, l;

	if (!isect(&a, clip))
		return;
	clip_on(&a);
	part_list(&l);
	{
		/* the ground, but the list's (its own) */
		GRECT p;

		part_find(&p);
		if (isect(&p, &a))
			fill(&p, 0);
		part_folds(&p);
		p.w += 1;
		if (!scrolling && isect(&p, &a))
			fill(&p, 0);
		part_status(&p);
		if (isect(&p, &a))
			fill(&p, 0);
	}
	draw_find(&a);
	draw_folds(&a);
	draw_status(&a);
	clip_off();
	if (isect(&l, &a))
		lv_draw(&lv, &a);
}

/* r drawn again through the window's rectangles */
static void redraw(const GRECT *r)
{
	GRECT w, c;

	if (wh < 0)
		return;
	font_sys_push();
	wind_update(BEG_UPDATE);
	graf_mouse(M_OFF, NULL);
	wind_get(wh, WF_FIRSTXYWH, &w.x, &w.y, &w.w, &w.h);
	while (w.w > 0 && w.h > 0) {
		c = w;
		if (isect(&c, r) && isect(&c, &work))
			paint(&c);
		wind_get(wh, WF_NEXTXYWH, &w.x, &w.y, &w.w, &w.h);
	}
	graf_mouse(M_ON, NULL);
	wind_update(END_UPDATE);
	font_sys_pop();
}

static void layout(void)
{
	GRECT l;

	wind_get(wh, WF_WORKXYWH, &work.x, &work.y, &work.w, &work.h);
	font_sys_push();
	if (fold_w > work.w / cw - 1 - LIST_MIN)
		fold_w = work.w / cw - 1 - LIST_MIN;
	if (fold_w < FOLD_MIN)
		fold_w = FOLD_MIN;
	part_list(&l);
	lv_layout(&lv, &l);
	ff.show = 26;
	{
		/* (the rigs click by these: "libwin-geom list x,y,w,h folds ... mode ... row h head h") */
		GRECT f, m;
		char g[120];

		part_folds(&f);
		mode_box(&m);
		snprintf(g, sizeof g, "list=%d,%d,%d,%d folds=%d,%d,%d,%d mode=%d,%d,%d,%d row=%d head=%d", l.x, l.y, l.w, l.h,
			 f.x, f.y, f.w, f.h, m.x, m.y, m.w, m.h, ch, lv.head_h);
		log_event("libwin-geom", g, NULL);
	}
	font_sys_pop();
}

/* ---- EPDF's calls ---- */

int libview_open(void)
{
	short x, y, w, h;

	if (wh >= 0) {
		wind_set(wh, WF_TOP, 0, 0, 0, 0);
		return 1;
	}
	drop_on = 0;
	if (!fn) {
		fn = calloc(FN_MOST, sizeof *fn);
		fvis = calloc(FN_MOST, sizeof *fvis);
		if (!fn || !fvis) {
			free(fn);
			free(fvis);
			fn = NULL;
			fvis = NULL;
			alert(1, "[1][Not enough memory for|the Library window.][ OK ]");
			return 0;
		}
	}
	w = desk_w * 9 / 10;
	h = desk_h * 9 / 10;
	if (w > 640)
		w = 640;
	x = desk_x + (desk_w - w) / 2;
	y = desk_y + (desk_h - h) / 2;
	wh = wind_create(KIND, desk_x, desk_y, desk_w, desk_h);
	if (wh < 0) {
		winset_no_window("EPDF");
		return 0;
	}
	wind_set_str(wh, WF_NAME, " Library \xFA on the Gateway ");
	wind_set_str(wh, WF_INFO, " ");
	memset(&ff, 0, sizeof ff);
	ff.text = find;
	ff.cap = FIND_N;
	ff.show = 26;
	lf_end(&ff);
	lv_init(&lv, cols, (int)(sizeof cols / sizeof cols[0]), cell, lv_redraw, NULL);
	lv.sort = sort_col;
	lv.rev = sort_rev;
	lv.focus = 1;
	tree_free();
	fold_op = 0;
	cur_fold[0] = 0;
	tree_first = 1;
	fold_w = epdf_lib_folds_w() >= FOLD_MIN ? epdf_lib_folds_w() : FOLD_W;
	fcur = F_ALL;
	ftop = 0;
	focus_folds = 0;
	rows_free();
	total = ready = 0;
	tree_ask("");
	want_list = 0;
	snprintf(status, sizeof status, "Opening the Library...");
	wind_open(wh, x, y, w, h);
	layout();
	log_event("libwin", "open", NULL);
	begin_next();
	return 1;
}

short libview_handle(void)
{
	return wh;
}

const char *libview_title(void)
{
	return "Library";
}

void libview_close(void)
{
	if (wh < 0)
		return;
	if (req_on) {
		lib_stop();
		while (!lib_w_slice(50))
			;
		lib_w_end(NULL, 0);
		req_on = 0;
	}
	wind_close(wh);
	wind_delete(wh);
	wh = -1;
	rows_free();
	free(rows);
	rows = NULL;
	caprows = 0;
	tree_free();
	free(fn);
	free(fvis);
	fn = NULL;
	fvis = NULL;
	fold_op = 0;
	log_event("libwin", "closed", NULL);
}

void libview_message(const short *m)
{
	if (wh < 0 || m[3] != wh)
		return;
	switch (m[0]) {
	case WM_REDRAW: {
		GRECT r;

		r.x = m[4];
		r.y = m[5];
		r.w = m[6];
		r.h = m[7];
		redraw(&r);
		break;
	}
	case WM_TOPPED:
		wind_set(wh, WF_TOP, 0, 0, 0, 0);
		break;
	case WM_CLOSED:
		libview_close();
		break;
	case WM_FULLED: {
		short x, y, w, h, fx, fy, fw, fh;

		wind_get(wh, WF_CURRXYWH, &x, &y, &w, &h);
		wind_get(wh, WF_FULLXYWH, &fx, &fy, &fw, &fh);
		if (x == fx && y == fy && w == fw && h == fh)
			wind_get(wh, WF_PREVXYWH, &fx, &fy, &fw, &fh);
		wind_set(wh, WF_CURRXYWH, fx, fy, fw, fh);
		layout();
		break;
	}
	case WM_SIZED:
	case WM_MOVED: {
		short w = m[6] < 40 * gl_wchar ? 40 * gl_wchar : m[6], h = m[7] < 14 * gl_hchar ? 14 * gl_hchar : m[7];

		wind_set(wh, WF_CURRXYWH, m[4], m[5], w, h);
		layout();
		if (m[0] == WM_SIZED)
			redraw(&work);
		break;
	}
	}
}

/* the cursor's row as the document it opens (a find's line: its row above) */
static LROW *doc_at(long i)
{
	if (i < 0 || i >= nrows)
		return NULL;
	return &rows[i];
}

static void open_row(long i, int original)
{
	LROW *r = doc_at(i);

	if (!r || r->kind == R_TRASH)
		return;
	log_event("libwin-open", r->disp, original ? "original" : r->kind == R_SNIP ? "at its page" : "");
	if (r->state == REPO_ST_READY || original)
		say("Opening it from the Library...");
	else {
		char s[96];

		snprintf(s, sizeof s, "Making \"%.40s\" for this Atari \xFA Esc stops", r->disp);
		say(s);
		r->state = REPO_ST_MAKING;
		font_sys_push();
		lv_row_changed(&lv, i);
		font_sys_pop();
	}
	lib_original(original);
	epdf_lib_open(r->path, r->kind == R_SNIP || searched ? r->page : 0);
}

static void ask(int what, const char *path, const char *words)
{
	if (req_on)
		return;		/* (one at a time: the click again once the list is in) */
	memset(&req, 0, sizeof req);
	req.ent = got_ent;
	req.hit = got_hit;
	req.trash = got_trash;
	req.what = what;
	snprintf(req_path, sizeof req_path, "%s", path ? path : "\\");
	req.path = req_path;
	snprintf(req_words, sizeof req_words, "%s", words ? words : "");
	req.words = req_words;
	req.dir = ask_dir;
	ask_dir = 0;
	if (lib_w_begin(&req) > 0)
		req_on = 1;
	else
		fold_op = 0;
}

/* (the rigs: "libwin-menu N", the row chosen, -1 none) */
static void menu_said(short k)
{
	char n[8];

	snprintf(n, sizeof n, "%d", k);
	log_event("libwin-menu", n, NULL);
}

/* the last part of a dialog path ("LIB:\Manuals\x.pdf": "x.pdf") */
static const char *last_part(const char *path)
{
	const char *b = strrchr(path, '\\');

	return b ? b + 1 : path;
}

/* a rename or a move asked of the Library (RNFR, RNTO: the id kept): to, the
   new dialog path in UTF-8; said, the status line once it is done */
static void rename_to(LROW *r, const char *to, const char *said)
{
	if (!strcmp(r->path, to))
		return;
	if (req_on) {
		say("The Library is still busy: try it again in a moment");
		return;
	}
	snprintf(renamed, sizeof renamed, "%s", said);
	log_event("libwin-rename", r->path, to);
	ask(LW_RENAME, r->path, to);
}

/* a document moved into folder f (an index of fn), -1 the top */
static void move_row(LROW *r, int f)
{
	char to[260], s[96];
	int k = 0;

	if (!r || r->kind == R_TRASH)
		return;
	k = snprintf(to, sizeof to, "LIB:\\%s%s", f >= 0 ? fn[f].path : "", f >= 0 ? "\\" : "");
	snprintf(to + k, sizeof to - (size_t)k, "%s", last_part(r->path));
	if (!strcmp(r->path, to)) {
		say("It is in that folder already");
		return;
	}
	snprintf(s, sizeof s, "Moved \"%.30s\" to %.30s", r->disp, f >= 0 ? fn[f].disp : "the top");
	rename_to(r, to, s);
}

/* the folders a Move to... offers, "The top" first, each indented under its
   parent: the tree as far as it has been listed. skip: a folder left out
   with what is under it (a folder can't go inside itself), -1 none. The
   popup's labels in lab, their folders (fn's indices, -1 the top) in at */
#define MT_MOST 40
static char mt_lab[MT_MOST][44];
static const char *mt_ptr[MT_MOST];
static short mt_at[MT_MOST];

static int move_targets(int skip)
{
	int i, n = 0;

	snprintf(mt_lab[n], sizeof mt_lab[0], "The top");
	mt_ptr[n] = mt_lab[n];
	mt_at[n++] = -1;
	for (i = 0; i < nfn && n < MT_MOST; i++) {
		if (skip >= 0 && under(fn[i].path, fn[skip].path))
			continue;
		snprintf(mt_lab[n], sizeof mt_lab[0], "%*s%s", fn[i].depth * 2, "", fn[i].disp);
		mt_ptr[n] = mt_lab[n];
		mt_at[n++] = (short)i;
	}
	return n;
}

/* a Move to... popup where the mouse is: the folder chosen (fn's index, -1
   the top), -2 none */
static int move_pick(int skip)
{
	short p, px, py, pb, pk;
	int n = move_targets(skip);

	graf_mkstate(&px, &py, &pb, &pk);
	p = popup_m(px, py, mt_ptr, (short)n);
	menu_said(p);
	return p >= 0 && p < n ? mt_at[p] : -2;
}

/* a name asked in a small dialog (Rename, New folder): 1 OK with nm set */
static int name_dialog(const char *title, const char *verb, char *nm, int n)
{
	DLGB b;
	short ok, cancel, name_f, x, y, w, h, d;

	if (!db_alloc(&b, 12, 4, 2, 1, 0)) {
		alert(1, "[1][Not enough memory for the dialog.][ OK ]");
		return 0;
	}
	db_begin(&b, 50, 7);
	{
		static char band[24];

		snprintf(band, sizeof band, " %s", title);
		db_band(&b, 50, band);
	}
	db_text(&b, 2, 2, "Name");
	name_f = db_framed(&b, db_long(&b, 10, 2, nm, 36, n - 1, 0));
	cancel = db_button(&b, 24, 5, 11, "Cancel", EXIT);
	ok = db_button(&b, 37, 5, 11, verb, EXIT | DEFAULT);
	db_end(&b);
	dlg_name(title);
	dlg_open(b.tree, &x, &y, &w, &h);
	d = dlg_do(b.tree, name_f, cancel) & 0x7fff;
	dlg_close();
	db_free(&b);
	if (d != ok || !nm[0])
		return 0;
	if (strpbrk(nm, "\\/")) {
		alert(1, "[1][A name can't have / or \\ in it.][ OK ]");
		return 0;
	}
	return 1;
}

/* Rename...: its name (without ".pdf") in a dialog, the folder kept */
static void rename_row(LROW *r)
{
	static char nm[FP_LONG];
	const char *last;
	char *a, to[260], u[200], s[96];
	long n, k;
	int pdf;

	if (!r || r->kind == R_TRASH)
		return;
	last = last_part(r->path);
	n = (long)strlen(last);
	pdf = n > 4 && !strcasecmp(last + n - 4, ".pdf");
	a = cs_to_atari(last, pdf ? n - 4 : n, CS_UTF8, &k);
	snprintf(nm, sizeof nm, "%.*s", a ? (int)k : 0, a ? a : "");
	free(a);
	if (!name_dialog("Rename", "Rename", nm, (int)sizeof nm))
		return;
	lib_typed(nm, u, sizeof u);
	k = last - r->path;
	if (k >= (long)sizeof to - 1)
		return;
	snprintf(to, sizeof to, "%.*s%s%s", (int)k, r->path, u, pdf ? ".pdf" : "");
	snprintf(s, sizeof s, "Renamed \"%.60s\"", nm);
	rename_to(r, to, s);
}


/* ---- a folder's own changes ---- */

/* the busy check every folder change makes first */
static int fold_busy(void)
{
	if (req_on || fold_op) {
		say("The Library is still busy: try it again in a moment");
		return 1;
	}
	return 0;
}

/* New folder...: made in folder k (fn's index), -1 the top */
static void folder_new(int k)
{
	static char nm[FP_LONG];
	char u[200], d[300];

	if (fold_busy())
		return;
	nm[0] = 0;
	if (!name_dialog("New folder", "Make", nm, (int)sizeof nm))
		return;
	lib_typed(nm, u, sizeof u);
	snprintf(op_to, sizeof op_to, "%s%s%s", k >= 0 ? fn[k].path : "", k >= 0 ? "\\" : "", u);
	snprintf(op_from, sizeof op_from, "%s", k >= 0 ? fn[k].path : "");
	snprintf(renamed, sizeof renamed, "Made the folder \"%.60s\"", nm);
	snprintf(d, sizeof d, "LIB:\\%s", op_to);
	log_event("libwin-folder", "new", op_to);
	fold_op = FO_NEW;
	ask(LW_MKDIR, d, NULL);
}

/* a folder renamed (to its name in the same parent) or moved (into folder
   to, fn's index, -1 the top) */
static void folder_rename_to(int k, const char *new_path, const char *said)
{
	char a[300], b[300];

	if (fold_busy() || !strcmp(fn[k].path, new_path))
		return;
	snprintf(op_from, sizeof op_from, "%s", fn[k].path);
	snprintf(op_to, sizeof op_to, "%s", new_path);
	snprintf(renamed, sizeof renamed, "%s", said);
	snprintf(a, sizeof a, "LIB:\\%s", op_from);
	snprintf(b, sizeof b, "LIB:\\%s", op_to);
	log_event("libwin-folder", "move", op_to);
	fold_op = FO_MOVE;
	ask(LW_RENAME, a, b);
}

static void folder_rename(int k)
{
	static char nm[FP_LONG];
	char *a, u[200], par[260], to[300], s[96];
	const char *last = strrchr(fn[k].path, '\\');
	long n;

	last = last ? last + 1 : fn[k].path;
	a = cs_to_atari(last, (long)strlen(last), CS_UTF8, &n);
	snprintf(nm, sizeof nm, "%.*s", a ? (int)n : 0, a ? a : "");
	free(a);
	if (!name_dialog("Rename", "Rename", nm, (int)sizeof nm))
		return;
	lib_typed(nm, u, sizeof u);
	parent_of(fn[k].path, par, sizeof par);
	snprintf(to, sizeof to, "%s%s%s", par, par[0] ? "\\" : "", u);
	snprintf(s, sizeof s, "Renamed the folder \"%.60s\"", nm);
	folder_rename_to(k, to, s);
}

static void folder_move(int k, int into)
{
	const char *last = strrchr(fn[k].path, '\\');
	char to[300], s[96];

	if (into >= 0 && under(fn[into].path, fn[k].path)) {
		say("A folder can't go inside itself");
		return;
	}
	last = last ? last + 1 : fn[k].path;
	snprintf(to, sizeof to, "%s%s%s", into >= 0 ? fn[into].path : "", into >= 0 ? "\\" : "", last);
	if (!strcmp(to, fn[k].path)) {
		say("It is in that folder already");
		return;
	}
	snprintf(s, sizeof s, "Moved the folder \"%.30s\" to %.30s", fn[k].disp, into >= 0 ? fn[into].disp : "the top");
	folder_rename_to(k, to, s);
}

static void folder_trash(int k)
{
	char d[300];

	if (fold_busy())
		return;
	snprintf(op_from, sizeof op_from, "%s", fn[k].path);
	snprintf(renamed, sizeof renamed, "Moved the folder \"%.50s\" to the Trash", fn[k].disp);
	snprintf(d, sizeof d, "LIB:\\%s", op_from);
	log_event("libwin-folder", "trash", op_from);
	fold_op = FO_TRASH;
	ask_dir = 1;
	ask(LW_DELETE, d, NULL);
}

/* a folder dropped while a listing came: made once it has ended */
static void drop_now(void)
{
	int k = node_of(drop_from), into = drop_to;

	drop_on = 0;
	if (k < 0)
		return;
	if (into >= 0 && (into = node_of(drop_into)) < 0)
		return;
	if (into == -2)
		folder_trash(k);
	else
		folder_move(k, into);
}

/* a folder's change ended: its parents listed again, the chosen folder
   following it */
static void folder_done(int rc)
{
	char pf[260], pt[260];
	int op = fold_op;

	fold_op = 0;
	log_event("libwin-folder", rc == 1 ? "ok" : "failed", op == FO_TRASH ? op_from : op_to);
	if (rc != 1)
		return;
	say(renamed);
	switch (op) {
	case FO_NEW:
		/* (its parent opened, so the new folder shows) */
		if (op_from[0]) {
			int k = node_of(op_from);

			if (k >= 0 && !fn[k].open) {
				fn[k].open = 1;
				tree_ask(op_from);
				tree_changed();
				break;
			}
		}
		tree_again(op_from);
		break;
	case FO_MOVE:
		parent_of(op_from, pf, sizeof pf);
		parent_of(op_to, pt, sizeof pt);
		tree_renamed(op_from, op_to);
		tree_again(pf);
		if (strcmp(pf, pt)) {
			int k = pt[0] ? node_of(pt) : -1;

			if (k >= 0 && !fn[k].listed && fn[k].kids < 255) {	/* (it holds one now: its arrow at once) */
				fn[k].peeked = 1;
				fn[k].kids++;
			}
			tree_again(pt);
		}
		list_asked(searched);
		want_from = 0;
		break;
	case FO_TRASH:
		parent_of(op_from, pf, sizeof pf);
		if (under(cur_fold, op_from)) {
			cur_fold[0] = 0;
			fcur = F_ALL;
			rows_free();
			list_asked(0);
		}
		tree_again(pf);
		break;
	}
}

/* the right button on a folder's row: New folder... in it (on All
   documents or Recent: at the top), Rename..., Move to..., Move to the Trash */
static void folder_menu(short mx, short my, int row)
{
	int k = row_node(row);

	if (row == nfolds + 2)
		return;		/* (the Trash: its documents' own menu) */
	if (k < 0) {
		static const char *const lab[] = { "New folder..." };
		short m = popup_m(mx, my, lab, 1);

		menu_said(m);
		if (m == 0)
			folder_new(-1);
		return;
	} else {
		static const char *const lab[] = { "New folder...", "-", "Rename...", "Move to...", "-",
						   "Move to the Trash" };
		short m = popup_m(mx, my, lab, 6);

		menu_said(m);
		if (m == 0)
			folder_new(k);
		else if (m == 2)
			folder_rename(k);
		else if (m == 3) {
			int f = move_pick(k);

			if (f >= -1)
				folder_move(k, f);
		} else if (m == 5)
			folder_trash(k);
	}
}

static void row_menu(short mx, short my, long i)
{
	LROW *r = doc_at(i);

	if (!r)
		return;
	if (r->kind == R_TRASH) {
		static const char *const lab[] = { "Put back", "-", "Empty the Trash" };
		short k = popup_m(mx, my, lab, 3);

		menu_said(k);

		if (k == 0)
			ask(LW_RESTORE, NULL, r->path);
		else if (k == 2 && alert(1, "[2][Empty the Trash? Its documents|are deleted from the Library.][Cancel|Empty]") == 2)
			ask(LW_EMPTY, NULL, NULL);
		return;
	} else {
		static const char *const lab[] = { "Open", "Open the original", "-", "Make it for this Atari", "-",
						   "Rename...", "Move to...", "-", "Move to the Trash" };
		short k = popup_m(mx, my, lab, 9);

		menu_said(k);

		if (k == 0)
			open_row(i, 0);
		else if (k == 1)
			open_row(i, 1);
		else if (k == 3)
			ask(LW_LATER, r->path, NULL);
		else if (k == 5)
			rename_row(r);
		else if (k == 6) {
			/* the folders open where Move to... was chosen */
			int f = move_pick(-1);

			if (f >= -1)
				move_row(r, f);
		} else if (k == 8)
			ask(LW_DELETE, r->path, NULL);
	}
}

/* the button held at x, y: 1 once it has moved a few pixels (a drag), 0 let go first */
static int dragging(short x, short y)
{
	short mx, my, b, k;

	for (;;) {
		graf_mkstate(&mx, &my, &b, &k);
		if (!(b & 1))
			return 0;
		if (mx - x > 3 || x - mx > 3 || my - y > 3 || y - my > 3)
			return 1;
		evnt_timer_(10);
	}
}

/* a press on the line between the folders and the list: the line dragged
   (the AES's box), the folders column as wide as where it is let go, kept
   in EPDF.INF (decided 13 Dec 2026) */
static int sep_drag(short mx, short my)
{
	GRECT f;
	short sx, nx, ny, lo, hi;
	int w;

	part_folds(&f);
	sx = f.x + f.w;
	if (mx < sx - 2 || mx > sx + 2 || my < f.y || my >= f.y + f.h)
		return 0;
	lo = work.x + FOLD_MIN * cw + cw;
	hi = work.x + work.w - (LIST_MIN + 1) * cw;
	if (hi < lo)
		return 1;
	graf_mouse(FLAT_HAND, NULL);
	graf_dragbox(3, f.h, sx - 1, f.y, lo - 1, f.y, hi - lo + 3, f.h, &nx, &ny);
	graf_mouse(ARROW, NULL);
	w = (nx + 1 - work.x - cw + cw / 2) / cw;
	if (w < FOLD_MIN)
		w = FOLD_MIN;
	if (w != fold_w) {
		char n[8];

		fold_w = w;
		layout();
		font_sys_pop();
		redraw(&work);
		font_sys_push();
		epdf_lib_folds_set(fold_w);
		snprintf(n, sizeof n, "%d", fold_w);
		log_event("libwin-folds", n, NULL);
	}
	return 1;
}

/* a document's row dragged: let go on a folder, it moves there; on the
   Trash, it goes to the Trash */
static void row_drag(short mx, short my)
{
	GRECT l, f;
	short nx, ny, x, y, b, k;
	long i = lv.cur;
	LROW *r = doc_at(i);
	int fi;

	if (!r || r->kind == R_TRASH || !dragging(mx, my))
		return;
	part_list(&l);
	part_folds(&f);
	graf_mouse(FLAT_HAND, NULL);
	graf_dragbox(l.w / 2, ch, mx - cw, my - ch / 2, work.x, work.y, work.w, work.h, &nx, &ny);
	graf_mouse(ARROW, NULL);
	graf_mkstate(&x, &y, &b, &k);
	if (!inside(&f, x, y))
		return;
	fi = ftop + (y - f.y - 2) / ch;
	{
		char n[16];

		snprintf(n, sizeof n, "%d", fi);
		log_event("libwin-drop", r->disp, n);
	}
	if (fi >= 2 && fi < nfolds + 2)
		move_row(r, row_node(fi));
	else if (fi == nfolds + 2)
		ask(LW_DELETE, r->path, NULL);
}

static void folds_redraw(void)
{
	GRECT r;

	part_folds(&r);
	r.w += 1;
	redraw(&r);
}

static void folder_pick(int i)
{
	int k;

	if (i < 0 || i >= nfolds + 3 || i == fcur)
		return;
	fcur = i;
	k = row_node(i);
	snprintf(cur_fold, sizeof cur_fold, "%s", k >= 0 ? fn[k].path : "");
	tree_scroll();
	rows_free();
	searched = 0;
	folds_redraw();
	list_asked(0);
	{
		char s[96];

		snprintf(s, sizeof s, "Loading %s...", i == F_ALL ? "All documents" : i == F_RECENT ? "Recent" :
			 k >= 0 ? fn[k].disp : "the Trash");
		say_loading(s);
	}
}

/* a folder opened or closed (its arrow, or Right and Left): its sub-folders
   asked of the Pi the first time; closed over the chosen folder, it is chosen */
static void folder_toggle(int k)
{
	char s[64];

	if (k < 0 || (!fn[k].open && !node_may_open(k)))
		return;
	fn[k].open = !fn[k].open;
	if (fn[k].open && !fn[k].listed) {
		tree_ask(fn[k].path);
		snprintf(wait_path, sizeof wait_path, "%s", fn[k].path);
		snprintf(s, sizeof s, "Loading the folders in %s...", fn[k].disp);
		say_loading(s);
	}
	snprintf(s, sizeof s, "%s", fn[k].open ? "open" : "closed");
	log_event("libwin-fold", s, fn[k].path);
	if (!fn[k].open && cur_fold[0] && strcmp(cur_fold, fn[k].path) && under(cur_fold, fn[k].path)) {
		snprintf(cur_fold, sizeof cur_fold, "%s", fn[k].path);
		tree_changed();
		rows_free();
		searched = 0;
		list_asked(0);
	} else
		tree_changed();
	folds_redraw();
}

/* a folder's row dragged in the column: let go on another folder, it moves
   into it; on All documents, to the top; on the Trash, to the Trash */
static void folder_drag(short mx, short my, int k)
{
	GRECT f;
	short nx, ny, x, y, b, ks;
	int fi;

	if (!dragging(mx, my))
		return;
	part_folds(&f);
	graf_mouse(FLAT_HAND, NULL);
	graf_dragbox(f.w - cw, ch, f.x + cw / 2, my - ch / 2, work.x, work.y, work.w, work.h, &nx, &ny);
	graf_mouse(ARROW, NULL);
	graf_mkstate(&x, &y, &b, &ks);
	if (!inside(&f, x, y))
		return;
	fi = ftop + (y - f.y - 2) / ch;
	{
		char n[16];

		snprintf(n, sizeof n, "%d", fi);
		log_event("libwin-folder-drop", fn[k].disp, n);
	}
	if (req_on && !fold_op && fi >= F_ALL && fi <= nfolds + 2 && (fi < 2 || fi == nfolds + 2 || row_node(fi) != k)) {
		/* (a listing still coming, the chosen folder's: the move when it ends) */
		snprintf(drop_from, sizeof drop_from, "%s", fn[k].path);
		drop_to = fi == F_ALL ? -1 : fi == nfolds + 2 ? -2 : row_node(fi);
		snprintf(drop_into, sizeof drop_into, "%s", drop_to >= 0 ? fn[drop_to].path : "");
		drop_on = 1;
		return;
	}
	if (fi == F_ALL)
		folder_move(k, -1);
	else if (fi >= 2 && fi < nfolds + 2 && row_node(fi) != k)
		folder_move(k, row_node(fi));
	else if (fi == nfolds + 2)
		folder_trash(k);
}

/* the folders' bar's callbacks: the column moved by n rows, or to row t */
static int fbar_scroll(long n)
{
	int was = ftop;

	ftop += (int)n;
	tree_clamp();
	if (ftop == was)
		return 0;
	fbar.top = ftop;
	{	/* the slider's old and new places, then the rows each over its own ground (no flash) */
		GRECT g = pb_moved(&fbar, was), rows;

		redraw(&g);
		part_folds(&rows);
		rows.w -= pb_width();
		scrolling = 1;
		redraw(&rows);
		scrolling = 0;
	}
	{
		char t[16];

		snprintf(t, sizeof t, "%d", ftop);
		log_event("libwin-fscroll", t, NULL);
	}
	return 1;
}

static int fbar_goto(long t)
{
	return fbar_scroll(t - ftop);
}

int libview_click(short mx, short my, short clicks, short kstate, short right)
{
	GRECT r;
	int col = 0, a;

	(void)kstate;
	if (wh < 0)
		return 0;
	{
		char c[40];

		snprintf(c, sizeof c, "%d,%d %d%s", mx, my, clicks, right ? " right" : "");
		log_event("libwin-click", c, NULL);
	}
	font_sys_push();
	if (!right && sep_drag(mx, my)) {
		font_sys_pop();
		return 1;
	}
	part_list(&r);
	if (inside(&r, mx, my)) {
		if (focus_folds) {
			focus_folds = 0;
			font_sys_pop();
			redraw(&work);
			font_sys_push();
		}
		a = lv_click(&lv, mx, my, clicks, right, &col);
		if (a == LV_SELECT && !right && clicks == 1)
			row_drag(mx, my);
		font_sys_pop();
		if (a == LV_OPEN)
			open_row(lv.cur, 0);
		else if (a == LV_MENU)
			row_menu(mx, my, lv.cur);
		else if (a == LV_SORT && !is_trash() && fcur != F_RECENT && !searched) {
			if (col == sort_col)
				sort_rev = !sort_rev;
			else {
				sort_col = col;
				sort_rev = col == 3;	/* (Added: the newest first) */
			}
			lv.sort = sort_col;
			lv.rev = sort_rev;
			rows_free();
			list_asked(0);
		}
		return 1;
	}
	part_folds(&r);
	if (fbar_set() && inside(&fbar.r, mx, my)) {
		font_sys_pop();
		if (!right)
			pb_click(&fbar, mx, my, fbar_scroll, fbar_goto);
		return 1;
	}
	if (inside(&r, mx, my)) {
		int row = ftop + (my - r.y - 2) / ch, k = row_node(row);
		short cell = (short)((mx - r.x - cw / 2) / cw);

		font_sys_pop();
		if (!focus_folds) {
			focus_folds = 1;
			redraw(&work);
		}
		if (row >= nfolds + 3)
			return 1;
		if (right) {
			folder_pick(row);
			folder_menu(mx, my, row);
		} else if (k >= 0 && node_may_open(k) && (cell == fn[k].depth * 2 || (clicks == 2 && fcur == row)))
			folder_toggle(k);	/* (its arrow; or a double click on it) */
		else {
			folder_pick(row);
			if (k >= 0 && clicks == 1)
				folder_drag(mx, my, k);
		}
		return 1;
	}
	mode_box(&r);
	if (inside(&r, mx, my)) {
		static const char *const lab[] = { "Titles", "Titles and text" };
		short k;

		font_sys_pop();
		k = popup_m(r.x, r.y + r.h, lab, 2);
		if (k >= 0 && k != find_text) {
			find_text = k;
			part_find(&r);
			redraw(&r);
		}
		return 1;
	}
	font_sys_pop();
	focus_folds = 0;
	part_find(&r);
	redraw(&r);
	return 1;
}

int libview_key(short kstate, short key)
{
	int sc = (key >> 8) & 0xff, c = key & 0xff, a;
	GRECT r;

	if (wh < 0)
		return 0;
	if (sc == 0x01 && lib_busy()) {		/* Esc: the opening or storing under way stopped */
		lib_stop();
		return 1;
	}
	if (sc == 0x0f) {			/* Tab: the folders or the list */
		focus_folds = !focus_folds;
		redraw(&work);
		return 1;
	}
	if (focus_folds && (sc == 0x48 || sc == 0x50)) {
		folder_pick(fcur + (sc == 0x48 ? -1 : 1));
		return 1;
	}
	if (focus_folds && (sc == 0x4b || sc == 0x4d)) {	/* Left, Right: close or open, or to its parent, its first sub-folder */
		int k = row_node(fcur);

		if (k < 0)
			return 1;
		if (sc == 0x4d) {
			if (!fn[k].open)
				folder_toggle(k);
			else if (k + 1 < nfn && fn[k + 1].depth > fn[k].depth)
				folder_pick(fcur + 1);
		} else if (fn[k].open)
			folder_toggle(k);
		else if (fn[k].depth > 0) {
			char par[260];
			int i;

			parent_of(fn[k].path, par, sizeof par);
			for (i = 0; i < nfolds; i++)
				if (!strcmp(fn[fvis[i]].path, par))
					folder_pick(i + 2);
		}
		return 1;
	}
	if (sc == 0x1c || sc == 0x72) {		/* Return: a text find, or the row opened */
		if (find_text && find[0] && (!searched || strcmp(asked, find))) {
			rows_free();
			list_asked(1);
			find_at = 0;
			say("Finding it in the pages' text on the Pi...");
			return 1;
		}
		if (lv.cur >= 0)
			open_row(lv.cur, 0);
		return 1;
	}
	font_sys_push();
	a = lv_key(&lv, kstate, key);
	font_sys_pop();
	if (a != LV_NONE)
		return 1;
	if (kstate & 4)
		return 0;		/* (Control: the menus' keys) */
	if (sc == 0x01 && !find[0])
		return 0;
	/* the find field: the letters, Backspace, Delete, Left, Right, Esc */
	if (lf_edit(&ff, key, (short)c, kstate)) {
		find_at = tos_ms() + 300;	/* (a burst of typing: one request) */
		part_find(&r);
		redraw(&r);
		return 1;
	}
	return 0;
}

/* the main loop's turn: 1 while the window wants another soon */
int libview_turn(void)
{
	if (wh < 0)
		return 0;
	if (find_at && (long)(tos_ms() - find_at) >= 0 && !req_on) {
		find_at = 0;
		if (strcmp(asked, find) || searched) {
			rows_free();
			list_asked(0);
		}
	}
	if (req_on) {
		if (lib_w_slice(40))
			ended();
	} else {
		/* the next 50 when the list nears its end */
		if (!want_list && more && lv.top + lv_shown(&lv) + 10 >= nrows) {
			want_list = searched ? 2 : 1;
			want_from = (int)nrows;
			more = 0;
		}
		if (drop_on)
			drop_now();
		if (!req_on)
			begin_next();
	}
	/* a job's progress in the status line (opening, storing) */
	if (lib_busy()) {
		static unsigned long last;
		char w[80], s[96];
		long d, t;

		if (tos_ms() - last > 500) {
			last = tos_ms();
			lib_words(w, sizeof w, &d, &t);
			if (t > 0)
				snprintf(s, sizeof s, "%s \xFA %ld%% \xFA Esc stops", w, d * 100 / t);
			else
				snprintf(s, sizeof s, "%s \xFA Esc stops", w);
			say(s);
			busy_shown = 1;
		}
	} else if (busy_shown) {
		busy_shown = 0;
		list_asked(searched);	/* (its state now: ready) */
	}
	return req_on || want_list || want_folders || find_at || drop_on || lib_busy();
}

/* a document opened from the window ended: its row drawn as it is now */
void libview_opened(int ok)
{
	if (wh < 0)
		return;
	say(ok ? "Opened in a window of its own" : "Not opened");
	list_asked(searched);
	want_from = 0;
}

/* ---- Store document... ---- */

static char st_name[FP_LONG], st_file[200];
static short st_now = 1, st_keep;

int libview_store(const char *local)
{
	DLGB b;
	short ok, cancel, fold, name_f, r, x, y, w, h, k, fsel_i = 0;
	char sizes[64], fl[48];
	const char *base = strrchr(local, '\\');
	long n;

	if (wh < 0 && !libview_open())
		return 0;
	if (lib_busy()) {
		alert(1, "[1][EPDF is still busy with|the Library.][ OK ]");
		return 0;
	}
	snprintf(st_file, sizeof st_file, "%s", local);
	snprintf(st_name, sizeof st_name, "%s", base ? base + 1 : local);
	n = (long)strlen(st_name);
	if (n > 4 && !strcasecmp(st_name + n - 4, ".pdf"))
		st_name[n - 4] = 0;
	epdf_lib_title_of(local, st_name, sizeof st_name);	/* (the PDF's own title, where it has one) */
	{
		long sz = pf_size(local);

		size_str(sz, sizes, sizeof sizes);
	}
	fsel_i = row_node(fcur) >= 0 ? row_node(fcur) + 1 : 0;	/* (fn's index + 1, 0 the top) */
	if (!db_alloc(&b, 24, 8, 4, 2, 0)) {
		alert(1, "[1][Not enough memory for the dialog.][ OK ]");
		return 0;
	}
	db_begin(&b, 50, 13);
	db_band(&b, 50, " Store in the Library");
	db_text(&b, 2, 2, "File");
	{
		static char ft[44];

		snprintf(ft, sizeof ft, "%.30s  %s", base ? base + 1 : local, sizes);
		db_text(&b, 10, 2, ft);
	}
	db_text(&b, 2, 4, "Name");
	name_f = db_framed(&b, db_long(&b, 10, 4, st_name, 36, FP_LONG - 1, 0));
	db_text(&b, 2, 6, "Folder");
	snprintf(fl, sizeof fl, " %-20.20s \x02", fsel_i ? fn[fsel_i - 1].disp : "The top");
	fold = db_button(&b, 10, 6, 24, fl, TOUCHEXIT);
	db_tick(&b, 2, 8, "Make it for this Atari now", &st_now);
	db_tick(&b, 2, 9, "Keep my copy on this Atari too", &st_keep);
	cancel = db_button(&b, 24, 11, 11, "Cancel", EXIT);
	ok = db_button(&b, 37, 11, 11, "Store", EXIT | DEFAULT);
	db_end(&b);
	dlg_name("Store in the Library");
	dlg_open(b.tree, &x, &y, &w, &h);
	for (;;) {
		r = dlg_do(b.tree, name_f, cancel) & 0x7fff;
		if ((k = db_tick_hit(&b, r)) >= 0) {
			db_tick_flip(&b, k);
			continue;
		}
		if (r == fold) {
			int nl = move_targets(-1);
			short p;

			p = popup_m(x + 10 * b.wc, y + 7 * b.hc, mt_ptr, (short)nl);
			if (p >= 0 && p < nl) {
				fsel_i = mt_at[p] + 1;
				snprintf(fl, sizeof fl, " %-20.20s \x02", fsel_i ? fn[fsel_i - 1].disp : "The top");
				b.tree[fold].ob_spec = (long)fl;
				dlg_draw(b.tree, fold);
			}
			continue;
		}
		break;
	}
	dlg_close();
	db_free(&b);
	if (r != ok || !st_name[0])
		return 0;
	{
		char path[260];

		snprintf(path, sizeof path, "LIB:\\%s%s%s.pdf", fsel_i ? fn[fsel_i - 1].path : "", fsel_i ? "\\" : "", st_name);
		snprintf(stored_path, sizeof stored_path, "%s", path);
		store_later = st_now;
		store_drop_local = !st_keep;
		snprintf(store_local, sizeof store_local, "%s", local);
		log_event("libwin-store", path, st_now ? "make now" : "");
		if (!epdf_lib_store(local, path)) {
			stored_path[0] = 0;
			return 0;
		}
	}
	/* its row while it is sent: "sending" */
	{
		LROW *rw = row_new();

		if (rw) {
			memmove(rows + 1, rows, (size_t)nrows * sizeof *rows);
			rw = &rows[0];
			memset(rw, 0, sizeof *rw);
			rw->added = CT_NONE;
			rw->path = strdup(stored_path);
			lib_name_shown(st_name, rw->disp, sizeof rw->disp);
			rw->size = pf_size(local);
			rw->state = -1;
			if (rw->path) {
				nrows++;
				font_sys_push();
				lv_rows(&lv, nrows, 1);
				lv_set_cursor(&lv, 0);
				font_sys_pop();
				redraw(&work);
			}
		}
	}
	return 1;
}

/* EPDF's store ended (lib_ended): made for this Atari now, the local copy
   deleted where the user asked */
void libview_stored(int ok)
{
	if (!stored_path[0])
		return;
	if (ok) {
		if (store_drop_local && store_local[0] && !epdf_file_open(store_local)) {
			pf_remove(store_local);
			log_event("libwin-store", "local deleted", NULL);
		}
		if (store_later && wh >= 0)
			ask(LW_LATER, stored_path, NULL);
		else
			list_asked(0);
	} else
		list_asked(0);
	stored_path[0] = 0;
	store_local[0] = 0;
}

/* ---- the folders ---- */

static void got_folder(const REPO_ENT *e, void *u)
{
	(void)u;
	if (peeking) {
		if (e->dir && e->name[0] != '.')
			peek_n++;
		return;
	}
	if (!e->dir || npend >= (int)(sizeof pend / sizeof pend[0]) || e->name[0] == '.')
		return;
	if ((pend[npend] = strdup(e->name)) != NULL)
		npend++;
}
