---
id: ho-59r68me
title: "Add the five bug patterns GitHub #90 proposes to the pattern library"
category: fixes
seq: 90
github: 90
discovered-from: ho-nkq5p22
docs:
  - skills/holtz/references/pattern-contribution-protocol.md
verify: "all(exists skills/holtz/patterns/string-config-coercion.md, exists skills/holtz/patterns/drop-in-wrapper-divergence.md, exists skills/holtz/patterns/partial-transformation.md, exists skills/holtz/patterns/import-time-optional-integration.md, exists skills/holtz/patterns/sink-format-leak.md, lacks docs/ARCHITECTURE.md /16 bug pattern/)"
status: done
created: 2026-12-23T15:55Z
parent: ho-btsj8aa
---
GitHub: https://github.com/jbrjake/holtz/issues/90, filed 2026-12-23 from tqdm
run 2. It proposes five patterns the library does not have, each with a full
draft in the library's format:

- `string-config-coercion`: text settings converted by inference
  (`bool("0")` is true).
- `drop-in-wrapper-divergence`: a function documented as the equivalent of
  another API rejects or ignores some of its arguments.
- `partial-transformation`: a scale or unit applied to some of a group of
  related values, which are then combined.
- `import-time-optional-integration`: a module calls an optional integration
  while it is imported.
- `sink-format-leak`: terminal-formatted or unescaped text sent to HTML, chat
  or a file.

The drafts are also in
`~/Documents/3rd-party-code/tqdm/docs/holtz/pattern-submissions/`.

The issue names the closest existing file for each, in case extending one is
better than adding one; it argues that each is distinct. It says every
detection command was run in bash and zsh against a fixture and that all but
one found the planted instance (the exception is `sink-format-leak`'s escaping
check, where no hits is the signal). Not re-run here.

`docs/ARCHITECTURE.md` counts the patterns twice (lines 240 and 297, "16 bug
pattern"). Close the GitHub issue once this is released; that is the owner's
word to give.

## log
- 2026-12-23T15:55Z created
- 2026-12-28T16:14Z open→doing — claimed by claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)
- 2026-12-28T16:17Z doing→done — verify exit 0 @ 5dd0da3+10

## comments
- 2026-12-28T16:17Z [claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)] Added 2026-12-28 as the issue drafts them; the drafts in the issue and in tqdm's
  `pattern-submissions/` are identical. All 11 detection commands re-run in bash and
  zsh on a planted and a clean fixture, with the same output in both shells: each
  finds its planted instance and is quiet on clean code, except the two that are not
  greps for a defect (the signature diff, and `sink-format-leak`'s escaping check,
  where no hits is the signal). holtz's Bash guard allows all of them.
  
  GitHub #90 stays open until this is released, on the owner's word.
