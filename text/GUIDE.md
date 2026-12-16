# Mario Party Superstars -> Arabic: translation guide

Game: a family party game (Nintendo Switch, 2021). Up to 4 players (Mario and friends) move around classic Nintendo 64
board maps rolling dice, collecting coins and Stars, using items, and playing 100 short minigames from the series'
history. Modes: Mario Party (boards), Mt. Minigames (minigame-only modes), online play, a collection/records room
(Data House / Party Room pages, stickers, music). Audience: families and kids.
Register: fluent, natural Modern Standard Arabic as in a high-quality Nintendo localization, not literal.
Tone: light, playful and energetic. Rewrite puns and jokes so they work in Arabic. Hosts are cheerful.
Keep UI strings short: they must fit small menu boxes and buttons.
This guide continues the style of our Super Mario Party Jamboree Arabic translation: same names and terms.

## Characters (voice and grammatical gender)
Koopa Troopa = كوبا تروبا (male): friendly, slightly nervous guide who opens the adventure.
Toad = تود (male): cheerful board host, explains rules, announces events.
Toadette = تودت (female): runs the Star Exchange ("Star Exchange" = محطة النجمة), bubbly.
Bowser = باوزر (male): boastful, gruff villain; Bowser Jr. = باوزر جونيور (male): bratty kid.
Koopa Kid / Baby Bowser style minions: playful troublemakers. Boo = بو (sly), Chain Chomp = تشين تشومب,
Mr. I = مستر آي, Cheep Chomp = تشيب تشومب, Kamek = كاميك (scheming), Lakitu = لاكيتو.
Announcer lines in Mt. Minigames (hsmm*/hsmmet) are an excited MC.
The player is addressed in the masculine singular (generic) and the group in the masculine plural (أنتم/لنبدأ).
Runtime names (`[0]` in the red name colour) can be any character, male or female: prefer neutral constructions
(e.g. "الدور على [0]!" not "حان دوره"; "[0] في المركز الأول" not "فاز [0]") or masculine generic. Never mix genders in one line.

## Writing rules
- NO tashkeel (no shadda, no fatha...) except tanween fath where natural (حقًا، شكرًا، جدًا). No kashida/tatweel.
  No emoji. No RLM/LRM or other invisible marks.
- Arabic punctuation ، ؛ ؟ . Western digits 0-9. Ellipsis "...". Exclamation "!".
- Write in normal logical order. The build tool does shaping and right-to-left reordering.
- Button names (A, B, X, Y, L, R, ZL, ZR, +, -) stay Latin. Imperatives for instructions: اضغط، اختر، استخدم، حرك.
- Credits (hsmn_ED): people and company names stay in Latin letters unchanged; translate job titles / section headings only.
- Development leftovers ("Dummy", "TEST", font charset strings) and token-only entries: copy unchanged.
- Units: yd. = ياردة (EU entries use m = م). pts. = نقطة. Rank suffixes 1st/2nd/3rd/4th = الأول/الثاني/الثالث/الرابع.

## Format rules (checked by tools/check_ar.py)
- `\n` is a line break. Arabic must have NO MORE lines than the English, and no line longer than the longest English
  line of that entry (min. 16 characters, +10% allowed). Balance multi-line entries. Text is NOT auto-wrapped.
