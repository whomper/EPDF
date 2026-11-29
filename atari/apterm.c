/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * APTERM.PRG - a shutdown's AP_TERM sent to EPDF, for tests/hatari/mint.py
 * (decided 29 Nov 2026: a shutdown with unsaved changes asks first, and
 * Cancel stops it with AP_TFAIL). Started beside EPDF under XaAES: it waits
 * for EPDF to be there, then 60 seconds in half-second waits (one of 60
 * held EPDF back under XaAES; the rig makes a change
 * meanwhile), sends AP_TERM by appl_write as the AES would, says so through NatFeats ("APTERM sent"), and stays to hear the
 * AP_TFAIL that comes back to the AES (not to it): it ends after another
 * 60 seconds.
 */
#include <string.h>
#include "tos.h"
#include "gem.h"

long nf_on = 1;		/* a test program: NatFeats always */

int main(void)
{
	short me = appl_init(), id = -1, msg[8];
	int k;

	for (k = 0; k < 600 && id < 0; k++) {
		id = appl_find("EPDF    ");
		if (id < 0)
			evnt_timer_(500);
	}
	if (id < 0) {
		nf_debug("APTERM no EPDF\n");
		appl_exit();
		return 1;
	}
	nf_debug("APTERM found EPDF\n");
	for (k = 0; k < 120; k++)
		evnt_timer_(500);	/* (in short waits, as the AES's own clients do) */
	memset(msg, 0, sizeof msg);
	msg[0] = 50;			/* AP_TERM */
	msg[1] = me;
	msg[5] = 0;			/* the reason: a shutdown */
	appl_write(id, 16, msg);
	nf_debug("APTERM sent\n");
	for (k = 0; k < 120; k++)
		evnt_timer_(500);
	appl_exit();
	return 0;
}
