/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * libcli.c - EPDF's side of the Library (libcli.h; docs/LIBRARY.md), in
 * epdflib.ovl. One session with the Library a run, opened in turns the
 * first time the family dialog asks whether the Library is there
 * (lib_ready: never waiting), kept while it answers, opened again after a
 * failure no sooner than 30 s on.
 *
 * Every exchange runs on a small stack of its own (coro.S): conn.c's waits
 * call pf_idle, which hands the machine back when the slice is up. The
 * dialog's own calls (a folder, a search) are slices in a loop under the
 * busy bee, as a folder on a floppy is read; opening and storing are the
 * main loop's turns (lib_slice), with the status bar's words.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tos.h"
#include "gem.h"
#include "plat.h"
#include "conn.h"
#include "repo.h"
#include "charset.h"
#include "ctime.h"
#include "pigate.h"
#include "scrsize.h"
#include "scrpens.h"
#include "gemui.h"
#include "alert.h"
#include "docview.h"
#include "epdf.h"
#include "gatedlg.h"
#include "libcli.h"
#include "libname.h"
#include "busy.h"
#include "libplace.h"
#include "trview.h"

void log_event(const char *what, const char *a, const char *b);	/* (epdf.c's) */

#define LIB_STACK (12L * 1024)
#define PREFIX "LIB:"

static char cache[160];
static char host[64], pass[64];
static LIBPLACE lp;
static int measured;			/* the screen's sizes and pens taken (on the main stack: the AES's) */

/* the request of EPDF's own under way (libplace's session and job stack; its kinds are EPDF's) */
enum { Q_NONE, Q_FETCH = LIBPLACE_APP | LIBPLACE_READ, Q_STORE = LIBPLACE_APP + 1, Q_EDIT = LIBPLACE_APP + 2,
       Q_COPY = LIBPLACE_APP + 3, Q_WIN = (LIBPLACE_APP + 4) | LIBPLACE_READ };
static LIBW *q_w;			/* the Library window's request (Q_WIN) */
static int q, q_done, q_rc, q_kind;
static char q_path[400], q_local[256], q_kept[24], q_err[200];
static long q_id, q_ver, q_base;
static char q_pw[384];
static char q_to[400], q_list[2048];
static const char *q_files[4];
static char q_file[4][200];
static int q_nfiles;
static int q_pw_on;
static int q_orig, want_orig;		/* the master as stored fetched (the Library window's Open the original) */
static long w_done, w_of;
static int w_phase;			/* 1 the Gateway makes it, 2 it comes, 3 it goes */

/* how the Gateway makes the documents for this Atari (Settings' Optimisation) */
static int c_pages, c_photos, c_optimise = 1, c_previews, c_keep, c_thumbs;
static int save_optimised;
static char save_title[FP_LONG];

static void pw_wipe(void)
{
	volatile char *v = q_pw;
	int k;
	for (k = 0; k < (int)sizeof q_pw; k++)
		v[k] = 0;
	q_pw_on = 0;
}

/* ---- the variant: pigate's options as the Library's lines ---- */

static int sz_page = 640, sz_pic = 640, sz_pen_n, sz_col;
static unsigned char (*sz_rgb)[3];

static void measure(void)
{
	short w, h;
	DOCVIEW *v = doc_view();

	scr_work_size(NAME | CLOSER | FULLER | MOVER | SIZER | UPARROW | DNARROW | VSLIDE, 8, &w, &h);
	sz_page = w;
	scr_work_size(NAME | CLOSER | FULLER | MOVER | SIZER | UPARROW | DNARROW | VSLIDE, 0, &w, &h);
	sz_pic = w;
	sz_col = v && v->pic_w > 0 ? v->pic_w : sz_pic;
	if (planes <= 8 && !sz_rgb)
		sz_rgb = malloc(256 * sizeof *sz_rgb);
	sz_pen_n = sz_rgb && c_optimise ? scr_pens(vdi_h, planes, sz_rgb) : 0;
}

/* the options pdfgate's query would carry, each its own line, a long value
   (pens) given again in pieces under 480 characters (LIBRARY.md); the
   options the Library has; translate while View > Translate is on (the Gateway
   translates each page with the copy, as pdfgate's translate=: AERA-Gateway
   1.81; an older Library refuses it and EPDF translates the copy itself) */
