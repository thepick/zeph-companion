# Zeph Companion Desktop (Unofficial)

> **This is an independent personal project.** I’m not affiliated with Zeph, its website, or the team behind it. The Zeph team doesn’t develop, sponsor, endorse, or support this Windows app or its optional Firefox and Zen add-on.

I built this for my own use because I wanted to send files straight from File Explorer and see when new files arrived without keeping a browser tab open.

## What it adds

- Right-click files in File Explorer to prepare a transfer. Check the destination before you press **Send**.
- See new file counts in the Windows tray and choose whether to download incoming files automatically.
- Open the desktop inbox from Firefox or Zen, even when there are no new files. The optional add-on also lets you share links, image addresses, and selected text.

## Get started

1. [Download the latest Companion installer](https://github.com/thepick/zeph-companion/releases/latest) for Windows 10 or 11 (x64). Under **Assets**, choose the dated `.exe`. The Windows installer is unsigned.
2. Run setup. **Desktop app only** is enough unless you want the browser add-on. On Windows 11, choose **No** for the optional experimental menu package to keep **Send to Zeph** under **Show more options**.
3. Sign in to the [official Zeph website](https://app.zeph.to/) inside the desktop window. The app uses Microsoft WebView2. The add-on requires no separate sign-in.

Desktop updates are automatic by default. See the [user guide](GUIDE.md) for settings, privacy, troubleshooting, and removal, or [build from source](BUILD.md).

## Questions or problems?

Please [open an issue in this repository](https://github.com/thepick/zeph-companion/issues) for help with Companion. Leave out private files, account details, and sign-in information.

## License

The [MIT license](LICENSE) covers my original Companion code. Zeph’s name, website, branding, and other assets belong to their respective owners. The WebView2 SDK has its own [license](WebView2-License.txt) and [notices](WebView2-Notice.txt).