- Keep every token EXACTLY (same tokens, same count, same values):
  - `[0]` `[1]` `[2]`...: replaced by the game at runtime. In the red colour `{c:ff3502ff}[0]...` it is a player /
    character name; otherwise usually a number (coins, turns, wins, points, record digits like `[0].[1]`).
    Place each one where Arabic grammar needs it. Keep number groups like `[0].[1]`, `[1]/[2]`, `[0]-[1]` intact.
  - `{c:XXXXXXXX}` text colour. They come in pairs: the first colours the following words, the next one resets it.
    Wrap the matching Arabic words, e.g. `{c:ff3502ff}[0]{c:000000ff} {c:110c1dff}يبدأ أولًا.{c:000000ff}`.
    Keep the ORDER of the colour tokens exactly as in English (the checker enforces it). `{c:110c1dff}` and
    `{c:ffffffff}` are the normal text colours; `{c:ff3502ff}`, `{c:ffdf00ff}` etc. highlight names/terms.
  - `{s:XXXX}` text size, `{f:XXXX}` font switch: keep them around the same words as in English, in the same order.
  - `{w:XXXX}` dialogue pacing (pause / text speed): keep each one at the equivalent point of the sentence.
  - `{i:e020}` = coin icon, `{i:e021}` = Star icon, `{i:e023}` = heart, `{i:e000}`=A, `{i:e001}`=B, `{i:e002}`=X,
    `{i:e003}`=Y, `{i:e004}`..`{i:e00d}` = lettered buttons (A B X Y L R ZL ZR SL SR), `{i:e00e}`=+, `{i:e00f}`=-,
    `{i:e015}` = control stick, `{i:e016}`..`{i:e01d}` = directions / D-pad, `{i:e024}`..`{i:e029}` = stick directions.
    Keep each icon next to the Arabic word/action it belongs to: `{i:e000} اضرب`, `اجمع {i:e020} العملات`,
    `اضغط {i:e008}/{i:e009}`. "{i:e020} coins" -> "{i:e020} عملات" (icon kept with the word).
  - `{p:coin|coins}` picks singular|plural from the number before it. Translate both forms: `{p:عملة|عملات}`.
    Keep exactly two forms. (`[0] {p:win|wins}` -> `[0] {p:فوز|انتصارات}`, `[0] {p:time|times}` -> `[0] {p:مرة|مرات}`.)
  - An ideographic space (U+3000 "　") between two UI hints must stay.
- Entries that are only tokens or numbers -> copy unchanged.

