# Work notes

## Summary (read this first)

### What works
- **Backend, end to end.** `smoke_test.py`: 9/9 checks pass (run twice: once in Phase 1, once in Phase 4
  from a brand-new venv following the README):
  health; upload `hr_policy.txt`; "annual leave policy" → answer says 18 days, source
  `hr_policy.txt` p.1; "create a task … tomorrow" → `get_current_datetime` + `create_task`, and
  `data/tasks.json` has a task due tomorrow; "current date and time" → `get_current_datetime`;
  `.docx` upload → 400.
- **MCP server alone.** `mcp_test.py`: lists `create_task` and `get_current_datetime`, calls both. PASSED.
- **Groq model** `openai/gpt-oss-120b` (from your `.env`) supports tool calling. No change needed.
- **Mobile app.** `npx expo-doctor` 20/20; `npx expo export --platform android` succeeds.
  Cleartext HTTP is allowed on Android (`expo-build-properties`). The app shows errors when the
  backend is down, the URL is missing, or an upload fails; Send is disabled for empty input.
- **Docs.** README has: overview, architecture diagram, tech stack, "how each concept is implemented",
  setup, run, test, APK build (local + EAS), demo steps, Render deploy notes.
- **No secrets** in the repo or git history (searched for `gsk_` and other key patterns).
  `.env`, `.venv`, `node_modules`, `backend/data`, `mobile/android` are all gitignored.

### What you must do in the morning (in order)
1. **Build the APK with EAS** (the local build failed; see Phase 3). In `mobile/`:
   1. Add the backend URL to the preview profile in `mobile/eas.json`, because EAS does not upload
      `mobile/.env`:
      `"env": { "EXPO_PUBLIC_API_URL": "http://<your-laptop-ip>:8000" }` (or your Render URL).
   2. `npx eas-cli@latest login`  (needs your Expo account)
   3. `npx eas-cli@latest init`   (links the project; answer Yes; it adds a project ID to `app.json`)
   4. `npx eas-cli@latest build -p android --profile preview`
      (if asked to create an Android keystore, answer Yes)
   5. Download the APK from the link it prints. Optionally save it as
      `release/ai-knowledge-assistant.apk` and commit it if it is under 50 MB.
   6. Commit the `app.json` and `eas.json` changes.
2. **Test the APK on your phone** with the backend running on the laptop
   (`uvicorn app.main:app --host 0.0.0.0 --port 8000`, same Wi-Fi; allow Python through Windows
   Firewall on private networks). Follow the demo steps in the README.
3. **Optional: deploy the backend to Render** (README, "Deploying the backend"). Then put the Render
   URL in `eas.json` and rebuild the APK, because the URL is baked in at build time.

### Known issues
- The local Android build fails because the Android SDK/NDK is under a path with a space
  (`C:\Users\AAKASH DEVKAR\...`). If you want local builds later, move the SDK to a path like
  `C:\Android\Sdk` and set ANDROID_HOME to it. EAS avoids this.
- `npx expo lint` is not configured (no ESLint in the project), so it was skipped.
- The first chat request is slower (it starts the MCP subprocess), and the first upload downloads
  the embedding model once (~80 MB).
- On the Render free tier, ChromaDB, uploads and `tasks.json` reset on every redeploy or restart.
- PowerShell crashed when started from my tools on this machine (a .NET type initializer error).
  Your own terminal should be fine; if it is not, use Git Bash or cmd.

---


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

## Phase 4: Docs and final check

Done:
- Rewrote README.md: overview, architecture diagram, tech stack, "How each concept is implemented"
  (LLM, Agent, RAG, Vector DB, MCP, with file and function names), setup, run, test, APK build,
  demo, API, Render deploy notes, project structure.
- Cleanup: removed the unused `_to_delete/` line from `.gitignore`. No unused files found.
  `mobile/AGENTS.md` and `mobile/LICENSE` came from the Expo template; I kept them.

Final checks:
- Followed the README backend setup in a brand-new venv in a temp folder: install OK, server starts,
  `smoke_test.py` 9/9 PASSED.
- Secret scan (tracked files and full git history) for `gsk_`, `sk-`, `AKIA`, `AIza`, `ghp_`,
  Slack tokens, private keys and `api_key=...`: nothing found. `.env` files are ignored.

## Phase 5: LangSmith observability and guardrails

