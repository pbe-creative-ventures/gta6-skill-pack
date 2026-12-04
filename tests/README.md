# Tests

`tests/test_pack_fixes.py` is this pack's test suite. Run it after you change anything in `tools/`:

```
python3 tests/test_pack_fixes.py
```

It needs Python 3 and ffmpeg (a few tests make tiny test clips; they skip if ffmpeg can't). Every test should say OK. A failure names the check that broke.

Older test harnesses from earlier pack versions (for example v2.10) are retired. Their fixtures predate the long-form-first order and the setup "what to make" choice, so they fail for reasons that are not bugs. Don't use them to judge this version.
