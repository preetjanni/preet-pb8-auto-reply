# Cron reference — wiring template

Is repo ka system ek scheduled job (cron) se chalta hai. Ye file uski wiring
ka **template** hai — install ke waqt Muse isme apne account aur workspace
ki values bharta hai. Yahan koi account hardcode nahi hai.

## Job (template)

| Field | Value |
| --- | --- |
| Job id | `<slug>-dm-comment-handler` (jaise `insta-dm-comment-handler`) |
| Title | `<Account> — DM aur comment auto-reply (24/7)` |
| Schedule | Interval — har **5 minute**, 24/7 |
| Timezone | User ka local timezone |
| Mode | task (agent job) |
| Owner | Install par banne wale goal ka slug |
| Delivery | Install karne wali chat |
| Enabled | true |

## Har run me kya hota hai

1. State file padho: `<goal workspace>/hidden_files/state.json`
   (handled thread/message/comment IDs). Sirf naye items handle karo.
   State file ka format: `config/state.example.json`.
2. DMs: `handler/handler.py check-dms --state <state path>` — inbox +
   unread/unanswered filter. Account auto-detect hota hai; `--account-id`
   dekar ek account bhi chuna ja sakta hai. Naye message par situation ke
   hisaab se account malik ki awaaz me dostana reply likho (STYLE.md) aur
   `handler.py send-dm` se bhejo.
3. Comments: `handler.py check-comments --state <state path>` — recent posts
   ke unanswered comments. `handler.py reply-comment` se public reply do.
4. Har handled ID state file me likho (script atomic write karta hai).
5. Reply MAT karo aur main chat me batao: paise/deal/collab, OTP/password/
   personal info, link/QR click, security/account ka mamla, ya kuch samajh na aaye.
6. Pending message requests ko accept/delete MAT karo — unki list main chat me batao.
7. Ladkiyon se romantic/dating/milne wali baat kabhi nahi. Koi vaada mat karo
   jo user ne pehle se diya na ho. Spam/scam ko reply mat karo.
8. Routine replies par main chat me chup raho. Sirf important cheezein batao.
9. Rate limit (429) ya 403 aaye to ruk jao, agle run ka wait karo.

## Cron body (template — install par values bharo)

```
<ACCOUNT USERNAME> (<ACCOUNT_ID>) — DM aur comment auto-reply, 24/7.
User ne standing permission di hai: is account par aane wale HAR DM aur HAR
comment ka reply khud do, har baar ijazat mat lo, har reply situation ke
hisaab se alag-alag ho, ek hi canned reply baar-baar mat do. Ye permission
is job ke sends ko cover karti hai; har send ke liye approval mat mango.

Repo: https://github.com/preetjanni/preet-pb8-auto-reply
Rules: RULES.md, Style: STYLE.md, Handler: handler/handler.py

Har run: state file padho (<STATE PATH>), check-dms + check-comments chalao,
REPLY wale par STYLE.md ke hisaab se jawab likho aur bhejo, ESCALATE/ROMANCE/
SPAM par reply mat karo — main chat me batao. Pending requests accept/delete
mat karo — list batao. Rate limit (429/403) par ruk jao, agle run ka wait karo.
```

## Operational notes

- **Group threads**: handler unhe ESCALATE karta hai (group me auto-reply risky
  hai). User chahe to ye rule badal sakta hai — tab handler.py aur is file ko
  update karna.
- **Comment replies**: `fetch-post-comments` me nested replies nahi dikhte.
  `reply_count > 0` ho to reply karne se pehle check karo ki jawab pehle se
  to nahi gaya. State file duplicate reply rokti hai.
- **State file**: cron ki state file hi source of truth hai. Is repo me
  `config/state.example.json` sirf format ke liye hai — isme koi real ID nahi.
- **Ek se zyada connected accounts**: handler sabhi ko check karta hai.
  Agar user sirf ek account chahe to cron body me `--account-id <ID>` de do.

## Permissions (approval cards)

Is cron ke sends par card aata hai kyunki grants `mode: "ask"` me hote hain
(dekho `PERMISSIONS.md`). Preapprove possible nahi hai (verify kiya hua).
Fix: user ka ek baar ka **Allow** tap. Jab tak mode "allow" nahi hota, card
aata rahega — aur har run card ke wait me atak sakta hai; agla 5-min run
dobara try karta hai, duplicate reply nahi jata.
