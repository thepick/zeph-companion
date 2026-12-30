# Zeph Companion Desktop (Unofficial)

> **This is an independent personal project.** I’m not affiliated with Zeph, its website, or the team behind it. The Zeph team doesn’t develop, sponsor, endorse, or support this Windows app or its optional browser extensions.

I built this for my own use because I wanted to send files straight from File Explorer and see when new files arrived without keeping a browser tab open.

## What it adds

- Right-click files in File Explorer to prepare a transfer. Check the destination before you press **Send**.
- See new file counts in the Windows tray and choose whether to download incoming files automatically.
- [Mirror Android notifications](GUIDE.md#android-phone-notifications-experimental) at the bottom right of your screen. Choose whether to see just the app name or also the sender and message.
- [Review missed notifications](GUIDE.md#notification-history) in an optional, searchable history on this PC. History is off by default. You choose whether to save message previews or filenames.
- [Choose how long alerts stay on screen](GUIDE.md#how-long-notifications-stay-on-screen). Click anywhere on the shaded **×** strip to dismiss one alert. Choose **+N more** to see waiting alerts. Each timer runs only while its alert is visible.
- Open the desktop inbox from Firefox, Zen, Chrome or Brave, even when there are no new files. The optional extension can prepare drafts from links, image addresses and selected text.

## Read phone messages on Windows

After [setting up Android mirroring](GUIDE.md#android-phone-notifications-experimental), open **Settings → Notifications → Alerts** and turn on **Show message previews**. Starting with Windows version **2026.12.30.1812**, the popup shows the app name, sender or title, and full message when available. Choose **Next page** to read longer messages.

Mirroring and previews are off by default. If you already have previews on, the next alert may show more private text than before. Companion can’t reveal text that Android or the sending app withholds. [Choose what gets saved](GUIDE.md#choose-what-to-save).

## Catch up on missed alerts

Turn on **Settings → Notifications → History → Save notification history**. Right-click the tray icon and choose **Notification history** to find a phone alert, file transfer or connection warning. Reviewing alerts leaves the file badge unchanged.

Companion keeps up to 200 entries for 24 hours by default. You can change both limits or keep the list only until you exit. [How storage and privacy work](GUIDE.md#notification-history)

## Get started

1. [Download the latest Companion installer](https://github.com/thepick/zeph-companion/releases/latest) for Windows 10 or 11 (x64). Under **Assets**, choose the dated `.exe`. The installer has no Windows publisher signature. [See how Companion verifies desktop updates.](GUIDE.md#update)
2. Run setup. **Desktop app only** is enough unless you want the browser add-on. On Windows 11, choose **No** for the optional experimental menu package to keep **Send to Zeph** under **Show more options**.
3. Sign in to the [official Zeph website](https://app.zeph.to/) inside the desktop window. The app uses Microsoft WebView2. The add-on requires no separate sign-in.

Setup displays the [desktop privacy policy](DESKTOP-PRIVACY.txt) offline. Clear **Check GitHub and install updates automatically** to use manual updates only. Existing installations keep their update preference. For Chrome and Brave, see [one-time browser setup](CHROME-LOCAL.md) and [extension privacy](PRIVACY.md). The Windows installer leaves your browser extensions alone. See the [user guide](GUIDE.md) or [build from source](BUILD.md).

## Why Windows 11 asks for administrator approval

Only the optional **Send to Zeph** command on the main right-click menu needs administrator approval. Windows treats this [unsigned package containing executable code](https://learn.microsoft.com/en-us/windows/msix/package/unsigned-package#install-an-unsigned-package) as a system-wide installation that can affect other users. Choose **No** to use **Show more options → Send to Zeph** without installing the package. The desktop app runs under your Windows account.

Existing menus keep working after a desktop update. If your menu predates version 1.0.3.0 and needs the updated icon, go to **Settings → Advanced → Troubleshooting → Repair Send to Zeph** and select **Repair** once per PC. Approve the upgrade only where permitted. From menu version **1.0.3.0** onward, the icon comes from the desktop app. Future icon changes arrive with normal desktop updates.

## Connections and privacy

The Explorer command makes no network connections of its own, collects no telemetry or personal information, and keeps no file history. When you choose **Send to Zeph**, it passes the selected files to the local desktop app to prepare a draft.

Companion and the optional browser add-on have no built-in analytics or telemetry. They send no usage reports or personal information to me. The desktop app connects to [Zeph](https://app.zeph.to/) for sign-in, notifications, and transfers. Update checks contact GitHub. The [user guide](GUIDE.md#support-and-privacy) explains what the app stores locally and how the browser add-on works.

## Code signing policy

[How Windows builds and updates are verified](CODE-SIGNING.md) · [Build history](https://github.com/thepick/zeph-companion/actions/workflows/windows.yml) · [Components and licenses](COMPONENTS.md)

The Windows installer is unsigned. The project is preparing for a possible SignPath Foundation application. Download stable versions from [Releases](https://github.com/thepick/zeph-companion/releases/latest). Workflow artifacts are development builds.

## Questions or problems?

Please [open an issue in this repository](https://github.com/thepick/zeph-companion/issues) for help with Companion. Leave out private files, account details, and sign-in information.

## License

The [MIT license](LICENSE) covers my original Companion code. Zeph’s name, website, branding, and other assets belong to their respective owners. The WebView2 SDK has its own [license](WebView2-License.txt) and [notices](WebView2-Notice.txt).
