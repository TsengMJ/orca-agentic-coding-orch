# Spec live path mismatches found in review (2026-12-07)

Pytest can stay green while the live Spec path still violates the spec. Review against FakeGitHub reproductions, not only helper tests.

## What failed

- Recovery treated a closed `Refs #N` PR as missing and opened a second PR.
- Half-claim recovery claimed every unlabeled open Issue, including backlog that never had `Ready`.
- Classify ran after Issue labels were wiped, so `bug` disappeared and Bug Fix became New Feature.
- Resume reclassified and swapped an existing `Complexity_*`.
- Live Spec commits stayed in `aac/.product` and were never pushed to the PR branch.
- Same generate/review models left `Spec_Running`, so recovery redispatched Spec.
- PR cron rewrote `human_override` / Plan-not-migrated comments on every tick.

## Rule

- Closed corresponding PR: `Spec_Blocked`, do not reopen.
- Half-claim: recover only when a local claim checkpoint exists.
- Keep pre-wipe Issue labels in `github.json` for classify.
- Resume keeps the existing unique complexity label unless Architecture/Security evidence upgrades it.
- Live Spec commits must reach the product PR branch.
- Same-model reject must leave `Spec_Blocked`.
- Stage-change comments are written once.
