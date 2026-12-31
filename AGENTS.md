# Rules for agents and developers

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"     # Blood 0.0.25
blood pkg fetch                          # once on a new machine
blood check                              # types and ownership
blood test <package>                     # tests of one package, for example: blood test mcp
blood test                               # all tests
bin/lint.sh                              # all checks of CI, without the tests
bin/veins help                           # build and run the program
```

The window (`pkg/desktop`) builds on macOS and on Linux. On Linux it needs more packages.

## Rules

- Do only the task of the issue. Make the smallest change that works.
- Write repository text in simple English.
- `verify` must stay ok. A short circuit or a missing connection is always an error.
- Before you merge a change that touches boards, run `bin/veins check <file.board.json>` on them.
- Do not add private boards, host names or user names to the repository.
- The process from issue to merge is in [docs/workflow.md](docs/workflow.md).
- New ideas, checks of ideas, proof with measurements and pictures, and the labels are in [docs/ideas.md](docs/ideas.md). Read it before you take an issue or write one.
