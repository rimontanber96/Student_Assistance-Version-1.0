# Build, install and update

**Before anything else:** change the TiDB password. Old ZIPs contain it.

## Build
- On Windows: install Python 3.12 and Inno Setup 6, then run `build_installer.bat`.
- Or push to GitHub, open **Actions**, and download the `StudentAssistance_Setup` artifact.

## Database (once, by the administrator)
1. Create the tables with `python tools/init_database.py` (existing databases need nothing new).
2. Create a limited user; never give out `root`. In TiDB's SQL editor (username needs your cluster prefix):
   `CREATE USER 'PREFIX.student_app'@'%' IDENTIFIED BY 'strong-password';`
   `GRANT SELECT, INSERT, UPDATE, DELETE ON test.* TO 'PREFIX.student_app'@'%';`
3. Fill in `.env.example` with that user and send it privately as `.env`.

## Install
Run the setup file, open the app, and select the `.env` file when asked. Then open the app again.
To change settings later, use Start Menu > Database Settings.

## Update
Raise `AppVersion` in `installer.iss`, build, and run the new setup over the old one. Keep `AppId` the same.

## Where data lives
Records are in the online database. Settings and `app.log` are in `%LOCALAPPDATA%\StudentAssistance`,
which uninstalling does not remove.

## Known limitations
- Anyone holding the settings file can read the password and edit the database directly, bypassing
  the app. A backend API is the real fix.
- The settings file is stored unencrypted. The server certificate is not verified unless `DB_SSL_CA` is set.
- The installer is unsigned, so Windows SmartScreen may warn users. There is no custom icon.

## Test checklist (NOT yet tested on Windows)
[ ] install [ ] Desktop shortcut [ ] Start Menu [ ] login and file upload/download
[ ] restart Windows [ ] upgrade [ ] uninstall keeps settings [ ] PC without Python
