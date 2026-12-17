# Gambit Master Android companion (Chess Vision AI foundation)

Separate Android Studio project (`android-overlay/`); the Vercel website remains unchanged.
Originally scaffolded by ChatGPT (branch `android-overlay-foundation`), then reviewed,
bug-fixed, and extended to v0.2 in the main repo.

## What works (v0.2)
- Connects to the FastAPI backend (Railway or any host); loads the 5-bot roster and calls `/api/bot/move`.
- Bobby Fischer **era selector** (1956/1958/1963/1972) wired through to the `era` API field.
- Floating overlay panel (SYSTEM_ALERT_WINDOW) that runs a chosen bot on a pasted FEN.
- MediaProjection screen capture with consent, foreground notification, and **background-thread**
  frame processing (v0.2 fix: frames used to be pixel-copied on the main thread → ANR risk).
- Board calibration (draggable region, aspect check) + one-shot 64-square crop verification.
- **v0.2: piece recognition without bundled artwork** — "teach mode": capture the real START
  position on your own screen once (`TeachTemplatesStage`), which writes 12 template PNGs into
  `filesDir/pieces` matched to your exact theme/DPI; then "อ่านกระดานอัตโนมัติ"
  (`BoardRecognitionStage`) classifies all 64 squares (template matching + empty-square variance
  gate) and fills the FEN placement field. Side to move / castling / en passant still need human
  confirmation — a single image cannot know them.
- Dropped the broadcast used by the old foundation (no receivers existed).

## Build
Open `android-overlay/` in Android Studio. JDK 17, Android SDK 35, Kotlin 2.0.21, AGP 8.7.3.
minSdk 26 / targetSdk 35. Run on an Android 8.0+ device; Android shows its own screen-capture
consent prompt each session (Android 14+ requires the foreground service type declared in the
manifest — already present).

## Release-APK checklist (when going past sideload)
1. Add launcher icons (`android:icon` is still unset — uses the system default).
2. Create a keystore + signing config; `versionCode`/`versionName` bump per release.
3. The repo's `stockfish17` ELF is 4 KB-aligned — if you ever embed the engine in the APK,
   devices with 16 KB page sizes need a re-aligned build (binary from stockfish.org official
   Android release, or compile via NDK).
4. Point `ApiClient.DEFAULT_BASE_URL` at your backend; keep HTTPS.

## Backend security (v1.18 server)
Mutation endpoints (`POST /api/weights/trained`, `/api/train/start`, `/api/train/stop`,
`/ws/train`) are gated when the server environment sets `ADMIN_TOKEN`: pass
`X-Admin-Token: <token>` (or `?admin_token=`). Without the env var the API stays open — set it
before exposing a public Railway/Render deployment.

## Ethics
Use engine assistance only for study, post-game review, or contexts where it is permitted; not
to gain assistance in live games against other people (violates chess.com/Lichess fair play and
harms real opponents).
