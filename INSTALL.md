# INSTALL — naye Muse ke liye step-by-step

Ye system **kisi bhi Muse account** par install hota hai. User ko bas repo
dena hai aur bolna hai: **"install kar lo"**. Baaki Muse khud karega.

## Zarooratein

- Instagram account connected ho (neeche Step 1).
- Python 3 (handler aur setup script ke liye, stdlib only — kuch install
  karne ki zaroorat nahi).
- Koi paid service nahi. Koi secret/key/password kahin nahi bharna.

## Step 1 — Instagram connect karo

Agar Instagram abhi connected nahi hai:

1. Muse se Instagram connect link lo (connect flow se).
2. Apne phone par link kholo aur Instagram account connect karo.
3. Check karo: `instagram-cli accounts` aur
   `instagram-messages-cli accounts` — account dikhna chahiye.

Messages (DM) ke liye **Instagram Messages** connection bhi chahiye hota hai.

## Step 2 — Repo do aur "install kar lo" bolo

User Muse ko ye repo deta hai (link ya clone) aur bolta hai: **"install kar lo"**.

Repo: https://github.com/preetjanni/preet-pb8-auto-reply

Muse repo ko clone karke `setup.py` chalata hai. Uske baad kaam Muse ka hai —
user ko koi account-id, user_fbid ya setting bharne ki zaroorat nahi.

## Step 3 — Setup script chalao (Muse karega)

```bash
cd <repo>
python3 setup.py
```

Script kya karta hai:

1. **Connected account(s) auto-detect** karta hai —
   `instagram-messages-cli accounts` se `connected == true` wale; na mile
   to `instagram-cli accounts` wale. Ek se zyada hon to sabhi.
2. **`config/config.json` likhta hai** — detected accounts, interval (5 min),
   state file ka path. Is file me koi secret nahi hota.
3. **Cron body print karta hai** — ready-to-use, detected accounts bhare hue.
4. **Verify karta hai** — `handler.py check-dms` aur `check-comments`
   (read-only) chala kar batata hai ki detection kaam kar raha hai.

Agar koi account connected nahi hai to script saaf bolkar ruk jata hai:
"pehle Instagram connect karo". Tab Step 1 dobara karo.

```bash
# Options:
python3 setup.py --state /path/to/state.json   # state file ki jagah badlo
python3 setup.py --skip-check                  # verify run mat karo
```

## Step 4 — Cron banao (Muse karega)

`setup.py` ne jo cron body print ki hai, usse scheduled job banao:

- **Schedule:** har 5 minute, 24/7 (interval `5m`).
- **Job:** agent task — har run me handler chalakar naye DM/comment
  handle karega, RULES.md aur STYLE.md ke hisaab se.
- **State file:** goal workspace ki `hidden_files/state.json`
  (`--state` se handler ko do).

Template aur wiring: [`config/cron-reference.md`](config/cron-reference.md).

## Step 5 — Pehli baar Allow tap (user karega, ek baar)

Jab cron pehli baar koi reply bhejne jayega to approval card aayega.
User us par **Allow** (standing) tap kare — sirf ek baar approve nahi.
Uske baad is cron ke sends par card nahi aayega, 24/7 apne aap chalta rahega.

> Sach: Instagram ke DM/comment sends ki **preapprove possible nahi hai**
> (verify kiya hua — dekho [`PERMISSIONS.md`](PERMISSIONS.md)). Allow tap
> hi ek rasta hai. Jab tak Allow nahi hota, card aata rahega.

## Step 6 — Verify karo

- `python3 handler/handler.py detect-accounts` — account dikhna chahiye.
- `python3 handler/handler.py check-dms --state <state path>` — read-only,
  naye items (agar hon) JSON me dikhenge. Koi send nahi hota.
- Agla cron run aane par routine replies par main chat me chup rehna
  chahiye; sirf deal/security/pending requests dikhni chahiye.

## Band karna ho to

- **Cron band karo:** job ko disable ya remove kar do — check ruk jayega.
- **Allow wapas lo:** Settings > Permissions se is cron ka grant hatao.
- **Repo hatana ho to:** clone delete kar do — state file goal workspace me
  rehti hai, use bhi hata sakte ho.

## Troubleshooting

| Problem | Hal |
| --- | --- |
| `koi Instagram account connected nahi hai` | Step 1 — pehle Instagram connect karo |
| Har send par card aata hai | Step 5 — ek baar Allow tap karo (preapprove possible nahi) |
| Rate limit (429) ya 403 | Ruk jao, agle run ka wait karo; dobara try mat karo |
| Duplicate reply gaya | State file check karo — handled IDs wahan likhe hone chahiye |
| Pending requests dikh rahe hain | Normal hai — unhe accept/delete mat karo, user ko dikhao |
| Group thread par reply nahi gaya | By design — group ESCALATE hota hai, user bataye |

## Limits — install ke baad bhi wahi

RULES.md padho: pending requests auto-accept nahi; paise/deal/OTP/security
par blind reply nahi; romantic/dating baat kabhi nahi; koi vaada nahi jo user
ne diya na ho; spam/scam ko reply nahi. Ye limits koi install nahi badalti.
