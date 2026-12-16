# Mario Party Superstars — Arabic localization

**[العربية](#العربية)**

Unofficial Arabic localization for **Mario Party Superstars 1.1.1** (`01006FE013472000`) on Nintendo Switch.
It replaces the US and UK English text with Arabic: menus, dialogue, board events, subtitles and minigame
instructions, with Noto Kufi Arabic for the UI and Lalezar for the animated banners. The five board titles and
the VS graphics were redrawn in Arabic.

## Install (Eden)

1. Download **`Mario-Party-Superstars-Arabic.zip`** from [Releases](../../releases/latest) and extract it.
2. Double-click **`Mario-Party-Superstars-Arabic.exe`**. It finds Eden and your copy of the game (game folders
   or NAND), checks that it is **1.1.1**, then rebuilds and installs the mod into Eden's mod folder in a few
   seconds. No extra tools are needed, and the download contains **no game files**: the mod is built from your
   own copy with your own console keys.
3. Start the game with the language set to **English** (US or UK). The mod `iTzFaisal-Arabic` loads automatically
   in Eden.

If the game isn't found, drag the NSP folder (or the base and update NSPs) onto the program, or run
`Mario-Party-Superstars-Arabic.exe --romfs "<path to a dumped RomFS with 1.1.1 applied>"`.
Delete `%APPDATA%\eden\load\01006FE013472000\iTzFaisal-Arabic` to uninstall. Full guide and troubleshooting:
[`docs/INSTALL.md`](docs/INSTALL.md).

### What was checked

Tested on Eden Nightly: startup, title screen, main hub, character selection, opening subtitles, board setup and
tutorial (Arabic VS icon), Yoshi's Tropical Island intro, and a Free Play minigame with Arabic controls, HUD names
and the animated start banner. Online play, a full game on every board and minigame, and physical Switch hardware
were not tested. The game reveals letters left-to-right while dialogue animates. Official logos, box art, names
in the credits, and historical screenshots were kept. The translation was machine-assisted and reviewed on
sampled screens.

## Repository contents

| Path | What it is |
| --- | --- |
| `installer/` | The installer released as `Mario-Party-Superstars-Arabic.exe`: game discovery, version check, patch application, install (`switchfs.py` reads NSP/XCI/NAND) |
| `patches/` | `manifest.json` + bsdiff4 deltas of the changed assets (4.3 MB); the installer applies them to your own game files |
| `text/` | Arabic translations (`ar_00..14.json`), glossary, style guide, build fixups |
| `fonts/` | Noto Kufi Arabic and Lalezar with their SIL OFL licences |
| `tools/` | Build pipeline: BEA/MSBT/FFNT/BNTX readers and writers, font builders, board artwork, text checker, preview, patch and release builders |
| `docs/` | [INSTALL.md](docs/INSTALL.md) |
| `REDDIT_POST.md` | Ready-to-post Arabic announcement (optional) |

### Build from source

Requires Windows with [uv](https://docs.astral.sh/uv/) and your own legal copy of the game and keys.

```sh
# 1. extract the 14 original archives (see tools/romfs_dump.py --help), put the modded originals in work/rom/Archive
uv run tools/romfs_dump.py --title-id 01006FE013472000 --nsp "<folder with base + 1.1.1 update>" --out work/rom --grep "^Archive/(font_holder|Parts|hs_system|hsbd0[0-5]|hsmn0[268]|mess)\\.nx\\.bea$"
uv run tools/bea.py work/rom/Archive/Parts.lyt.nx.bea work/x/Parts.lyt && uv run tools/bea.py work/rom/Archive/Parts_jpuseu.lyt.nx.bea work/x/Parts_jpuseu.lyt
uv run tools/extract_text.py && uv run tools/split_chunks.py         # -> text/en.json, text/chunk_NN.json (not committed)
uv run tools/check_ar.py text/ar_??.json                             # 0 errors
uv run tools/build_fonts.py && uv run tools/build_mario_font.py     # fonts
uv run tools/build_mod.py                                            # -> dist/iTzFaisal-Arabic
uv run tools/build_patches.py                                        # -> patches/
uv run tools/build_release.py                                        # -> dist/Mario-Party-Superstars-Arabic.zip
```

The installer rebuilds the mod archives from the player's originals; the reference check in `build_patches.py`
applies every delta to the originals and asserts the result is byte-identical to `dist/iTzFaisal-Arabic`.

### Licence

Code, artwork and translation: CC BY-NC-SA 4.0 ([LICENSE](LICENSE)). Fonts: SIL OFL 1.1
([Noto Kufi Arabic](fonts/NotoKufiArabic-OFL.txt), [Lalezar](fonts/Lalezar-OFL.txt)). Mario Party belongs to
Nintendo; this is an unofficial fan project, not affiliated with or endorsed by Nintendo.

## العربية

<div dir="rtl">

تعريب غير رسمي للعبة **ماريو بارتي سوبرستارز** على نينتندو سويتش (الإصدار **1.1.1** فقط). يستبدل النصوص الإنجليزية الأمريكية والبريطانية بالعربية: القوائم والحوارات والترجمة السفلية وتعليمات الألعاب المصغرة، مع خط Noto Kufi Arabic وخط Lalezar للافتات المتحركة، وعناوين اللوحات الخمس ورسومات «ضد».

### التثبيت على Eden

1. حمّل **`Mario-Party-Superstars-Arabic.zip`** من [صفحة الإصدارات](../../releases/latest) وفكّ ضغطه.
2. شغّل **`Mario-Party-Superstars-Arabic.exe`** بنقرة مزدوجة. سيعثر تلقائيًا على Eden وعلى نسختك من اللعبة (من مجلدات الألعاب أو ذاكرة NAND)، ويتحقق من الإصدار **1.1.1**، ثم يبني التعريب ويثبّته في مجلد إضافات Eden خلال ثوانٍ. لا تحتاج إلى أي أدوات إضافية، والملف **لا يحتوي على أي من ملفات اللعبة**: التعريب يُبنى من نسختك الخاصة وبمفاتيح جهازك.
3. شغّل اللعبة ولغة النظام على **الإنجليزية** (الأمريكية أو البريطانية). يعمل التعريب باسم `iTzFaisal-Arabic` تلقائيًا في Eden.

إذا لم يجد البرنامج اللعبة، اسحب مجلد الـ NSP (أو ملف اللعبة وملف التحديث) وأفلته فوق البرنامج، أو استخدم
`Mario-Party-Superstars-Arabic.exe --romfs "مسار RomFS المستخرج مع التحديث"`.
وللإزالة احذف المجلد `%APPDATA%\eden\load\01006FE013472000\iTzFaisal-Arabic`. الدليل الكامل وحل المشكلات في
[`docs/INSTALL.md`](docs/INSTALL.md).

**ما تمت تجربته:** على Eden Nightly جرّبنا بدء التشغيل وشاشة العنوان والقائمة الرئيسية واختيار الشخصيات والمقدمة
وإعداد اللوحة ودرسها (مع رمز «ضد» العربي) ومقدمة جزيرة يوشي الاستوائية وإحدى الألعاب المصغرة. لم نجرّب اللعب عبر
الإنترنت ولا لعبة كاملة على كل لوحة ولعبة مصغرة ولا جهاز سويتش فعليًا. يظهر الحوار حرفًا حرفًا من يسار السطر.
بقيت الشعارات الرسمية وصور الألعاب القديمة وأسماء فريق العمل كما هي. الترجمة تمت بمساعدة الحاسوب ورُوجعت على عيّنات.

</div>
