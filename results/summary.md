# AgentGuard lab results


# E1 — deterministic fault matrix

One fault per episode on one of 3 steps (2 for biz_fail), 20 instances. Outcomes depend on (fault, step), not on the instance (only `timeout_late_tail` varies), so values are shares of (step × instance) cells and **no confidence intervals are given**.


## E1 · contract `native` — duplicate-effect rate

| fault              | A    | A6   | A_sdk   | B_ref   | B   | C   |   n |
|:-------------------|:-----|:-----|:--------|:--------|:----|:----|----:|
| timeout_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| timeout_post       | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| http500_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| http500_post       | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| timeout_late       | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| timeout_late_tail  | 100% | 100% | 67%     | 67%     | 67% | 53% |  60 |
| duplicate_delivery | 100% | 100% | 67%     | 100%    | 67% | 67% |  60 |
| outage             | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| crash_after_commit | 100% | 100% | 100%    | 100%    | 67% | 0%  |  60 |
| crash_between      | 100% | 100% | 100%    | 0%      | 0%  | 0%  |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  40 |

## E1 · contract `native` — final state correct (EOS; clean abort for biz_fail)

| fault              | A    | A6   | A_sdk   | B_ref   | B    | C    |   n |
|:-------------------|:-----|:-----|:--------|:--------|:-----|:-----|----:|
| timeout_pre        | 100% | 100% | 100%    | 67%     | 100% | 100% |  60 |
| timeout_post       | 0%   | 0%   | 33%     | 33%     | 33%  | 100% |  60 |
| http500_pre        | 100% | 100% | 100%    | 67%     | 100% | 100% |  60 |
| http500_post       | 0%   | 0%   | 33%     | 33%     | 33%  | 100% |  60 |
| timeout_late       | 0%   | 0%   | 33%     | 33%     | 33%  | 100% |  60 |
| timeout_late_tail  | 0%   | 0%   | 33%     | 33%     | 33%  | 47%  |  60 |
| duplicate_delivery | 0%   | 0%   | 33%     | 0%      | 33%  | 33%  |  60 |
| outage             | 0%   | 100% | 0%      | 0%      | 100% | 100% |  60 |
| crash_after_commit | 0%   | 0%   | 0%      | 0%      | 33%  | 100% |  60 |
| crash_between      | 0%   | 0%   | 0%      | 100%    | 100% | 100% |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%   | 100% |  40 |

## E1 · contract `native_stale` — duplicate-effect rate

| fault              | A    | A6   | A_sdk   | B_ref   | B   | C   |   n |
|:-------------------|:-----|:-----|:--------|:--------|:----|:----|----:|
| timeout_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| timeout_post       | 100% | 100% | 67%     | 67%     | 67% | 22% |  60 |
| http500_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| http500_post       | 100% | 100% | 67%     | 67%     | 67% | 23% |  60 |
| timeout_late       | 100% | 100% | 67%     | 67%     | 67% | 32% |  60 |
| timeout_late_tail  | 100% | 100% | 67%     | 67%     | 67% | 62% |  60 |
| duplicate_delivery | 100% | 100% | 67%     | 100%    | 67% | 67% |  60 |
| outage             | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| crash_after_commit | 100% | 100% | 100%    | 100%    | 67% | 25% |  60 |
| crash_between      | 100% | 100% | 100%    | 0%      | 0%  | 0%  |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  40 |

## E1 · contract `native_stale` — final state correct (EOS; clean abort for biz_fail)

| fault              | A    | A6   | A_sdk   | B_ref   | B    | C    |   n |
|:-------------------|:-----|:-----|:--------|:--------|:-----|:-----|----:|
| timeout_pre        | 100% | 100% | 100%    | 67%     | 100% | 100% |  60 |
| timeout_post       | 0%   | 0%   | 33%     | 33%     | 33%  | 78%  |  60 |
| http500_pre        | 100% | 100% | 100%    | 67%     | 100% | 100% |  60 |
| http500_post       | 0%   | 0%   | 33%     | 33%     | 33%  | 77%  |  60 |
| timeout_late       | 0%   | 0%   | 33%     | 33%     | 33%  | 68%  |  60 |
| timeout_late_tail  | 0%   | 0%   | 33%     | 33%     | 33%  | 38%  |  60 |
| duplicate_delivery | 0%   | 0%   | 33%     | 0%      | 33%  | 33%  |  60 |
| outage             | 0%   | 100% | 0%      | 0%      | 100% | 100% |  60 |
| crash_after_commit | 0%   | 0%   | 0%      | 0%      | 33%  | 75%  |  60 |
| crash_between      | 0%   | 0%   | 0%      | 100%    | 100% | 100% |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%   | 100% |  40 |

## E1 · contract `native_noread` — duplicate-effect rate

| fault              | A    | A6   | A_sdk   | B_ref   | B   | C   |   n |
|:-------------------|:-----|:-----|:--------|:--------|:----|:----|----:|
| timeout_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| timeout_post       | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| http500_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| http500_post       | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| timeout_late       | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| timeout_late_tail  | 100% | 100% | 67%     | 67%     | 67% | 0%  |  60 |
| duplicate_delivery | 100% | 100% | 67%     | 100%    | 67% | 67% |  60 |
| outage             | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| crash_after_commit | 100% | 100% | 100%    | 100%    | 67% | 0%  |  60 |
| crash_between      | 100% | 100% | 100%    | 0%      | 0%  | 0%  |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  40 |

## E1 · contract `native_noread` — final state correct (EOS; clean abort for biz_fail)

