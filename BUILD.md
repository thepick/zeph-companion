# Building Zeph Companion Desktop

Use the Microsoft x64 Rust target, Visual Studio 2022 or later Build Tools with Desktop Development with C++, and the Windows 10 or 11 SDK. Build in a dedicated folder on a development PC. Include the SDK tools with MakeAppx. The native build requires no third-party Rust crates. Windows may contact certificate services to validate the bundled loader.

Run `.\build.ps1` in PowerShell from the extracted directory. The result is **Zeph-Companion-Setup-YYYY-MM-DD_HH-MM.exe** (Bangkok time). The script generates version.h and writes the exact filename to release-name.txt. Only this release file is intended for end users. The public update verification key is included. The private signing key stays with the maintainer.

The Rust sources handle installation, settings, badge messaging, tray behavior, window lifecycle and error recovery. The native C++ files provide the Windows and WebView2 COM interfaces. The loader, notices and unchanged signed XPI are embedded in the release executable.

The local WebView2 settings page is embedded from settings.html. The C++ bridge includes prefs.inc, panel.inc and downloads.inc. The Windows popup code lives in notices.inc. The placement, overflow and timing logic lives in notice-stack.inc.

After **.\build.ps1 -QA**, run **python -X utf8 stack-test.py** with other QA sessions closed. It uses synthetic phone messages and a reduced work area inside the QA popup code. It checks corner placement, close and reflow, overflow navigation, independent timers, Android removals, simulated lock cycles and updater idle state. It leaves the Windows display settings unchanged.

## Automated Windows builds