## Glossary (use consistently; names are fixed in text/glossary_names.json)
| English | Arabic |
|---|---|
| Mario Party Superstars | ماريو بارتي سوبرستارز |
| Mario Party | ماريو بارتي |
| Super Star (the winner title) | النجمة الخارقة |
| Star / Stars | نجمة / نجوم |
| Coin / coins | عملة / عملات |
| Bonus Star | نجمة المكافأة |
| Star Exchange | محطة النجمة |
| Board / Space | لوحة / خانة |
| Blue / Red / Event / Item / Lucky / Bowser / VS / Chance Time Space | الخانة الزرقاء / الحمراء / خانة الحدث / خانة الأدوات / خانة الحظ / خانة باوزر / خانة المواجهة / خانة وقت الفرصة |
| Chance Time | وقت الفرصة |
| Item / Item Shop / Item Bag | أداة / متجر الأدوات / حقيبة الأدوات |
| Dice Block / Custom Dice Block | مكعب النرد / مكعب النرد المخصص |
| Mushroom / Golden Mushroom | فطر / الفطر الذهبي |
| Skeleton Key / Golden Pipe / Boo Bell | المفتاح الهيكلي / الأنبوب الذهبي / جرس بو |
| Minigame | لعبة مصغرة / ألعاب مصغرة |
| Free-for-All / 1 vs. 3 / 2 vs. 2 / Duel / Battle / Coin Battle | الكل ضد الكل / 1 ضد 3 / 2 ضد 2 / مبارزة / معركة / معركة العملات |
| Turn / Last Five Turns / Round | دور / الأدوار الخمسة الأخيرة / جولة |
| Mt. Minigames | جبل الألعاب المصغرة |
| Mariothon / Online Mariothon | ماريوثون / ماريوثون عبر الإنترنت |
| Yoshi's Tropical Island | جزيرة يوشي الاستوائية |
| Space Land | أرض الفضاء |
| Peach's Birthday Cake | كعكة عيد ميلاد بيتش |
| Woody Woods | غابة وودي |
| Horror Land | أرض الرعب |
| Koopa Bank | بنك كوبا |
| Mario Party Card / Party Room / Data House | بطاقة ماريو بارتي / غرفة الحفلة / بيت البيانات |
| Sticker / Stamp | ملصق |
| Mario Party Lv. / Level | مستوى ماريو بارتي / المستوى |
| CPU | الكمبيوتر |
| Joy-Con / Nintendo Switch / Nintendo Switch Online / Nintendo Account | جوي-كون / نينتندو سويتش / نينتندو سويتش أونلاين / حساب نينتندو |
| Offline / Local / Online Play | اللعب دون اتصال / اللعب المحلي / اللعب عبر الإنترنت |
| Room / Passcode / Friend | غرفة / رمز المرور / صديق |
Characters: Mario ماريو | Luigi لويجي | Peach بيتش | Daisy ديزي | Wario واريو | Waluigi والويجي | Yoshi يوشي |
Rosalina روزالينا | Donkey Kong دونكي كونغ | Birdo بيردو | Toad تود | Toadette تودت | Bowser باوزر | Bowser Jr. باوزر جونيور |
Goomba غومبا | Shy Guy شاي غاي | Koopa Troopa كوبا تروبا | Koopa Paratroopa كوبا باراتروبا | Monty Mole مونتي مول | Boo بو |
King Boo الملك بو | Lakitu لاكيتو | Kamek كاميك | Thwomp ثوومب | Whomp ووومب | Chain Chomp تشين تشومب | Bullet Bill بوليت بيل |
Blooper بلوبر | Hammer Bro هامر برو | Bob-omb بوب-أومب | Piranha Plant نبتة البيرانا | Petey Piranha بيتي بيرانا | Cheep Cheep تشيب تشيب |
Spiny Egg بيضة سبايني | Fly Guy فلاي غاي | Swoop سووب | Penguin بطريق | Buzzy Beetle بازي بيتل | Urchin قنفذ البحر | Pokey بوكي |
Mr. I مستر آي | Peepa بيبا | Snifit سنيفت | Galoomba غالومبا | Ukiki أوكيكي | Huckit Crab سلطعون هاكيت | Baby Penguin بطريق صغير
Decided in earlier chunks (use the same): P1/P[0] stays Latin (P[0]) | CPU [0] = الكمبيوتر [0] | [0] pts. = [0] نقطة |
Score Attack = تحدي النقاط | Bonus Minigame(s) = لعبة المكافأة / ألعاب المكافأة | Minigame Pack = حزمة الألعاب |
course (Mt. Minigames) = مسار | Stage [0] = المرحلة [0] | Lv. [0] = المستوى [0] | Turn [0]/[1] = الدور [0]/[1] |
[0] turns left = تبقى [0] أدوار | Final turn! = الدور الأخير! | Practice Time! = وقت التدريب! | Ready! = جاهز! |
GO! = انطلق! | FINISH! = انتهى! | Win!/Wins! = فوز! | Tie! = تعادل! | Perfect! = مثالي! | Too Bad! = للأسف! |
Match Point = نقطة الحسم | View Board = عرض اللوحة | Hit (button) = اضرب | Mash {i:e000} = {i:e000} بسرعة |
Hold {i:e000} = {i:e000} مطولًا | Global Ranking/Online Ranking = الترتيب العالمي | Handicap = الأفضلية |
Room ID = رقم الغرفة | Encyclopedia = الموسوعة | Staff Credits = قائمة فريق العمل | Mushroom Kingdom = مملكة الفطر |
Mega Mushroom = الفطر العملاق | Mini Stars = النجوم الصغيرة | Village Square = ساحة القرية | roulette = عجلة الحظ |
deposit (Koopa Bank) = إيداع | Skill Grade = تقييم المهارة | win streak = سلسلة الانتصارات | vs. = ضد.
UI words: Start=ابدأ, Continue=متابعة, Options=الخيارات, Settings=الإعدادات, Back=رجوع, Exit/Quit=خروج, Yes=نعم, No=لا,
OK=موافق, Cancel=إلغاء, Confirm=تأكيد, Select=اختيار, Save=حفظ, Easy=سهل, Normal=عادي, Hard=صعب, Master=أستاذ,
Difficulty=الصعوبة, Rules=القواعد, Controls=التحكم, How to Play=طريقة اللعب, Practice=تدريب, Results=النتائج,
Ranking=الترتيب, Record=الرقم القياسي, New Record!=رقم قياسي جديد!, Save Data=بيانات الحفظ, ON/OFF=تشغيل/إيقاف, Skip=تخطي.
Proper names of minigames, items, events and modes: translate meaningfully and playfully when the English name is
descriptive or a pun; transliterate character names. Once a name is in glossary_names.json, use it everywhere.
