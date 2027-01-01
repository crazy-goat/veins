# Release workflow

One milestone = one release. Versions follow
[Semantic Versioning](https://semver.org/) and the changelog follows
[Keep a Changelog](https://keepachangelog.com/). Tags are `vX.Y.Z`.

Everything is written in **English**, including release notes.

## 1. Release gate

A release is ready when the milestone has **no open issues**:

```bash
gh api repos/{owner}/{repo}/milestones --jq '.[] | select(.title=="vX.Y.Z") | {title, open_issues, closed_issues}'
```

- Open issues that will not make it: move them to the next milestone
  (`gh issue edit <N> --milestone vX.Y.(Z+1)`).
- The default branch must have a green `ci-ok`.

## 2. Choose the version

| Change | Bump |
|---|---|
| Bug fixes only | patch (`1.2.3` → `1.2.4`) |
| New, backward compatible features | minor (`1.2.3` → `1.3.0`) |
| Breaking changes | major (`1.2.3` → `2.0.0`) |

Before `1.0.0`, breaking changes bump the minor version. The milestone title
already holds the planned version. Change the milestone title if the plan changed.

## 3. Candidates

A version starts as a **release candidate**, a version to try before the real one:

```bash
git switch main && git pull --ff-only
git tag -a vX.Y.Z-rc.1 -m "Candidate vX.Y.Z-rc.1"
git push origin vX.Y.Z-rc.1
```

The release workflow builds the archive and runs the end to end tests on it
(`.github/workflows/e2e.yaml`, [tools/e2e](../tools/e2e/README.md)). They use no language model.
Only a candidate that passes gets a GitHub Release (a pre-release, with the `[Unreleased]` section as notes).

- **A test fails:** the candidate is not published. Download the artifact `e2e` of the run: it holds the board,
  the output and the pictures of each test. Write an issue for the fault.
- **From the first candidate until the version, only repairs of faults go into `main`.** No new functions.
- After the repairs, tag the next candidate (`rc.2`, `rc.3`). All tests run again. Do not move an old tag.
- The owner decides whether a fault that a person found may wait for a later version. A failed test may not wait.
- A person gets a candidate only when they install one. `veins update` then offers them the next candidate, or the version.

To try the tests without a candidate: start the workflow "End to end" by hand, or push to the branch `e2e`.

## 4. Prepare the CHANGELOG (pull request)

```bash
git switch -c chore/release-vX.Y.Z
```

In `CHANGELOG.md`:

- Rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD`.
- Add a fresh empty `## [Unreleased]` above it.
- Group entries under Added, Changed, Deprecated, Removed, Fixed, Security.
- Update the compare links at the bottom, if the file has them.
- The release workflow writes `X.Y.Z` into the programs. Set `NEXT_VERSION` in
  `pkg/mcp/version.blood` to the version after this one (the dev builds use it).

Open a PR titled `chore: release vX.Y.Z`, wait for `ci-ok`, squash merge
(`gh pr merge --squash --delete-branch`).

## 5. Tag

Tag the merge commit on the default branch with an **annotated** tag:

```bash
git switch main && git pull --ff-only
git tag -a vX.Y.Z -m "Release vX.Y.Z"
git push origin vX.Y.Z
```

## 6. GitHub Release

`bin/release-gate.sh` runs first. It stops a version when the last candidate has no GitHub Release, or when
anything but `CHANGELOG.md`, `README.md`, `docs/` and `pkg/mcp/version.blood` changed after that candidate.

Pushing the tag starts `.github/workflows/release.yaml`. It builds with `blood build --release`
two archives: `veins_macos_arm64.tar.gz` (`veins`, `veins-mcp`, `veins-desktop`) and
`veins_linux_amd64.tar.gz` (`veins`, `veins-mcp`, `veins-desktop` and `libwgpu_native.so` with its licence files). It creates
the GitHub Release with the notes from the matching `CHANGELOG.md` section and attaches the
archives and a `checksums.txt` file. It fails when the section is missing. The workflow reads
`CHANGELOG.md` from the tagged commit, so the release PR with the `## [X.Y.Z]` section must be
**merged before** you tag. Tags with a `-` (for example `v0.1.0-rc.1`) become pre-releases.
Long notes are cut at about 119000 characters.

```bash
gh run watch
gh release view vX.Y.Z
```

## 7. Close the milestone

```bash
gh api -X PATCH repos/{owner}/{repo}/milestones/<number> -f state=closed
```

Make sure the next milestone `vX.Y.(Z+1)` (or the next minor) exists.

## 8. After the release

- Check that install instructions work with the new version (release binaries, `checksums.txt`, README).
- If something is wrong, do not move the tag. Fix forward with a patch release.

## Checklist

- [ ] Milestone has no open issues, CI is green
- [ ] The last candidate `vX.Y.Z-rc.N` is published: its end to end tests passed
- [ ] CHANGELOG section `[X.Y.Z] - date` written, `[Unreleased]` is empty
- [ ] Release PR merged
- [ ] Annotated tag `vX.Y.Z` pushed
- [ ] GitHub Release exists with the CHANGELOG notes and the two archives and `checksums.txt`
- [ ] Milestone closed, next milestone exists