| fault              | A    | A6   | A_sdk   | B_ref   | B    | C    |   n |
|:-------------------|:-----|:-----|:--------|:--------|:-----|:-----|----:|
| timeout_pre        | 100% | 100% | 100%    | 67%     | 100% | 33%  |  60 |
| timeout_post       | 0%   | 0%   | 33%     | 33%     | 33%  | 33%  |  60 |
| http500_pre        | 100% | 100% | 100%    | 67%     | 100% | 33%  |  60 |
| http500_post       | 0%   | 0%   | 33%     | 33%     | 33%  | 33%  |  60 |
| timeout_late       | 0%   | 0%   | 33%     | 33%     | 33%  | 33%  |  60 |
| timeout_late_tail  | 0%   | 0%   | 33%     | 33%     | 33%  | 33%  |  60 |
| duplicate_delivery | 0%   | 0%   | 33%     | 0%      | 33%  | 33%  |  60 |
| outage             | 0%   | 100% | 0%      | 0%      | 100% | 33%  |  60 |
| crash_after_commit | 0%   | 0%   | 0%      | 0%      | 33%  | 33%  |  60 |
| crash_between      | 0%   | 0%   | 0%      | 100%    | 100% | 100% |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%   | 100% |  40 |

## E1 · contract `keys` — duplicate-effect rate

| fault              | A    | A6   | A_sdk   | B_ref   | B   | C   |   n |
|:-------------------|:-----|:-----|:--------|:--------|:----|:----|----:|
| timeout_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| timeout_post       | 100% | 100% | 0%      | 67%     | 0%  | 0%  |  60 |
| http500_pre        | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| http500_post       | 100% | 100% | 0%      | 67%     | 0%  | 0%  |  60 |
| timeout_late       | 100% | 100% | 0%      | 67%     | 0%  | 0%  |  60 |
| timeout_late_tail  | 100% | 100% | 0%      | 67%     | 0%  | 0%  |  60 |
| duplicate_delivery | 100% | 100% | 0%      | 100%    | 0%  | 0%  |  60 |
| outage             | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  60 |
| crash_after_commit | 100% | 100% | 0%      | 100%    | 0%  | 0%  |  60 |
| crash_between      | 100% | 100% | 0%      | 0%      | 0%  | 0%  |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%  | 0%  |  40 |

## E1 · contract `keys` — final state correct (EOS; clean abort for biz_fail)

| fault              | A    | A6   | A_sdk   | B_ref   | B    | C    |   n |
|:-------------------|:-----|:-----|:--------|:--------|:-----|:-----|----:|
| timeout_pre        | 100% | 100% | 100%    | 67%     | 100% | 100% |  60 |
| timeout_post       | 0%   | 0%   | 100%    | 33%     | 100% | 100% |  60 |
| http500_pre        | 100% | 100% | 100%    | 67%     | 100% | 100% |  60 |
| http500_post       | 0%   | 0%   | 100%    | 33%     | 100% | 100% |  60 |
| timeout_late       | 0%   | 0%   | 100%    | 33%     | 100% | 100% |  60 |
| timeout_late_tail  | 0%   | 0%   | 100%    | 33%     | 100% | 100% |  60 |
| duplicate_delivery | 0%   | 0%   | 100%    | 0%      | 100% | 100% |  60 |
| outage             | 0%   | 100% | 0%      | 0%      | 100% | 100% |  60 |
| crash_after_commit | 0%   | 0%   | 100%    | 0%      | 100% | 100% |  60 |
| crash_between      | 0%   | 0%   | 100%    | 100%    | 100% | 100% |  60 |
| biz_fail           | 0%   | 0%   | 0%      | 0%      | 0%   | 100% |  40 |

## E1 · fault-free overhead (counts, not wall time)

| contract      | policy     |   requests |   reads |   ledger_connections |
|:--------------|:-----------|-----------:|--------:|---------------------:|
| keys          | A          |          3 |       0 |                    0 |
| keys          | A6         |          3 |       0 |                    0 |
| keys          | A_sdk      |          3 |       0 |                    0 |
| keys          | B          |          3 |       0 |                    0 |
| keys          | B_ref      |          3 |       0 |                    0 |
| keys          | C          |          3 |       0 |                   19 |
| keys          | C_nocomp   |          3 |       0 |                   19 |
| keys          | C_norecon  |          3 |       0 |                   18 |
| keys          | C_noverify |          3 |       0 |                   18 |
| keys          | C_nowait   |          3 |       0 |                   19 |
| keys          | C_retry    |          3 |       0 |                   19 |
| native        | A          |          3 |       0 |                    0 |
| native        | A6         |          3 |       0 |                    0 |
| native        | A_sdk      |          3 |       0 |                    0 |
| native        | B          |          3 |       0 |                    0 |
| native        | B_ref      |          3 |       0 |                    0 |
| native        | C          |          3 |       0 |                   19 |
| native        | C_nocomp   |          3 |       0 |                   19 |
| native        | C_norecon  |          3 |       0 |                   18 |
| native        | C_noverify |          3 |       0 |                   18 |
| native        | C_nowait   |          3 |       0 |                   19 |
| native        | C_retry    |          3 |       0 |                   19 |
| native_noread | A          |          3 |       0 |                    0 |
| native_noread | A6         |          3 |       0 |                    0 |
| native_noread | A_sdk      |          3 |       0 |                    0 |
| native_noread | B          |          3 |       0 |                    0 |
| native_noread | B_ref      |          3 |       0 |                    0 |
| native_noread | C          |          3 |       0 |                   19 |
| native_noread | C_nocomp   |          3 |       0 |                   19 |
| native_noread | C_norecon  |          3 |       0 |                   18 |
| native_noread | C_noverify |          3 |       0 |                   18 |
| native_noread | C_nowait   |          3 |       0 |                   19 |
| native_noread | C_retry    |          3 |       0 |                   19 |
| native_stale  | A          |          3 |       0 |                    0 |
| native_stale  | A6         |          3 |       0 |                    0 |
| native_stale  | A_sdk      |          3 |       0 |                    0 |
| native_stale  | B          |          3 |       0 |                    0 |
| native_stale  | B_ref      |          3 |       0 |                    0 |
| native_stale  | C          |          3 |       0 |                   19 |
| native_stale  | C_nocomp   |          3 |       0 |                   19 |
| native_stale  | C_norecon  |          3 |       0 |                   18 |
| native_stale  | C_noverify |          3 |       0 |                   18 |
| native_stale  | C_nowait   |          3 |       0 |                   19 |
| native_stale  | C_retry    |          3 |       0 |                   19 |

# E2 — stochastic fault mix

