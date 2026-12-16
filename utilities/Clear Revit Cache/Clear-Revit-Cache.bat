@echo off
setlocal EnableExtensions
title Clear Revit Cache (Revit 2022-2026)

rem ---------------------------------------------------------------------------
rem  Clears Revit's local caches for Revit 2022-2026. Run with Revit closed.
rem  CollaborationCache is RENAMED, not deleted, so a bad run can be undone.
rem  Only touches folders under %LOCALAPPDATA%\Autodesk\Revit and %TEMP%.
rem ---------------------------------------------------------------------------

set "RVT=%LOCALAPPDATA%\Autodesk\Revit"
set "VERSIONS=2022 2023 2024 2025 2026"
set "JOURNAL_DAYS=7"

rem Stamp to the second, so two runs in the same minute don't collide.
set "STAMP="
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss" 2^>nul') do set "STAMP=%%t"
if not defined STAMP set "STAMP=%RANDOM%%RANDOM%"

echo ============================================================
echo   Clear Revit Cache - Revit 2022 to 2026
echo ============================================================
echo.
echo   BEFORE YOU RUN THIS:
echo    - Sync and relinquish every workshared or cloud model you have
echo      edited. Unsynced changes exist only in the cache.
echo    - Close Revit and Autodesk Desktop Connector.
echo.

if not defined LOCALAPPDATA (
    echo   Can't find your AppData folder. Nothing was changed.
    goto :end
)
if not exist "%RVT%\" (
    echo   No Revit folders found for this Windows account. Nothing to clear.
    goto :end
)

rem Elevated with a separate admin account means %LOCALAPPDATA% is that account's.
rem (Kept out of a ( ) block: a profile path like "Smith (Contractor)" would break it.)
net session >nul 2>&1
if errorlevel 1 goto :notadmin
echo   NOTE: running as administrator. It will clear the folders of the
echo   account shown here, not necessarily yours:
echo     "%USERPROFILE%"
echo   If that isn't you, close this window and double-click the file instead.
echo.
:notadmin

tasklist /fi "imagename eq Revit.exe" 2>nul | find /i "Revit.exe" >nul
if not errorlevel 1 (
    echo   Revit is still running. Close every Revit window and run this again.
    echo   Nothing was changed.
    goto :end
)

echo   Which version?
echo     A = all     2 = 2022   3 = 2023   4 = 2024   5 = 2025   6 = 2026
choice /c A23456 /n /m "  Press A or 2-6: "
set "K=%errorlevel%"
set "TARGETS="
if "%K%"=="1" set "TARGETS=%VERSIONS%"
if "%K%"=="2" set "TARGETS=2022"
if "%K%"=="3" set "TARGETS=2023"
if "%K%"=="4" set "TARGETS=2024"
if "%K%"=="5" set "TARGETS=2025"
if "%K%"=="6" set "TARGETS=2026"
if not defined TARGETS goto :end

echo.
echo   For Revit %TARGETS% this will:
echo    1. Rename CollaborationCache to CollaborationCache_old_%STAMP%
echo       Revit builds a fresh one the next time you open a model.
echo    2. Delete CefCache and WebBrowserControl - Home screen browser cache.
echo    3. Delete family copies (.rfa) in Journals, and journals older
echo       than %JOURNAL_DAYS% days.
echo   Once, for every version:
echo    4. Empty PacCache - downloaded copies of cloud links, re-downloaded on open.
echo    5. Delete translation_copy_* folders left in %%TEMP%% by crashed runs.
echo.
choice /c YN /m "  Go ahead"
if errorlevel 2 (
    echo   Nothing was changed.
    goto :end
)

for %%v in (%TARGETS%) do call :clean %%v
call :shared
call :oldbackups

echo.
echo   Done. Open Revit and work normally for a day or two. If nothing is
echo   missing, run this again and say Y to delete the old backups.
goto :end


rem ---------------------------------------------------------------------------
:clean
set "V=%RVT%\Autodesk Revit %~1"
echo.
echo   --- Revit %~1 ---
if not exist "%V%\" (
    echo   Not on this computer.
    goto :eof
)
rem An old firm script moved CollaborationCache to D: and left a link here.
rem Renaming the link would undo that move, so leave linked caches alone.
dir /al /b "%V%" 2>nul | findstr /x /i "CollaborationCache" >nul
if not errorlevel 1 (
    echo   CollaborationCache: SKIPPED - it was moved to another drive by an older script.
    echo   Ask Digital Delivery to undo that move, then run this again.
    goto :cefcache
)
if exist "%V%\CollaborationCache\" (
    ren "%V%\CollaborationCache" "CollaborationCache_old_%STAMP%" 2>nul
    if errorlevel 1 (
        echo   CollaborationCache: NOT renamed - a file is in use. Close Desktop Connector and run again.
    ) else (
        echo   CollaborationCache: renamed to CollaborationCache_old_%STAMP%
    )
) else (
    echo   CollaborationCache: none
)
:cefcache
for %%d in (CefCache WebBrowserControl) do (
    if exist "%V%\%%d\" (
        rd /s /q "%V%\%%d" 2>nul
        if exist "%V%\%%d\" (echo   %%d: some files in use, partly cleared) else (echo   %%d: deleted)
    )
)
if exist "%V%\Journals\" (
    del /q /s "%V%\Journals\*.rfa" >nul 2>&1
    forfiles /p "%V%\Journals" /s /d -%JOURNAL_DAYS% /c "cmd /c if @isdir==FALSE del /q @path" >nul 2>&1
    echo   Journals: family copies and files older than %JOURNAL_DAYS% days deleted
)
goto :eof


rem ---------------------------------------------------------------------------
:shared
echo.
echo   --- All versions ---
if exist "%RVT%\PacCache\" (
    for /d %%d in ("%RVT%\PacCache\*") do rd /s /q "%%d" 2>nul
    del /q "%RVT%\PacCache\*" >nul 2>&1
    echo   PacCache: emptied
)
set "TC=0"
if defined TEMP (
    for /d %%d in ("%TEMP%\translation_copy_*") do (
        rd /s /q "%%d" 2>nul
        set "TC=1"
    )
)
if "%TC%"=="1" (echo   Temp translation_copy_ folders: deleted) else (echo   Temp translation_copy_ folders: none)
goto :eof


rem ---------------------------------------------------------------------------
:oldbackups
set "FOUND="
for %%v in (%VERSIONS%) do (
    for /d %%d in ("%RVT%\Autodesk Revit %%v\CollaborationCache_old_*") do (
        if /i not "%%~nxd"=="CollaborationCache_old_%STAMP%" (
            if not defined FOUND (echo. & echo   Backups from earlier runs:)
            echo    %%d
            set "FOUND=1"
        )
    )
)
if not defined FOUND goto :eof
echo.
echo   Only delete these if Revit has worked normally since they were made.
choice /c YN /m "  Delete these older backups now"
if errorlevel 2 goto :eof
for %%v in (%VERSIONS%) do (
    for /d %%d in ("%RVT%\Autodesk Revit %%v\CollaborationCache_old_*") do (
        if /i not "%%~nxd"=="CollaborationCache_old_%STAMP%" rd /s /q "%%d" 2>nul
    )
)
echo   Older backups deleted.
goto :eof


:end
echo.
pause
endlocal
exit /b