static char vline[16][500];
static char v_tr[8];		/* the translate the session's variant carries ("": none) */
static int no_tr;		/* this Library refused translate */
static int tr_skip;		/* a fetch made again without it */
static int no_tc;		/* this Library refused truecolour (before AERA-Gateway 1.84) */
static int v_tc;		/* the session's variant carries truecolour=1 */

static const char *want_tr(void)
{
	return !no_tr && !tr_skip && tr_on() && tr_to()[0] ? tr_to() : "";
}

static int variant_lines(char *buf, int n, const char **line, int most)
{
	static const char *const pg[] = { NULL, "none", "mono", "colouronly", "colour" };
	static const char *const ok[] = { "pages", "photos", "pictures", "page_width", "picture_width", "double", "pens",
					  "column", "aspect", "thumbs", "keep", "translate", "truecolour" };
	PGOPT o;
	char *p, *e;
	int k = 0, i;

	memset(&o, 0, sizeof o);
	o.pages = c_pages > GWP_AUTO && c_pages <= GWP_BOTH ? pg[c_pages] : planes >= 4 ? "colouronly" : "mono";
	o.photos = c_photos ? "jpeg" : "indexed";	/* (the Library takes it since AERA-Gateway 1.70) */
	o.pictures = "screen";
	o.page_w = sz_page;
	o.pic_w = sz_pic;
	o.page_double = -1;
	o.thumbs = c_previews == GWV_ON || (c_previews == GWV_STRIP && c_thumbs);
	o.keep = c_keep;
	snprintf(v_tr, sizeof v_tr, "%s", want_tr());
	o.translate = v_tr[0] ? v_tr : NULL;
	/* a true-colour screen's pages, as a direct conversion's (decided 8 Dec
	   2026: the Library's copy the same as the Gateway's) */
	o.true_colour = v_tc = !no_tc && planes > 8 && c_optimise;
	if (sz_pen_n >= 2) {
		o.pen_n = sz_pen_n;
		o.pen_rgb = (const unsigned char (*)[3])sz_rgb;
		o.pen_col = sz_col;
		o.pen_aspect = pix_aspect;
	}
	if (pg_query(&o, "", buf, n) < 0)
		return 0;
	for (p = buf + 1; *p && k < most; p = e) {
		char *eq;
		e = strchr(p, '&');
		if (e)
			*e++ = 0;
		else
			e = p + strlen(p);
		eq = strchr(p, '=');
		if (!eq)
			continue;
		for (i = 0; i < (int)(sizeof ok / sizeof ok[0]); i++)
			if ((int)strlen(ok[i]) == eq - p && !strncmp(p, ok[i], (size_t)(eq - p)))
				break;
		if (i == (int)(sizeof ok / sizeof ok[0]))
			continue;
		/* a value of more than 470: "pens=PART" lines, joined by the Gateway */
		{
			int nl = (int)(eq - p), at = 0, vl = (int)strlen(eq + 1);
			do {
				int part = vl - at > 470 ? 470 : vl - at;
				if (k >= most || k >= 16)
					return k;
				snprintf(vline[k], sizeof vline[k], "%.*s=%.*s", nl, p, part, eq + 1 + at);
				line[k] = vline[k];
				k++;
				at += part;
			} while (at < vl);
		}
	}
	return k;
}

/* the variant set on the session; one with truecolour or translate refused
   is set again without it, and it isn't asked of this Library again */
static int set_variant(REPO *rp, char *vb, int nvb, const char **lines, const char *pw)
{
	int n = variant_lines(vb, nvb, lines, 16), rc = repo_variant(rp, lines, n, pw);
	if (rc != 1 && v_tc && ftp_alive(rp->f)) {
		log_event("library", "no-truecolour", rp->err);
		no_tc = 1;
		n = variant_lines(vb, nvb, lines, 16);
		rc = repo_variant(rp, lines, n, pw);
	}
	if (rc != 1 && v_tr[0] && ftp_alive(rp->f)) {
		log_event("library", "no-translate", rp->err);
		no_tr = 1;
		n = variant_lines(vb, nvb, lines, 16);
		rc = repo_variant(rp, lines, n, pw);
	}
	return rc;
}