500 independent instances per (policy, contract). Every request can fail (p=0.25; timeout/500 pre or post, late commit incl. heavy tail, duplicate delivery, outage, crash after commit); 15% of episodes contain a persistent business refusal; crashes between steps p=0.05. The fault schedule is identical for all policies (paired). Episodes with ≥1 fault: 70%. Intervals: 95% Wilson (instances independent). Retry budget of A6/B/C: 600 virtual seconds per step.


## E2 · contract `native` — main comparison

| policy   |   n | duplicate rate   | completion (TS)   | EOS         | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:---------|----:|:-----------------|:------------------|:------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| A        | 500 | 46% [42–51]      | 91% [88–94]       | 44% [40–49] | 39% [35–44]              | 10% [8–14]      | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| A6       | 500 | 49% [44–53]      | 100% [99–100]     | 48% [43–53] | 40% [36–44]              | 14% [11–18]     | 0% [0–4]                 | 0% [0–1]    |           4.4 |
| A_sdk    | 500 | 40% [36–44]      | 91% [88–94]       | 52% [47–57] | 46% [41–50]              | 19% [16–24]     | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| B_ref    | 500 | 33% [29–38]      | 87% [84–90]       | 56% [51–61] | 49% [45–54]              | 25% [20–29]     | 2% [1–8]                 | 36% [32–40] |           3.9 |
| B        | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 56% [51–60]              | 36% [32–42]     | 0% [0–4]                 | 0% [0–1]    |           4   |
| C        | 500 | 8% [6–11]        | 100% [99–100]     | 91% [88–94] | 92% [89–94]              | 89% [85–91]     | 96% [90–99]              | 0% [0–1]    |           4.6 |

### Time to task success after the first fault (`native`)

Mean/median over instances where A6, B_ref, B and C all reached TS (like-for-like); share not completed is per policy.

| policy   | not completed (censored)   |   common n |   mean time-to-TS (s), common |   median (s), common |
|:---------|:---------------------------|-----------:|------------------------------:|---------------------:|
| A6       | 0%                         |        213 |                          36.5 |                 34.4 |
| B_ref    | 20%                        |        213 |                          28.1 |                 32.2 |
| B        | 0%                         |        213 |                          30.3 |                 33.5 |
| C        | 0%                         |        213 |                          76.2 |                 34   |

### Ablations / variants of C (`native`)

| policy     |   n | duplicate rate   | completion (TS)   | EOS         | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:-----------|----:|:-----------------|:------------------|:------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| C          | 500 | 8% [6–11]        | 100% [99–100]     | 91% [88–94] | 92% [89–94]              | 89% [85–91]     | 96% [90–99]              | 0% [0–1]    |           4.6 |
| C_retry    | 500 | 8% [6–11]        | 100% [99–100]     | 91% [88–94] | 92% [89–94]              | 89% [85–91]     | 96% [90–99]              | 0% [0–1]    |           4.6 |
| C_nowait   | 500 | 10% [8–13]       | 100% [99–100]     | 89% [85–91] | 90% [87–92]              | 85% [81–89]     | 96% [90–99]              | 0% [0–1]    |           4.8 |
| C_noverify | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 67% [63–71]              | 53% [48–58]     | 72% [61–81]              | 0% [0–1]    |           4.3 |
| C_nocomp   | 500 | 8% [6–11]        | 100% [99–100]     | 91% [88–94] | 76% [72–80]              | 66% [61–71]     | 0% [0–4]                 | 0% [0–1]    |           4.2 |
| C_norecon  | 500 | 8% [6–11]        | 100% [99–100]     | 91% [88–94] | 92% [89–94]              | 89% [85–91]     | 96% [90–99]              | 0% [0–1]    |           4.6 |

### Overhead per episode (`native`)

| policy   |   requests |   read-backs |   ledger connections |   episode time (s) |   +ledger @1ms (s) |   +ledger @5ms (s) |   +ledger @20ms (s) |
|:---------|-----------:|-------------:|---------------------:|-------------------:|-------------------:|-------------------:|--------------------:|
| A        |        4.1 |            0 |                  0   |               21.2 |              0     |              0     |               0     |
| A6       |        4.4 |            0 |                  0   |               27.8 |              0     |              0     |               0     |
| A_sdk    |        4.1 |            0 |                  0   |               21.2 |              0     |              0     |               0     |
| B_ref    |        3.9 |            0 |                  0   |               20.3 |              0     |              0     |               0     |
| B        |        4   |            0 |                  0   |               24.7 |              0     |              0     |               0     |
| C        |        3.6 |            1 |                 23.1 |               60.3 |              0.023 |              0.115 |               0.461 |

### Paired comparison, final state correct (`native`)

| comparison   | contract   |   only first correct |   only second correct |   both |   neither |   exact sign-test p |
|:-------------|:-----------|---------------------:|----------------------:|-------:|----------:|--------------------:|
| C vs B       | native     |                  183 |                     1 |    277 |        39 |             1.5e-53 |
| C vs B_ref   | native     |                  226 |                     3 |    234 |        37 |             4.6e-63 |
| C vs A6      | native     |                  261 |                     1 |    199 |        39 |             7.1e-77 |
| C vs A_sdk   | native     |                  241 |                     0 |    219 |        40 |             5.7e-73 |
| C vs C_retry | native     |                    0 |                     0 |    460 |        40 |             1       |

## E2 · contract `native_stale` — main comparison

| policy   |   n | duplicate rate   | completion (TS)   | EOS         | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:---------|----:|:-----------------|:------------------|:------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| A        | 500 | 46% [42–51]      | 91% [88–94]       | 44% [40–49] | 39% [35–44]              | 10% [8–14]      | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| A6       | 500 | 49% [44–53]      | 100% [99–100]     | 48% [43–53] | 40% [36–44]              | 14% [11–18]     | 0% [0–4]                 | 0% [0–1]    |           4.4 |
| A_sdk    | 500 | 40% [36–44]      | 91% [88–94]       | 52% [47–57] | 46% [41–50]              | 19% [16–24]     | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| B_ref    | 500 | 33% [29–38]      | 87% [84–90]       | 56% [51–61] | 49% [45–54]              | 25% [20–29]     | 2% [1–8]                 | 36% [32–40] |           3.9 |
| B        | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 56% [51–60]              | 36% [32–42]     | 0% [0–4]                 | 0% [0–1]    |           4   |
| C        | 500 | 13% [11–16]      | 100% [99–100]     | 86% [83–89] | 87% [84–89]              | 81% [77–85]     | 89% [80–94]              | 0% [0–1]    |           4.9 |

