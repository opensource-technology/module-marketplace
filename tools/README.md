# Signing tools

`hos-key.jar` and `hos-module.jar` are built from `platform/hos-signing` of Hospital-OS Web (`./mvnw -pl
platform/hos-signing package`). Copy both here and write their checksums:

```bash
sha256sum hos-key.jar hos-module.jar > SHA256SUMS
```

`build.py` refuses a jar that `SHA256SUMS` does not name. A change of these files is reviewed like a change of a key:
state the commit of Hospital-OS Web they were built from in the pull request.