/* ---- the job ---- */

static void work(long done, long of)
{
	w_phase = ftp_progress ? 2 : 1;	/* (the bytes while RETR runs, else the Gateway's pages) */
	w_done = done;
	w_of = of;
}

/* the dialog's path ("LIB:\Manuals\x.pdf", "\Manuals\") as the Library's ("/Manuals/x.pdf"); the last
   part in the Atari's set when atari_last (a name typed to save as) */
static void lib_path(const char *in, char *out, int n, int atari_last)
{
	const char *p = !strncmp(in, PREFIX, 4) ? in + 4 : in, *last = strrchr(p, '\\');
	int k = 0;
	for (; *p && k < n - 1; p++) {
		if (atari_last && last && p == last + 1) {
			long len;
			char *u = atari_to_utf8(p, (long)strlen(p), &len);
			if (u) {
				snprintf(out + k, (size_t)(n - k), "%s", u);
				free(u);
				return;
			}
		}
		out[k++] = *p == '\\' ? '/' : *p;
	}
	out[k] = 0;
	if (k > 1 && out[k - 1] == '/')
		out[k - 1] = 0;		/* (a folder: "/Manuals") */
	if (!out[0])
		snprintf(out, (size_t)n, "/");
}

static int win_request(REPO *rp, LIBW *w)
{
	char path[400];
	long n = 0;

	lib_path(w->path ? w->path : "", path, sizeof path, 0);
	w->total = w->ready = 0;
	w->where[0] = 0;
	switch (w->what) {
	case LW_FOLDERS:
		return repo_list(rp, path, REPO_BY_NAME, 0, w->ent, w->u);
	case LW_TITLES:
		return repo_find_title(rp, path, w->words ? w->words : "", w->by, w->desc, w->from, 50, w->ent, w->u,
				       &w->total, &w->ready);
	case LW_RECENT:
		return repo_recent(rp, w->from, 50, w->ent, w->u, &w->total);
	case LW_SEARCH:
		return repo_search(rp, path, w->words ? w->words : "", w->from, 50, w->hit, w->u, &w->total);
	case LW_TRASH:
		return repo_trash_list(rp, w->from, 50, w->trash, w->u, &w->total);
	case LW_RESTORE:
		return repo_trash_restore(rp, w->words, w->where, sizeof w->where, &w->total, &w->ready);
	case LW_EMPTY:
		n = 0;
		w->what = LW_EMPTY;
		{
			int rc = repo_trash_empty(rp, &n);

			w->total = n;
			return rc;
		}
	case LW_LATER:
		return repo_prepare_later(rp, path);
	case LW_DELETE:
		return repo_delete(rp, path, w->dir);
	case LW_MKDIR: {
		char cmdline[440];

		/* (MKD, as EConvert's folder uploads: the Library's name rules,
		   553, come back in the reply) */
		snprintf(cmdline, sizeof cmdline, "MKD %s", path);
		if (strpbrk(path, "\r\n"))
			return 0;
		if (ftp_quote(rp->f, cmdline) / 100 == 2)
			return 1;
		snprintf(rp->err, sizeof rp->err, "Can't make the folder: %.150s", rp->f->err[0] ? rp->f->err : rp->f->reply);
		return 0;
	}
	case LW_RENAME: {
		char to[400];

		lib_path(w->words ? w->words : "", to, sizeof to, 0);
		return repo_rename(rp, path, to);
	}
	}
	return 0;
}

/* the variant libplace sets on each session it opens (on the job's stack) */
static int app_variant(REPO *r, char *err, int errlen)
{
	char vb[2200];
	const char *lines[16];
	(void)err;
	(void)errlen;
	return set_variant(r, vb, sizeof vb, lines, 0);
}

/* EPDF's own requests, on libplace's session and stack: the Library window's, a document's opening, store, edit
   and copy */