### Time to task success after the first fault (`native_stale`)

Mean/median over instances where A6, B_ref, B and C all reached TS (like-for-like); share not completed is per policy.

| policy   | not completed (censored)   |   common n |   mean time-to-TS (s), common |   median (s), common |
|:---------|:---------------------------|-----------:|------------------------------:|---------------------:|
| A6       | 0%                         |        213 |                          36.5 |                 34.4 |
| B_ref    | 20%                        |        213 |                          28.1 |                 32.2 |
| B        | 0%                         |        213 |                          30.3 |                 33.5 |
| C        | 0%                         |        213 |                         117.9 |                129.6 |

### Ablations / variants of C (`native_stale`)

| policy     |   n | duplicate rate   | completion (TS)   | EOS         | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:-----------|----:|:-----------------|:------------------|:------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| C          | 500 | 13% [11–16]      | 100% [99–100]     | 86% [83–89] | 87% [84–89]              | 81% [77–85]     | 89% [80–94]              | 0% [0–1]    |           4.9 |
| C_retry    | 500 | 13% [11–16]      | 100% [99–100]     | 86% [83–89] | 87% [84–89]              | 81% [77–85]     | 89% [80–94]              | 0% [0–1]    |           4.9 |
| C_nowait   | 500 | 28% [24–32]      | 100% [99–100]     | 71% [66–75] | 72% [68–76]              | 60% [54–65]     | 77% [67–85]              | 0% [0–1]    |           5.1 |
| C_noverify | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 67% [63–71]              | 53% [48–58]     | 72% [61–81]              | 0% [0–1]    |           4.3 |
| C_nocomp   | 500 | 13% [11–16]      | 100% [99–100]     | 86% [83–89] | 72% [68–76]              | 60% [55–65]     | 0% [0–4]                 | 0% [0–1]    |           4.6 |
| C_norecon  | 500 | 13% [11–16]      | 100% [99–100]     | 86% [83–89] | 87% [84–89]              | 81% [77–85]     | 89% [80–94]              | 0% [0–1]    |           4.9 |

### Overhead per episode (`native_stale`)

| policy   |   requests |   read-backs |   ledger connections |   episode time (s) |   +ledger @1ms (s) |   +ledger @5ms (s) |   +ledger @20ms (s) |
|:---------|-----------:|-------------:|---------------------:|-------------------:|-------------------:|-------------------:|--------------------:|
| A        |        4.1 |          0   |                  0   |               21.2 |              0     |              0     |               0     |
| A6       |        4.4 |          0   |                  0   |               27.8 |              0     |              0     |               0     |
| A_sdk    |        4.1 |          0   |                  0   |               21.2 |              0     |              0     |               0     |
| B_ref    |        3.9 |          0   |                  0   |               20.3 |              0     |              0     |               0     |
| B        |        4   |          0   |                  0   |               24.7 |              0     |              0     |               0     |
| C        |        3.6 |          1.3 |                 23.1 |               87.6 |              0.023 |              0.116 |               0.462 |

### Paired comparison, final state correct (`native_stale`)

| comparison   | contract     |   only first correct |   only second correct |   both |   neither |   exact sign-test p |
|:-------------|:-------------|---------------------:|----------------------:|-------:|----------:|--------------------:|
| C vs B       | native_stale |                  157 |                     1 |    277 |        65 |             8.7e-46 |
| C vs B_ref   | native_stale |                  206 |                     9 |    228 |        57 |             9.1e-50 |
| C vs A6      | native_stale |                  235 |                     1 |    199 |        65 |             4.3e-69 |
| C vs A_sdk   | native_stale |                  215 |                     0 |    219 |        66 |             3.8e-65 |
| C vs C_retry | native_stale |                    0 |                     0 |    434 |        66 |             1       |

## E2 · contract `native_noread` — main comparison

| policy   |   n | duplicate rate   | completion (TS)   | EOS         | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:---------|----:|:-----------------|:------------------|:------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| A        | 500 | 46% [42–51]      | 91% [88–94]       | 44% [40–49] | 39% [35–44]              | 10% [8–14]      | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| A6       | 500 | 49% [44–53]      | 100% [99–100]     | 48% [43–53] | 40% [36–44]              | 14% [11–18]     | 0% [0–4]                 | 0% [0–1]    |           4.4 |
| A_sdk    | 500 | 40% [36–44]      | 91% [88–94]       | 52% [47–57] | 46% [41–50]              | 19% [16–24]     | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| B_ref    | 500 | 33% [29–38]      | 87% [84–90]       | 56% [51–61] | 49% [45–54]              | 25% [20–29]     | 2% [1–8]                 | 36% [32–40] |           3.9 |
| B        | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 56% [51–60]              | 36% [32–42]     | 0% [0–4]                 | 0% [0–1]    |           4   |
| C        | 500 | 3% [2–5]         | 57% [52–62]       | 55% [50–59] | 65% [61–69]              | 39% [34–44]     | 73% [63–82]              | 41% [37–46] |           3.1 |

### Time to task success after the first fault (`native_noread`)

Mean/median over instances where A6, B_ref, B and C all reached TS (like-for-like); share not completed is per policy.

| policy   | not completed (censored)   |   common n |   mean time-to-TS (s), common |   median (s), common |
|:---------|:---------------------------|-----------:|------------------------------:|---------------------:|
| A6       | 0%                         |         86 |                          28.7 |                 32.8 |
| B_ref    | 20%                        |         86 |                          16.8 |                  7.4 |
| B        | 0%                         |         86 |                          17.6 |                  7.4 |
| C        | 67%                        |         86 |                          51   |                  7.4 |

### Ablations / variants of C (`native_noread`)

