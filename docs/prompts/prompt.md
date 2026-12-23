# Bug fix prompts

One prompt per new session, top to bottom. Copy one block only. Use Opus for 1 to 5, Sonnet for the rest.

## Rules for every fix

- Follow `CLAUDE.md`. Branch `fix/<name>` from an up to date `main`.
- Read only the named bug in `docs/ai/BUGS.md`. Results: `docs/ai/QA_RESULTS.csv`. Summary: `docs/ai/QA_REPORT.md`.
- Find the cause first and prove it. Then tell me the plan before editing.
- Smallest fix. Add a test with one failure case. Run `docs/ai/CHECKLIST.md`.
- Run only the tests for the changed code and the listed failed cases. Do not run the full suite; CI does that. This overrides the full suite step in the checklist.
- App: `API_PORT=8001 docker compose -f docker-compose.yml -f docker-compose.laptop.yml up -d --build`.
- Re-run the listed cases on the laptop. Fixtures: `output/pdf/manual-test-pack/fixtures/`. Test helpers: `output/qa/scripts/`.
- Each fail should pass twice. Update `QA_RESULTS.csv`, `BUGS.md`, `HANDOVER.md`.
- Ask before any push, PR or merge.

## 1. `api` memory (bugs 38, 31)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bugs 38 and 31.
The api container holds about 2.36 GB of its 2.5 GB limit and gets OOM-killed. Measure what uses the memory (embedder, reranker, parser) before changing anything. Make the container limits fit in Docker's 10 GB. Check: upload a large PDF and ask during indexing, several times, with no OOM or "signal: killed". Report memory before and after.
```

## 2. Cold model timeout (bug 41)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bug 41.
The first question after the model unloads fails, because loading takes 13 to 350 s and the call limit is 60 s. Consider OLLAMA_KEEP_ALIVE, loading at startup, and /ready staying false until the model is loaded. Check: restart the stack, wait for ready, ask once; wait 10 minutes, ask again. Both must answer.
```

## 3. False "sources disagree" (bug 36)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bug 36 in src/agents/conflicts.py or wherever the cause is.
Different sites or subjects are reported as conflicting. Failed cases: B02, B03, B05 (B06 shows it too). Real conflicts between versions must still be reported. Add tests for both.
```

## 4. Refuses answerable questions (bug 32)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bug 32.
Failed cases: Q11, Q12, NUM01, VER02, PERF02. For each, find which stage refuses (retrieval, evidence check, or model). Missing-information questions must still be refused: re-run those cases too.
```

## 5. Missing or wrong facts (bugs 37, 33, 42)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bugs 37, 33 and 42.
Failed cases: PG005, PG010, PG025, PG050, PG100, PG150, PG199, PG200 (answer is "... is [C1]" with the identifier missing), LAY03, NUM04 (wrong table value), and REAL04 (wrong formula). Compare the raw model output with the final answer to find where the text is lost.
```

## 6. Chat forgets its sources (bug 39)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bug 39. Failed case: CHAT06.
A reopened chat must tick the sources it used. Also check: with more than 20 documents, a new chat must not tick all of them.
```

## 7. Rotated page and curve text (bugs 34, 35)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bugs 34 and 35.
Failed cases: LAY12, CIT04, SEC13. Check the extracted text first. Hidden text must stay rejected: re-run all SEC cases.
```

## 8. Small fixes (bugs 29, 30, 40)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bugs 29, 30 and 40.
29: cite the page that holds the fact, not the whole chunk range. 30: upload errors must name the reason (blank, scanned, encrypted). 40: on 375 px and 200% zoom the source list must not cover the Sources button.
```

## 9. Old open bug (bug 26)

```
Follow "Rules for every fix" in docs/prompts/prompt.md. Fix bug 26 (scholarship percentage given to the wrong item in achievements). Reproduce it first.
```

## 10. Final check before 27 Dec

```
Follow CLAUDE.md. On an up to date main, rebuild the stack on port 8001 and re-run every case in docs/ai/QA_RESULTS.csv that was Fail, plus 20 that passed, using output/qa/scripts/. Also run REAL01 to REAL05 if output/pdf/manual-test-pack/own/ has PDFs. Do not change app code. Report the new pass rate and any regression.
```
