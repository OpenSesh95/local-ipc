# Provenance — shortlist item 11
- REGISTER LINE: Repo Forensics Think Tank SLATE-REGISTER —
  ranked shortlist item 11 (authenticated local IPC + tab
  ownership). Synthesis of record:
  ~/workspace/router-refinery/think-tank-synthesis-2026-11-29/SYNTHESIS.md
- PINNED SOURCE: browser-use/browser-harness v0.1.15 →
  373aecc4c40ef67d97b5ee69c144684a64a42a11 · MIT ·
  VENDORED PART in substance (the _ipc.py threat model)
  + PATTERN (the tab-ownership guards) — implemented as
  estate code against the teardown's specification; no
  upstream files are copied into the set.
- TEARDOWN REFERENCE: teardown A (browser class), §4.2
  (authenticated local IPC) and §4.3 (tab ownership) —
  ~/workspace/coding-studio/distillation-2026-11-29/teardown-a-browser.md
- BINDING CARRIED: the attach daemon is NOT built. This
  set contains no code that finds, attaches to, or
  commands a browser (the test suite greps the package
  for the attach surface and asserts its absence).
