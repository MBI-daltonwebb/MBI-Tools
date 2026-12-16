# Clear Revit Cache

Standalone batch script (not a pyRevit button: Revit must be closed for it to work).
Double-click `Clear-Revit-Cache.bat`. Covers Revit 2022-2026.

## What it does
Under `%LOCALAPPDATA%\Autodesk\Revit\`:

| Item | Action | Why |
|---|---|---|
| `Autodesk Revit 20XX\CollaborationCache` | Renamed to `CollaborationCache_old_<stamp>` | Local copies of workshared/cloud models. Damaged entries cause "Some data in file needs to be recovered" and open crashes. Renamed, not deleted, so it can be put back. |
| `Autodesk Revit 20XX\CefCache`, `WebBrowserControl` | Deleted | Home screen browser cache; rebuilt on start. |
| `Autodesk Revit 20XX\Journals` | Every `.rfa` deleted; other files older than 7 days deleted | Revit saves a timestamped copy of each family it opens here for journal replay; batch family work leaves thousands (1.5 GB in two weeks during the library upgrade). Last week of journals kept for crash reports. |
| `PacCache` | Emptied | Shared by all versions: downloaded copies of cloud links. Re-downloads on open. |
| `%TEMP%\translation_copy_*` | Deleted | Full local model copies left by crashed Translation Copy runs. |

On a later run it lists `CollaborationCache_old_*` folders from earlier runs and offers to delete them.

## Before running
1. Sync and relinquish every model you've edited. Unsynced work lives only in CollaborationCache.
2. Close Revit (the script refuses to run if Revit.exe is open) and Desktop Connector.
3. Double-click it. Don't use Run as administrator: if IT gave you a separate admin account,
   it would clear that account's folders instead of yours (the script warns when elevated).

## Undo
Delete the new `CollaborationCache` folder and rename `CollaborationCache_old_<stamp>` back to `CollaborationCache`.

## Caches moved to D: by the old script
An older firm script (retired) moved CollaborationCache and PacCache to
`D:\Users\<name>\Autodesk\Revit\Cloud\` and left links in their place. It had bugs (only 2021
fully moved; deleted the C: copy without checking the copy worked). This script skips a
CollaborationCache that is a link and says so; PacCache is emptied through the link as normal.
To undo the move on a PC (Revit closed, everything synced): delete the `CollaborationCache` and
`PacCache` links in `%LOCALAPPDATA%\Autodesk\Revit\...` (deleting a link leaves D: alone), then
delete `D:\Users\<name>\Autodesk\Revit\Cloud`. Revit builds fresh caches on C:.

## Not touched
`DDGraph*`, `Product Feedback`, `Revit Personal Accelerator`, `interprocess`, Revit 2021 and older.

## Status
2026-12-15, Dalton's machine, all versions: every step worked. CollaborationCache renamed in
2022-2026 (21 GB on 2025), CefCache/WebBrowserControl deleted, PacCache emptied, journals pruned.
2026-12-15 08:49, second run after changes (all .rfa in Journals, 7-day journals, one-key version
pick, stamp to the second, admin warning), run as administrator on his own account: all worked.
Journals .rfa all gone (2023 Journals 1.9 GB to 175 MB), files older than 7 days gone, earlier
CollaborationCache_old_* backups deleted on Y.
Not yet tested: the rename failing on a locked file (e.g. Desktop Connector open); the skip for
a CollaborationCache moved to D: (added after the 08:49 run, no PC with a link to test on).

## Sharing
Outlook and Teams chat block `.bat` attachments. Share a link to it in the shared beta folder
or on SharePoint instead of attaching it. A copy downloaded from SharePoint may show a Windows
security prompt the first time it runs; that's expected for downloaded scripts.
Run straight from a network share, Windows first prints "CMD does not support UNC paths as current
directories... Defaulting to Windows directory." That's harmless: the script uses no relative paths.
Copy it to the desktop first if the message is confusing.
