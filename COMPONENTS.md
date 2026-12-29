# Components and licenses

This inventory describes the Windows desktop release and optional browser add-on built from this repository. Versions below are the versions recorded in the current source, build scripts, or bundled files. Review the component source and license again when changing a dependency or release payload.

| Component | Version or scope | Source and license |
| --- | --- | --- |
| Zeph Companion desktop app, installer, optional Windows 11 menu, and original browser add-on source | Project release version is generated at build time. The current bundled Firefox/Zen add-on is `2026.12.29.1401`. | Project source in this repository, under the [MIT License](LICENSE). |
| Microsoft WebView2 SDK header and loader | `Microsoft.Web.WebView2` NuGet package `1.0.3485.44`. The repository pins the header and loader hashes in `build.ps1`. | [NuGet package](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3485.44), with the included [license](WebView2-License.txt) and [notices](WebView2-Notice.txt). The included SDK license permits source and binary redistribution subject to its conditions and disclaimer, including a no-endorsement clause. |
| Microsoft Edge WebView2 Evergreen Runtime | Installed separately by Microsoft and used by the desktop app. It is not bundled in the installer. | Microsoft runtime, distributed under Microsoft's applicable terms. The app links to Microsoft's runtime download page when the runtime is unavailable. |
| Microsoft C/C++ runtime | The desktop and menu builds use `/MT`. Rust also uses `+crt-static`. | Microsoft runtime code supplied with the Visual Studio toolchain. This is part of the executable, not a separately installed runtime dependency. |
| Windows SDK and operating-system APIs | Build-time Windows 10/11 SDK headers and tools. The executable uses Windows APIs provided by the operating system. | Microsoft SDK and Windows components. The build uses SDK tools such as `rc.exe`, `MakeAppx`, and `SignTool` where applicable. Their licensing follows Microsoft's terms. |
| Firefox/Zen add-on package | Bundled `Zeph-Companion.xpi`, version `2026.12.29.1401`. | Built from the repository's add-on source and signed by Mozilla. Do not modify the signed archive. Its source is covered by the project's MIT license. |
| Application and notification icons | `Zeph.ico` and `Pending.ico`, included in the Windows application. The add-on uses its own `addon/icon.png`. | Only original project work is covered by the MIT license. Zeph's name and service branding remain owned by their respective owners, as described in [README.md](README.md). |

The included WebView2 notice also reproduces BSD 3-Clause notices for ANTLR 3 Runtime `3.5.2-rc1` and StringTemplate 4 `4.0.9-rc1`. The notice records these third-party attributions. It does not by itself show whether either component's code is present in the specific bundled WebView2 files or final executable.

The desktop app displays the Zeph website in WebView2 and relies on that service for account and transfer features. The website is an external service, not code bundled in this repository. See [DESKTOP-PRIVACY.txt](DESKTOP-PRIVACY.txt) and [PRIVACY.md](PRIVACY.md) for the data flows that affect users.

No third-party Rust crates or package scripts are required by the documented desktop build. The desktop installer includes the WebView2 loader, its license and notices, and the signed browser add-on. It does not include the Evergreen Runtime.

This inventory does not establish SignPath eligibility. [Its terms](https://signpath.org/terms) require an OSI-approved license for all components and prohibit proprietary non-open-source components, with an exception for system libraries. Because the desktop executable statically links Microsoft's runtime and embeds a Mozilla-signed add-on, confirm with SignPath how those items fit its current requirements before applying or configuring a certificate. The bundled notice's component list also warrants checking against the exact files included in a release.
