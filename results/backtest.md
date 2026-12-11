# Backtest Results (Frozen Config `S-freeze`, SAD §7.9)

- **Mode:** `template` (LLM off; single-shot baseline `manual`)
- **Pre-registration commit:** `b9c69c0f8846939d105bad9d2d992d264482f445`
- **Directional consistency (Full SwarmFork):** 2 of 3 cases (n = 3 is too small for statistics; directional consistency only).
- **Directional consistency (Flat Crowd baseline):** 2 of 3 cases.

> **Contamination & Verification Disclosure:** Case briefs are anonymized per SAD §7.9, but the author of the launch vectors may have prior knowledge of public outcomes. All case facts currently carry `"verified": false` pending human verification.

## Direction Table

| Case | Role | Known (`verified`) | Single-Shot LLM (`manual`) | Flat Crowd (`template`) | Full SwarmFork (`template`) | Median delta(net loyalty) |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | dev | negative (False) | not run (manual) | negative (-0.3180) | negative (-0.5640) | -0.5640 |
| B2 | test | positive (False) | not run (manual) | negative (-0.1080) | negative (-0.2440) | -0.2440 |
| B3 | test | negative (False) | not run (manual) | negative (-0.4600) | negative (-0.7140) | -0.7140 |

## Worst-Branch Table

| Case | Expected R | Worst Case R | P(Disaster) | Worst Path |
| --- | --- | --- | --- | --- |
| B1 | +0.3385 | -0.4750 | 0.0246 | Sharp combined price hike plus service split -> Data privacy audit sparks compliance fear -> Early adopters build workaround scripts -> Top creator posts viral rant thread |
| B2 | +0.4724 | -0.4760 | 0.0269 | Password-sharing restriction with paid extra-member tier -> Competitor runs aggressive switching promo -> Data privacy audit sparks compliance fear -> Top creator posts viral rant thread |
| B3 | -0.5912 | -1.4970 | 0.3863 | 11-25% prepaid tariff hike with flat state rival -> Data privacy audit sparks compliance fear -> Competitor launches zero-fee rival tier -> Fake policy screenshot goes viral |

## What the Model Got Wrong / Limitations
- **B2**: predicted `negative` (median delta `-0.2440`) vs known `positive`. With `llm.mode: off`, generic template shocks cannot capture domain-specific switching lock-in or inelastic demand.
