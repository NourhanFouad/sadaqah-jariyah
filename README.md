# صدقة جارية

موقع إسلامي ثابت (static) يعمل بلا خادم ولا اشتراك، مبني بـ **Blazor WebAssembly (C#)**،
ومحتواه كله من مصادر منشورة ومُسنَدة.

## ما في الموقع

| القسم | المحتوى | المصدر |
| --- | --- | --- |
| المصحف | ١١٤ سورة، ٦٢٣٦ آية بالرسم العثماني | مشروع تنزيل — [tanzil.net](https://tanzil.net/download/) |
| التفسير | التفسير الميسر لكل آية، يُفتح تحت الآية | مجمع الملك فهد لطباعة المصحف الشريف |
| التلاوة | أربعة قراء، تلاوة آية آية مع تتبّع الآية أثناء التشغيل | [everyayah.com](https://everyayah.com) |
| الحديث | ٥٤ حديثًا صحيحًا، مع الكتاب والرقم والتصنيف والشرح | [hadith-api](https://github.com/fawazahmed0/hadith-api) + [mishkat-data](https://github.com/msh3ban74/mishkat-data) |
| السيرة | ٣٤ فصلًا مرتبة على تسلسل الأحداث | السيرة الحلبية — [ويكي مصدر](https://ar.wikisource.org/wiki/السيرة_الحلبية) |
| الأذكار | ١٣٣ بابًا من حصن المسلم + ٣٩ دعاءً قرآنيًا | [hisn_almuslim_json](https://github.com/rn0x/hisn_almuslim_json) + نص المصحف |

المزيد من التفاصيل والإسنادات في صفحة «المصادر» داخل الموقع.

## كيف أضيف الاسم؟

مكان واحد فقط: `src/SadaqahJariyah/SiteInfo.cs`

```csharp
public const string Dedication = "الاسم هنا";
```

بعد الحفظ والرفع (push) إلى `main`، يُعاد النشر تلقائيًا.

## التشغيل محليًا

```bash
dotnet --version          # يحتاج .NET 9
dotnet run --project src/SadaqahJariyah
```

أو للنشر:

```bash
dotnet publish src/SadaqahJariyah/SadaqahJariyah.csproj -c Release -o out
# الملفات الجاهزة للنشر في out/wwwroot
```

> ملاحظة: `<base href>` في `wwwroot/index.html` مضبوط على `/sadaqah-jariyah/` لأن الموقع يُنشر
> على GitHub Pages تحت اسم المستودع. لو غيّرت اسم المستودع، غيّر هذا السطر معه.

## كيف أضيف محتوى؟

لا يُكتب أي نص ديني بيدٍ؛ كل شيء يأتي من مصدره عبر سكربتات في مجلد `tools`:

```bash
python3 tools/fetch_quran.py   src/SadaqahJariyah/wwwroot/data   # المصحف + التفسير
python3 tools/fetch_hadith.py  src/SadaqahJariyah/wwwroot/data   # الأحاديث + الشروح
python3 tools/fetch_seerah.py  src/SadaqahJariyah/wwwroot/data   # السيرة
python3 tools/fetch_adhkar.py  src/SadaqahJariyah/wwwroot/data   # الأذكار
```

- `fetch_quran.py` ينسخ النص من ملف تنزيل الرسم العثماني كما هو، ويطبع بصمة SHA-256 للملف.
- `fetch_hadith.py` لا يُدرج إلا حديثًا يحمل تصنيفًا صريحًا من عالم مسمّى، ولا يُرفق شرحًا إلا إذا
  كان نص الشرح يحتوي نص الحديث فعلًا (فحص تقاطع الكلمات)، وإلا حُذف الشرح.
- `fetch_seerah.py` ينسخ فصول السيرة الحلبية من ويكي مصدر بالترتيب الزمني للكتاب.
- `fetch_adhkar.py` ينسخ أذكار حصن المسلم مع تخريجها، والأدعية القرآنية من ملفات المصحف.

لتغيير مجموعة الأحاديث: عدّل قائمة الموضوعات وكلمات البحث في `tools/fetch_hadith.py`.

## النشر

`.github/workflows/deploy.yml` يبني الموقع ويرفعه على GitHub Pages عند كل push إلى `main`.
لا يحتاج أي خطوة يدوية، ولا يوجد خادم أو فاتورة.

## الرخصة

- الكود: MIT.
- النصوص: لكل مصدر رخصته المذكورة في صفحة «المصادر» (نص تنزيل: CC BY 3.0 مع نسبة إلى المشروع).
