# Zeph Companion Desktop user guide

[Back to the project overview](README.md)

This unofficial Windows app and its optional browser extensions are my personal project. I’m not affiliated with Zeph or its team. For help with Companion, [open a GitHub issue](https://github.com/thepick/zeph-companion/issues).

The desktop app opens the [official Zeph website](https://app.zeph.to/) in Microsoft WebView2. Sign in with your own Zeph account. In this guide, **Zeph** also appears in menu names and commands in the Companion app.

**First install or upgrade from an older local build?** Download just the dated **.exe** under **Assets** on the [Companion releases page](https://github.com/thepick/zeph-companion/releases/latest) and run it once on each PC. Future desktop releases install automatically by default. The Windows installer is unsigned. Follow your organization’s policy on unsigned software.

## Install

First-time setup displays the [desktop privacy policy](DESKTOP-PRIVACY.txt) from the installer itself. Use **Alt+P** to focus it, then scroll with the arrow keys or Page Down. Setup adds a Start menu shortcut, an Installed apps entry and an Explorer command for your Windows account. The optional add-on registers a local browser helper. Choose **Cancel** to leave setup without installing.

**Check GitHub and install updates automatically** starts checked. Clear it before **Install and open** to prevent scheduled desktop checks. Manual checks still work. To change this later, open **Settings > Advanced > Updates**. Updates and repairs keep your saved choice. Browser updates have their own controls.

Read the [Code signing policy](CODE-SIGNING.md) for the difference between a verified update and a Windows publisher signature.

1. Run **Zeph-Companion-Setup-YYYY-MM-DD_HH-MM.exe** on x64 Windows 10 or 11. Leave **Desktop app only** selected, or choose **Desktop app + Firefox / Zen add-on**. Keep **Start with Windows** checked to start in the tray at Windows sign-in. Select **Install and open**.
2. If you chose an add-on, approve it in the selected browser and pin the toolbar icon. Sign in to Zeph only in the desktop window. Keep the language set to English for incoming alerts. The title changes to **Inbox open** when the app recognizes the inbox.
3. Select **Zeph > Test notification**. Click anywhere on the shaded strip along the right edge of the sample to dismiss it. This test sends nothing and stays out of notification history. Close the window. Click the Zeph icon near the clock to bring it back. Look under the hidden-icons arrow if necessary.

The desktop app installs for your Windows account. It uses Microsoft’s [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/#download). If it’s missing, use the Microsoft Evergreen Runtime installer or contact IT.

**Windows 11 menu**. Choose **No** at the optional menu prompt to keep **Send to Zeph** under **Show more options**. The main-menu package is an unsigned test build. Use it only on your own test PC. It needs administrator approval with the same account and can affect other users. You can rerun setup later to change this choice.

## Send files from Windows

1. On the Desktop or in File Explorer, select **one to five files**. Right-click and choose **Send to Zeph**. If you skipped the Windows 11 package or Windows blocked it, choose **Show more options** first.
2. Zeph opens a draft with the selected files already attached. Look for the green **✓ Attached** rows above **Add more files**. The window title confirms when the selected files are present and **Send** is available. Check the destination, which may default to **All Devices**, then click **Send**. Press Escape to cancel.

Selecting the menu command makes the chosen files available to the Zeph web app, just like dragging them into the inbox. It leaves the originals in place. If you already have a draft open, finish or close it first. If Zeph has signed out, sign in and select the files again.

## Streams on Windows

Use **Mark all as read** beside the Streams heading to clear unread indicators across your Zeph account. In a narrow list, look for the double check mark. It works in place so you can keep your scroll position and selection. Zeph keeps your files and messages.

Use the **trash button** on any post in the left list without opening it. **Clear inbox** beside search works on your entire direct inbox, including older posts. Clear any search and select **All** first.

- **Hide on this PC** keeps the post in your account. Use **Undo** immediately or **Clear inbox → Restore hidden posts on this PC** later. Companion stores hidden post IDs in this PC’s Zeph profile. Hiding doesn’t change your account’s unread count.
- **Delete from Zeph** removes the whole post, including all its attachments, across your synced devices. Confirm the scope before proceeding. Clearing the account inbox includes hidden posts and excludes channels. It deletes posts individually. **Stop** prevents further requests, but can’t undo completed deletions.
- Neither option deletes files you already saved on disk. The existing detail-pane trash button still uses Zeph’s own account deletion.

When a file arrives in Streams, Companion selects it and shows its details without marking it read. In a single-pane window, it highlights the file in the list. Active searches, other views and open drafts stay in place.

## Update

The installer name shows the build date and 24-hour time in Bangkok. Windows Properties and Installed apps show the same stamp as **YYYY.MM.DD.HHmm**.

Open **Settings > Advanced > Updates** and select **Check for updates**. When an update is available, **What’s new** shows a short list of changes for that version. If the summary is missing or can’t be verified, you can still update. Select **Update and restart** when you’re ready. Zeph closes Settings and restarts itself. A visible inbox reopens, and a minimized app returns to the tray. You can do this even with automatic updates turned off. If Zeph is busy, finish transfers and close any draft or dialog before trying again.

With **Automatic updates** on, choose **Daily** (the default) or **Weekly** under **Check frequency**. Zeph checks GitHub every 24 hours or seven days from the last successful check, including a manual check. Restarting Zeph keeps that schedule unless Settings warns that the check time applies only to the current session. A first or overdue check runs about 45 seconds after launch. A failed check, including when offline, retries hourly while Zeph runs. You can also check manually when back online. An update waiting in memory is checked again after a restart. For a background update, minimize Companion to the tray and close Settings, notification history and any popups. Drafts, dialogs and active downloads delay installation. Paused and resumable downloads also delay both types of restart. Use **Zeph > Downloads** to resume or cancel them. Finish uploads before minimizing. Both update paths verify the signed release metadata and installer SHA-256 before starting the installer. A small panel shows progress and confirms the installed version. Zeph keeps your local profile and settings. Zeph controls session renewal.

Only published stable releases trigger desktop updates. Firefox and Zen check for add-on updates separately.

**Windows 11 menu icon.** Starting with menu package **1.0.3.0**, **Send to Zeph** uses the installed desktop app’s icon. An ordinary desktop update leaves your registered menu in place. To refresh an older icon or repair a broken menu, open **Settings → Advanced → Troubleshooting → Repair Send to Zeph**, select **Repair**, and approve the menu upgrade where permitted. Future icon changes come with desktop updates. Windows may cache the previous icon briefly. Upgrading the menu package itself still requires administrator approval.

Update checks use a separate HTTPS connection to GitHub. GitHub receives ordinary web request details including your IP address. Companion sends no Zeph cookies, account details, filenames or message contents with these requests. No GitHub account is needed. The signature on the update metadata is independent of Windows publisher signing.

## Uninstall

Use **Settings > Apps > Zeph Companion Desktop > Uninstall** or select the same entry in Revo. Confirm once. This erases the desktop sign-in, saved notification history, local keys, cache, startup command, app shortcut, Explorer integration, browser helper registration, matching tray setting and installed files. Keep another approved Zeph device available for future sign-in. The removal helper uses Windows PowerShell to delete its temporary copy.

The optional extension is a separate installation. Remove it from **Extensions** in Zen or Firefox if you no longer use it. The uninstaller leaves your online account, downloads, original installer, shared WebView2 runtime and unrelated files alone. Windows and browser history can remain.

## Devices

The **Devices** strip shows this PC first, followed by your other devices. A green dot means Zeph reports a live connection. A hollow circle means a desktop or browser is **Offline**. Android and iOS devices without a live connection show a yellow dot and **Unknown** because push delivery may still work. A question mark means the desktop’s status is unknown. Hover over a device to see its last known activity time when available. Select the strip for full device names, **Refresh** and **Manage devices**. Press Esc or click outside to close the list.

Drag the vertical divider between **Streams** and the preview to adjust their widths. The Devices dropdown follows the width of the search field and stream cards. The app remembers the split on this PC. You can also focus the divider with Tab and use the arrow keys. Double-click it or press Enter to restore the default. Narrow windows use Zeph’s single-pane layout.

The panel uses Zeph’s device list and connection updates. **Unknown** means live status is unavailable. A phone can still receive push notifications while the app is in the background. The panel uses your existing desktop session.

## Settings

Right-click the tray icon and choose **Settings**, or use **Settings** in the Zeph window. Changes save on this PC.

- **General** groups startup and tray behavior, sharing through Explorer, and appearance and device settings. **Manage in Zeph** opens Zeph’s own device settings.
- **Notifications** opens on **Alerts**. Choose sounds, full-screen behavior, phone and filename previews, transfer completion and disconnect warnings. You can show or clear the unread tray count even with popups off. Use **Timing & position** to place and test popups and **History** to choose what to save. Use the arrow keys to switch tabs.
- **File transfers** groups receiving and sending options. **Remember last destination** pauses your default destination until you turn it off. **Manage transfer completion alerts** opens the corresponding control in Notifications.
- **Advanced** groups updates, browser add-on setup, troubleshooting and reset. Clearing the disk cache keeps your sign-in. Resetting settings also clears notification history.

**Show test** previews a popup even when regular alerts are off. These popups are separate from Windows notification history. Turning off alerts or filename previews immediately closes any affected alert. To dismiss all popups with the keyboard, press **Windows+B**, select the Zeph tray icon, press **Shift+F10**, then choose **Dismiss all notifications**.

**Show images in the feed** is on by default under **Settings → File transfers → Receiving**. It shows the whole picture within the feed card when Zeph supplies a thumbnail. Zeph typically previews the first file and may skip large encrypted images. If Zeph has already displayed a matching image in the details pane, Companion can also show it in the feed. Otherwise, open the transfer to see what is available. Turning previews off hides the feed pictures. Zeph still manages its own loading and cache. This switch does not save files, change read status, or control the details pane.

Automatic downloads and filename previews start off. Automatic downloads work while the app is running and can match a new incoming event to a visible download action in the English inbox. With automatic downloads on, Companion lets app.zeph.to download multiple files without a separate permission prompt. The browser’s Downloads list stays hidden in this mode, including for individual downloads. Choose **Zeph → Downloads** to check progress or cancel a download. An existing block still applies. This does not change permissions in other browsers. With automatic downloads off, the small permission prompt lets you allow or block multiple downloads. Close it to decline once. Older items, filtered items and unrecognized transfers may need a manual download. Files never open automatically. **Open folder after download** selects the saved file in Explorer. Turn it off to download without opening a window. Existing names get a numbered copy by default. Turn off **Rename duplicates** to skip duplicates.

**Ask each time** adds a reminder to check the destination on Explorer drafts. Zeph may still have **All Devices** selected. A preferred device is selected only if its name matches exactly one available choice. **Remember last destination** uses your last manual device selection while enabled. Always check the destination and press **Send** yourself.

## Notification history

History is off by default. Open **Settings → Notifications → History** and turn on **Save notification history** to see storage limits, alert categories and private details. Turning history off deletes saved entries.

History starts empty and records new alerts while Companion is running, the inbox has identified the device and Windows is unlocked. It cannot retrieve older Android notifications. Phone alerts require [phone mirroring](#android-phone-notifications-experimental). Test popups are excluded.

Choose **Zeph → Notification history**, or right-click the tray icon and choose **Notification history**. You can also use **Open history** in notification settings. The newest alerts appear first, with local times. Combine search with **New only** and a category (**Phone**, **Files & transfers** or **System**). The footer shows how many alerts match. If none match, choose **Reset filters and search** to see the full list. Dismissing a popup or removing an alert on your phone leaves its history entry in place. Opening history leaves your inbox and file badge alone.

- **Mark reviewed** removes the New label from all current entries, including alerts hidden by filters. Newer arrivals keep their New label. Your file count stays the same.
- The trash button deletes one entry. **Clear all** asks for confirmation and covers all filters. Alerts received during confirmation stay in the list. These actions affect only Companion’s local history.
- The default limit is 200 entries or 24 hours, whichever comes first. Choose 1 hour, 6 hours, 24 hours, 3 days, 7 days or **Until cleared**. The entry limit still applies. You can choose 50, 100, 200 or 500 entries. Older entries expire while running or when history next opens for that account.

### Choose what to save

Phone history shows the app name by default. **Save message previews** keeps only Zeph’s original short line. That line may be a sender, a title or a short message. Extra text shown in the popup stays out of history. To save a preview or filename, enable both switches in its row under **Settings → Notifications**.

| Detail | Alerts tab | History tab |
| --- | --- | --- |
| Short phone message | Show message previews | Save message previews |
| Filename | Show filenames in notifications | Save filenames |

Keep the corresponding history category enabled. Messages can contain private information or sign-in codes. Turning off either switch removes the corresponding saved details. Turning off a category removes its entries. If Companion cannot safely edit a hidden account’s history when you restrict what is saved, it clears that history.

**Keep history between sessions** saves an encrypted file under your Windows account when Companion can identify the signed-in Zeph account and device. The file stays on this PC. Other programs running as your Windows user may be able to read it. Turning this option off deletes the file and keeps the current list in memory until exit. If Companion can identify the device alone, temporary entries are discarded when the account is confirmed. If the inbox has not identified a device, saved history stays hidden and capture waits.

Locking Windows closes history. Signing out, switching accounts, turning off history, resetting Companion settings or uninstalling removes saved history. If another program blocks deletion, close it so Companion can retry. History saves in short batches. An unexpected exit may lose the most recent alerts.

## How long notifications stay on screen

Open **Settings → Notifications → Timing & position**. Choose a screen for all popups. Phone alerts always stack at the bottom right. **Position** sets the corner for other alerts. Set **Phone notification duration** for Android popups and **Other notification duration** for inbox, transfer and connection alerts. Turn on phone notifications in **Alerts** to change their duration. **Show test** displays a sample with no personal content.

Choose **3, 5, 10, 15 or 30 seconds**, **1 minute**, **Custom…** or **Until dismissed**. For a custom time, enter a whole number from 1 to 300 seconds and select **Save**. **Cancel** or **Esc** discards the edit. Changes apply to the next popup. Both durations default to 5 seconds. On upgrade, other alerts keep their old duration. Phone alerts start with the time they previously used, including 10 seconds if the old setting was longer or indefinite.

### Dismiss one alert or clear the stack

New alerts stack at the selected corner. Phone alerts always use the bottom right.

- **Dismiss one alert** by clicking anywhere on the shaded strip along its right edge, even above or below the **×**. The remaining alerts close the gap. A saved [history entry](#notification-history) stays in the list.
- **Click the message** to open the inbox for a desktop alert. Clicking a phone message dismisses the popup on this PC.
- **Dismiss all notifications** in the tray menu clears visible and waiting popups. It leaves history intact.

When the screen fills up, click **+N more** to bring a waiting alert into view. You can also choose **Show waiting notification** from the tray menu. Each timer runs only while its alert is visible.

**Until dismissed** turns off the timer. Automatic updates wait for all popups to close. Message previews and filenames can remain visible, so turn off previews if you share your screen.

## Android phone notifications (experimental)

Starting with Windows version **2026.12.29.1947**, you can show notifications from your Android phone without installing a browser extension.

1. Sign in to the same Zeph account on both devices. In Zeph on Android, open **Settings → Notification Mirroring**. Review **App Filter** and exclude sensitive apps. Grant Android notification access if you want Zeph to forward notifications, then enable mirroring.
2. In the Companion window, choose **Block** if the Zeph website asks to show notifications. Companion only shows phone popups when the website’s notification permission is blocked in its desktop profile. It leaves that permission unchanged. If you allow the website to send notifications, its own alerts may include message text.
3. In Companion, open **Settings → Notifications → Alerts**. Enable **Show notifications** and **Phone notifications**. Leave the signed-in inbox running in the background or tray.
4. Trigger a harmless reminder from an app you allow. If nothing appears, check the phone filter, the website permission and whether Windows is suppressing alerts during a full-screen activity.

### Read a message preview

By default, a mirrored popup identifies the app. Turn on **Show message previews** in **Alerts** to see the sender or notification title and the full message that Zeph makes available. For example, a chat alert might show **Messages**, **Alex**, then **Meet me at the library after lunch.**

Windows version **2026.12.30.1812** keeps your existing preview setting. If it’s on, more private text, including sign-in codes, may now appear on screen. Both phone switches start off on a new installation. Filename previews and [saving previews in history](#choose-what-to-save) have separate controls.

For a long message, select **Next page**. The page counter shows how much remains. On the last page, select **First page** to start over. The usual timer still applies. For more reading time, open **Settings → Notifications → Timing & position** and increase **Phone notification duration** or choose **Until dismissed**. The preview limit is 65,536 UTF-16 code units, including the sender or title.

**If you see only a name or title**, Zeph may have supplied just that line, or Companion may have been unable to match the full text to the alert. Companion uses the short preview in that case. Android or the sending app may also hide sensitive text. If you see **Sensitive notification content hidden**, check the original message on your phone.

Click the popup to dismiss it on this PC. If Zeph reports that the notification was removed on your phone, the matching popup closes too. Locking Windows clears both visible and waiting phone alerts. Companion skips phone alerts it cannot match reliably. If Zeph is in front, use its in-app alerts.

Companion checks the live event against Zeph’s latest rendered banner and short alert. By default it handles the app name and optional preview in memory. It does not send them to browser extensions, add them to Windows notification history or change file counts. A change to Zeph’s website can interrupt detection. Turn off **Phone notifications** to stop the trial.

## Daily use

- Minimizing keeps Zeph in the tray. Closing does too unless you turn off **Close to system tray**. Choose **Exit Zeph** to stop it.
- **The tray number** counts new files detected while the app is running. Open the desktop inbox to clear the count. Above 99, hover over **99+** for the total. If Zeph reports a file transfer without the number of attachments, it counts as one. This count can differ from your account’s unread history.
- **Sign in to receive alerts** means Zeph is showing its login page. **Inbox open** means the inbox interface is present. It can’t guarantee that Zeph’s servers delivered a particular item.
- **Zeph > Reload Zeph** opens the inbox again. Save any drafts first.
- **Zeph > Open in browser** opens an independent browser session. Signing in there does not sign in the desktop app. If your sign-in provider rejects embedded windows, use Zeph in a supported browser. The standalone app needs its own successful sign-in for tray alerts.

## Optional extension for Chrome and Brave

Follow the [Chrome and Brave instructions](CHROME-LOCAL.md) on each PC. The Windows updater and browser updates work separately. The desktop app's **Browser add-on** installer handles Zen and Firefox. See the [extension privacy policy](PRIVACY.md) for what passes between the browser and your PC.

## Optional add-on for Zen and Firefox

Zeph Companion Desktop works on its own. Install the add-on only if you want right-click sharing and a toolbar file count. **Sign in to the Windows app only.** The add-on needs no browser login, open Zeph tab, pairing or extra Zeph device slot.

Firefox and Zen use the same signed add-on. Choose **Desktop app + Firefox / Zen add-on** during installation. Setup opens the detected browser for approval. If both are installed, it prefers your Windows default and falls back to Firefox. You can add it to another browser later in Settings. Updates and reinstalls leave browser choices alone.

1. To install it later, open **Settings > Advanced > Browser add-on > Set up** in the Windows app. Choose **Install in Zen** or **Install in Firefox**. This connects the local helper and opens the bundled, Mozilla-signed add-on.
2. Approve the add-on in the browser and pin it to see the file count. If the prompt does not appear, open **Zeph > Help** to find the installation folder. In Zen or Firefox, press **Ctrl+Shift+A**, select the gear, then **Install Add-on From File** and choose **Zeph-Companion.xpi**.
3. Right-click a link, an image with a web address, or selected text on a webpage. Choose the Zeph Desktop command. Review the draft and destination in the Windows app, then press **Send** yourself.

Image sharing uses the image address. For an actual image file, save it first and choose **Send to Zeph** in Explorer. Private windows are excluded. The add-on passes only what you choose to the local Windows app. It never submits a draft or signs in to the website. The toolbar and Windows tray share the same Zeph icon and red file count. Hover over **99+** for the full total. The toolbar shows **×** if the helper is unavailable or **!** after an error.

### Automatic browser updates

**Open the inbox from the toolbar.** With add-on **2026.12.29.1401** and the matching Windows app, click the toolbar icon to open or focus the desktop inbox. The local file count clears when the inbox is ready and in front. If a draft or sign-in screen is in the way, finish or dismiss it first. Hover over the icon for help if the number stays visible. Opening the inbox leaves account-wide **Mark all as read** up to you.

**Already using 0.3.1 or earlier?** Update the Windows app first. In each browser profile that uses the add-on, run **Settings > Advanced > Browser add-on > Set up** once and approve the newer version. Keep your existing add-on installed. For a manual upgrade, choose the dated **.xpi** from the [release](https://github.com/thepick/zeph-companion/releases) using **Install Add-on From File**. New installs already include the GitHub update address.

Starting with **2026.12.27.2149**, Firefox and Zen use the same [GitHub update file](https://raw.githubusercontent.com/thepick/zeph-companion/main/updates.json). Version **2026.12.28.825** enlarges the unread numbers on the toolbar to match the Windows tray. It keeps the startup reconnection fix from **2026.12.27.2215**. The browser checks for newer Mozilla-signed packages and verifies the published SHA-256. To control updates, press **Ctrl+Shift+A**, select **Zeph Companion** and check **Allow automatic updates**. Browser settings and workplace policy apply independently of the Windows app's switch. No extra Zeph device or GitHub login is needed. GitHub receives normal browser requests for the update file and package. The add-on gains no website permissions.

If you used the older tab-based add-on, install the new version from the updated desktop app. Your existing Zeph browser session and its device registration remain yours to manage. The update never signs you out or removes devices.

## Support and privacy

[Notification history](#notification-history) explains what Companion can save on this PC, when entries expire and how to remove them. The browser extensions never receive the history list.

- If an update reports a blocked installer, exit Zeph. Paste `%LOCALAPPDATA%\Programs\Zeph Companion Desktop` into File Explorer’s address bar. Move only **ZephUpdate.exe** to a separate backup folder without opening it. Leave **Zeph.exe** and **Profile** in place. Reopen Zeph and check for updates again.
- If Explorer cannot pass files to Zeph, check whether you started Zeph as administrator. Choose **Exit Zeph** from the tray and reopen it normally from Start.
- If alerts are missing, check **Settings > Notifications**, full-screen apps and the inbox title. The app recognizes English Zeph alert labels. Changes to Zeph’s site can affect detection.
- The standalone app uses its own WebView2 profile. It does not import your browser logins. For incoming alerts, the desktop app checks Zeph’s existing real-time events and visible notifications. The desktop app uses event types and counts, and can include a filename if previews are on. It reads device names already loaded by Zeph to populate the destination list. The optional browser badge receives the file count. No filenames or message contents go to the badge.
- If you already run the earlier Edge helper, exit it before testing the standalone app to avoid duplicate alerts. The new installer leaves the older helper and its browser registration alone. If that older helper owns the browser connection, remove it before enabling the new add-on.
- To repair the app, run the installer again.
- Only the setup EXE is needed on another PC. Never share the installed folder. It contains your private profile. Microsoft’s WebView2 license and notices are installed alongside the app. Microsoft reserves the [unsigned package option](https://learn.microsoft.com/windows/msix/package/unsigned-package) for testing. Use a trusted signed menu build for wider distribution.

## License

The [MIT license](LICENSE) covers the original Zeph Companion code. The Microsoft WebView2 SDK files have their own [license](WebView2-License.txt) and [notices](WebView2-Notice.txt). Zeph's website, branding and third-party assets belong to their respective owners.
