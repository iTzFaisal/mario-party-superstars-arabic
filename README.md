# Mario Party Superstars — Arabic localization

**[العربية](#العربية)**

A fan-made Arabic localization for **Mario Party Superstars 1.1.1** (`01006FE013472000`). It replaces US and UK English text with Arabic across menus, dialogue, board events, subtitles and minigame instructions. It adds right-to-left Arabic lettering, Noto Kufi Arabic for the UI and Lalezar for the animated gameplay banners. All five board titles and the VS graphics were redrawn in Arabic.

## Build and install

The download contains the translation, fonts and build tools. It builds the mod locally from **your own copy**; it does not include Nintendo game archives or keys.

1. Extract the release ZIP. Open a terminal in the extracted folder and have [uv](https://docs.astral.sh/uv/getting-started/installation/) installed.
2. Dump the game's **RomFS with update 1.1.1 applied**. Pass the directory that contains `Archive/`:
   ```console
   uv run --locked tools/install.py --romfs "D:/path/to/dumped/romfs"
   ```
   Alternatively, on Windows, pass the directory containing your base NSP/XCI and the 1.1.1 update NSP. This uses your local Eden keys, or a `prod.keys` path supplied with `--keys`.
   ```console
   uv run --locked tools/install.py --nsp "D:/path/to/game-and-update"
   ```
3. The builder creates `dist/iTzFaisal-Arabic/`. Close the game, then install it:
   - **Eden:** right-click the game → **Open Mod Data Location**. Copy in the entire `iTzFaisal-Arabic` folder.
   - **Atmosphère:** copy the `romfs` folder to `sd:/atmosphere/contents/01006FE013472000/romfs`.
4. Select **English (US or UK)** as the system language. To uninstall, remove the folder you copied.

The builder checks the original archives against the tested 1.1.1 dump. `--output` lets you build to a different new folder.

## Test status

- Checked on Eden Nightly: startup, title screen, main hub, character selection, opening subtitles, board setup and tutorial, and a Free Play minigame with Arabic controls, HUD names and the animated start banner.
- Online play, a full playthrough of every board and minigame, and physical Switch hardware were not tested. Text may still be tight in some rarely visited screens. The game reveals individual letters in its original left-to-right order while dialogue animates.
- Official series logos, box art, names in the staff credits, and the historical screenshots were preserved. Board artwork is shared by the game's language slots, so the Arabic board logos and VS art may also appear with a non-English language selected.

The translation was machine-assisted and reviewed on sampled screens. Project code and translation follow the Jamboree project's [CC BY-NC-SA 4.0 license](LICENSE); [Noto Kufi Arabic](fonts/NotoKufiArabic-OFL.txt) and [Lalezar](fonts/Lalezar-OFL.txt) are under SIL OFL 1.1. This is an unofficial fan project.

## العربية

<div dir="rtl">

تعريب للعبة **ماريو بارتي سوبرستارز** على نينتندو سويتش، للإصدار **1.1.1** فقط. يستبدل النصوص الإنجليزية الأمريكية والبريطانية بالعربية: القوائم والحوارات والترجمة السفلية وتعليمات الألعاب المصغرة، مع إعادة رسم عناوين اللوحات الخمس ورسومات المواجهة.

1. فك ضغط الإصدار وثبّت **uv** إن لم يكن موجودًا.
2. استخرج **RomFS** من نسختك بعد تطبيق تحديث **1.1.1**، ثم نفّذ الأمر التالي من المجلد الذي فككت فيه الضغط. اختر المجلد الذي يحتوي على `Archive/`:

   ```console
   uv run --locked tools/install.py --romfs "D:/path/to/dumped/romfs"
   ```

   يمكنك بدلًا من ذلك تمرير مسار مجلد نسختك وتحديثها باستخدام `--nsp`. يستخدم هذا الخيار مفاتيح Eden المحلية.
3. على **Eden**: اضغط بزر الفأرة الأيمن على اللعبة، واختر **Open Mod Data Location**، ثم انسخ مجلد `dist/iTzFaisal-Arabic` كاملًا. على **Atmosphère**: انسخ مجلد `romfs` إلى `sd:/atmosphere/contents/01006FE013472000/romfs`.
4. اضبط لغة النظام على **الإنجليزية** الأمريكية أو البريطانية. لإزالة التعريب، احذف المجلد الذي نسخته.

جرّبنا القوائم والحوارات واختيار الشخصيات وشرح اللوحات وإحدى الألعاب المصغرة على Eden Nightly. لم نختبر اللعب عبر الإنترنت أو على جهاز سويتش فعليًا. بقيت الشعارات الرسمية وصور الأجزاء القديمة وأسماء فريق العمل كما هي. الحزمة لا تحتوي على ملفات اللعبة أو مفاتيحها.

</div>