static int app_job(REPO *rp, int kind, void *arg)
{
	char vb[2200];
	const char *lines[16] = { 0 };
	int rc = 0;

	switch (kind) {
	case Q_FETCH:
		if (q_pw_on) {		/* (the variant again, its password last: this PREPARE's alone) */
			rc = set_variant(rp, vb, sizeof vb, lines, q_pw);
			if (rc != 1)
				break;
		} else if (strcmp(v_tr, want_tr())) {	/* (View > Translate turned on or off since) */
			rc = set_variant(rp, vb, sizeof vb, lines, 0);
			if (rc != 1)
				break;
		}
		w_phase = 1;
		if (q_orig) {
			/* the variant original: the master as it is (LIBRARY.md), then the session's again */
			rc = repo_variant(rp, lines, 0, 0);
			if (rc == 1) {
				w_phase = 2;
				rc = repo_fetch(rp, q_path, q_kind, work, q_local, sizeof q_local, &q_id, &q_ver);
			}
			if (set_variant(rp, vb, sizeof vb, lines, 0) != 1 && rc == 1)
				rc = 0;
			break;
		}
		rc = repo_fetch(rp, q_path, q_kind, work, q_local, sizeof q_local, &q_id, &q_ver);
		if (rc == 0 && v_tr[0] && !q_pw_on && !conn_stop && ftp_alive(rp->f)) {
			/* not made translated (the Gateway's translator away, the pair not installed):
			   made as it is, EPDF translating it itself; the next fetch asks again */
			log_event("library", "untranslated", rp->err);
			tr_skip = 1;
			rc = set_variant(rp, vb, sizeof vb, lines, 0);
			tr_skip = 0;
			if (rc == 1)
				rc = repo_fetch(rp, q_path, q_kind, work, q_local, sizeof q_local, &q_id, &q_ver);
		}
		break;
	case Q_STORE:
		w_phase = 3;
		rc = repo_store(rp, q_local, q_path, q_base, q_kept, sizeof q_kept, &q_id, &q_ver);
		break;
	case Q_EDIT:
		w_phase = 3;
		rc = repo_edit(rp, q_path, q_base, q_files, q_nfiles, q_list, work, q_kept, sizeof q_kept, &q_id, &q_ver);
		break;
	case Q_WIN:
		rc = win_request(rp, (LIBW *)arg);
		break;
	case Q_COPY:
		/* a Library document stored again under another name: its master fetched (the
		   variant original: the master as it is, LIBRARY.md) and stored there, then the
		   variant set again */
		w_phase = 3;
		rc = repo_variant(rp, lines, 0, 0);
		if (rc == 1) {
			snprintf(q_local, sizeof q_local, "%slc.pdf", cache);
			ftp_progress = 0;
			rc = ftp_get(rp->f, q_path, q_local, 0, -1, 0, 0) == 1 ? 1 : 0;
			if (rc == 1)
				rc = repo_store(rp, q_local, q_to, q_base, q_kept, sizeof q_kept, &q_id, &q_ver);
			pf_remove(q_local);
			q_local[0] = 0;
		}
		if (set_variant(rp, vb, sizeof vb, lines, 0) != 1 && rc == 1)
			rc = 0;
		break;
	}
	pw_wipe();
	return rc;
}

static void ensure_measured(void)
{
	if (!measured) {
		measure();
		measured = 1;
	}
}

/* a request begun: one of EPDF's at a time (its result read, or not begun) */
static int begin(int what, void *arg)
{
	if (q && !q_done)
		return 0;
	if (!libplace_begin(what, arg))
		return 0;
	q = what;
	q_done = 0;
	q_rc = 0;
	w_phase = 0;
	w_done = w_of = 0;
	q_err[0] = 0;
	return 1;
}

static const char *p_note(void)
{
	return save_optimised ? "Kept: this optimized copy, as it is" : "Kept: the original, made for each Atari";
}

static const char *p_propose(void)
{
	return save_title;
}

/* ---- EPDF's calls ---- */

void lib_setup(const char *h, unsigned short p, const char *pw, const char *dir)
{
	snprintf(host, sizeof host, "%s", h ? h : "");
	snprintf(pass, sizeof pass, "%s", pw ? pw : "");
	snprintf(cache, sizeof cache, "%s%s", dir, dir[0] && dir[strlen(dir) - 1] != '\\' ? "\\" : "");
	lp.host = host;
	lp.port = p;
	lp.pass = pass;
	lp.cache = cache;
	lp.all_files = 0;		/* (a plain file isn't a document EPDF can open) */
	lp.variant = app_variant;
	lp.job = app_job;
	lp.note = p_note;
	lp.propose = p_propose;
	lp.shown = lib_name_shown;
	lp.log = log_event;
	libplace_setup(&lp);
}

