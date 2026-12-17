# Gambit Master Android companion

Separate Android Studio project; the Vercel website remains unchanged.

## Current foundation
- Connects to the Railway FastAPI backend.
- Loads the bot roster dynamically from GET /api/personalities.
- Calls POST /api/bot/move for a smoke test.
- Provides a floating overlay badge.
- Starts/stops an Android MediaProjection foreground service only after the system consent dialog.
- Captured frames are currently consumed locally and closed; no screen images are uploaded or stored.

## Build
Open this directory in Android Studio. Use JDK 17 and Android SDK 35. Run on an Android 8.0+ device/emulator. Android will show its own screen-capture consent prompt each time a new capture session starts.

## Backend
Default API URL in ApiClient.kt:
https://chess-app-production-a7fa8889.up.railway.app

## Next implementation milestones
1. Add local chessboard detection and square/piece classification, with confidence scores.
2. Reconstruct FEN plus side-to-move/castling/en-passant state. A single board image cannot reliably infer all FEN fields, so move history or explicit user correction will be required.
3. Add a compact overlay panel that shows selected bot results for user-authorized study and post-game analysis.
4. Before public use, secure the backend with authentication, rate limits, and protected training/weight mutation routes. Do not expose admin/training endpoints unauthenticated.

Use engine assistance only for study, post-game review, or contexts where it is permitted; not to gain assistance in live games against other people.