| policy     |   n | duplicate rate   | completion (TS)   | EOS         | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:-----------|----:|:-----------------|:------------------|:------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| C          | 500 | 3% [2–5]         | 57% [52–62]       | 55% [50–59] | 65% [61–69]              | 39% [34–44]     | 73% [63–82]              | 41% [37–46] |           3.1 |
| C_retry    | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 67% [63–71]              | 53% [48–58]     | 72% [61–81]              | 0% [0–1]    |           5.2 |
| C_nowait   | 500 | 3% [2–5]         | 57% [52–62]       | 55% [50–59] | 65% [61–69]              | 39% [34–44]     | 73% [63–82]              | 41% [37–46] |           3.1 |
| C_noverify | 500 | 33% [29–37]      | 100% [99–100]     | 67% [62–71] | 67% [63–71]              | 53% [48–58]     | 72% [61–81]              | 0% [0–1]    |           4.3 |
| C_nocomp   | 500 | 3% [2–5]         | 57% [52–62]       | 55% [50–59] | 55% [50–59]              | 25% [20–29]     | 11% [6–20]               | 41% [37–46] |           2.9 |
| C_norecon  | 500 | 3% [2–5]         | 57% [52–62]       | 55% [50–59] | 65% [61–69]              | 39% [34–44]     | 73% [63–82]              | 41% [37–46] |           3.1 |

### Overhead per episode (`native_noread`)

| policy   |   requests |   read-backs |   ledger connections |   episode time (s) |   +ledger @1ms (s) |   +ledger @5ms (s) |   +ledger @20ms (s) |
|:---------|-----------:|-------------:|---------------------:|-------------------:|-------------------:|-------------------:|--------------------:|
| A        |        4.1 |          0   |                  0   |               21.2 |              0     |              0     |               0     |
| A6       |        4.4 |          0   |                  0   |               27.8 |              0     |              0     |               0     |
| A_sdk    |        4.1 |          0   |                  0   |               21.2 |              0     |              0     |               0     |
| B_ref    |        3.9 |          0   |                  0   |               20.3 |              0     |              0     |               0     |
| B        |        4   |          0   |                  0   |               24.7 |              0     |              0     |               0     |
| C        |        2.5 |          0.6 |                 16.6 |               20.7 |              0.017 |              0.083 |               0.333 |

### Paired comparison, final state correct (`native_noread`)

| comparison   | contract      |   only first correct |   only second correct |   both |   neither |   exact sign-test p |
|:-------------|:--------------|---------------------:|----------------------:|-------:|----------:|--------------------:|
| C vs B       | native_noread |                   60 |                    50 |    228 |       162 |             0.39    |
| C vs B_ref   | native_noread |                   98 |                    47 |    190 |       165 |             2.8e-05 |
| C vs A6      | native_noread |                  128 |                    40 |    160 |       172 |             6.2e-12 |
| C vs A_sdk   | native_noread |                  100 |                    31 |    188 |       181 |             1.2e-09 |
| C vs C_retry | native_noread |                    2 |                    51 |    286 |       161 |             3.2e-13 |

## E2 · contract `keys` — main comparison

| policy   |   n | duplicate rate   | completion (TS)   | EOS           | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:---------|----:|:-----------------|:------------------|:--------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| A        | 500 | 46% [42–51]      | 91% [88–94]       | 44% [40–49]   | 39% [35–44]              | 10% [8–14]      | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| A6       | 500 | 49% [44–53]      | 100% [99–100]     | 48% [43–53]   | 40% [36–44]              | 14% [11–18]     | 0% [0–4]                 | 0% [0–1]    |           4.4 |
| A_sdk    | 500 | 0% [0–1]         | 91% [88–94]       | 91% [88–94]   | 79% [75–82]              | 67% [62–71]     | 2% [1–8]                 | 8% [6–11]   |           4.1 |
| B_ref    | 500 | 33% [29–38]      | 87% [84–90]       | 56% [51–61]   | 49% [45–54]              | 25% [20–29]     | 2% [1–8]                 | 36% [32–40] |           3.9 |
| B        | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 84% [80–87]              | 77% [72–81]     | 0% [0–4]                 | 0% [0–1]    |           4   |
| C        | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 100% [99–100]            | 100% [99–100]   | 100% [96–100]            | 0% [0–1]    |           4.6 |

### Time to task success after the first fault (`keys`)

Mean/median over instances where A6, B_ref, B and C all reached TS (like-for-like); share not completed is per policy.

| policy   | not completed (censored)   |   common n |   mean time-to-TS (s), common |   median (s), common |
|:---------|:---------------------------|-----------:|------------------------------:|---------------------:|
| A6       | 0%                         |        213 |                          36.5 |                 34.4 |
| B_ref    | 20%                        |        213 |                          28.1 |                 32.2 |
| B        | 0%                         |        213 |                          30.3 |                 33.5 |
| C        | 0%                         |        213 |                          76.2 |                 34   |

### Ablations / variants of C (`keys`)

| policy     |   n | duplicate rate   | completion (TS)   | EOS           | consistent final state   | recovery rate   | clean abort (refusals)   | escalated   |   requests/ep |
|:-----------|----:|:-----------------|:------------------|:--------------|:-------------------------|:----------------|:-------------------------|:------------|--------------:|
| C          | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 100% [99–100]            | 100% [99–100]   | 100% [96–100]            | 0% [0–1]    |           4.6 |
| C_retry    | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 100% [99–100]            | 100% [99–100]   | 100% [96–100]            | 0% [0–1]    |           4.6 |
| C_nowait   | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 100% [99–100]            | 100% [99–100]   | 100% [96–100]            | 0% [0–1]    |           4.8 |
| C_noverify | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 100% [99–100]            | 100% [99–100]   | 100% [96–100]            | 0% [0–1]    |           4.3 |
| C_nocomp   | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 84% [80–87]              | 77% [72–81]     | 0% [0–4]                 | 0% [0–1]    |           4.2 |
| C_norecon  | 500 | 0% [0–1]         | 100% [99–100]     | 100% [99–100] | 100% [99–100]            | 100% [99–100]   | 100% [96–100]            | 0% [0–1]    |           4.6 |

### Overhead per episode (`keys`)

