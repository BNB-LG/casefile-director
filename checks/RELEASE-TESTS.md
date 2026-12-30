# Validation · 2026-12-30

The original case research, scene direction, narration, captions, layout, social and editing code are preserved. The public workflow now generates actual faceless scene footage via LeapLark. The separate program-illustration demonstration is not part of this package.

- Seven existing workflow scripts are byte-identical to the original private skill: brief, layout, mandarin, narrate, preview, render, social.
- Skill metadata validation and 11 isolated tests pass, using synthetic provider replies: missing key, missing approval, single submission / existing task / polling / download path, explicit wallet rejection and manual resume, timeout with unchanged idempotency key, modified request rejection, error distinctions, redaction, invalid spec and resume authorization.
- The portable client uses the API origin, methods, request fields and documented idempotency from the public LeapLark API JSON checked on 30 Dec 2026. Public rate estimates are distinct from billing receipts. The client refuses untrusted redirects and only accepts documented text-to-video inputs; richer reference modes can use an authorized host integration.
- Isolated Linux environment: actual local toolchain readiness check and metadata validator succeeded. No credential was present there. Tests do not claim a new billable generation or a live top-up. A real provider transaction requires a funded authorized key, working network and user-approved generation. Other workstation/Agent environments must check their own video capability and dependencies.
- Earlier case-production footage and edit workflows remain independent; no third-party footage, private keys, provider receipts or voice weights are included.
