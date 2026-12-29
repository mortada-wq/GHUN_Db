---
topic: production
authority: curated
lang: ar
sources: [maqamworld-maqam, maqamworld-iqaa, touma-2006, unesco-iraqi-maqam]
updated: 2026-11-15
---

# من المعرفة إلى الإنتاج (Production Mapping)

هذا الملف هو الجسر بين المعرفة الموسيقية والبرومبت/الوسوم التي يستعملها الوكيل غنّ.
هدفان: (1) أن تكون التوليدات صحيحة موسيقياً، (2) أن تكون قابلة للربط ببيانات تطبيقات الموسيقى.

## جدول المقامات: من الاسم إلى وسوم الإنتاج

| المقام | mood tags | timbre / instruments | BPM مقترح | قالب مناسب | معرّف الويب (إن وجد) |
|--------|-----------|----------------------|------------|-------------|----------------------|
| راست | dignified, proud, ceremonial | oud, qanun, ney, riqq | 70–90 | قصيدة، أغنية بغدادية | `rast` |
| بياتي | longing, tender, storytelling | oud, joza, ney, tabla | 65–85 | موال، أغنية عاطفية | `bayati` |
| حجاز | dramatic, yearning, devotional | qanun, violin, daf | 75–95 | أغنية وجد/دراما | `hijaz` |
| سيكاه | intimate, spiritual, bittersweet | ney, oud, santur | 65–85 | موال، أغنية رقيقة | `sikah` |
| صبا | mourning, grief, lament | joza, ney, daf | 55–75 | مرثية/لطمية، أغنية حزينة | `saba` |
| نهاوند | romantic, dreamy, poetic | oud, qanun, strings | 75–95 | أغنية رومانسية | `nahawand` |
| كرد | warm, nocturnal, calm | oud, guitar-like, daf | 70–90 | بالاد، أغنية ليلية | `kurd` |
| لامي | Iraqi-rooted, bittersweet, proud | santur, joza, dumbeg | 65–85 | أغنية/مقام عراقي | `lami` |
| جهاركاه | bright, joyful, elegant | qanun, oud, riqq | 85–105 | أغنية بهجة | — |
| نوا أثر | mysterious, contemplative | qanun, ney, santur | 60–80 | تقاسيم/مقدمة | — |
| عجم | pure, innocent, open | oud, strings, riqq | 80–100 | أغنية عذبة | `ajam` |
| حسيني | mournful, southern | joza, ney, khashaba | 55–75 | طور جنوبي/مرثية | `husayni` |
| هزام | charming, playful-sad | oud, qanun, riqq | 75–95 | موال/أغنية | `huzam` |
| دشت | rustic, pastoral | clarinet, santur, tabla | 70–90 | طور ريفي | `dasht` |

تنبيه: `saba_mukhalif` في تطبيق الويب فرع من صبا بجنس مختلف؛ لا تخلطه بصبا الأصلي في
الوسوم. و`bayati_hijazkar` مركب يحتاج انتقالاً واضحاً في المنتصف.

## جدول الإيقاعات: من الاسم إلى البرمجة

| الإيقاع | time signature | BPM | percussion | معرّف الويب | استخدام |
|---------|----------------|-----|------------|-------------|----------|
| جورجينة | 10/8 | 70–90 | santur, riqq, tabla | `jurjina` | بغدادي حضري |
| خشابة | 6/8 | 120–140 | khashaba, riqq | `khashaba` | بصري بحري |
| چوبي | 2/4 | 100–120 | zurna, tabl | `chobi` | ريفي/رقص |
| يكرغ | 6/8 | 110–125 | tabla, riqq | — | أفراح بغدادية |
| هچة | 4/4 | 100–120 | tabla, def | `hacha` | أعراس/احتفال |
| پستة | 2/4 أو 4/4 | 100–130 | riqq, tabla | `basta` | خاتمة المقام |
| سماعي ثقيل | 10/8 | 60–80 | riqq, tabla | `samai_thaqil` | موشح/سماعي |
| وحدة عراقية | 4/4 | 80–95 | tabla, riqq | `wahda_iraqiyya` | وقار |
| وحدة سيارة | 4/4 | 100–115 | darbuka, riqq | `wahda_sayara` | اندفاع |
| مقسوم | 4/4 | 90–110 | tabla, riqq | — | أساسي |
| بلدي | 4/4 | 90–100 | tabla, riqq | — | ثقيل |
| سعيدي | 4/4 | 95–115 | tabla, def | — | صعيدي |
| أيوب | 2/4 | 100–130 | def, tabla | — | صوفي |
| مصمودي كبير | 8/4 | 80–100 | tabla, def | — | فخامة |

