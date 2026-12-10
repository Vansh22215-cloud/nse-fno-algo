# Stop review — did a stop hit first and the target come after? (all 4 Claude trades, real NIFTY 1-min tape)

Question from the owner (10 Dec): in some trades the chart may hit the SL first and then reach the target.

| Trade | Stop that fired | Was the index invalidation also hit? | Target after the exit? | Verdict |
|---|---|---|---|---|
| C-01 9 Dec 26050 CE | premium 197.4 at 09:56 | **yes**, NIFTY < 25,995 at 09:57 | no (day high stayed 26,042; target 26,140) | stop was right |
| C-02 9 Dec 25900 PE | premium 148.45 at 11:20 (NIFTY 25,920) | **yes**, NIFTY > 25,938 at 11:22 | 25,874 only at 13:29, after the invalidation | stop was right (premium stop got out 2 min earlier) |
| C-03 9 Dec 25900 PE | premium 162.6 at 14:04 | **yes**, NIFTY > 25,885 at 14:26 | no (low after exit 25,864; target 25,820) | stop was right, but the stop sat above the option value at the index stop (rule 5 added) |
| C-07 10 Dec 25900 PE | **12-pt trailing** premium stop 212.7 at 14:04 (in profit) | **no**: the index stop (25,812 → 25,785) was never broken after the exit (max 25,776) | **yes**: 25,745 at 14:11 (7 min later); close 25,708; put bid 240.3 at 15:29 | **stop-then-target case**: about ₹1,800 left |

Findings:
- On 9 Dec the stops were not the problem: the market really broke each invalidation level. Those losses were entry errors (late entry, trading into a pinned range), already listed in the 9 Dec review.
- The one stop-then-target case was a **profit trail that was too tight** (12 premium points ≈ 22 index points on a trend afternoon).
- Change in my own trading (playbook rules 8–9, not a competition rule): trail with the index stop at chart structure + 5–8 points buffer, keep the premium trail only as a wide backstop (gap ≥ 20–25), and give breakout limits ≥ +10 headroom.
- Sample is 4 trades: this is a check of my execution, not a statistical result. I will repeat this review weekly as trades accumulate.
