# knowledge/ — طبقة المعرفة المشتركة (ليست تطبيقاً)

هذه الطبقة يملكها `sha_DB`، وتقرأها التطبيقات. لا تنتمي إلى `ugun-web` ولا
`ugun-mobile` ولا `sahib`، ولا تُخلط مع مجلدات أي تطبيق.

## القانون

1. **مصدر حقيقة واحد**: حقائق الموسيقى واللهجة تُكتب هنا فقط. أي نسخة داخل تطبيق
   (مثل `ugun.fun-main/knowledge-base`) هي نسخة تطبيق وليست مصدراً.
2. **المستهلكون**:
   - تطبيقات الموسيقى: `ugun-web`, `ugun-mobile`, `notghun` — تقرأ الموسيقى والقواعد
     وخدمة المعرفة.
   - تطبيقات الكلمات: `sahib`, `sahib-studio` — تقرأ صندوق اللهجة والموسيقى المرجعية.
3. **القراءة فقط**: لا تطبيق يكتب هنا وقت التشغيل.
4. **الإسناد**: كل معلومة لها مصدر في `music/SOURCES.md` ودرجة ثقة في رأس الملف.
5. **المجمّد**: `../real talks/` ليس جزءاً من هذه الطبقة ولا يُلمس.

## المحتويات

| المسار | الوصف |
|--------|-------|
| `manifest.json` | تعريف الطبقة: 11 مجموعة، مع المستهلكين |
| `music/` | حزمة الموسيقى العربية والعراقية (9 ملفات + `dist/`) |
| `music/dist/` | مخرجات جاهزة: كتلة prompt، `.ts`، JSONL بمصادر |
| `music/HOW-TO-GROW.md` | كيف نضيف معرفة جديدة |
| `music/SOURCES.md` | 21 مرجعاً بتراخيصها |
| `studio-capabilities.md` | ما يمكن للاستوديو فعله |
| `hussaini_latmiya.md` | قواعد اللطمية |
| `maqamat.md`, `instruments.md`, `music_history.md` | ملاحظات قديمة (superseded) |
| `../صندوق اللهجة/` | المفردات والتشكيل (مشترك) |
| `../iraq/` | القواعد المشتركة (system prompt + song request) |
| `../iraqi_transcriptions/` | مقابلات بحثية |
| `../kb/` | خدمة معرفة الموسيقى (`DOM-07`/`SUB-07`) |

## كيف يُفحص

```bash
python3 apps/doctor.py            # الطبقة والتطبيقات منفصلة في التقرير
python3 apps/resolve.py --knowledge
python3 knowledge/music/build_pack.py --check
python3 kb/selftest.py
```
