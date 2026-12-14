/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * OVERWIN.PRG - another program's window over EPDF's, for tests/hatari/
 * mint.py's "overlap" (the hub, 13 Dec 2026: under a multitasking AES what
 * a program draws outside a WM_REDRAW goes through its rectangle list
 * under BEG_UPDATE, the "wholly visible" check made inside the hold).
 * Started beside EPDF under XaAES: it waits for EPDF's window, opens its
 * own (after C:\OVERWIN.TXT's half seconds, else 20 s) over the lower right
 * of EPDF's work area, painted black on every
 * WM_REDRAW, and says where through NatFeats ("OVERWIN at X Y W H screen
 * W H"); then it sends EPDF's window WM_ARROWED, a line down and a page
 * down, 30 times, half a second apart, as the AES would for a click on
 * EPDF's scroll bar (EPDF scrolls while it is not on top), and says
 * "OVERWIN sent N". It stays, painting, for another 15 seconds (the rig's
 * shot: its window still black), then closes it, says "OVERWIN done" and
 * ends, so EPDF is on top again for its ^Q.
 */
#include <string.h>
#include "tos.h"
#include "gem.h"
#include <stdio.h>

long nf_on = 1;		/* a test program: NatFeats always */

static short vh, mine = -1;
static int mid;		/* C:\OVERWIN.TXT says "mid" */

static void paint(short x, short y, short w, short h)
{
	short r[4], a[4], o[4];

	wind_update(BEG_UPDATE);
	graf_mouse(256, NULL);		/* M_OFF */
	wind_get(mine, 11, &r[0], &r[1], &r[2], &r[3]);	/* WF_FIRSTXYWH */
	while (r[2] > 0 && r[3] > 0) {
		a[0] = r[0] > x ? r[0] : x;
		a[1] = r[1] > y ? r[1] : y;
		a[2] = (r[0] + r[2] < x + w ? r[0] + r[2] : x + w) - 1;
		a[3] = (r[1] + r[3] < y + h ? r[1] + r[3] : y + h) - 1;
		if (a[2] >= a[0] && a[3] >= a[1]) {
			memcpy(o, a, sizeof o);
			vs_clip(vh, 1, o);
			vr_recfl(vh, o);
		}
		wind_get(mine, 12, &r[0], &r[1], &r[2], &r[3]);	/* WF_NEXTXYWH */
	}
	graf_mouse(257, NULL);		/* M_ON */
	wind_update(END_UPDATE);
}

/* the messages for half a second */
static void serve(void)
{
	short msg[8];
	AEVENT ev;

	int k;

	for (k = 0; k < 10; k++) {
		memset(&ev, 0, sizeof ev);
		if (evnt_multi_(0x30, 0, 0, 0, 50, msg, &ev) & 0x10) {	/* MU_MESAG | MU_TIMER */
			if (msg[0] == 20 && msg[3] == mine)		/* WM_REDRAW */
				paint(msg[4], msg[5], msg[6], msg[7]);
		}
	}

}

int main(void)
{
	short me = appl_init(), id = -1, msg[8], wo[57], d, cw, ch, bw, bh;
	short ew = -1, ex, ey, eW, eH, dx, dy, dw, dh, x, y, w, h;
	int k, sent = 0;
	char s[96];

	for (k = 0; k < 600 && id < 0; k++) {
		id = appl_find("EPDF    ");
		if (id < 0)
			evnt_timer_(500);
	}
	if (id < 0) {
		nf_debug("OVERWIN no EPDF\n");
		appl_exit();
		return 1;
	}
	/* EPDF's window: the top one once EPDF has opened its document */
	wind_get(0, 4, &dx, &dy, &dw, &dh);	/* WF_WORKXYWH of the desktop */
	for (k = 0; k < 240 && ew <= 0; k++) {
		short t, o, d2;

		evnt_timer_(500);
		wind_get(0, 10, &t, &o, &d2, &d2);	/* WF_TOP: the handle, its owner */
		if (t > 0 && o == id)
			ew = t;
	}
	if (ew <= 0) {
		nf_debug("OVERWIN no window of EPDF\n");
		appl_exit();
		return 1;
	}
	{
		/* the half seconds to wait: C:\OVERWIN.TXT's number, else 40
		   (its pages read: the rig waits for them too) */
		char t[8];
		long f = Fopen("C:\\OVERWIN.TXT", 0), n = 0, halves = 40;

		if (f >= 0) {
			n = Fread((short)f, sizeof t - 1, t);
			Fclose((short)f);
			t[n > 0 ? n : 0] = 0;
			for (halves = 0, n = 0; t[n] >= '0' && t[n] <= '9'; n++)
				halves = halves * 10 + t[n] - '0';
			mid = strstr(t, "mid") != NULL;
		}
		for (k = 0; k < halves; k++)
			evnt_timer_(500);
	}
	{
		/* EPDF's window again: a zoom makes it anew (its horizontal bar) */
		short t, o, d2;

		wind_get(0, 10, &t, &o, &d2, &d2);
		if (t > 0 && o == id)
			ew = t;
	}
	wind_get(ew, 4, &ex, &ey, &eW, &eH);	/* WF_WORKXYWH */
	vh = graf_handle(&cw, &ch, &bw, &bh);
	for (k = 0; k < 10; k++)
		wo[k] = 1;
	wo[10] = 2;
	vh = v_opnvwk_(vh, wo);
	vsf_interior(vh, 1);
	vsf_color(vh, 1);
	vswr_mode(vh, 1);
	vsf_perimeter(vh, 0);
	if (mid) {
		/* "mid": over the middle third, from a few rows down: EPDF's
		   rectangle list then splits what is under it into a left and a
		   right piece (the hub, 14 Dec 2026) */
		x = (short)(ex + eW / 3);
		y = (short)(ey + 40);
		w = (short)(eW / 3);
		h = (short)(eH / 2);
	} else {
		x = (short)(ex + eW / 2);
		y = (short)(ey + eH / 3);
		w = (short)(eW / 2 - 8);
		h = (short)(eH / 2);
	}
	mine = wind_create(0x0001, dx, dy, dw, dh);	/* NAME */
	wind_set(mine, 2, 0, 0, 0, 0);		/* (no name: WF_NAME "") */
	{
		short ox, oy, ow, oh;

		/* the outer frame for that work area */
		wind_calc(1, 0x0001, x, y, w, h, &ox, &oy, &ow, &oh);
		wind_open(mine, ox, oy, ow, oh);
	}
	wind_get(mine, 4, &x, &y, &w, &h);
	snprintf(s, sizeof s, "OVERWIN at %d %d %d %d screen %d %d\n", x, y, w, h, dx + dw, dy + dh);
	nf_debug(s);
	for (k = 0; k < 4; k++)
		serve();
	for (k = 0; k < 30; k++) {
		memset(msg, 0, sizeof msg);
		msg[0] = 24;		/* WM_ARROWED */
		msg[1] = me;
		msg[3] = ew;
		msg[4] = (short)(k & 1 ? 1 : 3);	/* WA_DNPAGE, WA_DNLINE */
		appl_write(id, 16, msg);
		sent++;
		serve();
	}
	snprintf(s, sizeof s, "OVERWIN sent %d\n", sent);
	nf_debug(s);
	for (k = 0; k < 30; k++)
		serve();
	(void)d;
	wind_close(mine);
	wind_delete(mine);
	nf_debug("OVERWIN done\n");
	v_clsvwk(vh);
	appl_exit();
	return 0;
}
