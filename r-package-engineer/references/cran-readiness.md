# CRAN readiness checklist

Verify the live [CRAN policy](https://cran.r-project.org/web/packages/policies.html)
and [submission checklist](https://cran.r-project.org/web/packages/submission_checklist.html).
Consult [Writing R Extensions](https://cran.r-project.org/doc/manuals/r-release/R-exts.html#Checking-and-building-packages)
for build, checks, metadata, namespace, Rd, tests, vignettes and portability.
Record the review date and policy revision when available.
This checklist is an engineering gate, not a guarantee of acceptance or a frozen
copy of policy. Mark each item complete, pending, or not applicable with evidence
and rationale; do not mark unavailable platform checks complete.

## Product and metadata

- [ ] Explain the non-trivial contribution. Check new names case-insensitively
  against CRAN, its Archive and current Bioconductor. Failed lookups are unknown.
  Review the rendered Title (title case, no final period) and Description
  (complete sentences) by eye. Use single quotes for package/software names,
  foo() for functions, and relevant author-year citations with identifiers
  such as <doi:10.prefix/suffix> or <https://example.org/>. Verify any
  ORCID/ROR before adding it. Never fabricate citations or attribution.
- [ ] Version identifies this release; NEWS records changes. Maintainer identity
  and email are real and reachable; Authors@R roles and contributors are accurate.
- [ ] License choice is confirmed and compatible with all bundled code/data;
  perpetual CRAN distribution, sources and third-party attribution are covered.
  Verify a single human maintainer with an unfiltered mailbox in the built
  DESCRIPTION. Confirm all contributors' consent and rights with the maintainer.
- [ ] DESCRIPTION dependencies, minimum versions, encoding, URLs, BugReports,
  system requirements and vignette builder match actual use. No development-only
  Remotes dependency is required for CRAN installation.
- [ ] Public API is reviewed; exports are intentional; compatibility or migration
  is documented; internal helpers remain unexported.

## Artifact and technical evidence

Run in fresh output directories outside the source tree. Substitute actual
paths and filenames. Use trusted code only, as builds and checks execute it.

```sh
/path/R-release/bin/R CMD build /path/to/pkg
/path/R-release/bin/R CMD check pkg_1.0.tar.gz
/path/R-devel/bin/R CMD check --as-cran /path/to/pkg_1.0.tar.gz
```

The middle command is useful baseline feedback. Save its .Rcheck separately.
The last adds incoming and stricter checks. It is the release check, including
examples, tests, manuals and vignette rebuilds where applicable. Use the same
PACKAGE_VERSION.tar.gz from current release or patched R throughout. If current
R-devel is unavailable, check on current R-patched or release and explain the
reason in submission comments. Record actual version/date, not just a CI label.
The skill helper builds and runs the strict check using one R by default.
Use its --tarball, --sha256 and --r options to repeat on another runtime.
Check 00check.log, 00install.out and timings even on exit 0. Review inherited
_R_CHECK_* overrides, skipped steps and NOTE text. Never certify a partial run.

- [ ] Documentation regenerated where appropriate, versioned and aligned with code.
  Examples, tests and relevant vignettes run with public/local resources.
- [ ] Build contents exclude secrets, caches, credentials, machine paths and
  development artifacts; include all install-time assets and source required.
- [ ] Full `R CMD check --as-cran` was run on the release tarball, with 0 ERRORs,
  0 WARNINGs; all NOTEs investigated and recorded. Include SHA-256 and log paths.
- [ ] Test portability on major platforms (normally at least two must be supported).
  Check data and documentation sizes separately (generally <= 5 MB each),
  source archive preferably <= 10 MB. No executable binaries. Keep examples
  to seconds and concurrent threads/cores at most two during checks.
  Avoid workspace changes, user-file writes, starting viewers and unsolicited
  transmission. Use cleaned temporary output. Check network failure handling,
  TLS, public APIs and actual dependency availability, including Suggests.
- [ ] Address portability, non-ASCII handling, library restrictions, runtime/memory
  use, offline operation, optional dependencies and appropriate temporary-file cleanup.
- [ ] Native code has registration/portable build evidence and any applicable
  sanitizer/strict checks. Reverse-dependency impact evaluated for updates that
  change widely used behavior, interfaces or compiled code.

## Optional Windows service

[Win-builder](https://win-builder.r-project.org/) supplements local checks,
particularly without Windows. Verify the current queues and the built maintainer
email. Only after a local pass and explicit authorization for external testing,
send the checked source archive via its [upload page](https://win-builder.r-project.org/upload.aspx)
to the relevant queue (usually R-devel). The maintainer receives the results
link. Save logs promptly (normally removed after about 72 hours), record the
queue, real R version, upload hash and findings. Keep private result URLs out
of public repositories. No reply means pending. A Windows CI job is separate
evidence. This upload and a CRAN submission are distinct external actions.

## Submission package

- [ ] `cran-comments.md` concisely lists platforms/R versions, exact ERROR/WARNING/
  NOTE counts, explanations and reverse-dependency results where relevant. Missing
  checks are stated honestly. Exclude this development note from the tarball.
- [ ] New-submission or incoming-feasibility NOTEs are explained; network outages
  are documented and relevant checks retried when service is available. Do not
  suppress checks or classify missing dependencies as a harmless NOTE.
- [ ] Resubmission notes address each reviewer point; release tarball is unchanged
  since its final check; filenames/version/hash match the prepared submission.
- [ ] User has explicitly requested actual submission before uploading or sending
  email. Preparation and local checking are allowed without a separate upload flow.
- [ ] For an authorized submission use the [web form](https://cran.r-project.org/submit.html),
  confirm by email and retain the receipt. Do not email the archive or resubmit
  while pending. Explain reviewer responses in Optional comment. Increase the
  version for published updates (also preferred for retries). For updates inspect
  CRAN check results and reverse dependencies, announce breaking API changes to
  affected maintainers at least two weeks ahead and report impacts. Explain
  maintainer, email and licence changes. Track subsequent CRAN mail.

## Suggested evidence record

```text
Version / source revision:
Tarball / SHA-256:
Platform / R / toolchain:
Command / date / log path:
ERROR / WARNING / NOTE counts:
Each NOTE and disposition:
Cross-platform / R-devel / reverse-dependency evidence:
Pending readiness items:
```