Done:
- LangSmith tracing (optional). `.env.example` has `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`,
  `LANGSMITH_PROJECT` (empty). `main.py` imports `app.config` first so `.env` is loaded before any
  LangChain code. `agent.run()` passes `run_name="knowledge-assistant-chat"`, tag `chat`, metadata
  `question_length`, and `recursion_limit`. `rag.ingest` and `rag.search` use `@traceable`.
- New `app/guardrails.py` with the input checks, limits and fallback messages. Tool checks are in
  `mcp_server/server.py`. See the README "Guardrails" table.
- Tests: `smoke_test.py` now has 16 checks (added: too-long message, prompt injection, unrelated
  question, past due date, empty file, text-less file). `mcp_test.py` also calls the tools with bad
  input (past date, bad date format, 201-character title, unknown timezone).

Decisions:
- **Distance threshold `RAG_MAX_DISTANCE = 1.5`.** ChromaDB uses squared L2 distance by default (lower is
  closer). Measured with `sample_docs/hr_policy.txt`: related questions 0.82 (annual leave), 1.18 (sick
  days), 1.35 (remote work); unrelated questions 1.92 (2018 FIFA World Cup), 2.01 (capital of France),
  2.06 (chocolate cake). 1.5 sits in the gap between the two groups. It may need tuning for longer or
  different documents.
- **"Not found" is enforced in code, not only in the prompt.** If `search_documents` was called and no
  chunk passed the filter, `agent.run()` replaces the answer with a fixed message. The system prompt now
  also tells the LLM to search for any information question and never to answer from its own knowledge;
  without that, it could answer general questions without searching.
- **Prompt injection** is a short regex list (`INJECTION_PATTERNS`), not a model. It is easy to explain but
  will not catch every attack. Phrases were chosen so that normal questions such as "show me the
  instructions for applying leave" are not blocked.
- **Empty files** are rejected before saving. **Text-less files** are saved, read, then deleted again if
  no text is found, so `uploads/` does not keep useless files.
- **Past due date check** uses today's date in Asia/Kolkata, the same timezone as the MCP server.
- `langsmith` (0.16.3) is already installed as a dependency of `langchain-core`, so `requirements.txt`
  is unchanged.

Test results:
- Tracing on: `mcp_test.py` PASSED, `smoke_test.py` 16/16 PASSED, no LangSmith errors in the server log.
  The LangSmith project shows `knowledge-assistant-chat` traces (tag `chat`, `question_length` metadata),
  `rag.ingest` runs, and `rag.search` inside the chat traces.
- Tracing off (`LANGSMITH_TRACING=false`): both tests PASSED again, and no new runs appeared in LangSmith.

Known issues:
- In the past-due-date smoke check, the LLM sometimes refuses by itself and never calls `create_task`.
  The check accepts either a tool error or a refusal; the tool's own check is tested in `mcp_test.py`.
- On a Windows console with the cp1252 code page, `smoke_test.py` can crash while *printing* answers that
  contain Unicode characters (for example a non-breaking hyphen). Run it with `PYTHONIOENCODING=utf-8`.

## Phase 6: API key and rate limiting

**Before building the APK:** `mobile/eas.json` has `"EXPO_PUBLIC_API_KEY": "REPLACE_ME"` in the
`preview` profile. Set the real value (the same as `APP_API_KEY` in `backend/.env`) before running
`eas build`, and do not commit it. You can also store it as an EAS environment variable
(`npx eas-cli@latest env:create`) and remove it from `eas.json`. Also set `APP_API_KEY` on Render.

Done:
- New `backend/app/security.py`: `require_api_key` (FastAPI dependency, checks `X-API-Key` with
  `secrets.compare_digest`, 401 if missing or wrong), `RateLimiter` (sliding 60-second window),
  `client_ip()` and `rate_limit()` (dependency factory, 429 over the limit).
- `main.py`: `/upload`, `/documents` and `/chat` use both dependencies; `/health` and `/docs` stay open.
- `config.py`: `APP_API_KEY`, `RATE_LIMIT_CHAT_PER_MIN=20`, `RATE_LIMIT_UPLOAD_PER_MIN=5`,
  `RATE_LIMIT_OTHER_PER_MIN=60` (all can be overridden by env vars). `.env.example` has `APP_API_KEY=`.
- Mobile: `src/api.js` sends `X-API-Key` on every request and shows "Invalid API key" (401) and
  "Too many requests, wait a minute" (429). `App.js` needed no change, because it already shows the
  error message. `mobile/.env.example` has `EXPO_PUBLIC_API_KEY=`.
