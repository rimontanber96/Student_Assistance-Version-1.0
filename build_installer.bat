@echo off
cd /d "%~dp0"
call build_exe.bat || exit /b 1
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo ERROR: Install Inno Setup 6 from jrsoftware.org & exit /b 1)
"%ISCC%" installer.iss || (echo ERROR: installer compile failed. & exit /b 1)
if not exist installer_output\StudentAssistance_Setup.exe (echo ERROR: Setup missing. & exit /b 1)
echo DONE: installer_output\StudentAssistance_Setup.exe
