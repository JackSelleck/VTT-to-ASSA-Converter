@echo off
setlocal enabledelayedexpansion

set "SE_PATH=C:\Program Files\Subtitle Edit\SubtitleEdit.exe"
set "VTT_FOLDER=vtt_originals"

set "WORK_DIR=%~dp0"
if "%WORK_DIR:~-1%"=="\" set "WORK_DIR=%WORK_DIR:~0,-1%"

set "PY_SCRIPT=%WORK_DIR%\fix_ass_overlaps.py"
set "PYTHON_OK="
set "processed=0"

:: Check Path
if not exist "%SE_PATH%" (
    echo [ERROR] Subtitle Edit not found at:
    echo         %SE_PATH%
    echo Please update SE_PATH in this script to point to SubtitleEdit.exe
    pause
    exit /b 1
)

:: Check Python
if not exist "%PY_SCRIPT%" (
    echo [WARNING] fix_ass_overlaps.py not found next to this script.
    echo           Overlap stacking will be skipped for all folders.
    echo.
) else (
    python --version >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] Python 3 not found on PATH. Overlap fix will be skipped, this will result in text overlapping.
        echo           Install Python from https://python.org and add it to your PATH.
        echo.
    ) else (
        set "PYTHON_OK=1"
    )
)

call :process_folder "%WORK_DIR%"

for /d %%D in ("%WORK_DIR%\*") do (
    if /i not "%%~nxD"=="%VTT_FOLDER%" (
        call :process_folder "%%~fD"
    )
)

:: ── Summary ───────────────────────────────────────────────────
echo.
if "!processed!"=="0" (
    echo [INFO] No .vtt files were found anywhere under:
    echo        %WORK_DIR%
) else (
    echo All done! Processed !processed! folder(s^).
    echo .ass files are in each source folder, originals are in their "%VTT_FOLDER%\" subfolders.
)
echo.
pause
exit /b 0


:process_folder
set "DIR=%~1"
set "has_vtt=0"
set "has_originals=0"

for %%F in ("%DIR%\*.vtt") do set "has_vtt=1"
if exist "%DIR%\%VTT_FOLDER%\" (
    for %%F in ("%DIR%\%VTT_FOLDER%\*.vtt") do set "has_originals=1"
)

:: Nothing to do here
if "!has_vtt!"=="0" if "!has_originals!"=="0" goto :eof

echo.
echo ============================================================
echo  Folder : %DIR%
echo ============================================================

if "!has_vtt!"=="0" (
    echo [INFO] No .vtt files here, but "%VTT_FOLDER%\" has some.
    echo.
    choice /c YN /m "Move them back and re-convert"
    if !errorlevel!==2 (
        echo Skipped.
        goto :eof
    )
    robocopy "%DIR%\%VTT_FOLDER%" "%DIR%" *.vtt /MOV /NJS /NJH
    echo.
)

REM 1 / 3: Convert
echo [1/3] Converting .vtt files to .ass ...
pushd "%DIR%"
"%SE_PATH%" 
popd

REM 2 / 3: Fix overlaps
echo.
echo [2/3] Fixing overlapping subtitle lines ...
if defined PYTHON_OK (
    pushd "%DIR%"
    python "%PY_SCRIPT%"
    popd
) else (
    echo        [SKIPPED] Python or fix_ass_overlaps.py not available.
)

REM 3 / 3 : Move originals
echo.
echo [3/3] Moving .vtt originals to "%VTT_FOLDER%\" ...
if not exist "%DIR%\%VTT_FOLDER%" mkdir "%DIR%\%VTT_FOLDER%"
robocopy "%DIR%" "%DIR%\%VTT_FOLDER%" *.vtt /MOV /NJS /NJH

:: Warn about any that couldn't be moved
for %%F in ("%DIR%\*.vtt") do (
    echo [WARNING] Could not move: %%~nxF
)

set /a processed+=1
goto :eof