void lib_set_conv(int pages, int photos, int optimise, int previews, int keep, int thumbs)
{
	if (c_pages == pages && c_photos == photos && c_optimise == optimise && c_previews == previews && c_keep == keep &&
	    c_thumbs == thumbs)
		return;			/* (as it was: the session's variant stands) */
	c_pages = pages;
	c_photos = photos;
	c_optimise = optimise;
	c_previews = previews;
	c_keep = keep;
	c_thumbs = thumbs;
	measured = 0;
	ensure_measured();		/* (the pens depend on Optimise for) */
	libplace_stale();		/* (the variant set again on the next ask) */
}

const FP_PLACE *lib_place(void)
{
	return libplace();
}

void lib_set_save(int optimised_only, const char *title)
{
	save_optimised = optimised_only;
	snprintf(save_title, sizeof save_title, "%s", title ? title : "");
}

int lib_open(const char *path, const char *password)
{
	if (libplace_state() != 2 || !begin(Q_FETCH, 0))
		return 0;
	lib_path(path, q_path, sizeof q_path, 0);
	q_kind = 0;
	q_orig = want_orig;
	want_orig = 0;
	pw_wipe();
	if (password && password[0]) {
		snprintf(q_pw, sizeof q_pw, "%s", password);
		q_pw_on = 1;
		q_kind = 1;		/* (protected: its copy never kept for another opening) */
	}
	log_event("library-open", q_path, q_kind ? "with its password" : "");
	return 1;
}

int lib_store(const char *local, const char *path, long base)
{
	if (libplace_state() != 2 || !begin(Q_STORE, 0))
		return 0;
	lib_path(path, q_path, sizeof q_path, 1);
	snprintf(q_local, sizeof q_local, "%s", local);
	q_base = base;
	log_event("library-store", q_path, base ? "replacing" : "new");
	return 1;
}

int lib_edit(const char *path, long base, const char *const *files, int nfiles, const char *list)
{
	int i;
	if (libplace_state() != 2 || nfiles > 4 || !begin(Q_EDIT, 0))
		return 0;
	lib_path(path, q_path, sizeof q_path, 0);
	q_base = base;
	q_nfiles = nfiles;
	for (i = 0; i < nfiles; i++) {
		snprintf(q_file[i], sizeof q_file[i], "%s", files[i]);
		q_files[i] = q_file[i];
	}
	snprintf(q_list, sizeof q_list, "%s", list);
	log_event("library-edit", q_path, NULL);
	return 1;
}

int lib_copy(const char *from, const char *to, long base)
{
	if (libplace_state() != 2 || !begin(Q_COPY, 0))
		return 0;
	lib_path(from, q_path, sizeof q_path, 0);
	lib_path(to, q_to, sizeof q_to, 1);
	q_base = base;
	log_event("library-copy", q_path, q_to);
	return 1;
}

/* ---- the Library window's requests (libview.c), in its own turns ---- */

int lib_w_begin(LIBW *w)
{
	if (libplace_state() != 2) {
		ensure_measured();
		libplace_ready();	/* (the session opened in the window's turns) */
		return libplace_state() == 3 ? -1 : 0;
	}
	q_w = w;
	if (!begin(Q_WIN, w)) {
		q_w = 0;
		return 0;
	}
	return 1;
}

int lib_w_slice(int ms)
{
	if (q != Q_WIN)
		return 1;
	return lib_slice(ms);
}

int lib_w_end(char *why, int n)
{
	int rc = q_rc;

	if (q != Q_WIN)
		return 0;
	if (why)
		snprintf(why, (size_t)n, "%s", q_err);
	libplace_lost();		/* (the session closed when its line is dead; a stop forgotten) */
	q = Q_NONE;
	q_w = 0;
	return rc;
}

