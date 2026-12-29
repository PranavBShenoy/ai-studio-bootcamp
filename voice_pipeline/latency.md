# Day 21 — Voice Pipeline Latency

| Clip | Lang | STT (ms) | LLM (ms) | TTS (ms) | Total (ms) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| en_01.mp3 | en | 1787 | 1604 | 1830 | 5220 |
| en_02.mp3 | en | 1684 | 1293 | 1409 | 4387 |
| en_03.mp3 | en | 1347 | 2378 | 1391 | 5117 |
| ta_01.mp3 | ta | 1963 | 1269 | 1237 | 4468 |
| ta_02_codemix.mp3 | ta | 1520 | 1558 | 1048 | 4126 |

**Median total latency:** 4468 ms (4.47 s)

## Transcripts & Tamil / Code-Mixed Notes

- **en_01.mp3** (`en`): `Which is the motherboard RMA policy for dead on arrival units.`
- **en_02.mp3** (`en`): `How many days do I have to claim a standard warranty replacement?`
- **en_03.mp3** (`en`): `Do I need the original GST invoice for a warranty claim?`
- **ta_01.mp3** (`ta`): `மதர்போர்டு வாரண்டி கிளைம் பண்ண எத்தனை நாளாகும்`
- **ta_02_codemix.mp3** (`ta`): `டேடோன ராய்வில் மாதபோர்ட் கூ இன்ஸ்டன்ட் ரிப்ளெஸ்மெண்ட் கிதி குமா ஓர் இன் வோய்ஸ் வெரொவெக்கேஷன் வீனம`

### Error Observations
- Note any Tamil transliteration issues, dropped English nouns in code-mixed speech, or wrong slot values here.

### Where to Cut Latency First
- Check which stage (usually LLM or TTS) dominates the table above, then shorten LLM `max_tokens`, switch to a faster model, or stream STT → LLM → TTS.
