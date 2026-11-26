# PERMISSIONS — approval cards ka sach aur uska hal

## Shikayat

User ki shikayat sahi hai: chhote-chhote DM/comment reply ke liye baar-baar
approval card aata hai. Is repo ka ek maksad ye bhi hai ki ye card aana band ho.

## Aaj ki haalat — sach

Is system ke cron ke liye Instagram ke permission grants `mode: "ask"` me
hote hain:

| Action | Mode | Matlab |
| --- | --- | --- |
| Instagram Messages · Send messages (`messages.send`) | **ask** | Har send par card aayega |
| Instagram · Reply to comments (`comments.reply`) | **ask** | Har reply par card aayega |

`mode: "ask"` ka matlab hai — har baar poochha jayega. User ne standing
permission de di hai, par **permission mode abhi bhi "ask" hai**. Isiliye card
aata hai. Cron job ke body me likha "har send ke liye approval mat mango"
permission mode ko nahi badalta — wo sirf instruction hai.

## Preapprove POSSIBLE NAHI hai — verify kiya hua

**26 Nov 2026 ko live verify kiya gaya:** `permissions.preapprove` dono
actions par `not_preapprovable` deta hai:

- connector `instagram_messages`, method `messages.send` →
  "This connector method cannot be pre-approved; it asks for approval when it runs."
- connector `instagram`, method `comments.reply` → wahi jawab.

Matlab: **pehle se approval lekar card band karne ka koi tareeka nahi hai.**
Jo bhi ye vaada kare, wo jhooth hai. Is repo me is baare me koi jhootha vaada
nahi hai.

## Hal — sirf ek rasta: ek baar ka Allow tap

Agli baar jab is cron se approval card aaye, user us par **"Allow"** (standing)
tap kare — sirf ek baar approve nahi. Uske baad is cron ke sends par card
nahi aayega. Ye allow **Settings > Permissions** se kabhi bhi revoke ho sakta hai.

> Note: card par "Allow" ka option tabhi dikhega jab card is cron ke scope se
> aaye. Chat se bheje gaye ek-off send par ye nahi lagta.

### Saboot ki "allow" mode maujood hai

Ek aur scheduled task ke liye wahi actions `mode: "allow"` (durable) me mile
hain — matlab system me **schedule-scoped standing allow** ka mechanism
maujood hai aur kaam karta hai. Bas is cron ke grants abhi "ask" par hain;
user ka ek Allow tap unhe "allow" me badal dega.

## Jab tak allow nahi hota

- Card aata rahega. Is baare me koi jhootha vaada nahi.
- Cron ke runs atakenge nahi — card aane par run wait karta hai; user ke tap
  ke baad kaam aage badhta hai. Agar tap na aaye, run agle 5-min slot me
  dobara try karta hai (koi duplicate reply nahi jata, state file ki wajah se).

## Revoke

User kabhi bhi allow wapas le sakta hai: **Settings > Permissions** se is
cron ka grant hataye. Uske baad phir har send par card aayega. System ko
band karna ho to cron ko disable/remove kar do — tab koi check nahi hoga.