## وصفات جاهزة (Recipes)

### 1. بغدادي كلاسيكي
```
mood: dignified, nostalgic
maqam: rast أو bayati
iqa: jurjina 10/8 @ 80
instruments: santur (lead), joza, oud, riqq, tabla
form: مقدمة → مذهب → كوبليه → تقسيم جوزة → مذهب → خاتمة
vocal: قارئ/مغنّي بزخرفة عراقية، فصحى أو لهجة بغدادية
```

### 2. ريفي جنوبي
```
mood: earthy, heartfelt
maqam: bayati أو lami
iqa: chobi 2/4 @ 110 أو khashaba 6/8 @ 130
instruments: zurna أو mizmar, tabla, khashaba, oud
form: أبوذية/عتابة → كورس
vocal: لهجة جنوبية، مدّ طويل، هوسة في الخاتمة (إن كانت احتفالية)
```

### 3. حزين/مرثية (غير ديني)
```
mood: grief, loss
maqam: saba
iqa: 4/4 بطيء 55–65 أو حر
instruments: joza, ney, daf, oud
form: موال → مذهب → كوبليه
ملاحظة: إن كان العمل حسينياً فهو لطمية: مفرداتها الخاصة، ولا يُسمّى أغنية
```

### 4. رومانسي حديث
```
mood: romantic, intimate
maqam: nahawand أو kurd
iqa: 4/4 @ 85 (wahda/maqsum)
instruments: oud, qanun, strings, soft bass, riqq
form: مقدمة → مذهب → كوبليه → جسر → مذهب
vocal: لهجة عراقية حديثة، زخرفة قليلة
```

### 5. خليجي
```
mood: serene, romantic
maqam: nahawand/kurd (أو بياتي)
iqa: سامري/خبيتي هادئ 6/8 أو 4/4 @ 80
instruments: oud, qanun, violin, tar, mirwas, tabla
form: مقدمة → مذهب → كوبليه
vocal: لهجة خليجية، جوقة
```

### 6. عرس/احتفال
```
mood: joyful, celebratory
maqam: hijaz أو ajam
iqa: zaffa 4/4 @ 110 أو hacha
instruments: zurna, tabla, riqq, oud
form: لازمة → كوبليهات → هوسة/زغاريد (اختياري)
```

## هيكل برومبت عام (قالب)

```
[اللغة واللهجة]        عراقية بغدادية / جنوبية / خليجية / فصحى
[المقام]               الاسم + الركوز + الطبع
[الإيقاع]              الاسم + الميزان + BPM
[الآلات]               3–5 آلات، مع تحديد الآلة القائدة
[القالب]               مقدمة/مذهب/كوبليه/جسر/خاتمة
[الصوت]                ذكر/أنثى/كورال، طابع الزخرفة
[المزاج]               شجن/فرح/فخر/غزل/غربة
[ممنوعات]              لا سلالم غربية، لا إيقاع 4/4 فوق 10/8، لا لهجة أجنبية
```

## قائمة فحص قبل تسليم أي توليد

- [ ] المقام صحيح والركوز واضح في أول جملتين.
- [ ] الإيقاع من الميزان الصحيح (10/8 لا تُعزف 4/4).
- [ ] اللهجة تتبع المدرسة والطلب.
- [ ] الآلات لا تتزاحم في نفس المدى.
- [ ] الزخرفة في موضعها، لا في كل مازورة.
- [ ] لا لطمية مسماة أغنية.
- [ ] لا ذكر لنماذج/شركات تقنية.
- [ ] إذا كانت المعلومة غير موثقة، ذُكر ذلك.

## ربط بتطبيقات الموسيقى

- الويب: `src/data/maqamPresets.ts` و`src/data/iqaPresets.ts` فيها المعرّفات أعلاه؛
  المعرفة هنا تملأ الحقول الناقصة (الطبع، الاستخدام، العلاقة بين المقام والإيقاع).
- الموبايل: يقرأ `dist/ghun-knowledge-block.md` في system prompt، ويستعلم من خدمة
  المعرفة (KB) عن التفاصيل عبر `/internal/kb/retrieve`.
- الحزمة لا تستبدل بيانات التطبيقات؛ هي المرجع الذي يصححها.
- notghun (القديم): لا يقرأ الحزمة اليوم؛ إن أُحيي يُربط بنفس الخدمة.