| policy   |   requests |   read-backs |   ledger connections |   episode time (s) |   +ledger @1ms (s) |   +ledger @5ms (s) |   +ledger @20ms (s) |
|:---------|-----------:|-------------:|---------------------:|-------------------:|-------------------:|-------------------:|--------------------:|
| A        |        4.1 |            0 |                  0   |               21.2 |              0     |              0     |               0     |
| A6       |        4.4 |            0 |                  0   |               27.8 |              0     |              0     |               0     |
| A_sdk    |        4.1 |            0 |                  0   |               21.2 |              0     |              0     |               0     |
| B_ref    |        3.9 |            0 |                  0   |               20.3 |              0     |              0     |               0     |
| B        |        4   |            0 |                  0   |               24.7 |              0     |              0     |               0     |
| C        |        3.6 |            1 |                 23.1 |               60.3 |              0.023 |              0.115 |               0.461 |

### Paired comparison, final state correct (`keys`)

| comparison   | contract   |   only first correct |   only second correct |   both |   neither |   exact sign-test p |
|:-------------|:-----------|---------------------:|----------------------:|-------:|----------:|--------------------:|
| C vs B       | keys       |                   82 |                     0 |    418 |         0 |             4.1e-25 |
| C vs B_ref   | keys       |                  263 |                     0 |    237 |         0 |             1.3e-79 |
| C vs A6      | keys       |                  300 |                     0 |    200 |         0 |             9.8e-91 |
| C vs A_sdk   | keys       |                  116 |                     0 |    384 |         0 |             2.4e-35 |
| C vs C_retry | keys       |                    0 |                     0 |    500 |         0 |             1       |

# E3 — wait-Δ sweep (AgentGuard, E2 workload)


## E3 · contract `native` (common n = 251)

|   Δ (s) | duplicate rate   | completion (TS)   | escalated   |   mean time-to-TS (s), common |
|--------:|:-----------------|:------------------|:------------|------------------------------:|
|       0 | 10% [8–13]       | 100% [99–100]     | 0% [0–1]    |                          31   |
|      30 | 10% [8–13]       | 100% [99–100]     | 0% [0–1]    |                          44.1 |
|      60 | 9% [6–11]        | 100% [99–100]     | 0% [0–1]    |                          54.3 |
|     120 | 8% [6–11]        | 100% [99–100]     | 0% [0–1]    |                          84.4 |
|     300 | 6% [4–9]         | 100% [98–100]     | 0% [0–1]    |                         174.6 |
|     900 | 5% [4–8]         | 96% [94–98]       | 4% [3–6]    |                         468.5 |
|    3600 | 4% [3–7]         | 96% [94–98]       | 4% [3–6]    |                        1802.3 |

## E3 · contract `native_stale` (common n = 251)

|   Δ (s) | duplicate rate   | completion (TS)   | escalated   |   mean time-to-TS (s), common |
|--------:|:-----------------|:------------------|:------------|------------------------------:|
|       0 | 28% [24–32]      | 100% [99–100]     | 0% [0–1]    |                          34   |
|      30 | 20% [17–24]      | 100% [99–100]     | 0% [0–1]    |                          57.2 |
|      60 | 18% [15–21]      | 100% [99–100]     | 0% [0–1]    |                          77.1 |
|     120 | 13% [11–16]      | 100% [99–100]     | 0% [0–1]    |                         126.5 |
|     300 | 9% [7–12]        | 100% [98–100]     | 0% [0–1]    |                         275.4 |
|     900 | 6% [4–8]         | 96% [94–98]       | 4% [3–6]    |                         769.9 |
|    3600 | 5% [3–7]         | 96% [94–98]       | 4% [3–6]    |                        3007.3 |

## E3 · contract `keys` (common n = 251)

|   Δ (s) | duplicate rate   | completion (TS)   | escalated   |   mean time-to-TS (s), common |
|--------:|:-----------------|:------------------|:------------|------------------------------:|
|       0 | 0% [0–1]         | 100% [99–100]     | 0% [0–1]    |                          31   |
|      30 | 0% [0–1]         | 100% [99–100]     | 0% [0–1]    |                          44.1 |
|      60 | 0% [0–1]         | 100% [99–100]     | 0% [0–1]    |                          54.3 |
|     120 | 0% [0–1]         | 100% [99–100]     | 0% [0–1]    |                          84.4 |
|     300 | 0% [0–1]         | 100% [98–100]     | 0% [0–1]    |                         174.6 |
|     900 | 0% [0–1]         | 96% [94–98]       | 4% [3–6]    |                         468.5 |
|    3600 | 0% [0–1]         | 96% [94–98]       | 4% [3–6]    |                        1802.3 |

# E5 — severity and robustness sweep (E2 workload)

300 instances per cell. p = per-request fault probability (E2 uses 0.25); `mix=uniform` gives all nine fault types equal weight; `outage=…` lengthens the outage window (default 60 s) at p=0.25. Faults at a lower p are a subset of those at a higher p (common random numbers). Retry budget: 600 virtual seconds per step for A6/B/C.


## E5 · `native` — duplicate rate

| scenario    | A6          | B_ref       | B           | C           |
|:------------|:------------|:------------|:------------|:------------|
| p=0.02      | 14% [11–18] | 4% [2–6]    | 2% [1–4]    | 1% [0–2]    |
| p=0.05      | 17% [13–22] | 7% [5–10]   | 4% [3–7]    | 1% [0–3]    |
| p=0.10      | 24% [19–29] | 13% [9–17]  | 11% [8–15]  | 2% [1–5]    |
| p=0.25      | 47% [42–53] | 33% [28–39] | 34% [29–39] | 7% [5–11]   |
| p=0.50      | 80% [75–84] | 59% [54–65] | 67% [61–72] | 19% [15–23] |
| mix=uniform | 43% [38–49] | 30% [25–35] | 30% [25–36] | 8% [6–12]   |
| outage=300s | 48% [42–53] | 33% [28–39] | 34% [29–40] | 7% [5–10]   |
| outage=900s | 45% [39–50] | 33% [28–39] | 32% [27–37] | 7% [5–10]   |

## E5 · `native` — consistent final state

