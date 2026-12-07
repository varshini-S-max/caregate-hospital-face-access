# CareGate Architecture

```mermaid
flowchart LR
  A[Camera] --> B[YuNet detect]
  B --> C{Quality gate}
  C -- fail --> X[Retry message]
  C -- pass --> D[SFace 128-D embedding]
  D --> E[Cosine match vs SQLite]
  E --> F[Policy engine]
  F --> G[GRANTED / DENIED / CODE BLUE]
  F --> H[(Audit log)]
  I[Emergency toggle] --> F
```

## Policy order (first failing rule wins)
1. Unknown face → deny
2. Pass disabled → deny
3. Pass expired (`valid_until`) → deny
4. **Code Blue** + emergency role + clinical zone → grant
5. Role not allowed in zone → deny
6. Outside shift window → deny (night shift wraps midnight)
7. Otherwise grant

## Modules
| File | Job |
|---|---|
| `streamlit_app.py` | UI: overview, scanner, register, registry, logs |
| `caregate/policy.py` | Role + shift + expiry + emergency rules |
| `caregate/face_engine.py` | Detect, quality check, embed, match |
| `caregate/db.py` | SQLite: users, embeddings, logs, settings |
| `caregate/model_fetch.py` | Auto-download ONNX models |
| `caregate/config.py` | Zones, roles, shifts, timezone (Asia/Kolkata) |

## Design notes
- Cloud servers use UTC, so all shift checks use the hospital timezone from `config.now()`.
- Embeddings are stored, not face photos.
- Policy is separate from AI, so rules are unit-tested (18 tests) without a camera.

## Limitations / future work
- No liveness detection (photo spoofing possible) → add blink or depth check.
- Emergency toggle has no login → add admin authentication + PIN.
- Free Streamlit Cloud resets the SQLite file on restart → use PostgreSQL / Supabase for persistence.
- Add door-lock hardware via ESP32 / Raspberry Pi relay.
