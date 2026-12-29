# Code signing policy

Zeph Companion is an independent project maintained by `@thepick`. It is not affiliated with Zeph, its website, or its team. Zeph Companion is preparing for a possible SignPath Foundation application. The project has no Foundation signing approval.

The public Windows installer is currently an unsigned `.exe`. The optional Windows 11 context-menu MSIX uses a test identity unless a developer builds it with a separately trusted certificate. Neither package currently has a trusted Windows publisher signature. The maintainer uses a local RSA-3072 key to sign the update manifest and the short summary shown in the app. The updater checks these signatures using the bundled public key. Those signatures authenticate update data and do not sign the installer or identify its publisher. The optional Firefox/Zen `.xpi` is signed by Mozilla and remains unchanged inside Windows-only releases.

If SignPath Foundation accepts the project and signing is configured, the intended scope is the Windows desktop release built from this repository. Every signed release would require manual approval. A SignPath signature would identify SignPath Foundation as publisher under its program. It would not imply endorsement by Zeph or its team. Until acceptance and a verified signed release, the installer remains unsigned.

## Team roles

- **Author and committer** — [@thepick](https://github.com/thepick) maintains the project, including the release scripts.
- **Reviewer** — `@thepick` reviews every change proposed by anyone outside the maintainer role before it is merged.
- **Approver** — `@thepick` manually approves each signing request and release.

The project currently has one maintainer, so review and approval are not independent of authorship. If the team grows, these roles and access controls will be updated before additional people receive signing responsibilities. Everyone with project access must use multi-factor authentication on GitHub and, once enrolled, on SignPath. Automation may submit a request but cannot approve it.

## Privacy and complaints

See [DESKTOP-PRIVACY.txt](DESKTOP-PRIVACY.txt) for desktop behavior and local data handling, and [PRIVACY.md](PRIVACY.md) for the browser extension. The desktop app connects to Zeph for account and transfer features and contacts GitHub for update checks. It has no built-in analytics or telemetry. Third-party components and their notices are listed in [COMPONENTS.md](COMPONENTS.md).

If SignPath Foundation receives a complaint about a possible policy violation, `@thepick` will cooperate with verification, investigation, and root-cause analysis, as required by the program terms.

Eligibility and program requirements are determined by [SignPath Foundation's current terms](https://signpath.org/terms). Applying would not guarantee acceptance.
