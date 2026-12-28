![YouTube Studio](docs/banner.jpg)

# YouTube Studio

A free, open-source alternative to vidIQ and TubeBuddy that runs on your own computer. No subscription, no server. The interface is in Arabic.

[Download v1.1.0](https://github.com/ahmedmostafa147/youtube-studio/releases/tag/v1.1.0) · [Run it](#run-it) · [Use it from Claude Code](#use-it-from-claude-code-mcp) · [الشرح بالعربي](#العربية)

## Features

| Page | What it does | YouTube quota cost |
| --- | --- | --- |
| Ideas | Hourly checks for new competitor uploads, videos taking off and niche videos entering trending. AI daily ideas, a video planner, and trending videos in your region | About 3 units per competitor per hour while open |
| Keywords | Live autocomplete, a 0–100 score for demand against competition, most-used tags, and the top 25 results | Autocomplete is free, an analysis is about 102 |
| AI writing | Titles ranked by an SEO check, description and tags, script outline, and chapters from an `.srt` transcript | None (uses the Claude API) |
| Thumbnails | Preview at real sizes and next to competitors' videos, contrast check, AI review | None |
| SEO | Scores your title, description and tags as you type, and flags words that can limit ads | None |
| Video report | A score out of 100 for any video, with a score for its title, description, tags, thumbnail, views and engagement, and fixes ranked by impact. Also comment insights, and retention for your own videos | About 4, comments about 3 |
| Competitors | Compares your channel with others, finds their outlier videos, and shows which weekday and hour perform best | About 3 per channel |
| My channel | Recent videos with views per hour, channel audit, milestones, earnings estimate, full metadata backup. Once linked: the search terms that brought viewers, traffic sources and audience | Low, Analytics has its own quota |
| Edit channel | Bulk edits, title and description templates, translations, scheduled changes, A/B rotation, playlists, comment replies, and a log with one-click undo | 50 per change |
| Search ranks | A video's rank for each of its tags, daily tracking for the keywords you choose, and brand-mention alerts | 100 per keyword |

Google's free quota is 10,000 units a day, which is about 90 keyword analyses.

## Run it

**Windows**

1. Install [Python](https://www.python.org/downloads/) 3.11 or newer and tick "Add Python to PATH".
2. Download **Source code (zip)** from the [latest release](https://github.com/ahmedmostafa147/youtube-studio/releases/latest) and extract it.
3. Double-click `run.bat`. The first run installs the libraries, then opens `http://127.0.0.1:8765` in your browser.

**macOS / Linux** (not tested yet)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python run.py
```

Then open the **Settings** page (الإعدادات) and add your own free keys from [Google Cloud](https://console.cloud.google.com/):

- **YouTube Data API key:** enough for keywords, competitors and video analysis.
- **OAuth client ID and secret** (Desktop app type): for the "My channel" page. Access is read-only unless you turn editing on.

Keys are saved in `.env` on your machine. AI writing inside the dashboard also needs a Claude API key. From Claude Code it does not.

The default region is Egypt and the default language is Arabic. You can change both in Settings.

## Use it from Claude Code (MCP)

The same features are available as MCP tools, such as `analyze_keyword`, `video_report`, `seo_check`, `competitor_outliers` and `my_search_terms`. After running `run.bat` once:

```bash
claude mcp add youtube-studio -- "<repo>/.venv/Scripts/python.exe" "<repo>/mcp_server.py"
```

The dashboard and the MCP server share the same keys and data. Link your channel from the dashboard to use the `my_*` tools.

Tools that change your channel, such as `edit_video` and `bulk_edit_apply`, only return a preview unless they are called with `confirm=true`.

## Editing your channel is off by default

The app only reads until you tick "allow editing" in Settings and link the channel again, which adds the `youtube.force-ssl` scope. After that:

- Every edit starts with a preview, and nothing changes until you pick the videos and press apply. Comment replies are posted only when you press send on each one.
- The video is read again right before writing, and the old value is kept in the log so you can undo it.
- Scheduled changes and A/B switches run from the hourly check, so they happen within an hour of their time and only while the dashboard is running.
- A/B rotation shows one version after another and compares the Analytics numbers. YouTube's own Test & Compare splits viewers at the same time and is more accurate, so use it if your channel has it.
- Turning editing off stops all writes immediately.

## How the scores work

- **Demand:** how fast the top 10 results gain views, and how early autocomplete suggests the phrase.
- **Competition:** the size of the channels in the top 10, and how many of them use the phrase in the title.
- **Outlier:** a video's views divided by its channel's usual (the median of its recent videos of the same type).

vidIQ's search volume comes from its own user data, which no public API provides. Use these scores to compare keywords with each other, not as real search counts.

## Tests

`tests/run_phase2.py` runs against fake YouTube, Analytics and Claude responses, with no network and a temporary data folder:

```bash
.venv/Scripts/python.exe tests/run_phase2.py
.venv/Scripts/python.exe tests/run_report.py
```

**Stack:** Python, FastAPI, SQLite, plain HTML/CSS/JS. No build step.

## License

[MIT](LICENSE)

---

## العربية

أداة يوتيوب مجانية ومفتوحة المصدر، بديلة لـ vidIQ و TubeBuddy. بتشتغل على جهازك، من غير اشتراك ومن غير سيرفر.

### المميزات

| الصفحة | بتعمل إيه | التكلفة من الـ quota |
| --- | --- | --- |
| الأفكار | تنبيهات لما منافس ينزّل فيديو أو فيديو يفرقع أو حاجة في مجالك تدخل الترند، وأفكار يومية بالـ AI، ومخطط للفيديوهات الجاية، والترند في بلدك | حوالي 3 لكل منافس في الساعة وهو مفتوح |
| الكلمات المفتاحية | اقتراحات البحث وإنت بتكتب، وتقييم للطلب والمنافسة، والتاجز الأكتر استخدامًا، وأول 25 نتيجة | الاقتراحات مجانية، والتحليل حوالي 102 |
| الكتابة بالـ AI | عناوين، ووصف وتاجز، وسكريبت، و Chapters من الترانسكريبت، بصوت قناتك | مجاني من الـ quota (بيتحاسب على Claude API) |
| الثمبنيل | معاينة الثمبنيل بأحجامه الحقيقية وجنب فيديوهات المنافسين، وفحص التباين، وتقييم بالـ AI | مجاني |
| SEO | فحص العنوان والوصف والتاجز وإنت بتكتب، وترتيب التاجز وقوايم محفوظة، وفحص الكلمات اللي بتقلل الإعلانات | مجاني |
| تقرير الفيديو | تقييم من 100 لأي فيديو، وتقييم لوحده للعنوان والوصف والتاجز والثمبنيل والمشاهدات والتفاعل مقارنة بالمعتاد لقناته، وأهم التصليحات بالترتيب. ومعاه تحليل الكومنتات، والاحتفاظ (لفيديوهاتك) | حوالي 4، والكومنتات حوالي 3 |
| المنافسين | مقارنة قناتك بالمنافسين، والفيديوهات اللي فرقعت مع المشاهدات في الساعة، وأحسن وقت للنشر | حوالي 3 لكل قناة |
| قناتي | آخر فيديوهاتك ومشاهداتها في الساعة، وفحص صحة القناة، والأهداف، والأرباح التقديرية، ونسخة احتياطية. وبعد الربط: الكلمات اللي الناس بحثت بيها ووصلتلك، ومصادر المشاهدات، والجمهور | قليلة، و Analytics ليها quota منفصلة |
| تعديل القناة | تعديل جماعي (دوّر واستبدل، أو ضيف سطر في أول/آخر الوصف أو العنوان)، وقوالب للعنوان والوصف والتاجز، وترجمة العنوان والوصف للغات تانية، وتغييرات في ميعاد (عنوان، وصف، ثمبنيل، إخفاء الفيديو)، واختبار A/B بالتبديل، وإضافة وترتيب قوايم التشغيل، والرد على الكومنتات بردود جاهزة أو مسودات بالـ AI، وسجل لكل تعديل مع زرار «رجّع» | المعاينة ببلاش تقريبًا، وكل تعديل 50 |
| ترتيبك في البحث | ترتيب الفيديو في البحث لكل تاج، ومتابعة ترتيبك يوميًا لكلمات بتختارها، وتنبيه لما حد يذكر اسم قناتك | 100 لكل كلمة (والمتابعة 100 لكل كلمة في اليوم) |

الكتابة بالـ AI من الداشبورد محتاجة Claude API key. من Claude Code مش محتاجاه: Claude بيكتب بنفسه وبيستخدم أدوات البرنامج.

الـ quota المجانية من جوجل 10,000 وحدة في اليوم، يعني حوالي 90 تحليل كلمة في اليوم. بتتجدد حوالي الساعة 10 الصبح بتوقيت مصر.

#### التعديل على القناة (مقفول افتراضيًا)

البرنامج بيقرأ بس لحد ما تفعّل «اسمح للبرنامج يعدّل على قناتك» من الإعدادات وتربط القناة تاني. ساعتها جوجل بتطلب صلاحية `youtube.force-ssl` (تعديل العناوين والوصف والثمبنيل والظهور وقوايم التشغيل والرد على الكومنتات). وبعد كده:

- كل تعديل بيبدأ بمعاينة، ومفيش حاجة بتتغيّر غير لما تختار الفيديوهات بنفسك وتدوس تطبيق. الردود على الكومنتات مش بتتبعت غير لما تدوس «ابعت» على كل رد.
- الفيديو بيتقري تاني قبل التعديل مباشرة، والقيمة القديمة بتتحفظ في «السجل» عشان ترجّعها بزرار (والثمبنيل القديم بيتحفظ نسخة منه).
- التغييرات المجدولة واختبارات A/B بتتنفذ من الفحص اللي بيحصل كل ساعة، يعني في خلال ساعة من الميعاد وبس لو الداشبورد شغال.
- اختبار A/B هنا بيبدّل النسخ ورا بعض كل كام يوم ويقارن أرقام Analytics. لو قناتك عندها «Test & Compare» في YouTube Studio استخدمه الأول، لأنه بيقسم المشاهدين في نفس الوقت وأدق.
- لو قفلت التعديل تاني من الإعدادات، كل التعديلات بتتوقف فورًا.

### التشغيل على ويندوز

1. سطّب [Python](https://www.python.org/downloads/) (3.11 أو أحدث)، وعلّم على «Add Python to PATH» وإنت بتسطّب.
2. نزّل المشروع: زرار **Code** الأخضر ← **Download ZIP**، وفك الضغط.
3. دبل كليك على `run.bat`. أول مرة بيسطّب المكتبات لوحده، وبعدين بيفتح `http://127.0.0.1:8765` في المتصفح.
4. روح لصفحة **الإعدادات** جوه البرنامج وحط المفاتيح. الخطوات مكتوبة هناك وبتاخد حوالي 10 دقايق مرة واحدة.

على ماك أو لينكس:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python run.py
```

### المفاتيح (مجانية)

كل واحد بيستخدم مفاتيحه هو من [Google Cloud](https://console.cloud.google.com/):

- **YouTube API key:** كفاية للكلمات والمنافسين وتحليل الفيديو.
- **OAuth Client ID و Secret** (نوع Desktop app): عشان صفحة «قناتي». الصلاحية قراءة فقط، إلا لو فعّلت التعديل من الإعدادات.

المفاتيح بتتحفظ في ملف `.env` على جهازك، ومش بتتبعت لأي حد غير جوجل.

### الاستخدام من Claude Code

نفس المميزات متاحة كأدوات (MCP) جوه Claude Code، فتقدر تقوله مثلًا «حلل كلمة شرح Claude وقارنها بشرح ChatGPT» أو «إيه الكلمات اللي الناس بحثت بيها ووصلت لقناتي الشهر ده». من فولدر مشروعك:

```bash
claude mcp add youtube-studio -- "<مكان المشروع>/.venv/Scripts/python.exe" "<مكان المشروع>/mcp_server.py"
```

لازم تشغّل `run.bat` مرة الأول عشان المكتبات تتسطّب، وتربط قناتك من الداشبورد لو عاوز أدوات «قناتي». الداشبورد والـ MCP بيستخدموا نفس المفاتيح ونفس البيانات.

أدوات التعديل من Claude Code (زي `edit_video` و `bulk_edit_apply` و `save_localizations` و `reply_to_comment`) بتعمل معاينة بس، ومش بتغيّر حاجة غير لو اتنادت بـ `confirm=true` بعد ما توافق إنت على المعاينة.

### الاختبارات

اختبارات المرحلة التانية بتشتغل على داتا وهمية (من غير نت ومن غير ما تلمس بياناتك):

```bash
.venv/Scripts/python.exe tests/run_phase2.py
.venv/Scripts/python.exe tests/run_report.py
```

### إزاي الأرقام بتتحسب

- **الطلب:** سرعة مشاهدات أول 10 نتايج (مشاهدة في اليوم)، وأد إيه يوتيوب بيقترح الجملة بدري وإنت بتكتبها.
- **المنافسة:** حجم القنوات اللي في أول 10 نتايج، وكام واحد فيهم حاطط الكلمة في العنوان.
- **Outlier:** مشاهدات الفيديو ÷ المعتاد لقناته (الوسيط لآخر فيديوهاتها من نفس النوع).

vidIQ عنده رقم «حجم البحث» من داتا ملايين اليوزرز، وده مش موجود في أي API. أرقام الأداة دي تقدير بيقارن الكلمات ببعض، مش رقم بحث حقيقي.

الدولة واللغة الافتراضيين مصر والعربي، وتقدر تغيّرهم من الإعدادات.
