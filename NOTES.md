# Work notes

## Phase 1: Backend works end to end

Done:
- Created `backend/.venv` and installed `requirements.txt` (Python 3.13.2). No new dependencies.
- Server starts with `uvicorn app.main:app --host 0.0.0.0 --port 8000` (no `--reload`).
  The MCP stdio subprocess starts fine on Windows; no code change was needed.
- Groq model: `.env` uses `openai/gpt-oss-120b`. It supports tool calling (the agent calls
  `search_documents`, `get_current_datetime` and `create_task` in the smoke test).
  `.env.example` and the default in `app/config.py` were changed from `llama-3.3-70b-versatile`
  to `openai/gpt-oss-120b`, so the defaults match the tested model.
- Added `backend/tests/smoke_test.py` (standard library only, calls the running API) and
  `backend/tests/mcp_test.py` (connects to the MCP server over stdio, lists and calls both tools).

Test results:
- `mcp_test.py`: tools listed `['create_task', 'get_current_datetime']`, both calls succeed. PASSED.
- `smoke_test.py`: all 9 checks PASSED (health, upload, RAG answer "18 days" with source
  `hr_policy.txt`, create_task with due date = tomorrow, get_current_datetime, .docx rejected with 400).

Decisions:
- "Tomorrow" is computed in Asia/Kolkata in the smoke test, because the MCP server uses that timezone.

Known issues:
- The first `/chat` call is slower: it starts the MCP subprocess and builds the graph.
  The first upload is also slower, because ChromaDB downloads the embedding model once (~80 MB).

## Phase 2: Mobile app builds

Done:
- `npm install`, then `npx expo install expo-document-picker expo-build-properties` (Expo SDK 58).
- New dependency `expo-build-properties`: needed to set `android.usesCleartextTraffic = true` in
  `app.json`. Without it, Android 9+ blocks plain `http://` calls from the release APK.
- Config checked against the Expo SDK 58 docs (build-properties and document-picker pages).
- `src/api.js`: one `request()` helper. If the backend cannot be reached it shows
  "Cannot reach the backend at <url>. Is the server running?". It also shows a clear error
  when `EXPO_PUBLIC_API_URL` is missing.
- `App.js`: shows an error message if the backend is down when the app opens; the Send button is
  disabled while the input is empty; the file picker and upload are both inside try/catch, so any
  upload error (including the backend's 400 for wrong file types) is shown in the chat.

Checks:
- `npx expo-doctor`: 20/20 checks passed.
- `npx expo lint`: skipped. ESLint is not configured in this project, and setting it up would
  add new dependencies.
- `npx expo export --platform android`: succeeded (598 modules, 1.5 MB bundle).

## Phase 3: Android APK

Found: JDK 20 (`java -version`) and an Android SDK at `%LOCALAPPDATA%\Android\Sdk`
(ANDROID_HOME was not set; I set it only for the build command).

Local build attempt (not successful):
- `npx expo prebuild -p android` worked. The generated manifest has `android:usesCleartextTraffic="true"`
  and the release build uses the debug signing config.
- Prebuild also changed the `android`/`ios` scripts in `package.json` to `expo run:*`; I reverted that,
  because `android/` is generated and gitignored, and the README uses Expo Go for development.
- `gradlew assembleRelease`, 3 attempts:
  1. The Gradle wrapper download timed out from Java (curl worked). Fixed by forcing IPv4
     (`JAVA_TOOL_OPTIONS=-Djava.net.preferIPv4Stack=true`).
  2. Gradle installed NDK 27.1.12297006 by itself, then the native C++ link failed in
     `:app` and `:expo-modules-core` (`buildCMakeRelWithDebInfo[arm64-v8a]`) with
     "undefined symbol" errors for basic C++ runtime functions (`operator new`, `std::to_string`).
  3. Same error after pointing ANDROID_HOME at the 8.3 short path (`C:\Users\AAKASH~1\...`);
     the NDK still resolved to the long path.
- Likely cause: the user folder name has a space (`C:\Users\AAKASH DEVKAR`), so the NDK path has a space.
  React Native native builds on Windows break on that. Fixing it means moving the Android SDK
  (or the Gradle home) to a path without spaces, which is a big change to the machine, so I stopped
  and used the EAS fallback below.
- No APK is committed. `release/` was not created.

Done instead:
- Added `mobile/eas.json` with a `preview` profile (`android.buildType = "apk"`), checked against
  the Expo docs. Valid JSON.
- README: "EXPO_PUBLIC_API_URL is baked in at build time, rebuild after deploying"; local and EAS
  build steps; the "no spaces in the SDK path" warning.
- Important: EAS does not upload `mobile/.env` (it is gitignored), so the URL must go into
  `eas.json` under `build.preview.env` before building (see TODO).