[Windows build](https://github.com/thepick/zeph-companion/actions/workflows/windows.yml) runs on pushes to main or a manual run on main. The GitHub-hosted Windows job fetches the triggering public commit without credentials, checks the revision and runs **ci-build.ps1**. It has no repository write permissions, publishing step or signing keys. The pinned GitHub artifact action uses the job's temporary artifact service access.

For a local rehearsal, use a fresh Git clone and PowerShell 7.4 or later with a current Node.js LTS, Python 3.10 or later and the native tools listed above. Run **./ci-build.ps1**. It tests inbox and add-on behavior, exercises Explorer selection without live transfers, compiles the installer and checks the embedded menu, license, privacy text and dependencies. The output folder **package** must not already exist. Keep interactive tests in a separate QA checkout.

The workflow retains a short-lived artifact with the unsigned installer, **release-name.txt**, SHA-256 and a JSON record of the source revision, workflow run, toolchain and version. Repeated builds can have different timestamps and bytes. Never promote a local rebuild under another artifact's checksum. Inspect the workflow and build scripts on every change, including action revisions. Review the exact source and bundled runtime before changing a pinned action.

## Tests

After building QA.exe, run **python -X utf8 dismiss-strip-test.py** with the Trial folder free. It checks native hit targets, individual dismissal, the separate overflow control, phone and file behavior and UI Automation. The native button uses the body rectangle from **notice-dismiss.inc** on creation and when the stack is rearranged.

For notification timing, run **python -X utf8 ui-test.py** and **python -X utf8 layout-test.py**. With **.\build.ps1 -QA**, run **python -X utf8 duration-test.py**, **python -X utf8 phone-test.py** and **python -X utf8 notification-test.py** one at a time. The first checks migration, blocked writes, sample popups, restart and reset. The phone test times real Windows popups through the one-minute preset, closes a five-minute popup early and checks Android dismissal after the duplicate filter expires. Allow several minutes for these tests.

For the Android mirror trial, run **node --test watch.test.cjs** and **python -X utf8 mirror-test.py**. The latter uses Playwright and Edge with synthetic events, markup and React keys. Run **python -X utf8 phone-test.py** separately after **.\build.ps1 -QA**. This uses a temporary local fixture and a notification block in the isolated Trial WebView2 profile. Keep other QA sessions closed. Never put test files in the installed profile. A simulated pass cannot establish that a particular Android client and the current Zeph site deliver matching events.

For Companion’s local notification history, run **python -X utf8 history-panel-test.py** and **python -X utf8 ui-test.py** with Edge and Playwright. After building **QA.exe**, run **python -X utf8 notification-history-test.py**, **python -X utf8 history-privacy-test.py** and **python -X utf8 history-burst-test.py** one at a time on an unlocked desktop with popups allowed. They use a synthetic inbox, disposable QA settings and Windows user protection. The burst test generates a large popup queue. Keep the Trial directory exclusive. Never point these tests at an installed profile.

The native history code is split between settings defaults and validation (`history-settings.inc`), capture and retention (`notification-history.inc`), protected storage (`history-storage.inc`) and the local window (`history-panel.inc` and `notification-history.html`). The hosted Zeph page supplies identity hints and events. Only the local panel receives history data and can review or delete entries.

Run **python -X utf8 history-test.py** with Playwright and Edge to test post removal, confirmation, local persistence and partial failures against an offline fixture. Never test deletion on real inbox contents.

Run **python -X utf8 setup-addon-test.py** after a QA build. It checks first-run choices, cancellation, startup and repair. The QA app records the selected browser instead of launching it. Test browser approval separately on an installed desktop build.

Run **python -X utf8 feedback-test.py** after building QA.exe to check the install, update, reinstall, duplicate launch and failed repair notifications. It captures the panel in progress and after completion. Give each test exclusive use of the QA folder.

Run **node addon-test.cjs** to test the optional add-on with simulated browser APIs. Run **python -X utf8 addon-bridge-test.py** after a QA build to check native messaging, the tray count and a simulated desktop draft without signing in or sending anything. Check that opening the inbox preserves the count while signed out, clears it after foreground activation and leaves drafts intact. Run **python -X utf8 split-test.py** for the in-place bulk read checks, including delayed replies and account changes. The development source lives under **addon/**. The bundled XPI stays at its last signed version until the next Mozilla approval. The toolbar uses the 256-pixel PNG frame from **Zeph.ico**.

Run **python -X utf8 settings-test.py** for a blocked reset followed by restart, Windows sign-in modes, saved menu selections, automatic startup, manual launch, Explorer registration, local fixture downloads, duplicate handling, repair and removal. Run **python ui-test.py** with Playwright and Microsoft Edge installed for the settings layout and interaction tests. Neither tool is needed for the installer.

- Use Node.js and run **node --test watch.test.cjs** for alert counts, duplicate filtering and file drafts. Run **python -X utf8 uninstall-test.py** and **python -X utf8 failure-test.py** after the QA trial to check the actual uninstaller, cancellation, cleanup and failed repair recovery. These tests require an idle QA folder. Bring the QA inbox to the foreground if prompted.
- For development only, **.\build.ps1 -QA** builds QA.exe with test commands, a distinct window class, an isolated Trial subdirectory and HKCU\Software\ZephStandaloneQA settings. Run **python -X utf8 trial.py** with pywin32, Pillow and network access in a disposable working folder. This opens the real sign-in page without signing in. It creates and removes a simulated alert in the page, exercises the badge protocol and removes its test installation. Close any prior test installation before starting. Never distribute the QA build or its profile.
- The client relies on English labels in Zeph’s interface. Recheck detection, sign-in and a live incoming file with a consenting test account before broader rollout.

Run **python -X utf8 elevation-test.py** in a development session with a split administrator token and a normal File Explorer window open to check installer handoff and Explorer repairs. It uses the isolated QA build.

With the QA build, run `python -X utf8 settings-test.py` to check startup preferences and `python -X utf8 feedback-test.py` to exercise setup. After the feedback test, run `python positions.py repair tray install update` to check the captured logo and title for vertical movement.

## Windows 11 menu

Build with the x64 Windows SDK including MakeAppx and SignTool. The installer embeds a self-contained MSIX with an IExplorerCommand DLL hosted by the Windows COM surrogate. It passes a single selection to the desktop app’s existing IDropTarget. The desktop executable, menu host and menu DLL use the same product name and Bangkok version. MakeAppx receives its numeric equivalent from the build, overriding the template. The timestamp changes the menu payload. Automatic desktop updates leave existing menu registrations untouched.

The default identity uses Microsoft’s unsigned testing OID. Use that build only on a personal test PC. For distribution, run `.\build.ps1 -MenuSigner THUMBPRINT` with a trusted code signing certificate in CurrentUser\My. Setup embeds the verified signed package and skips the unsigned test flow. If using Windows publisher signing, sign the final EXE before creating the update manifest. Uninstall the unsigned test version before switching identities.

Run `.\menu-test.ps1` in Windows PowerShell. It uses the existing drop implementation in process with no live COM activation or transfer. Verify the normal and classic file menus each have one entry. Check that choosing No on a test installation preserves the classic route, reinstalling the same menu version skips elevation, and removing the desktop app removes that user’s matching package.

## Dependency provenance

Microsoft.Web.WebView2 **1.0.3485.44** from [NuGet](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3485.44), archive SHA-256 **BC09150B179246AC90189649B13BE8E6B11B3AC200E817E18DF106E1F3CF489E**. The x64 loader and Win32 header are from the build/native directory. The included Microsoft license and notices apply to those components. Build checks require the expected hashes for the header, loader and add-on, plus a valid Microsoft loader signature.

The optional browser add-on is Zeph Companion 2026.12.29.1401. Its source can be inspected as a ZIP archive inside the signed XPI. Changing that archive invalidates its signature.

## Versioning the optional Firefox / Zen add-on

For every new submission, run **python build-addon.py** once from this directory. The script stages only the three add-on sources in **Zeph-Companion-YYYY-MM-DD_HH-MM.zip**. It uses Bangkok time, the same clock as the Windows installer. Only an add-on release changes this version. The browser package stays signed across Windows-only updates.

The numeric version follows **YYYY.M.D.HHmm**, with any leading zeroes removed from each field as required by Mozilla. For January 5, 2027 at 09:05, the filename ends in **2027-01-05_09-05** and the browser version is **2027.1.5.905**. Never reuse a submitted build minute.

After unlisted signing, run **python build-addon.py --collect SUBMISSION_ZIP MOZILLA_XPI** with the two paths. It compares the payload and saves the original signed bytes with the submission timestamp and an **.xpi** extension. Firefox or Zen must still verify Mozilla’s signature. Before bundling a new release, keep the staged manifest in addon/manifest.json, replace Zeph-Companion.xpi with the signed file, update the pinned hash in build.ps1 and update the version references in the guides. Run the add-on and bridge tests. Never edit the signed archive.

### Publishing an add-on update

**Desktop compatibility.** Mozilla's validator also checks the Android 140 implementation of **data_collection_permissions**, which arrived on Android in 142. It warns even when only desktop Firefox is selected. This add-on requires the Windows native host. Keep the Android checkbox clear, retain the data disclosure and keep Firefox 140 ESR support. Recheck the warning on future submissions. See [Mozilla’s platform documentation](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/manifest.json/browser_specific_settings).

Keep the add-on ID and HTTPS update URL stable across releases. Submit the three packaged files to Mozilla as an unlisted desktop extension. Wait for approval and use the original signed download for every step. The package checks compare the archive contents. Firefox or Zen must also verify the signature.

1. After collecting the signed download as described above, update the bundled XPI, corresponding sources and pinned SHA-256. Run **node addon-test.cjs**. Commit these files locally.
2. Run **python build-addon.py --feed** with a full Git checkout. This generates **updates.json** from the signed XPI and pins its URL to the commit containing those exact bytes. The feed is independent of the latest Windows release. Run **node addon-test.cjs --release**, commit the feed and push both commits together to main.
3. Verify the public feed, linked XPI and SHA-256 without authentication. Allow for GitHub caching. In the browser's Add-ons Manager, check for updates and confirm the expected version. Keep older signed builds and their commits available.
4. For a standalone browser release, attach the dated XPI to its own add-on tag and publish with **--latest=false**. Confirm that **releases/latest** still points to the Windows installer. Include the same signed XPI in the next Windows build and attach its dated copy to that release. Use the desktop release procedure below. A Windows-only update leaves the browser feed unchanged.

For a fork, use a distinct add-on ID, native host registration and update channel. Update the matching tests and constants before publishing.

For interface regression checks, run **python -X utf8 layout-test.py**. With a QA build, run **python -X utf8 notification-test.py** and **python -X utf8 tray-menu-test.py** separately. Use a single trial at a time.

## Preparing for Foundation signing

Use the [code signing policy](CODE-SIGNING.md), [component inventory](COMPONENTS.md), [desktop privacy policy](DESKTOP-PRIVACY.txt) and a successful [hosted build](https://github.com/thepick/zeph-companion/actions/workflows/windows.yml) as evidence. Confirm the Foundation accepts the maintainer roles, reputation, linked runtimes, unmodified third-party payloads and embedded Explorer components. See the [current conditions](https://signpath.org/terms).

If approved, enable MFA for everyone and connect only this repository. Use [GitHub origin verification](https://docs.signpath.io/trusted-build-systems/github). Limit automation to submission from reviewed release commits. Keep approval manual for every signing request. Enforce the product name **Zeph Companion** and the same product version on all first-party binaries in the build. Exclude the loader and browser packages from signing.

The current workflow deliberately stops at an unsigned artifact. Before changing it, confirm the certificate subject and [MSIX requirements](https://docs.signpath.io/artifact-configuration/reference). Sign eligible inner files first, package with the assigned publisher, sign the MSIX, verify it and bind the final package bytes and hash into the desktop EXE. Sign and timestamp the EXE last. Verify all signatures and extracted payloads before generating update metadata. The local certificate-store option is separate from Foundation signing.

A different publisher creates a different Windows package family. Test a consented transition in disposable profiles before enabling it for anyone. Check the classic fallback, earlier opt-outs, failure recovery, single menu entry and complete uninstall of the intended identity. Do not silently replace a registered menu or remove another publisher's package. Link the required attribution on the homepage and release page only when it applies.

## Publishing a desktop update

A commit by itself never updates anyone's PC. Clients check the latest stable release of **thepick/zeph-companion**. They accept only a later Bangkok timestamp, a valid RSA-3072 / SHA-256 signature on the metadata, and an installer with the authenticated SHA-256. The maximum installer size is 32 MiB. Windows WinHTTP and CNG provide transport, hashing and verification.

1. Write one to three short, plain-text changes in **whats-new.txt**, one per line (up to 160 UTF-8 bytes each). Start with a clean reviewed commit on main. Run interactive QA and select a successful Windows build for that exact revision. Download its artifact into a clean release workspace. Confirm the workflow run, commit, filename, version and SHA-256 against the run log and build record. Keep the original EXE and release-name.txt together. Confirm that the timestamp is later than the previous release. Apply any Windows signing before the next step.
2. On the maintainer's signing PC, run **sign-update.ps1**, then **test-update.ps1**. The tests exercise the production verifier against the actual package, changed bytes, malformed dates, older versions, size limits and a network failure. The offline checks also exercise installer staging, retry, launch locking and schedule write failures in a scratch directory. They never run the staged files.
3. Tag that commit using a lowercase v followed by the exact file version, such as **v2026.12.27.2100**. Push the commit and tag. Create a draft GitHub release for the tag. Upload the exact dated installer, **zeph-update-v1.bin** and **zeph-notes-v1.bin** together. The optional summary is signed separately for this exact version and installer hash so older clients can keep using the original manifest. Include a product description, a **Code signing policy** link, desktop and extension privacy links, the originating Actions run, release notes and SHA-256 checksums. Verify every draft asset against the local release before publishing it as latest.
4. Run **test-update.ps1 -Live** after publication. It fetches the public signed metadata and installer through the actual updater, compares the bytes with the local build, and checks that a current client skips the installer. It never starts the downloaded program. Leave old versions intact. Publish fixes as newer releases.

The signing script uses a per-user, nonexportable Windows CNG key named **ZephCompanion.Release.v1**. This signs update metadata and the short release summary. The installer itself does not have a trusted publisher signature. Keep the signing account secure. Losing the key requires a manual upgrade to a build with a new verification key. Never publish private key material or an installed profile.

Forks must change the release path in updates.rs and choose their own signing identity before distribution. For an independent channel, choose a unique key name in sign-update.ps1, remove the upstream public blob in the fork and run **sign-update.ps1 -Initialize** once before building. A normal source build retains the upstream update channel. Disable automatic updates in Advanced if you plan to keep local modifications.
