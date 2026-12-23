# Code signing policy

## Current status

SkillHub Replay 2.1.1 is unsigned. The project is seeking admission to the SignPath Foundation program. The following credit applies only to future releases signed under that program.

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## Responsibilities

[nihad-ibrahimov](https://github.com/nihad-ibrahimov) is the project author, committer, reviewer and signing approver. Contributions from other authors require maintainer review, including changes to build scripts, workflows and dependencies. All signing participants must use multi-factor authentication for GitHub and SignPath. The maintainer must approve every signing request manually.

## Build and verification

The [Windows build](https://github.com/nihad-ibrahimov/skillhub-replay/actions/workflows/windows.yml) checks out the source, runs tests, checks model and compiler hashes, builds the desktop program, runs its self-test and packages a Windows installer. It produces an unsigned candidate. A build alone cannot authorize a signature or publish a release.

Only project binaries from verified builds may be submitted for signing. Third-party components retain their own licenses and must not be individually signed as project binaries. The product name must be SkillHub Replay and product versions must match across the project binaries. A signed release will identify its signing status in its release notes.

The checksum on a release page lets users compare the downloaded bytes with the published digest. To inspect an Authenticode signature, run `Get-AuthenticodeSignature` on the downloaded installer in PowerShell.

## Privacy policy

SkillHub Replay processes skill files and task text locally. It includes no usage analytics or automatic upload of skills, prompts or reports. Local settings, history, backups and reports can contain sensitive paths or text. Review them before sharing. A folder you choose may be synchronized independently by your operating system or a third-party storage service.

An explicit model download contacts [Hugging Face](https://huggingface.co/privacy). A requested catalog download contacts [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). The source installation can download dependencies from [PyPI](https://policies.python.org/pypi.org/Privacy-Notice/). These services receive normal network request details, such as IP address and the requested resource. The Windows installer includes the models. The optional MCP interface returns results to the client you configure. That client's own privacy settings apply.
