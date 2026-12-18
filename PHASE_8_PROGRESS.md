# Phase 8 Progress — Quality Assurance & Deployment

## Completed

- Added a production smoke-check command for the Render FastAPI deployment.
- The smoke check verifies the public health endpoint and an authenticated
  cursor-based pull without printing the configured API key.
- HTTPS is required by the smoke check so an API key is not sent over plain HTTP.
- HTTP proxy environment variables are bypassed for the check, matching the
  desktop synchronization transport behavior.
- Added regression coverage for cursor persistence and duplicate prevention when
  remote events are pulled more than once.
- Added security regression coverage for bcrypt passcodes, invalid passcodes,
  expired JWT sessions, and role permission enforcement.
- Added a PyInstaller specification that bundles the application assets and
  invoice directory for a windowed Windows executable. Build it with:
  `pyinstaller --clean --noconfirm shakfaz_store.spec`.
- Added `tools/build_windows_release.ps1` to build and stage the executable,
  `.env.example`, and README together in a release directory.

## Run before a release

PowerShell:

```powershell
$env:CLOUD_API_KEY = "set-the-same-value-as-render-sync-api-key"
python tools/phase8_smoke_check.py https://fastapi-ytjg.onrender.com
```

Expected output:

```text
PASS: Render health endpoint is OK
PASS: authenticated cursor pull is available
```

## Next Phase 8 items

- Add end-to-end coverage for sale creation, outbox acknowledgement, and
  normalized cloud projections.
- Add an installer wrapper around the generated executable and perform a
  clean-machine upgrade test.
- Complete permission regression checks before release.
