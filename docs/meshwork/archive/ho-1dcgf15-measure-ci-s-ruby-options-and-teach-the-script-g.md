---
id: ho-1dcgf15
title: Measure CI's ruby options and teach the script guard the ones that take an argument
category: fixes
seq: 1
relates: [ho-e4ek1jq, ho-nkq5p22]
verify: "all(contains tests/test_sahjhan_integration.py /\"--backtrace-limit\"/, contains tests/test_sahjhan_integration.py /\"--rjit-call-threshold\"/, contains tests/test_sahjhan_integration.py /\"--rjit-exec-mem-size\"/)"
docs:
  - CLAUDE.md#running-tests
status: done
created: 2026-12-08T01:37Z
---
CI run 47961392229 (dev at 68afbbe, ubuntu-26.04) failed
tests/test_sahjhan_integration.py::TestTheOptionTablesMatchTheInterpreters::test_the_guard_reads_each_option_as_the_interpreter_does[ruby].
This failure was expected: ho-nkq5p22's handoff said CI's ruby would name
options to measure. Its message:

    ruby: no probe could tell whether these take the next word; measure them
    and add each to _PROBE_WITH or _MEASURED_BY_HAND:
        --backtrace-limit: ruby: wrong limit for backtrace length (RuntimeError)
        --rjit-call-threshold: ruby: --rjit-call-threshold needs an argument (RuntimeError)
        --rjit-exec-mem-size: ruby: --rjit-exec-mem-size needs an argument (RuntimeError)

The guard's ruby table (_RUBY_OPTION_ARGS in
enforcement/hooks/_sahjhan_bootstrap.py) was measured against this
machine's only ruby, /usr/bin/ruby 2.6.10, which has none of the three. The
test stops at the "unreadable" assertion, so a ruby 3.x option the table
reads wrongly has not been reported yet.

The owner ruled 2026-11-17 that the tables are measured, not read from
--help. Measure on the ruby CI runs: ubuntu-26.04, through docker. Then add
each option to _PROBE_WITH (a word the probe can pass) or _MEASURED_BY_HAND
(with why no probe can tell), and add every option that takes the next word
to _RUBY_OPTION_ARGS.

Done when the test passes against that ruby locally and on CI.

## log
- 2026-12-08T01:37Z created
- 2026-12-08T01:46Z open→doing — claimed by claude (7c031498-e8e3-4931-b087-47fedddf2953)
- 2026-12-08T02:12Z doing→done — verify exit 0 @ e060ca7+4

## comments
- 2026-12-08T02:12Z [claude (7c031498-e8e3-4931-b087-47fedddf2953)] CI run 47966943196 on dev at e060ca7 (carries 2238e13): conclusion success; TestTheOptionTablesMatchTheInterpreters passed on ubuntu-26.04's ruby 3.3.8 and node.
