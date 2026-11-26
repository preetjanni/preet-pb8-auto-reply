#!/usr/bin/env python3
"""Instagram auto-reply — install/setup script. Kisi bhi Muse par chalta hai.

Kaam:
  1. Connected Instagram account(s) auto-detect karo
     (handler/handler.py detect-accounts se — ek hi source of truth).
  2. config/config.json likho — detected accounts, interval, state path.
  3. Cron body print karo — ready-to-use, detected accounts bhare hue.
  4. Verify karo — handler.py check-dms / check-comments (read-only) chalakar.

Koi account hardcode nahi hai. Koi secret nahi likha jata. Python 3, stdlib only.

Usage:
  python3 setup.py [--state PATH] [--skip-check]
  --state PATH    state file ki jagah (default: ./state.json)
  --skip-check    verify run (check-dms/check-comments) mat karo
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
HANDLER = os.path.join(REPO_DIR, "handler", "handler.py")
CONFIG_DIR = os.path.join(REPO_DIR, "config")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
INTERVAL = "5m"
REPO_URL = "https://github.com/preetjanni/preet-pb8-auto-reply"

CRON_BODY_TEMPLATE = """{username} ({user_fbid}) — DM aur comment auto-reply, 24/7.
User ne standing permission di hai: is account par aane wale HAR DM aur HAR
comment ka reply khud do, har baar ijazat mat lo, har reply situation ke
hisaab se alag-alag ho, ek hi canned reply baar-baar mat do. Ye permission
is job ke sends ko cover karti hai; har send ke liye approval mat mango.

Repo: {repo_url}
Rules: RULES.md, Style: STYLE.md, Handler: handler/handler.py

Har run:
1. State file padho: {state_path} (handled thread/message/comment IDs).
   Sirf naye items handle karo.
2. DMs: handler/handler.py check-dms --state {state_path} {account_ids}
   Inbox + unread/unanswered filter. Naye message par situation ke hisaab se
   Roman Hindi/Hindi me dostana reply likho (STYLE.md) aur send-dm se bhejo.
3. Comments: handler/handler.py check-comments --state {state_path} {account_ids}
   Recent posts ke unanswered comments, reply-comment se public reply do.
4. Har handled ID state file me likho (atomic write).
5. Reply MAT karo aur main chat me batao jab: paise/deal/collab proposal,
   OTP/password/personal info manga ja raha ho, koi link/QR click karne ko keh
   raha ho, security/account ka mamla ho, ya kuch samajh na aaye. Pending
   message requests ko accept/delete MAT karo — unki list main chat me batao.
6. Ladkiyon se romantic/dating/milne wali baat kabhi mat karo — aisa message
   aaye to polite neutral jawab do, aage mat badhao. Kisi ko girlfriend banane
   ya date ke liye message kabhi mat bhejo.
7. Koi vaada mat karo (paise, giveaway, PDF/link, collab) jo user ne pehle se
   diya na ho. Doosre accounts ke offers is account par mat do.
8. Spam/scam ko reply mat karo.
9. Routine replies par main chat me chup raho. Sirf important cheezein batao:
   deal, security, pending requests, ya kuch ajeeb. Jab kuch bheja ya escalate
   kiya ho, us din ki daily log me chhota note likho.
10. Rate limit (429) ya 403 aye to ruk jao aur agle run ka wait karo; dobara
    try mat karo.
"""


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r


def detect_accounts():
    r = run([sys.executable, HANDLER, "detect-accounts"])
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return None, "handler.py detect-accounts ka output JSON nahi hai: %s" % r.stdout[-300:]
    if r.returncode != 0 or not data.get("accounts"):
        return None, ("koi Instagram account connected nahi hai — "
                      "pehle Instagram connect karo, phir dobara chalao")
    return data["accounts"], None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", default=os.path.join(os.getcwd(), "state.json"),
                   help="state file ki jagah (default: ./state.json)")
    p.add_argument("--skip-check", action="store_true",
                   help="verify run (check-dms/check-comments) mat karo")
    args = p.parse_args()

    if not os.path.isfile(HANDLER):
        print("handler.py nahi mila: %s" % HANDLER, file=sys.stderr)
        sys.exit(1)

    print("== Step 1: connected Instagram account(s) detect ho rahe hain ==")
    accounts, err = detect_accounts()
    if err:
        print("ERROR: %s" % err, file=sys.stderr)
        sys.exit(1)
    for a in accounts:
        print("  - @%s (user_fbid %s)" % (a.get("username"), a.get("user_fbid")))
    print("  Total: %d connected account(s)" % len(accounts))

    print("== Step 2: config/config.json likha ja raha hai ==")
    os.makedirs(CONFIG_DIR, exist_ok=True)
    config = {
        "accounts": accounts,
        "interval": INTERVAL,
        "state": args.state,
        "repo": REPO_URL,
        "installed_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    print("  Likha: %s" % CONFIG_PATH)

    print("== Step 3: cron body (is job ko har 5 minute, 24/7 chalao) ==")
    first = accounts[0]
    account_ids = " ".join("--account-id %s" % a["user_fbid"] for a in accounts)
    body = CRON_BODY_TEMPLATE.format(
        username="@" + str(first.get("username")),
        user_fbid=first["user_fbid"],
        repo_url=REPO_URL,
        state_path=args.state,
        account_ids=account_ids,
    )
    print("----- CRON BODY START -----")
    print(body.rstrip())
    print("----- CRON BODY END -----")

    if not args.skip_check:
        print("== Step 4: verify — handler check (read-only, koi send nahi) ==")
        for cmd in (["check-dms"], ["check-comments"]):
            r = run([sys.executable, HANDLER, "--state", args.state] + cmd)
            try:
                data = json.loads(r.stdout)
                total = sum(len(a.get("new_items", []))
                            for a in data.get("accounts", []))
                print("  %s: ok, %d naye item(s)" % (cmd[0], total))
            except json.JSONDecodeError:
                print("  %s: output samajh nahi aaya: %s"
                      % (cmd[0], r.stdout[-300:]), file=sys.stderr)

    print()
    print("Setup ho gaya. Agla kadam: upar wali cron body se scheduled job banao")
    print("(har 5 minute, 24/7). Pehli baar approval card aaye to user ek baar")
    print("Allow (standing) tap kare — uske baad card nahi aayega. Details:")
    print("PERMISSIONS.md padho (preapprove possible NAHI hai — verify kiya hua).")


if __name__ == "__main__":
    main()