int lib_w_state(void)
{
	int st = libplace_state();
	return st == 2 ? 1 : st == 3 ? -1 : 0;
}

void lib_original(int on)
{
	want_orig = on;
}

int lib_busy(void)
{
	return q && q != Q_WIN && !q_done ? (q == Q_STORE || q == Q_EDIT || q == Q_COPY ? LIBJ_STORE : LIBJ_OPEN) : LIBJ_NONE;
}

int lib_slice(int ms)
{
	int rc;

	if (!q || q_done)
		return 1;
	if (libplace_slice(ms, &rc)) {
		q_rc = rc;
		q_done = 1;
		snprintf(q_err, sizeof q_err, "%s", libplace_err());
		pw_wipe();
	}
	return q_done;
}

static void size_words(char *s, size_t n, long bytes)
{
	if (bytes >= 1024L * 1024L)
		snprintf(s, n, "%ld.%ld MB", bytes / (1024L * 1024L), bytes % (1024L * 1024L) * 10 / (1024L * 1024L));
	else
		snprintf(s, n, "%ld KB", (bytes + 1023) / 1024);
}

/* the session opened from EPDF's start, a turn at a time, so the file
   dialog's first look finds the Library there: 1 while it is opening */
int lib_warm(void)
{
	int st = libplace_state();

	if (st == 0 || st == 3)
		ensure_measured();
	libplace_ready();
	return libplace_state() == 1;
}

const char *lib_words(char *w, int n, long *done, long *total)
{
	char a[16], b[16];
	*done = w_done;
	*total = w_of > 0 ? w_of : 0;
	if (q == Q_STORE || q == Q_COPY || (q == Q_EDIT && !(w_of > 0))) {
		snprintf(w, (size_t)n, "Storing in the Library");
		*done = *total = 0;
	} else if (q == Q_EDIT)
		snprintf(w, (size_t)n, "Storing in the Library: step %ld of %ld", w_done, w_of);
	else if (w_phase == 1 && w_of > 0)
		snprintf(w, (size_t)n, "Making it for this Atari: page %ld of %ld", w_done, w_of);
	else if (w_phase == 2 && w_of > 0) {
		size_words(a, sizeof a, w_done);
		size_words(b, sizeof b, w_of);
		snprintf(w, (size_t)n, "Opening from the Library: %s of %s", a, b);
	} else {
		snprintf(w, (size_t)n, "Opening from the Library");
		*done = *total = 0;
	}
	return w;
}

int lib_result(char *local, int nlocal, long *id, long *ver, char *kept, int nkept, char *why, int nwhy)
{
	int rc = q_rc;
	if (!q_done)
		return 0;
	if (local)
		snprintf(local, (size_t)nlocal, "%s", q_local);
	if (id)
		*id = q_id;
	if (ver)
		*ver = q_ver;
	if (kept)
		snprintf(kept, (size_t)nkept, "%s", q_kept);
	if (why)
		snprintf(why, (size_t)nwhy, "%s", q_err);
	if (rc == 0)
		libplace_lost();
	q = Q_NONE;
	return rc;
}

void lib_stop(void)
{
	if (q && !q_done)
		libplace_stop();
}

void lib_title(const char *path, char *out, int n)
{
	const char *b = strrchr(path, '\\');
	char t[FP_LONG];
	size_t k;
	snprintf(t, sizeof t, "%s", b ? b + 1 : path);
	k = strlen(t);
	if (k > 4 && !strcasecmp(t + k - 4, ".pdf"))
		t[k - 4] = 0;
	lib_name_shown(t, out, n);
}

void lib_close(void)
{
	libplace_close();
}

/* ftp.c's platform calls that EPDF.PRG doesn't have: a transfer's buffer
   from the heap (a Library copy is a few hundred KB), and no file dates */
void *pf_bigbuf(long want, long *got, int *tt)
{
	long n = want > 32768L ? 32768L : want < 4096 ? 4096 : want;
	void *p = malloc(n);
	*got = p ? n : 0;
	if (tt)
		*tt = 0;
	return p;
}

void pf_bigfree(void *p)
{
	free(p);
}

int pf_settime_h(int h, const PFTIME *t)
{
	(void)h;
	(void)t;
	return -1;
}
