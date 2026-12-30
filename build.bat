@echo off
setlocal EnableExtensions

REM ============================================================
REM Builds the Windows release in the "dist" folder:
REM   - a folder with the program and the data that the user edits
REM   - the same folder as a .zip file, for the GitHub releases
REM ============================================================

REM ============================================================
REM CONFIGURATION
REM ============================================================

set "APP_NAME=renshuu-tango-bot"
set "ENTRY_POINT=run.py"
set "ICON=assets\icon.ico"
set "DATA_DIR=data"
set "VERSION_FILE=renshuu_tango_bot\__init__.py"

set "VENV=.venv"
set "MIN_PYTHON=3.10"

REM Directories
set "BUILD_DIR=build"
set "DIST_DIR=dist"

REM ============================================================
REM INITIALIZATION
REM ============================================================

cd /d "%~dp0"

set "PYTHON=%VENV%\Scripts\python.exe"
set "PACKAGE_DIR=%DIST_DIR%\%APP_NAME%"
set "EXE_PATH=%PACKAGE_DIR%\%APP_NAME%.exe"
set "ZIP_PATH=%DIST_DIR%\%APP_NAME%.zip"

REM The version is the one of the program: __version__ = "1.2.3"
set "APP_VERSION=unknown"
for /f "tokens=2 delims== " %%V in ('findstr /b "__version__" "%VERSION_FILE%"') do set "APP_VERSION=%%~V"

echo.
echo ============================================================
echo  BUILD: %APP_NAME% %APP_VERSION%
echo ============================================================

REM ============================================================
REM CHECKS
REM ============================================================

echo.
echo [1/5] Checking the environment...

if not exist "%PYTHON%" (
    echo ERROR: the virtual environment was not found.
    echo Expected: %PYTHON%
    echo To create it, run: python -m venv %VENV%
    goto :ERROR
)

"%PYTHON%" -c "import sys; sys.exit(sys.version_info < tuple(map(int, '%MIN_PYTHON%'.split('.'))))"
if errorlevel 1 (
    echo ERROR: Python %MIN_PYTHON% or later is required. The virtual environment uses:
    "%PYTHON%" --version
    goto :ERROR
)

REM Each "package==version" line of the requirements. Newer versions are fine.
set "PACKAGES_OK=1"
for /f "tokens=1,2 delims== " %%A in ('findstr "==" requirements.txt') do call :CHECK_PACKAGE "%%A" "%%B"
for /f "tokens=1,2 delims== " %%A in ('findstr "==" requirements-dev.txt') do call :CHECK_PACKAGE "%%A" "%%B"

if not defined PACKAGES_OK (
    echo To install the dependencies, run:
    echo "%PYTHON%" -m pip install -r requirements-dev.txt
    goto :ERROR
)

REM ============================================================
REM CLEANING
REM ============================================================

echo.
echo [2/5] Removing the previous build...

if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
if exist "%PACKAGE_DIR%" rmdir /s /q "%PACKAGE_DIR%"
if exist "%ZIP_PATH%" del /q "%ZIP_PATH%"

if exist "%PACKAGE_DIR%" (
    echo ERROR: %PACKAGE_DIR% could not be removed.
    echo Close the program and the files of this folder, then try again.
    goto :ERROR
)

REM ============================================================
REM COMPILATION
REM ============================================================

echo.
echo [3/5] Building the program with PyInstaller...

"%PYTHON%" -m PyInstaller ^
    --clean ^
    --noconfirm ^
    --onefile ^
    --console ^
    --name "%APP_NAME%" ^
    --icon "%CD%\%ICON%" ^
    --distpath "%PACKAGE_DIR%" ^
    --workpath "%BUILD_DIR%\work" ^
    --specpath "%BUILD_DIR%\spec" ^
    "%ENTRY_POINT%"

if errorlevel 1 (
    echo ERROR: PyInstaller failed.
    goto :ERROR
)

if not exist "%EXE_PATH%" (
    echo ERROR: the program was not created.
    goto :ERROR
)

REM ============================================================
REM USER DATA
REM ============================================================

echo.
echo [4/5] Copying the data folder...

xcopy "%DATA_DIR%" "%PACKAGE_DIR%\%DATA_DIR%" /E /I /Q /Y
if errorlevel 1 (
    echo ERROR: the data folder could not be copied.
    goto :ERROR
)

REM The files of remaining kanji are personal: they are left out.
del /s /q "%PACKAGE_DIR%\%DATA_DIR%\*_kanjis_left.txt" >nul 2>&1

REM ============================================================
REM ZIP FILE
REM ============================================================

echo.
echo [5/5] Creating the .zip file...

"%PYTHON%" -m zipfile -c "%ZIP_PATH%" "%PACKAGE_DIR%"

if errorlevel 1 (
    echo ERROR: the .zip file could not be created.
    goto :ERROR
)

REM ============================================================
REM SUMMARY
REM ============================================================

echo.
echo ============================================================
echo  BUILD SUCCESSFUL: %APP_NAME% %APP_VERSION%
echo ============================================================
echo.
echo Folder: %PACKAGE_DIR%
echo File for the GitHub release: %ZIP_PATH%
echo.

pause
exit /b 0

REM ============================================================
REM FUNCTIONS
REM ============================================================

:CHECK_PACKAGE
"%PYTHON%" -c "import re, sys; from importlib.metadata import version; numbers = lambda text: [int(n) for n in re.findall('[0-9]+', text)]; sys.exit(numbers(version('%~1')) < numbers('%~2'))" >nul 2>&1
if errorlevel 1 (
    echo ERROR: %~1 %~2 or later is required. It is missing or too old.
    set "PACKAGES_OK="
)
exit /b 0

:ERROR
echo.
echo ============================================================
echo  BUILD STOPPED: SOMETHING WENT WRONG
echo ============================================================
echo.

pause
exit /b 1
