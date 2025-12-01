@echo off
REM CPU Scheduler Build Script for Windows
REM Automatically detects Visual Studio or MSYS2 and builds the project

echo ========================================
echo CPU Scheduler Build Script
echo ========================================
echo.

REM Check for Visual Studio 2022
set "VS_CMAKE=C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
set "VS_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"

REM Check for MSYS2 g++
set "MSYS2_GPP=C:\msys64\mingw64\bin\g++.exe"

REM Determine build method
if exist "%VS_CMAKE%" if exist "%VS_VCVARS%" (
    echo [1/3] Found Visual Studio 2022
    echo Using: CMake + MSVC
    echo.
    goto :build_vs
) else if exist "%MSYS2_GPP%" (
    echo [1/3] Found MSYS2 MinGW
    echo Using: g++ direct compilation
    echo.
    goto :build_msys2
) else (
    echo ERROR: No compatible compiler found!
    echo.
    echo Please install one of:
    echo   - Visual Studio 2022 with C++ workload
    echo   - MSYS2 MinGW64
    echo.
    pause
    exit /b 1
)

:build_vs
REM Build with Visual Studio
echo [2/3] Setting up Visual Studio environment...
call "%VS_VCVARS%" >nul 2>&1

echo [3/3] Building with CMake...
cd /d "%~dp0cpp"

if not exist "build" mkdir build
cd build

"%VS_CMAKE%" .. -G "Visual Studio 17 2022" -A x64
if errorlevel 1 (
    echo.
    echo ERROR: CMake configuration failed!
    pause
    exit /b 1
)

"%VS_CMAKE%" --build . --config Release
if errorlevel 1 (
    echo.
    echo ERROR: Build failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo Build Successful!
echo ========================================

REM Check for Release or Debug build
if exist "%~dp0cpp\bin\Release\scheduler.exe" (
    set "SCHEDULER_EXE=%~dp0cpp\bin\Release\scheduler.exe"
) else if exist "%~dp0cpp\bin\Debug\scheduler.exe" (
    set "SCHEDULER_EXE=%~dp0cpp\bin\Debug\scheduler.exe"
) else if exist "%~dp0cpp\bin\scheduler.exe" (
    set "SCHEDULER_EXE=%~dp0cpp\bin\scheduler.exe"
) else (
    echo ERROR: Could not find scheduler.exe
    pause
    exit /b 1
)

echo Executable: %SCHEDULER_EXE%
echo.
echo Testing executable...
"%SCHEDULER_EXE%" --help
echo.
pause
exit /b 0

:build_msys2
REM Build with MSYS2 g++
echo [2/3] Detected MSYS2 MinGW compiler
echo Compiler: %MSYS2_GPP%

set "PROJECT_ROOT=%~dp0"
set "CPP_DIR=%PROJECT_ROOT%cpp"
set "BIN_DIR=%CPP_DIR%\bin"

REM Create bin directory
if not exist "%BIN_DIR%" mkdir "%BIN_DIR%"

echo [3/3] Compiling source files...

REM Compile all sources
"%MSYS2_GPP%" -std=c++17 -O2 -I"%CPP_DIR%\include" ^
    "%CPP_DIR%\src\process.cpp" ^
    "%CPP_DIR%\src\scheduler.cpp" ^
    "%CPP_DIR%\src\logger.cpp" ^
    "%CPP_DIR%\src\fcfs.cpp" ^
    "%CPP_DIR%\src\sjf.cpp" ^
    "%CPP_DIR%\src\srtf.cpp" ^
    "%CPP_DIR%\src\rr.cpp" ^
    "%CPP_DIR%\src\priority.cpp" ^
    "%CPP_DIR%\src\main.cpp" ^
    -o "%BIN_DIR%\scheduler.exe" ^
    -lws2_32 -lpthread

if errorlevel 1 (
    echo.
    echo ERROR: Compilation failed!
    echo.
    echo This might be due to threading issues with MSYS2 in PowerShell.
    echo Try running from MSYS2 terminal instead:
    echo   C:\msys64\msys2_shell.cmd -mingw64
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo Build Successful!
echo ========================================
echo Executable: %BIN_DIR%\scheduler.exe
echo.
echo Testing executable...
"%BIN_DIR%\scheduler.exe" --help
echo.
pause
exit /b 0
