# Gambit Master Android companion (foundation)

This is a separate Android Studio project. It does not change the Vercel website.

## Current foundation
- Connects to the Railway FastAPI backend.
- Loads the complete bot roster from GET /api/personalities (no hard-coded two-bot list).
- Calls POST /api/bot/move for a smoke test using the standard starting FEN.
- Requests Android draw-over-other-apps permission and displays a dismissible floating badge.

## Open in Android Studio
Open the `android-overlay/` directory. Use JDK 17 and Android SDK 35. Let Gradle sync, then run on an Android device (API 26+).

## Backend
Default API URL is configured in `ApiClient.kt`:
`https://chess-app-production-a7fa8889.up.railway.app`

## Important next milestones
1. Verify all five personalities load and all five can return legal moves.
2. Implement board capture with Android MediaProjection and explicit user consent.
3. Add board recognition and FEN reconstruction.
4. Feed recognized FEN/move history to the selected bot.
5. Replace the placeholder floating badge with a compact analysis panel.
6. Add authentication/rate limiting and restrict training/weight mutation endpoints before public launch.

Use analysis only for study, post-game review, or contexts where engine assistance is permitted.
