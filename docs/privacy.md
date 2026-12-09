# Privacy and licensing

Public repository: source, documentation, synthetic fixtures and approved licensed assets only.

Keep real photos, biometric geometry, measurements, preference logs and personal datasets outside Git and CI. Local storage and exports are user-controlled; provide deletion and warn users that exported profiles may be identifying. Do not sync or upload without opt-in. .gitignore is defense in depth, not a security boundary.

Before adopting any third-party component, document the source URL, revision, code license, model weight license, dataset/image license, distribution terms and attribution. Missing or ambiguous permission means do not redistribute. No scraping of celebrity photos by default. Use licensed data only and record provenance.

Never use user images in public demos, issue attachments, screenshots or AI prompts without explicit approval for that destination. Do not enable telemetry by default.

If private data is committed accidentally, stop publication, inform the maintainer, revoke exposed secrets and arrange history cleanup; deletion in a later commit does not remove history.
