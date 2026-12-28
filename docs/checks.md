# Checks and privacy

Run from the repository root after installing the [render dependencies](../skills/product-launch-video/references/setup.md). Tests use synthetic fixtures, never an account. Optional integration tests copy the folder into an isolated project and render inside a temporary directory. They check local discovery layout, not agent invocation.

```sh
python3 -m pip install ruff==0.14.10
ruff check --select F skills tests
ruff format --line-length 105 --check skills tests
PLV_INTEGRATION=1 python3 -B -m unittest discover -s tests -v
```

The checks cover beat rounding, caption and contrast guards, private fields, evidence gates, hero footage, matching palette values, portrait blank frames, duplicate output protection and complete audio/video decode. The provider suite mocks HTTP, price checks and identity. It tests missing keys, insufficient balance, prompt changes, terminal errors, lost responses, timed resumes, redirects and the one-submit boundary. These checks do not validate a particular user's account.

Use [six example intents](../tests/intents.json) for manual discovery evaluation. Hide `should_trigger`, ask a fresh agent whether to load this skill, then score the answers. Measure host behavior separately. A prompt match alone says nothing about the quality of a film.

## Before sharing

1. Inspect the complete render on desktop and a phone. Confirm letters, glyphs, interaction states, cuts, source fidelity, quiet intervals and final status. Keep any held frame intentional.
2. Remove private captures, account IDs, URLs with signed parameters and customer data. Inspect the image itself for secrets. Text guards are heuristic and cannot inspect screenshot pixels.
3. Review the origin and distribution rights for footage, audio, fonts, marks, UI and claims. Keep the installed skill separate from your project. Do not add private job files or the environment to version control.
4. For unexpected behavior, share a minimal fictional brief and the sanitized error. Keep authentication details and media receipts private. A failure after a paid submit is a reconciliation problem. Never run another paid job to investigate it.
