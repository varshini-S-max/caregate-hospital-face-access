# Viva Q&A: CareGate

1. **Why face recognition in a hospital?** Contactless (hygiene), cannot be shared or lost like ID cards, and logs who entered restricted areas like ICU or OT.
2. **How does recognition work?** YuNet detects the face, SFace converts it to a 128-number embedding, and we compare it to stored embeddings using cosine similarity (threshold 0.363).
3. **What is Code Blue?** Hospital emergency code. Our toggle lets doctors, nurses, security and admin enter clinical zones at any hour. Records Room and expired passes stay blocked.
4. **How are night shifts handled?** `in_shift()` treats start > end as an overnight window (22 to 6 means hour >= 22 or hour < 6).
5. **How do visitor passes work?** Each pass has a `valid_until` date. After that date, access is denied automatically.
6. **Why check quality before matching?** Blurry or tiny faces cause false matches, so we reject them first.
7. **Why store embeddings, not photos?** Better privacy, smaller storage, faster matching.
8. **Why a separate policy module?** The rules can change without touching the AI part, and it can be unit-tested.
9. **What is FAR vs FRR?** False accept: wrong person admitted. False reject: right person blocked. Raising the threshold lowers FAR but raises FRR.
10. **Weaknesses?** No liveness detection, no admin login yet, and the free-cloud DB is temporary. Fixes are listed in docs/ARCHITECTURE.md.
11. **Why Asia/Kolkata timezone in code?** Cloud servers run in UTC, which would shift every shift boundary by 5.5 hours.
