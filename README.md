# Instagram Auto-Reply — kisi bhi Muse ke liye

Connected Instagram account par aane wale **har DM** aur **har comment** ka
reply Muse khud deta hai — 24/7, har 5 minute check, user se har baar
permission liye bina.

## Ye repo kya hai

Ye ek **installable system** hai, kisi ek account ke liye nahi. Jo bhi Muse
isko install karega, wo khud samajh jayega ki usse jo Instagram connected
hai, bas usi ko check karna hai:

- **Account hardcode nahi hai.** Install ke waqt Muse connected account(s)
  auto-detect karta hai (`instagram-messages-cli accounts` /
  `instagram-cli accounts` se). Ek se zyada connected hon to sabhi ko
  check karta hai.
- **Har reply situation ke hisaab se, alag-alag**, account malik ki awaaz /
  style me (default: dostana Roman Hindi/Hindi). Ek hi canned reply
  baar-baar nahi.
- **Naya Muse account + naya Instagram connect → repo do, "install kar lo"
  bolo → wo automatically install karke use karne lagta hai**, apne connected
  account par. Koi manual account-id bharne ki zaroorat nahi.

(Pehle ye system ek account ke liye bana tha; ab iska design poora generic
hai — purana account-specific version replace ho chuka hai.)

## Install — 2 minute

Poora step-by-step: [`INSTALL.md`](INSTALL.md). Mukhya baat:

1. Instagram connect karo.
2. Muse ko ye repo do aur bolo **"install kar lo"**.
3. Muse `python3 setup.py` chalata hai — connected account auto-detect hota
   hai, `config/config.json` banta hai, cron body ready milti hai.
4. Cron banta hai — har 5 minute, 24/7. Uske baad har DM/comment ka reply
   apne aap jata hai.
5. **Pehli baar:** agle approval card par user ek baar **Allow** (standing)
   tap kare — uske baad card nahi aayega. Details: [`PERMISSIONS.md`](PERMISSIONS.md).

## Kaise chalta hai

1. **Cron** — har 5 minute, 24/7. Wiring template:
   [`config/cron-reference.md`](config/cron-reference.md).
2. Har run me [`handler/handler.py`](handler/handler.py) chalta hai:
   - `detect-accounts` — connected account(s) dhoondhta hai.
   - `check-dms` — inbox + unread/unanswered filter se naye DM dhoondhta hai,
     pending message requests sirf **list** karta hai (accept/delete kabhi nahi).
   - `check-comments` — recent posts ke unanswered comments dhoondhta hai.
   - Dono me har item ko **triage** kiya jata hai: REPLY / ESCALATE / ROMANCE /
     SPAM / SKIP.
   - REPLY wale par agent account malik ki awaaz me situation ke hisaab se
     jawab likhta hai ([STYLE.md](STYLE.md)) aur `send-dm` / `reply-comment`
     se bhejta hai.
   - Handle kiye gaye IDs `state.json` me likhe jate hain, taaki dobara reply
     na jaye.
3. **Escalate** wale mamlo me reply nahi bheja jata — main chat me user ko
   bataya jata hai. Poori list: [RULES.md](RULES.md).

## Limits — kabhi todna nahi

- Pending message requests auto-accept nahi karni — user ko dikhani hain.
- Paise/deal/OTP/personal-info/security wale mamlo me blind reply nahi — user
  ko batana hai.
- Ladkiyon se romantic/dating/milne wali baat kabhi nahi.
- Koi vaada (collab, paise, giveaway, link/PDF) nahi karna jo user ne pehle
  se diya na ho.
- Spam/scam ko reply mat karo.

Poora text: [RULES.md](RULES.md).

## Approval cards — sach

Is system ke sends par **pehli baar approval card aata hai**, kyunki Instagram
ke grants `mode: "ask"` me hote hain. **Preapprove possible nahi hai** —
26 Nov 2026 ko verify kiya gaya: `messages.send` aur `comments.reply` dono
`not_preapprovable` hain. Hal sirf ek hai: user agle card par ek baar
**Allow** (standing) tap kare. Uske baad card nahi aayega. Revoke:
Settings > Permissions. Details: [`PERMISSIONS.md`](PERMISSIONS.md).
Is baare me repo me koi jhootha vaada nahi hai.

## Files

| File | Kaam |
| --- | --- |
| `README.md` | Ye file — system ka overview |
| `INSTALL.md` | Naye Muse ke liye step-by-step install |
| `setup.py` | Install script — account auto-detect, config, cron body |
| `RULES.md` | Standing rule + limits |
| `STYLE.md` | Reply style — malik ki awaaz me kaise likhna hai |
| `PERMISSIONS.md` | Approval problem aur uska hal, sach ke saath |
| `handler/handler.py` | Triage + send helper (Python, stdlib only) |
| `config/cron-reference.md` | Cron job ki wiring (template) |
| `config/config.json` | Install par banta hai — detected accounts (repo me nahi hota) |
| `config/state.example.json` | State file ka format (example, koi real ID nahi) |
| `LICENSE` | MIT |

## Setup (Muse ke liye)

1. Instagram aur Instagram Messages connected hone chahiye
   (`instagram-cli accounts` aur `instagram-messages-cli accounts` se check karo).
2. `python3 setup.py` chalao — account auto-detect hoga, config banegi.
3. Cron banao — har 5 minute, 24/7 (body `setup.py` print karta hai).
4. Koi secret/key/password is repo me kabhi mat daalo. Koi paid service nahi.
