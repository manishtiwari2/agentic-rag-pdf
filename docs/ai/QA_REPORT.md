# QA report: 2026-12-22 (laptop, CPU only, localhost:8001)

Run finished on 2026-12-22: all 179 cases have a result (REAL01-05 ran last, after their files were added). No app code was changed.

## Results
| Priority | Pass | Fail | Exploratory | Blocked |
|---|---|---|---|---|
| P0 | 37 | 2 | 0 | 0 |
| P1 | 94 | 14 | 2 | 0 |
| P2 | 22 | 7 | 1 | 0 |
| **Total (179)** | **153** | **23** | **3** | **0** |

Pass rate: 86.9% of Pass + Fail. 85.5% of all 179.

## Two test setups
- The first 142 results ran with Docker at 7.6 GB. Memory crashes were common.
- The last 32 ran with Docker at 10 GB. No container was killed, and recovery, quota and load cases ran.
- `api` still sits at about 2.36 GB of its 2.5 GB limit, so bug 38 can return.
- `AUTH07` and `PERF04` used shortcuts. Load and recovery cases ran through the API, not the browser.

## How to read the passes
- Answer tests ran with the model already loaded. A cold model fails (bug 41).
- A citation range such as "pages 1-2" counts as Pass if it includes the right page (bug 29).
- Several cases passed only after restarting `api` and `worker` to free memory.
- Most accuracy cases ran through the API. Result text in `test-cases.csv` says API or UI.

## Bugs
| Severity | Bugs |
|---|---|
| Critical | 41 cold model times out; 31 model killed for lack of memory; 38 `api` killed at its 2.5 GB limit |
| High | 32 refuses answerable questions; 33 wrong fact from a table; 42 wrong formula from a paper; 36 false "sources disagree"; 37 identifier missing from answer |
| Medium | 34 rotated page not found; 35 white-on-dark-curve text not found; 39 chat does not keep its selected sources |
| Low | 29 citation page ranges; 30 vague upload errors; 40 source list covers its own button on mobile |

## Root causes
| Bugs | Cause | Certainty |
|---|---|---|
| 31, 38 | Docker has 7.6 GB. `api` (1.9-2.5) + model (about 3.4) + `worker` (up to 1.6) do not fit. Container limits add up to 10.75 GB. | Measured |
| 41 | Loading the model takes 13-350 s. The call limit is 60 s. The model unloads after 5 idle minutes. | Measured |
| 30, 29 | One generic error message; citations use the whole chunk's pages. | From code |
| 32-37, 42 | Model or pipeline behaviour. | Not confirmed |

Memory facts: 32 model loads worked, 208 failed (147 killed). `api` hit its limit 35,161 times after its last restart.

## Speed
| PDF | Upload to Ready |
|---|---|
| 1-25 pages | 11-18 s |
| 100 pages | 95 s |
| 199 pages | 191 s |
| 200 pages | 165 s |
| 1 to 32 MiB (few pages) | 4-13 s |

50 and 150 pages took 3 s. They probably reused cached work, so do not quote them.

Answers (165 timed): median 12 s, 90% within 31 s, slowest 100 s. With 20 documents selected: about 30 s. `api` startup after a crash: up to 5 minutes.

Load (10 GB): small file Ready in 4 s; answers 7-9 s; question during a 199-page upload 9 s; all services back in 32 s; 20 documents selected 46 s.

## Fix before 27 Dec, in this order
1. Memory: keep Docker at 10 GB (now set in `.wslconfig`), find why `api` holds 2 GB, and set limits that fit (31, 38).
2. Keep the model loaded (`OLLAMA_KEEP_ALIVE=-1`), load it at startup, and do not report ready until it is loaded (41).
3. Fix the false "sources disagree" (36). It breaks multi-file questions.
4. Look into over-refusals (32), the missing identifier (37), the table error (33) and the wrong formula (42).
5. Then 39, 34, 35, 30, 29, 40.

For the demo: restart the stack, ask one warm-up question, avoid large uploads during the demo.
