# Zeph Companion for Chrome and Brave

The optional extension opens the Windows inbox, shows a local unread file count and prepares drafts. This independent project is unaffiliated with Zeph.

## Enable the connection once per Windows account

1. Install or update [Zeph Companion Desktop](https://github.com/thepick/zeph-companion/releases/latest) for Windows x64. The local preview requires version **2026.12.29.1445** or later. On first installation, choose **Desktop app only** if you only want Chrome or Brave. The optional Explorer menu is unrelated to browser support. The Windows installer has no trusted publisher signature.
2. Close the setup window. Run the following in PowerShell to enable the Chrome connection for your Windows account.

```powershell
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\Zeph Companion Desktop\Zeph.exe" -ArgumentList '--enable-chrome' -Wait
```

## Install the Chrome Web Store version

Use Windows companion version **2026.12.29.1516** or later. If you already enabled the unpacked preview, the Windows update refreshes the connection for you. Otherwise, run the command above once per Windows account.

Once Google approves the unlisted extension, open the direct store link in each Chrome or Brave profile where you want to use it. Disable the unpacked preview first to avoid duplicate menus. Install **Zeph Companion (Unofficial)** from the store, pin it and click the icon to check that your inbox opens. The browser handles future updates to that copy. The unpacked preview cannot switch to the store version automatically.

## Load the development version instead

From the project folder, run `python build-chrome.py` to create **Chrome-unpacked**. Open `chrome://extensions` or `brave://extensions`, enable **Developer mode**, click **Load unpacked** and select that folder. Leave it in place. Pin Zeph Companion from the Extensions menu.

## Use either version

Click the icon to open the inbox, even with no unread files. Sign in through the desktop app. On a regular HTTP or HTTPS page, right-click a link, an image with a web address, or selected text. For images, only the address is shared. Check the desktop draft and destination before pressing **Send**. Clear the text before closing a draft you want to discard.

Chrome's right-click menu can replace line breaks in selected text with spaces. Review paragraph breaks before sending.

A × badge means the desktop connection is unavailable. Check that setup finished, run the enable command again and reload the extension. A ! badge indicates a failed action. Hover over the icon for details. The badge caps at 99+ and the tooltip gives the full count.

## Privacy and updates

The extension uses the browser's context menu, local native messaging and an alarm to retry a dropped connection. It has no website access permissions, injected scripts, incognito access, analytics or separate account. See the [privacy policy](PRIVACY.md).

Windows updates arrive through GitHub. The unpacked extension has no automatic store updates. Its local ID is `caanicidjjicigejjcomidplfmdgclmg`. Store builds require a separate installation and a matching desktop version.

## Remove the Chrome and Brave connection

Remove the extension from `chrome://extensions`, then run the command below. This leaves the Windows desktop app and any Zen or Firefox connection installed.

```powershell
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\Zeph Companion Desktop\Zeph.exe" -ArgumentList '--disable-chrome' -Wait
```

## Rebuild and test from source

Use the toolchain in [BUILD.md](BUILD.md). The signed Mozilla package is unchanged and predates this shared source change. A future Mozilla release needs fresh signing.

```powershell
python build-chrome.py
node chrome-unit.cjs
node addon-test.cjs --release
.\build.ps1 -QA
python addon-bridge-test.py
python chrome-test.py Chrome-unpacked "C:\path\to\Chrome for Testing\chrome.exe"
.\build.ps1
```

Use a dedicated test checkout with no existing QA session or Chrome host. The browser test requires Python Playwright, pywin32, Pillow and an interactive Windows desktop. It temporarily registers the isolated test host under the current user, opens a fresh profile and uses the mouse on the test window. Leave the mouse free during the test. Test data goes to a simulated inbox. No personal login is needed.
