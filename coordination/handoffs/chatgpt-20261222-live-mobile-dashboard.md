# ICARUS live mobile dashboard handoff

**Status:** waiting for external owner-device access; no source code changed.
**Current owner:** ChatGPT/Codex thread.
**Proposed next owner:** current thread after an authorized owner PC/phone connection is available.

## Goal and scope

Provide the existing live ICARUS dashboard on the owner's phone through the existing observation path. Keep trading state read-only and live broker arming disabled. Do not restart or reconfigure the owner's working PC runtime as part of mobile setup.

## Verified repository state

- Canonical repository: [reppiks490/Icarus](https://github.com/reppiks490/Icarus), main at 53fae4c8ba7e33c3a251473c610bb6a93617db69.
- Existing native app: mobile/, Expo SDK 57 / React Native 0.86. It includes device pairing, rotating SecureStore refresh credentials, authenticated live snapshots and dashboard screens.
- Exact-main Actions run [48868753986](https://github.com/reppiks490/Icarus/actions/runs/48868753986) passed. Its mobile job passed npm install, Expo dependency checks, TypeScript checking, and iOS + Android JavaScript exports. These are bundles, not signed/installable binaries.
- mobile/app.json has no EAS extra.eas.projectId. [MOBILE_RELEASE.md](https://github.com/reppiks490/Icarus/blob/main/docs/icarus/MOBILE_RELEASE.md) requires owner Expo account linkage and the EXPO_TOKEN GitHub Actions secret before a signed preview build.
- [PHONE_ACCESS.md](https://github.com/reppiks490/Icarus/blob/main/docs/PHONE_ACCESS.md) requires a reachable HTTPS/private-network gateway and physical phone pairing. The engine remains loopback-only; the mobile gateway is observation-first and does not expose trade-state mutations.
- The currently visible Cloud environment is separate from the owner's PC. Remote Desktop Commander reported no connected devices. This environment exposes no Icarus runtime secrets or runtime variables.

## Actions taken

- Read current repo and mobile setup, current phone access/release docs, app source, workflow configuration, and exact-main mobile CI status.
- Confirmed the static Render portal is not a live dashboard.
- No engine/gateway process, tunnel, EAS build, app-store release, repository source file, broker state, or user credential was changed or started.
- Registered session chatgpt-20261222-live-mobile-dashboard; published PLAN and WAITING events in the canonical owner-actions coordination bus.

## Remaining external dependencies

1. An authorized connection to the owner's PC and phone is required to verify/pair the live gateway without relying on this separate Cloud machine.
2. The operator-owned Expo project must be linked (EAS project ID) and its token must be available to the repository's GitHub Actions secret EXPO_TOKEN. Keep the token in the Expo/GitHub secret manager, never in chat or the repository.
3. The gateway must have a reachable HTTPS or private VPN address for the phone. Pairing credentials should be entered only through the native app on the phone.

## Next steps when access is available

1. Verify the running owner PC engine and configured gateway without restarting either.
2. Link the existing mobile/ app to the operator's Expo project and confirm the CI secret is present without exposing its value.
3. Start mobile-eas-build with platform=all, profile=preview; install the preview on the physical phone.
4. Pair it to the gateway and verify live read-only snapshots. Do not promote to production/App Store until owner-directed device validation is complete.

## Exact work locations and state

- Cloud checkout: /workspace/work/Icarus, clean at start, branch main, HEAD 53fae4c8ba7e33c3a251473c610bb6a93617db69.
- Coordination checkout: /workspace/work/icarus-owner-actions, branch main at f411316ade254d267b642eb51b5872a26d7951d2 when cloned; this session has since published coordination records on remote main.
- Source work: none staged, unstaged, or untracked in the Icarus repository.
- Next action: resume only when authorized owner-device access and Expo project linkage are available; keep the goal active meanwhile.
## 2026-12-23 dashboard target correction

The owner clarified that the target is the existing live Icarus dashboard. The full desktop UI at [`icarus_engine/dashboard.html`](https://github.com/reppiks490/Icarus/blob/53fae4c8ba7e33c3a251473c610bb6a93617db69/icarus_engine/dashboard.html) contains admin-token controls and remains private. The existing phone-safe dashboard is the native app at [`mobile/App.tsx`](https://github.com/reppiks490/Icarus/blob/53fae4c8ba7e33c3a251473c610bb6a93617db69/mobile/App.tsx), authenticated through [`mobile/src/api.ts`](https://github.com/reppiks490/Icarus/blob/53fae4c8ba7e33c3a251473c610bb6a93617db69/mobile/src/api.ts). The gateway also serves the same-origin browser observer at `/observe`; its observer scope is limited to cached snapshot/events and revoke, with session credentials held in tab memory. See [`browser_observer.py`](https://github.com/reppiks490/Icarus/blob/53fae4c8ba7e33c3a251473c610bb6a93617db69/icarus_mobile_gateway/browser_observer.py) and [`server.py`](https://github.com/reppiks490/Icarus/blob/53fae4c8ba7e33c3a251473c610bb6a93617db69/icarus_mobile_gateway/server.py).

A separate private hosted chart app was inspected and is not the live engine dashboard. No Site, source, gateway, build, pairing, or runtime change was made. Remote Desktop Commander still reports no connected owner-PC devices, `mobile/app.json` has no EAS project ID, and the manual mobile build workflow requires `EXPO_TOKEN`. The existing owner-PC and Expo dependencies remain open. Keep the engine on loopback, the full desktop control UI private, and mobile trade-state mutations disabled.

## Handoff state — 2026-12-23T03:35:53Z

**Status:** partial; waiting for external owner-PC/phone access and Expo project linkage. **Current owner:** this Codex thread. **Proposed next owner:** this thread when an authorized device connection is present.

- `reppiks490/Icarus` remains on `main` at `53fae4c8ba7e33c3a251473c610bb6a93617db69`, clean; no Icarus source was changed.
- The private Site source checkout under `/workspace/sites/icarus-fusion` was read-only. No Site commit or deployment was made.
- Remote Desktop Commander reports no connected devices. The selected Cloud environment is a separate computer and has no runtime secrets or variables. The phone gateway hostname is not available in this workspace.
- `mobile/app.json` has no EAS project ID; the manual build workflow requires the Expo token through GitHub Actions. No signed build or phone pairing was started.
- The current exact-main mobile CI evidence remains [run 48868753986](https://github.com/reppiks490/Icarus/actions/runs/48868753986), which validates JavaScript exports rather than an installable app.

When device access is available, verify the already-running gateway without restarting the owner runtime, then pair the existing mobile app. The same-origin browser observer is at `/observe` on the gateway's HTTPS/private-network host. Keep engine port 8791 private and trade-state mutations disabled.
