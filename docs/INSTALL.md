# iTzFaisal-Arabic — تعريب ماريو بارتي سوبرستارز

## العربية

تعريب غير رسمي للعبة **Mario Party Superstars** على محاكي **Eden**. يستبدل النص الإنجليزي (الأمريكي والبريطاني) بالعربية:
القوائم والحوارات والترجمة السفلية وتعليمات الألعاب المصغرة، مع خط Noto Kufi Arabic وخط Lalezar للأسماء المتحركة،
وعناوين اللوحات الخمس ورسومات «ضد».

### المتطلبات

- اللعبة مضافة إلى Eden وتعمل، **مع تحديث 1.1.1**.
- مفاتيح جهازك (`prod.keys`) مثبتة في Eden كالمعتاد.

### التثبيت

1. حمّل `Mario-Party-Superstars-Arabic.zip` وفكّ ضغطه.
2. شغّل **`Mario-Party-Superstars-Arabic.exe`** بنقرة مزدوجة.
   سيعثر البرنامج تلقائيًا على Eden وعلى نسختك من اللعبة، ويتحقق من الإصدار 1.1.1، ثم يبني التعريب ويثبّته في مجلد إضافات Eden خلال ثوانٍ.
   لا يحتوي الملف على أي من ملفات اللعبة؛ التعريب يُبنى من نسختك الخاصة.
3. شغّل اللعبة ولغة النظام على **الإنجليزية** (الأمريكية أو البريطانية). التعريب يعمل تلقائيًا (يظهر باسم `iTzFaisal-Arabic` في Properties ← Add-Ons).

إذا لم يجد البرنامج اللعبة، ضع ملفي الـ NSP (اللعبة الأساسية والتحديث 1.1.1) بجانب البرنامج وشغّله مرة أخرى،
أو اسحب المجلد/الملف وأفلته فوق البرنامج. ويمكن لمن استخرج RomFS بنفسه (مع التحديث) استخدام:

```console
Mario-Party-Superstars-Arabic.exe --romfs "مسار مجلد RomFS"
```

### الإزالة

احذف المجلد `%APPDATA%\eden\load\01006FE013472000\iTzFaisal-Arabic` (أو أزل التحديد عن الإضافة في Eden).

### حل المشكلات

| الرسالة | الحل |
| --- | --- |
| `the Mario Party Superstars 1.1.1 update was not found` | ثبّت تحديث 1.1.1 في Eden (File ← Install Files to NAND)، أو ضع ملف التحديث بجانب البرنامج |
| `the Mario Party Superstars base game was not found` | أضف اللعبة إلى Eden، أو ضع ملف اللعبة بجانب البرنامج |
| `is not from Mario Party Superstars 1.1.1` | تأكد من تثبيت تحديث 1.1.1 في Eden (أو استخراج RomFS مع التحديث) |
| `Could not find Eden` | شغّل Eden مرة واحدة بعد تثبيت المفاتيح، أو استخدم `--emu-dir` أو `--out` |
| `titlekek_xx missing` / `no working title key` | مفاتيحك أقدم من اللعبة؛ استخرج مفاتيح أحدث من جهازك |

---

## English

Unofficial Arabic localization of **Mario Party Superstars** for the **Eden** emulator. It replaces the English text
(US and UK) with Arabic: menus, dialogue, subtitles, minigame instructions, Arabic fonts (Noto Kufi Arabic and
Lalezar for the animated banners), plus Arabic board title logos and VS graphics.

### Requirements

- The game added to Eden and working, **with update 1.1.1**.
- Your console keys (`prod.keys`) set up in Eden as usual.

### Install

1. Download `Mario-Party-Superstars-Arabic.zip` and extract it.
2. Double-click **`Mario-Party-Superstars-Arabic.exe`**. It finds Eden and your copy of the game automatically, checks
   that it is version 1.1.1, then rebuilds and installs the mod into Eden's mod folder in a few seconds.
   The program contains no game files: the mod is built from your own copy.
3. Start the game with the system language set to **English** (US or UK). The mod loads automatically
   (it shows as `iTzFaisal-Arabic` under Properties → Add-Ons).

If the game isn't found, put the base and update NSPs next to the program (or drag them onto it) and run it again.
If you dumped RomFS yourself (with the update applied), you can use:

```console
Mario-Party-Superstars-Arabic.exe --romfs "path to the RomFS folder"
```

### Uninstall

Delete `%APPDATA%\eden\load\01006FE013472000\iTzFaisal-Arabic` (or untick the mod in Eden).

### Where it looks

- Eden's user folder: `%APPDATA%\eden`, or a portable `user` folder next to the program. Other yuzu-family
  emulators (Citron, Sudachi, Suyu, Torzu, yuzu) are also detected.
- Your game: Eden's game folders, games installed into Eden's NAND, NSP/XCI files next to the program or dragged onto it.

### Troubleshooting

| Message | Fix |
| --- | --- |
| `the Mario Party Superstars 1.1.1 update was not found` | Install the 1.1.1 update in Eden (File → Install Files to NAND), or put the update NSP next to the program |
| `the Mario Party Superstars base game was not found` | Add the game folder in Eden, or put the NSP next to the program |
| `is not from Mario Party Superstars 1.1.1` | Make sure update 1.1.1 is installed in Eden (or that the RomFS dump includes the update) |
| `Could not find Eden` | Start Eden once with your keys installed, or use `--emu-dir` / `--out` |
| `titlekek_xx missing` / `no working title key` | Your keys are older than the game; dump newer keys from your console |

Linux / macOS / from source: `uv run installer/install.py` (with `--keys` and `--romfs` or NSP paths).
