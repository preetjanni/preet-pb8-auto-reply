#!/usr/bin/env python3
"""Instagram auto-reply handler — connected Instagram account(s) ke DMs aur
comments ka triage + send helper. Kisi bhi Muse install par chalta hai.

Ye script khud reply NAHI likhta aur na hi khud se kuch bhejta hai. Iska kaam:
  * connected account(s) auto-detect karna (koi account hardcode nahi)
  * naye DM / comments dhoondhna (instagram-messages-cli, instagram-cli se)
  * har item ko triage karna: REPLY / ESCALATE / ROMANCE / SPAM / SKIP
  * agent ke likhe hue exact text ko bhejna (send-dm / reply-comment)
  * handled IDs ko state file me likhna (dobara reply na jaye)

Account kaise chunta hai:
  * `--account-id ID` diya ho to sirf wahi account.
  * Nahi diya ho to auto-detect: `instagram-messages-cli accounts` se
    `connected == true` wale accounts; agar wahan koi na mile to
    `instagram-cli accounts` wale sabhi accounts. Ek se zyada connected
    hon to SABHI ko check karta hai — jo connected hai, bas wahi.

Reply ka text hamesha agent (Muse) likhta hai — STYLE.md ke hisaab se, account
malik ki awaaz me, situation dekh kar. Script sirf category aur suggested
action batata hai; canned reply kabhi auto-send nahi hota.

Usage:
  handler.py detect-accounts
  handler.py check-dms [--account-id ID] [--limit N] [--state PATH]
  handler.py check-comments [--account-id ID] [--posts N] [--days N] [--state PATH]
  handler.py send-dm --account-id ID --thread-fbid ID --text '...' [--state PATH]
  handler.py reply-comment --account-id ID --media-id ID --comment-id ID --text '...' [--state PATH]
  handler.py mark-handled --kind dm|comment --id ID [--message-id MID] [--state PATH]

State file default: $INSTA_AUTOREPLY_STATE, warna ./state.json (jahan se chalao).
Cron install par --state se goal workspace ki hidden_files/state.json do.

Koi secret is script me nahi hai. Python 3, stdlib only. Koi paid service nahi.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

MSG_CLI = "/opt/hatch/bin/instagram-messages-cli"
IG_CLI = "/opt/hatch/bin/instagram-cli"
DEFAULT_STATE = os.environ.get(
    "INSTA_AUTOREPLY_STATE",
    os.path.join(os.getcwd(), "state.json"),
)

# --- triage keywords (lowercase substring match) ---------------------------
ESCALATE_WORDS = [
    "paise", "payment", "paytm", "upi", "bank", "kitne ka", "price", "deal",
    "collab", "sponsor", "giveaway", "otp", "password", "verify",
    "verification", "link", "click karo", "qr", "account band",
    "phone number", "number do", "address", "aadhaar", "aadhar",
    "pan card", "bank account",
]
ROMANCE_WORDS = [
    "girlfriend", "gf ", "date par", "milna", "milo", "shaadi", "pyaar",
    "pyar", "i love you", "love you", "crush", "jaan", "baby", "darling",
    "bhabhi",
]
SPAM_WORDS = [
    "jeeto", "lottery", "crypto", "investment", "double your money",
    "free money", "you won", "claim now", "buy followers", "earn money",
    "work from home", "promotion",
]


def triage(text):
    """Return (cls, reason) for a message/comment text."""
    t = (text or "").lower()
    if not t.strip():
        return "SKIP", "khali message"
    for w in ESCALATE_WORDS:
        if w in t:
            return "ESCALATE", "keyword: %s (paise/deal/OTP/link/security — user ko batana hai)" % w
    for w in ROMANCE_WORDS:
        if w in t:
            return "ROMANCE", "keyword: %s (romantic/dating — polite neutral jawab, aage mat badhao)" % w
    for w in SPAM_WORDS:
        if w in t:
            return "SPAM", "keyword: %s (spam/scam — reply mat karo)" % w
    return "REPLY", "normal message — situation ke hisaab se jawab do"


def run_cli(cmd):
    """Run a CLI command, return parsed JSON. Exit non-zero on failure."""
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(json.dumps({"ok": False, "cmd": cmd, "stderr": r.stderr[-500:]},
                         ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "error": "CLI output JSON nahi hai",
                          "cmd": cmd}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)


def detect_accounts():
    """Connected Instagram account(s) auto-detect karo.

    Pehle instagram-messages-cli accounts se `connected == true` wale.
    Agar wahan koi connected na mile, instagram-cli accounts wale sabhi.
    Returns: list of {"username", "user_fbid", "user_igid"}.
    """
    accounts = []
    try:
        data = run_cli([MSG_CLI, "accounts"])
        for a in data.get("accounts", []):
            if a.get("connected"):
                accounts.append({
                    "username": a.get("username"),
                    "user_fbid": str(a.get("user_fbid")),
                    "user_igid": str(a.get("user_igid") or ""),
                })
    except SystemExit:
        accounts = []
    if accounts:
        return accounts
    data = run_cli([IG_CLI, "accounts"])
    for a in data.get("accounts", []):
        accounts.append({
            "username": a.get("username"),
            "user_fbid": str(a.get("user_fbid")),
            "user_igid": str(a.get("user_igid") or ""),
        })
    return accounts


def resolve_accounts(args):
    """--account-id diye hon to wahi, warna auto-detect. Empty par exit 1."""
    if getattr(args, "account_id", None):
        ids = args.account_id
        if isinstance(ids, str):
            ids = [ids]
        return [{"username": None, "user_fbid": str(i), "user_igid": ""}
                for i in ids]
    accounts = detect_accounts()
    if not accounts:
        print(json.dumps({
            "ok": False,
            "error": "koi Instagram account connected nahi hai — pehle Instagram connect karo, phir dobara chalao",
        }, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    return accounts


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"handled": {"dm": {}, "comment": []}, "escalated": []}


def save_state(path, state):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp-%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def message_text(msg):
    """Extract readable text from an inbox message object."""
    content = msg.get("content") or {}
    if content.get("text_body"):
        return content["text_body"]
    frags = content.get("text_fragments") or []
    return " ".join(f.get("plaintext", "") for f in frags if f.get("plaintext"))


def check_dms_one(account_id, state, limit):
    """Ek account ke DMs check karo. Returns (new_items, pending, skipped)."""
    handled = state.get("handled", {}).get("dm", {})
    data = run_cli([MSG_CLI, "inbox", "--account-id", account_id,
                    "--first", str(limit), "--message-count", "2"])
    items, skipped = [], 0
    for th in data.get("threads", []):
        tid = th.get("thread_fbid")
        msgs = th.get("messages") or []
        if not msgs:
            skipped += 1
            continue
        # NOTE: inbox messages newest-first aate hain — timestamp se sort karo
        # aur sabse naya TEXT/SHARE message lo (reaction log ko ignore karo,
        # warna wo unreplied text ko chhupa dega).
        def _ts(m):
            try:
                return int(m.get("timestamp") or 0)
            except (TypeError, ValueError):
                return 0
        ordered = sorted(msgs, key=_ts, reverse=True)
        last = None
        for m in ordered:
            if m.get("content_type") in ("TEXT", "MESSAGE_INLINE_SHARE"):
                last = m
                break
        if last is None:
            # Sirf reaction log / sticker hai — reply ki zaroorat nahi
            skipped += 1
            continue
        # Pehle se handled hai (yehi message handle ho chuka hai)
        if handled.get(tid) == last.get("message_id"):
            skipped += 1
            continue
        # Apna hi message sabse naya hai — reply ja chuka hai
        if last.get("sender_fbid") == account_id:
            skipped += 1
            continue
        ctype = last.get("content_type")
        if th.get("is_group"):
            items.append({
                "thread_fbid": tid, "kind": "dm-group",
                "username": th.get("thread_title", "group"),
                "text": message_text(last)[:200],
                "message_id": last.get("message_id"),
                "class": "ESCALATE",
                "reason": "group thread — group me auto-reply risky hai, user bataye",
                "suggested_action": "escalate_to_user",
            })
            continue
        others = [u for u in th.get("users", []) if u.get("id") != account_id]
        username = others[0].get("username", "?") if others else "?"
        text = message_text(last)
        if ctype == "MESSAGE_INLINE_SHARE":
            cls, reason = "REPLY", "reel share — chhota natural jawab do"
        else:
            cls, reason = triage(text)
        items.append({
            "thread_fbid": tid, "kind": "dm",
            "username": username, "text": text[:200],
            "message_id": last.get("message_id"),
            "class": cls, "reason": reason,
            "suggested_action": {
                "REPLY": "agent reply likhe (STYLE.md) aur send-dm chalaye",
                "ROMANCE": "polite neutral jawab de, aage mat badhaye",
                "ESCALATE": "reply MAT karo — main chat me user ko batao",
                "SPAM": "reply MAT karo",
                "SKIP": "kuch mat karo",
            }[cls],
        })
    # Pending requests — sirf ginna aur list karna, accept/delete kabhi nahi
    pend = run_cli([MSG_CLI, "inbox", "--account-id", account_id,
                    "--folder", "pending", "--first", "20", "--message-count", "1"])
    pending = []
    for th in pend.get("threads", []):
        others = [u for u in th.get("users", []) if u.get("id") != account_id]
        pending.append({
            "thread_fbid": th.get("thread_fbid"),
            "username": others[0].get("username", "?") if others else "?",
        })
    return items, pending, skipped


def check_dms(args):
    accounts = resolve_accounts(args)
    state = load_state(args.state)
    out = {"ok": True, "checked": "dms", "accounts": [], "pending_note":
           "pending requests ko accept/delete MAT karo — user ko dikhani hain"}
    for acc in accounts:
        items, pending, skipped = check_dms_one(acc["user_fbid"], state,
                                                args.limit)
        out["accounts"].append({
            "username": acc.get("username"),
            "user_fbid": acc["user_fbid"],
            "new_items": items,
            "pending_requests": pending,
            "skipped_threads": skipped,
        })
    print(json.dumps(out, ensure_ascii=False, indent=2))


def check_comments_one(account_id, state, posts_n, days):
    """Ek account ke comments check karo. Returns (items, posts_checked)."""
    handled = set(state.get("handled", {}).get("comment", []))
    posts = run_cli([IG_CLI, "posts", "--account-id", account_id])
    post_ids = [p.get("post_id") for p in posts.get("posts", [])[:posts_n]
                if p.get("post_id")]
    if not post_ids:
        return [], 0
    data = run_cli([IG_CLI, "fetch-post-comments", "--account-id", account_id,
                    "--post-ids", ",".join(post_ids)])
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    items = []
    for grp in data.get("post_groups", []):
        for c in grp.get("comments", []):
            cid = c.get("comment_id")
            if not cid or cid in handled:
                continue
            if c.get("author_id") == account_id:
                continue  # apna hi comment/reply hai
            created = c.get("created_at") or ""
            try:
                cdt = datetime.strptime(created, "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc)
                if cdt < cutoff:
                    continue  # purana comment — naye run me nahi chhedna
            except ValueError:
                pass
            text = c.get("comment_text") or ""
            cls, reason = triage(text)
            if not text.strip():
                cls, reason = "REPLY", "emoji-only comment — chhota natural jawab do"
            items.append({
                "media_id": c.get("post_id"), "comment_id": cid,
                "kind": "comment", "username": c.get("author_name", "?"),
                "text": text[:200], "class": cls, "reason": reason,
                "reply_count": c.get("reply_count"),
                "note": "reply_count > 0 ho to reply karne se pehle check karo — kahin pehle se jawab na gaya ho",
                "suggested_action": {
                    "REPLY": "agent reply likhe (STYLE.md) aur reply-comment chalaye",
                    "ROMANCE": "polite neutral jawab de, aage mat badhaye",
                    "ESCALATE": "reply MAT karo — main chat me user ko batao",
                    "SPAM": "reply MAT karo",
                    "SKIP": "kuch mat karo",
                }[cls],
            })
    return items, len(post_ids)


def check_comments(args):
    accounts = resolve_accounts(args)
    state = load_state(args.state)
    out = {"ok": True, "checked": "comments", "accounts": []}
    for acc in accounts:
        items, n = check_comments_one(acc["user_fbid"], state,
                                       args.posts, args.days)
        out["accounts"].append({
            "username": acc.get("username"),
            "user_fbid": acc["user_fbid"],
            "new_items": items,
            "posts_checked": n,
        })
    print(json.dumps(out, ensure_ascii=False, indent=2))


def send_dm(args):
    if not args.text or not args.text.strip():
        print(json.dumps({"ok": False, "error": "text khali hai — reply text do"},
                         ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    if len(args.text) > 1000:
        print(json.dumps({"ok": False, "error": "text 1000 chars se zyada hai"},
                         ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    account_id = args.account_id
    if not account_id:
        accounts = detect_accounts()
        if len(accounts) != 1:
            print(json.dumps({
                "ok": False,
                "error": "send-dm ke liye --account-id do (connected accounts: %d, ek chuno)" % len(accounts),
            }, ensure_ascii=False), file=sys.stderr)
            sys.exit(1)
        account_id = accounts[0]["user_fbid"]
    # NOTE: sends par retry nahi — dobara bhejne se duplicate DM jayega.
    res = run_cli([MSG_CLI, "send", "--account-id", account_id,
                   "--thread-fbid", args.thread_fbid, "--text", args.text])
    state = load_state(args.state)
    state.setdefault("handled", {}).setdefault("dm", {})[args.thread_fbid] = \
        res.get("message_id") or "sent"
    save_state(args.state, state)
    print(json.dumps({"ok": True, "sent": "dm", "thread_fbid": args.thread_fbid,
                      "result": res}, ensure_ascii=False, indent=2))


def reply_comment(args):
    if not args.text or not args.text.strip():
        print(json.dumps({"ok": False, "error": "text khali hai — reply text do"},
                         ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    account_id = args.account_id
    if not account_id:
        accounts = detect_accounts()
        if len(accounts) != 1:
            print(json.dumps({
                "ok": False,
                "error": "reply-comment ke liye --account-id do (connected accounts: %d, ek chuno)" % len(accounts),
            }, ensure_ascii=False), file=sys.stderr)
            sys.exit(1)
        account_id = accounts[0]["user_fbid"]
    res = run_cli([IG_CLI, "comment-reply", "--account-id", account_id,
                   "--media-id", args.media_id, "--comment-id", args.comment_id,
                   "--text", args.text])
    state = load_state(args.state)
    handled = state.setdefault("handled", {}).setdefault("comment", [])
    if args.comment_id not in handled:
        handled.append(args.comment_id)
    save_state(args.state, state)
    print(json.dumps({"ok": True, "sent": "comment_reply",
                      "reply_comment_id": res.get("reply_comment_id"),
                      "result": res}, ensure_ascii=False, indent=2))


def mark_handled(args):
    state = load_state(args.state)
    if args.kind == "dm":
        state.setdefault("handled", {}).setdefault("dm", {})[args.id] = \
            args.message_id or "handled"
    else:
        handled = state.setdefault("handled", {}).setdefault("comment", [])
        if args.id not in handled:
            handled.append(args.id)
    save_state(args.state, state)
    print(json.dumps({"ok": True, "marked": args.kind, "id": args.id},
                     ensure_ascii=False))


def detect_cmd(args):
    accounts = detect_accounts()
    print(json.dumps({"ok": True, "accounts": accounts,
                      "count": len(accounts)}, ensure_ascii=False, indent=2))
    if not accounts:
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", default=DEFAULT_STATE,
                   help="state file (default: $INSTA_AUTOREPLY_STATE ya ./state.json)")
    p.add_argument("--account-id", action="append", default=None,
                   help="sirf is account ko handle karo (dobara de sakte ho; na do to auto-detect)")
    sub = p.add_subparsers(dest="cmd", required=True)

    dt = sub.add_parser("detect-accounts")
    dt.set_defaults(func=detect_cmd)

    d = sub.add_parser("check-dms")
    d.add_argument("--limit", type=int, default=20)
    d.set_defaults(func=check_dms)

    c = sub.add_parser("check-comments")
    c.add_argument("--posts", type=int, default=5)
    c.add_argument("--days", type=int, default=7)
    c.set_defaults(func=check_comments)

    s = sub.add_parser("send-dm")
    s.add_argument("--thread-fbid", required=True)
    s.add_argument("--text", required=True)
    s.set_defaults(func=send_dm)

    r = sub.add_parser("reply-comment")
    r.add_argument("--media-id", required=True)
    r.add_argument("--comment-id", required=True)
    r.add_argument("--text", required=True)
    r.set_defaults(func=reply_comment)

    m = sub.add_parser("mark-handled")
    m.add_argument("--kind", choices=["dm", "comment"], required=True)
    m.add_argument("--id", required=True)
    m.add_argument("--message-id")
    m.set_defaults(func=mark_handled)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