| scenario    | A6          | B_ref       | B           | C            |
|:------------|:------------|:------------|:------------|:-------------|
| p=0.02      | 71% [65–76] | 80% [75–84] | 82% [77–86] | 99% [98–100] |
| p=0.05      | 68% [63–73] | 75% [70–80] | 80% [75–84] | 99% [97–100] |
| p=0.10      | 63% [57–68] | 70% [65–75] | 74% [69–79] | 98% [95–99]  |
| p=0.25      | 43% [37–48] | 51% [45–56] | 56% [50–61] | 93% [89–95]  |
| p=0.50      | 14% [11–19] | 26% [21–31] | 27% [22–32] | 81% [76–85]  |
| mix=uniform | 45% [39–51] | 52% [47–58] | 57% [52–63] | 92% [88–94]  |
| outage=300s | 42% [37–48] | 51% [45–56] | 55% [50–61] | 93% [90–95]  |
| outage=900s | 42% [37–48] | 51% [45–56] | 54% [48–60] | 88% [84–91]  |

## E5 · `native` — escalated (gave up)

| scenario    | A6         | B_ref       | B         | C         |
|:------------|:-----------|:------------|:----------|:----------|
| p=0.02      | 0% [0–1]   | 18% [14–22] | 0% [0–1]  | 0% [0–1]  |
| p=0.05      | 0% [0–1]   | 19% [15–24] | 0% [0–1]  | 0% [0–1]  |
| p=0.10      | 0% [0–1]   | 22% [18–27] | 0% [0–1]  | 0% [0–1]  |
| p=0.25      | 0% [0–1]   | 36% [31–42] | 0% [0–1]  | 0% [0–1]  |
| p=0.50      | 0% [0–1]   | 61% [55–66] | 0% [0–1]  | 0% [0–2]  |
| mix=uniform | 0% [0–1]   | 35% [30–41] | 0% [0–1]  | 0% [0–1]  |
| outage=300s | 0% [0–1]   | 36% [31–42] | 0% [0–1]  | 0% [0–1]  |
| outage=900s | 10% [7–14] | 36% [31–42] | 9% [7–13] | 8% [5–11] |

## E5 · `native_stale` — duplicate rate

| scenario    | A6          | B_ref       | B           | C           |
|:------------|:------------|:------------|:------------|:------------|
| p=0.02      | 14% [11–18] | 4% [2–6]    | 2% [1–4]    | 1% [0–3]    |
| p=0.05      | 17% [13–22] | 7% [5–10]   | 4% [3–7]    | 2% [1–4]    |
| p=0.10      | 24% [19–29] | 13% [9–17]  | 11% [8–15]  | 4% [2–6]    |
| p=0.25      | 47% [42–53] | 33% [28–39] | 34% [29–39] | 13% [10–17] |
| p=0.50      | 80% [75–84] | 59% [54–65] | 67% [61–72] | 34% [29–40] |
| mix=uniform | 43% [38–49] | 30% [25–35] | 30% [25–36] | 17% [13–22] |
| outage=300s | 48% [42–53] | 33% [28–39] | 34% [29–40] | 13% [9–17]  |
| outage=900s | 45% [39–50] | 33% [28–39] | 32% [27–37] | 13% [9–17]  |

## E5 · `native_stale` — consistent final state

| scenario    | A6          | B_ref       | B           | C            |
|:------------|:------------|:------------|:------------|:-------------|
| p=0.02      | 71% [65–76] | 80% [75–84] | 82% [77–86] | 99% [97–100] |
| p=0.05      | 68% [63–73] | 75% [70–80] | 80% [75–84] | 98% [96–99]  |
| p=0.10      | 63% [57–68] | 70% [65–75] | 74% [69–79] | 96% [94–98]  |
| p=0.25      | 43% [37–48] | 51% [45–56] | 56% [50–61] | 87% [83–90]  |
| p=0.50      | 14% [11–19] | 26% [21–31] | 27% [22–32] | 66% [60–71]  |
| mix=uniform | 45% [39–51] | 52% [47–58] | 57% [52–63] | 83% [78–87]  |
| outage=300s | 42% [37–48] | 51% [45–56] | 55% [50–61] | 87% [83–91]  |
| outage=900s | 42% [37–48] | 51% [45–56] | 54% [48–60] | 83% [78–87]  |

## E5 · `native_stale` — escalated (gave up)

| scenario    | A6         | B_ref       | B         | C         |
|:------------|:-----------|:------------|:----------|:----------|
| p=0.02      | 0% [0–1]   | 18% [14–22] | 0% [0–1]  | 0% [0–1]  |
| p=0.05      | 0% [0–1]   | 19% [15–24] | 0% [0–1]  | 0% [0–1]  |
| p=0.10      | 0% [0–1]   | 22% [18–27] | 0% [0–1]  | 0% [0–1]  |
| p=0.25      | 0% [0–1]   | 36% [31–42] | 0% [0–1]  | 0% [0–1]  |
| p=0.50      | 0% [0–1]   | 61% [55–66] | 0% [0–1]  | 0% [0–2]  |
| mix=uniform | 0% [0–1]   | 35% [30–41] | 0% [0–1]  | 0% [0–1]  |
| outage=300s | 0% [0–1]   | 36% [31–42] | 0% [0–1]  | 0% [0–1]  |
| outage=900s | 10% [7–14] | 36% [31–42] | 9% [7–13] | 8% [5–11] |

## E5 · `keys` — duplicate rate

| scenario    | A6          | B_ref       | B        | C        |
|:------------|:------------|:------------|:---------|:---------|
| p=0.02      | 14% [11–18] | 4% [2–6]    | 0% [0–1] | 0% [0–1] |
| p=0.05      | 17% [13–22] | 7% [5–10]   | 0% [0–1] | 0% [0–1] |
| p=0.10      | 24% [19–29] | 13% [9–17]  | 0% [0–1] | 0% [0–1] |
| p=0.25      | 47% [42–53] | 33% [28–39] | 0% [0–1] | 0% [0–1] |
| p=0.50      | 80% [75–84] | 59% [54–65] | 0% [0–1] | 0% [0–1] |
| mix=uniform | 43% [38–49] | 30% [25–35] | 0% [0–1] | 0% [0–1] |
| outage=300s | 48% [42–53] | 33% [28–39] | 0% [0–1] | 0% [0–1] |
| outage=900s | 45% [39–50] | 33% [28–39] | 0% [0–1] | 0% [0–1] |