- `backend/.env` and `mobile/.env` already had the same key (checked by comparing them, not by printing).

Decisions:
- **Rate limit before the key check**, so someone guessing keys is also slowed down.
- **Separate buckets** (`chat`, `upload`, `other`) per IP, so many document-list calls do not use up the
  chat limit. Chat is the strictest after upload because every chat costs Groq quota.
- **In-memory limiter**: simple and needs no new dependency. It resets on restart and only works for one
  process; with several instances you would use Redis.
- **Empty `APP_API_KEY` = check off** with one startup warning, so local development still works
  without setup.
- The shared key in the APK is not real authentication; see the README "Security" section.

Test results:
- `rate_limit_test.py` (new, no server): sliding window, separate counters per IP and per bucket,
  `X-Forwarded-For` handling. PASSED.
- `smoke_test.py`: 27/27 PASSED (new: `/health` without key 200, `/documents` without key 401,
  wrong key 401 on `/documents` and `/chat`, with key 200). `mcp_test.py` PASSED.
- Manual: `/docs` without a key returns 200. 61 quick `/documents` calls give 60 x 200 and then 429 (no
  Groq calls used). With `APP_API_KEY` empty, the warning is logged and the check is skipped.

## Phase 7: list_tasks tool, smaller chunks, UI polish

Done:
- **list_tasks** MCP tool (`mcp_server/server.py`): returns all saved tasks, or only those due on
  `due_date` (`YYYY-MM-DD`). It uses the same date-format check as `create_task` (shared `_parse_date`).
  Past dates are allowed here, because listing old tasks is harmless; only creating them is blocked.
  System prompt: use `list_tasks` for questions like "what tasks do I have tomorrow", calling
  `get_current_datetime` first for relative dates.
- **Chunks**: `chunk_size=400`, `chunk_overlap=60` (was 800/100).
- **Re-upload replaces**: `rag.ingest()` deletes the file's old chunks (`where={"source": name}`) before
  adding the new ones. Before, a shorter new version left old chunks behind.
- **Mobile UI**: `App.js` keeps the state and logic; the UI is in `src/components/` (Header, MessageBubble,
  Chip, EmptyState, Composer, theme). Markdown answers, source and tool chips with icons, "Thinking…" and
  "Uploading <name>…" bubbles, tappable example prompts when the chat is empty, auto-scroll. `api.js` unchanged.

New mobile dependencies (all with `npx expo install`):
- `react-native-markdown-display` (pure JS) and `@expo/vector-icons` (it is not in `node_modules` with
  this Expo version, so it had to be added).
- `expo-font`: required peer dependency of `@expo/vector-icons` (expo-doctor fails without it). The
  install also added `"expo-font"` to the plugins in `app.json`.
- `punycode`: `react-native-markdown-display` uses `markdown-it` 10, which imports Node's built-in
  `punycode`. React Native has no Node built-ins, so the Android bundle failed without this package.

RAG thresholds re-checked with 400/60 chunks (`hr_policy.txt` + the 3-page smoke-test handbook, in a
throwaway in-memory collection). No change needed: `RAG_MAX_DISTANCE = 1.5`, `RELATIVE_MARGIN = 0.25`.
- Related: annual leave 0.71 (handbook p.1, first) and 0.85 (hr_policy), sick days 0.76, remote work 1.28.
- Unrelated: 1.83 (chocolate cake), 1.92 (FIFA), 2.02 (capital of France).
- The leave question keeps handbook p.1 only and first.
- Note: "remote work policy" also keeps handbook p.3 (IT and Security, 1.28) next to hr_policy (1.38).
  Smaller chunks make borderline pages closer; watch this if you add more documents.

Test results:
- `mcp_test.py` PASSED (new: `list_tasks` by date, all tasks, another date, bad date format).
- `smoke_test.py` PASSED twice (new check d2: "What tasks do I have tomorrow?" → `get_current_datetime`
  + `list_tasks`, and every listed task is due tomorrow).
- `rate_limit_test.py` PASSED.
- Re-upload: a file ingested with 8 chunks, then a shorter version with 1 chunk → 1 chunk stored
  (test file removed afterwards).
- `npx expo-doctor` 20/20; `npx expo export --platform android` succeeds.
- Not tested on a phone.

Known issues:
- The local `tasks.json` collects one "Review the annual leave policy" task per smoke-test run, so the
  "tomorrow" answer can list several identical tasks. Delete `backend/data/tasks.json` to reset.
