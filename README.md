# Mini Forge AI – தினசரி தமிழ் Cartoon Shorts (இலவச அமைப்பு)

தினமும் தானாக: Gemini கதை → Pollinations படங்கள் → edge-tts தமிழ்க் குரல் → ffmpeg video → (விருப்பம்) YouTube / Facebook / Instagram பதிவேற்றம். GitHub Actions இயக்கும்.

## ⚠️ என்ன சோதிக்கப்பட்டது / இல்லை
- ✅ சோதிக்கப்பட்டது: ffmpeg video உருவாக்கம் (1080x1920, zoom, subtitles, ஒலி).
- ❌ சோதிக்கப்படாதவை (என் sandbox-ல் இணையம் இல்லை): Gemini, Pollinations, edge-tts, Composio, **தமிழ் subtitles-ன் எழுத்து வடிவம்**.
  முதல் run-ல் வெளியீட்டை நீங்கள் பார்த்துச் சொல்லுங்கள்; பிழை இருந்தால் Actions log-ஐ அனுப்புங்கள்.
- ⚠️ Facebook/Instagram tool பெயர்களும் parameters-ம் ஊகம் (ஆவணங்களில் இல்லை) → படி 6-ல் சரிபார்க்கவும்.

## அமைப்பு (ஒருமுறை)

1. **GitHub-ல் புதிய repo** உருவாக்கி இந்த folder-ஐ push செய்யவும்.
   - **Public** ஆக வைக்கவும் (Actions இலவசம்; Instagram/Facebook-க்கு பொது URL தேவை).
   - Public என்பதால் keys-ஐ code-ல் எழுதாதீர்கள்; Secrets-ல் மட்டும்.
2. Repo → **Settings → Secrets and variables → Actions**:
   - **Secrets:** `GEMINI_API_KEY` (aistudio.google.com), `COMPOSIO_API_KEY` (composio.dev)
   - **Variables** (விருப்பம்): `COMPOSIO_USER_ID` (இயல்பு `mini-forge`), `PUBLISH`, `ENABLE_YOUTUBE`, `ENABLE_FACEBOOK`, `ENABLE_INSTAGRAM`, `YT_PRIVACY`, `FB_PAGE_ID`, `IG_USER_ID`
3. Repo → **Settings → Actions → General → Workflow permissions → Read and write**.
4. **Draft சோதனை:** Actions tab → *daily-short* → **Run workflow**. முடிந்ததும் run பக்கத்தில் `short-N` artifact-ஐப் பதிவிறக்கி video-வைப் பாருங்கள். (இயல்பாக `PUBLISH=false`; எதுவும் பதிவேறாது.)
5. **Composio இணைப்பு:** composio.dev dashboard → Connected accounts-ல் YouTube (பிறகு Facebook, Instagram) கணக்குகளை `COMPOSIO_USER_ID` உடன் இணைக்கவும். சரிபார்க்க:
   `COMPOSIO_API_KEY=... python -m tools.check_connections`
6. **Facebook/Instagram மட்டும்:** `COMPOSIO_API_KEY=... python -m tools.inspect_tools facebook instagram`
   வரும் tool பெயர்/fields-ஐ `shorts_bot/publish.py`-ல் (SLUG_* மற்றும் `*_args`) பொருத்தவும்.
   Instagram: **Business/Creator கணக்கு** தேவை.
7. **பதிவேற்றம் தொடங்க (படிப்படியாக):**
   1. `PUBLISH=true`, `YT_PRIVACY=private` → YouTube-ல் private ஆகப் பதிவேறுவதைப் பாருங்கள்.
   2. திருப்தி என்றால் `YT_PRIVACY=public`.
   3. பிறகு `ENABLE_FACEBOOK=true`, அதன் பின் `ENABLE_INSTAGRAM=true`.

## தினசரி நேரம்
`.github/workflows/daily.yml` → `cron: "30 3 * * *"` (UTC) = இலங்கை காலை 9:00. மாற்றலாம்.
ஒரு run சுமார் 6–10 நிமிடம் (இலவச பட API-க்கு படங்களுக்கிடையே 46 வினாடி இடைவெளி).

## மாற்றக்கூடியவை (env / Variables)
| பெயர் | பொருள் |
|---|---|
| `CHANNEL_BRIEF` | கதைகளின் வகை/நோக்கம் |
| `SCENES` | காட்சிகள் (இயல்பு 6) |
| `TTS_VOICE` | `ta-IN-PallaviNeural` (பெண்) / `ta-IN-ValluvarNeural` (ஆண்) |
| `GEMINI_MODEL` | Gemini model பெயர் (இயல்பு `gemini-2.5-flash`; நிறுத்தப்பட்டால் புதியதை இடவும்) |
| `IMAGE_PROVIDER` | `pollinations` (இலவசம்) / `gemini` (கட்டணம்) |

## அறிந்த வரம்புகள்
- இலவசப் பட API-ல் பாத்திரத் தோற்றம் காட்சிகளுக்கிடையே முழுமையாக ஒரே மாதிரி இருக்காது.
- Pollinations வரம்பு/கொள்கை மாறலாம்; தோல்வியடைந்தால் run தோல்வி (தவறான video பதிவேறாது).
- YouTube: சரிபார்க்கப்படாத சொந்த API project-ல் upload private ஆகலாம்; Composio-வின் managed app-ல் இதைச் சோதிக்கவும்.
- தானியங்கு, ஒரே மாதிரி content-க்கு YouTube monetization மறுக்கப்படலாம் ("inauthentic content"); கதைகள் வேறுபட்டிருக்கட்டும்.
- Instagram, GitHub Release URL-ன் redirect-ஐ ஏற்காவிட்டால் வேறு பொது hosting தேவை.