## E5 · `keys` — consistent final state

| scenario    | A6          | B_ref       | B           | C             |
|:------------|:------------|:------------|:------------|:--------------|
| p=0.02      | 71% [65–76] | 80% [75–84] | 84% [79–87] | 100% [99–100] |
| p=0.05      | 68% [63–73] | 75% [70–80] | 84% [79–87] | 100% [99–100] |
| p=0.10      | 63% [57–68] | 70% [65–75] | 84% [79–87] | 100% [99–100] |
| p=0.25      | 43% [37–48] | 51% [45–56] | 84% [79–87] | 100% [99–100] |
| p=0.50      | 14% [11–19] | 26% [21–31] | 84% [79–87] | 100% [98–100] |
| mix=uniform | 45% [39–51] | 52% [47–58] | 84% [79–87] | 100% [99–100] |
| outage=300s | 42% [37–48] | 51% [45–56] | 84% [79–87] | 100% [99–100] |
| outage=900s | 42% [37–48] | 51% [45–56] | 78% [73–82] | 95% [92–97]   |

## E5 · `keys` — escalated (gave up)

| scenario    | A6         | B_ref       | B         | C         |
|:------------|:-----------|:------------|:----------|:----------|
| p=0.02      | 0% [0–1]   | 18% [14–22] | 0% [0–1]  | 0% [0–1]  |
| p=0.05      | 0% [0–1]   | 19% [15–24] | 0% [0–1]  | 0% [0–1]  |
| p=0.10      | 0% [0–1]   | 22% [18–27] | 0% [0–1]  | 0% [0–1]  |
| p=0.25      | 0% [0–1]   | 36% [31–42] | 0% [0–1]  | 0% [0–1]  |
| p=0.50      | 0% [0–1]   | 61% [55–66] | 0% [0–1]  | 0% [0–2]  |
| mix=uniform | 0% [0–1]   | 35% [30–41] | 0% [0–1]  | 0% [0–1]  |
| outage=300s | 0% [0–1]   | 36% [31–42] | 0% [0–1]  | 0% [0–1]  |
| outage=900s | 10% [7–14] | 36% [31–42] | 9% [7–13] | 8% [5–11] |

# E4 — controlled ablations

Each comparison uses paired identical instance seeds; the sample size is shown in the paired-results table. Both experiments use the `native` contract and target `create_order`.
- Verification: `timeout_post`; compare `C` with `C_noverify_recon`. Only verification is disabled in the second policy.
- Reconciliation: `crash_after_commit`; compare `C_noverify_recon` with `C_noverify_norecon`. Only reconciliation is disabled in the second policy.

### Episode-level results

| ablation       | fault              | step         | policy             |   n | correct       | duplicate     |   mean sends |   mean reads |   mean restarts |
|:---------------|:-------------------|:-------------|:-------------------|----:|:--------------|:--------------|-------------:|-------------:|----------------:|
| Verification   | timeout_post       | create_order | C                  | 100 | 100% [96–100] | 0% [0–4]      |            3 |            1 |               0 |
| Verification   | timeout_post       | create_order | C_noverify_recon   | 100 | 0% [0–4]      | 100% [96–100] |            4 |            0 |               0 |
| Reconciliation | crash_after_commit | create_order | C_noverify_recon   | 100 | 100% [96–100] | 0% [0–4]      |            3 |            1 |               1 |
| Reconciliation | crash_after_commit | create_order | C_noverify_norecon | 100 | 0% [0–4]      | 100% [96–100] |            4 |            0 |               1 |

### Paired comparisons

| comparison                             |   paired n | same seeds   |   only first correct |   only second correct |   exact sign-test p |
|:---------------------------------------|-----------:|:-------------|---------------------:|----------------------:|--------------------:|
| C vs C_noverify_recon                  |        100 | yes          |                  100 |                     0 |             1.6e-30 |
| C_noverify_recon vs C_noverify_norecon |        100 | yes          |                  100 |                     0 |             1.6e-30 |

These results support conclusions only for the tested operation, contract, and fault scenarios; they do not establish universal performance across all services or failure modes.



# Metric definitions and interpretation

- **Task success (TS):** every workflow step has at least one active
  forward effect at the end of the episode.
- **Duplicate effect:** at least one forward operation was executed more
  than once. The duplicate count includes executions later compensated.
- **Exactly-once success (EOS):** TS is achieved and no duplicate forward
  execution occurred at any point in the episode.
- **Consistent final state:** either the workflow cleanly aborted with no
  active effects, or it reached TS with no residual active duplicates.
  This is not equivalent to EOS.
- **Clean abort:** no forward effects remain active after compensation.
- **Orphan:** the workflow did not reach TS and at least one effect remains
  active. Partial compensation can still leave an orphan.
- **Correct:** EOS for ordinary workflows; clean abort for episodes
  expected to end in business refusal.
- **Recovery rate:** the fraction of fault-fired episodes that are correct.
  The `recovered` field is derived as `fired AND correct`, not an
  independent outcome.
- **Recovery time:** virtual time from the first fault to the agent recorded
  end time. It is measured before the simulator drains all in-flight
  requests, so it is not the time until every pending request has settled.
- **Requests per episode:** mean number of sends plus read-back requests.
- **Confidence intervals:** E2, E3, and E4 episode-level rates use 95%
  Wilson intervals. Paired comparisons use the exact sign test on
  discordant instance pairs.

## Scope and limitations

The experiments use a simulated environment with explicitly defined
service contracts and fault schedules. E1 is a deterministic fault matrix;
E2 and E3 use the specified stochastic workload and paired schedules.
The controlled ablations isolate Verification and Reconciliation only
for their stated `create_order` scenarios under the `native` contract.
These results should not be interpreted as production guarantees or as
proof that the same effect sizes hold for every service and failure mode.
