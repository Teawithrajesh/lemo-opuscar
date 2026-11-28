@AGENTS.md

# मेरे नियम (owner के लिए, हर session में पढ़ो)

- मुझसे **हिंदी** में, छोटे-छोटे स्टेप में बात करो। मैं सिर्फ़ **मोबाइल** से काम करता हूँ।
- यह repo `lemomo-ai/lemo-opuscar` का मेरा fork है। लक्ष्य: code से छोटी वीडियो फ़िल्में बनाना।
1. सिर्फ़ इसी repo में काम करो। मेरे किसी दूसरे repo (जैसे मेरी वेबसाइट) को मत छूना।
2. `main` branch में push मत करना। सारा काम **`films`** branch में commit और push करो।
3. कोई भी बड़ा या ज़्यादा tokens वाला काम (पूरी फ़िल्म) शुरू करने से पहले मुझसे पूछो।
4. हर काम के बाद यह file (setup, फ़िल्मों की list, अगला स्टेप) अपडेट करके push करो।

## Setup की स्थिति (cloud container, हर नए session में फिर से करना पड़ सकता है)

| चीज़ | स्थिति |
|---|---|
| Node | 22.x ✓ |
| Python | 3.13 ✓ |
| ffmpeg | system में 6.1 है (कम)। 7+ के लिए PyPI का `imageio-ffmpeg` (ffmpeg 9) इस्तेमाल किया: `python3 -m venv /tmp/ffv && /tmp/ffv/bin/pip install imageio-ffmpeg`, फिर उसकी binary को `~/.local/bin/ffmpeg` में copy करके `export PATH=~/.local/bin:$PATH`। ffprobe system वाला (6.1) चलता है। GitHub से static build download करना permission से रुक गया था। |
| core packages | `sh plugin/skills/lemo-opuscar/scripts/setup.sh deps` ✓ (हर session में ~2 मिनट) |
| voice / music tiers | अभी install नहीं (ज़रूरत पड़ने पर) |
| Devanagari font | npm से `@fontsource/kalam` (OFL), `films/diya/fonts/` में |

`films/` folder `.gitignore` में है, इसलिए फ़िल्म की files `git add -f` से जोड़ी जाती हैं (सिर्फ़ source + final mp4, `out/` नहीं)।

## बनी फ़िल्में

| # | फ़िल्म | Style | लंबाई | File |
|---|---|---|---|---|
| 1 | एक दीया (test) — दीया अँधेरे कमरे में जलता है | Firefly Pointillism (萤火光点) | 10 s, 1080p 60fps, synth संगीत | `films/diya/ek-diya.mp4` |

## अगला स्टेप

- मालिक का असली सवाल: क्या premium cinematic quality बन सकती है? "एक दीया" test उनके काम की नहीं थी। जवाब दिया: stylized/animated cinematic हाँ, photoreal live-action नहीं (उसके लिए AI video tools)। अगला: मालिक gallery demos देखकर तय करेगा।

- मालिक अगली फ़िल्म के लिए style और कहानी चुनेगा (सुझाए गए: Chinese Ink Wash, Shadow Puppetry, Paper-cut Lightbox, Watercolor Brush, Chalkboard)।
- पूरी फ़िल्म शुरू करने से पहले पूछना है (नियम 3)।
