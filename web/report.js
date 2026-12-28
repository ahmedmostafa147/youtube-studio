'use strict';
// "تقرير الفيديو": vidIQ-style scorecard for one video, plus Claude's review saved from Claude Code.

let currentReport = null;

onEnter.video = (videoId) => {
  if (videoId && videoId !== currentReport?.video.id) loadReport(videoId);
};

$('#video-form').addEventListener('submit', (e) => {
  e.preventDefault();
  const url = $('#video-url').value.trim();
  if (url) loadReport(url, $('#video-keyword').value);
});

async function loadReport(url, keyword = '') {
  const box = $('#video-result');
  box.innerHTML = loading('بيجهّز تقرير الفيديو');
  try {
    const r = await api(`/api/report?url=${encodeURIComponent(url)}&keyword=${encodeURIComponent(keyword)}`);
    currentReport = r;
    box.innerHTML = renderReport(r);
    if (location.hash !== `#video/${r.video.id}`) history.replaceState(null, '', `#video/${r.video.id}`);
  } catch (err) { box.innerHTML = errorBox(err.message); }
}

const verdictOf = (s) => (s >= 80 ? 'ممتاز' : s >= 65 ? 'كويس' : s >= 45 ? 'محتاج شغل' : 'ضعيف');

function partCard(p) {
  const t = p.score == null ? '' : tone(p.score);
  const main = p.checks.find((c) => c.status !== 'pass') || p.checks[0];
  return `<details class="panel part">
    <summary>
      <span class="part-name">${esc(p.name)}</span>
      <span class="part-score ${t} num">${p.score == null ? '—' : p.score}</span>
      <div class="meter ${t === 'bad' ? 'rust' : ''}"><span style="width:${p.score || 0}%"></span></div>
      <span class="muted small">${esc(p.note || (main ? (main.status === 'pass' ? 'تمام' : main.label) : ''))}</span>
    </summary>
    ${p.checks.length ? `<div class="checks">${p.checks.map((c) => `
      <div class="check ${c.status}"><span class="mark"></span><span>${esc(c.label)}</span>${c.tip ? `<span class="tip">${esc(c.tip)}</span>` : ''}</div>`).join('')}</div>` : ''}
  </details>`;
}

function renderReview(r) {
  const rv = r.review;
  if (!rv) {
    return `<h2>رأي Claude</h2>
      <p>التقييمات اللي فوق محسوبة من غير AI. عشان رأي في تصميم الثمبنيل وعناوين ووصف مقترحين:</p>
      <ol class="notes-num">
        <li>انسخ الرسالة دي.</li>
        <li>الصقها في Claude Code بعد ما تضيف له أدوات youtube-studio (الطريقة في README).</li>
        <li>لما يقول «اتحفظ»، ارجع هنا واضغط «حدّث».</li>
      </ol>
      <div class="row-inline wrap">
        <button class="btn primary" data-copy="${esc(r.claude_prompt)}">انسخ الرسالة</button>
        <button class="btn" id="report-reload">حدّث</button>
      </div>`;
  }
  const t = tone(rv.thumbnail_score);
  return `<div class="panel-head"><h2>رأي Claude</h2><span class="muted small">${since(rv.created)}</span></div>
    <p>${esc(rv.summary)}</p>
    <div class="review-thumb"><span class="part-score ${t} num">${rv.thumbnail_score}</span>
      <div><b>الثمبنيل</b><ul class="notes">${rv.thumbnail_notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul></div></div>
    ${rv.title_ideas.length ? `<h3>عناوين مقترحة</h3><div>${rv.title_ideas.map((ti) => `
      <div class="title-opt"><span class="t">${esc(ti.title)}</span><span class="badge num">${ti.length} حرف</span>
        <span class="row-inline wrap" style="grid-column:1/-1"><button class="btn small" data-copy="${esc(ti.title)}">انسخ</button></span></div>`).join('')}</div>` : ''}
    ${rv.description ? `<div class="panel-head"><h3>وصف مقترح</h3><button class="btn small" data-copy="${esc(rv.description)}">انسخ</button></div><div class="pre">${esc(rv.description)}</div>` : ''}
    ${rv.tags.length ? `<div class="panel-head"><h3>تاجز مقترحة</h3><button class="btn small" data-copy="${esc(rv.tags.join(', '))}">انسخ الكل</button></div>
      <div class="chips">${rv.tags.map((tg) => `<button class="chip" data-copy="${esc(tg)}">${esc(tg)}</button>`).join('')}</div>` : ''}
    ${rv.fixes.length ? `<h3>أهم التعديلات</h3><ol class="notes-num">${rv.fixes.map((f) => `<li>${esc(f)}</li>`).join('')}</ol>` : ''}
    <div class="row-inline wrap"><button class="btn small" data-copy="${esc(r.claude_prompt)}">انسخ رسالة لمراجعة جديدة</button><button class="btn small" id="report-reload">حدّث</button></div>`;
}

function renderReport(r) {
  const v = r.video;
  const t = r.overall == null ? '' : tone(r.overall);
  const kwNote = r.keyword_source === 'first_tag' ? ' (اتخمنت من أول تاج)' : '';
  return `
    <div class="panel report-head">
      <a href="https://www.youtube.com/watch?v=${esc(v.id)}" target="_blank" rel="noopener"><img src="${esc(r.thumbnail?.url || v.thumbnail)}" alt=""></a>
      <div class="report-info">
        <h2>${esc(v.title)}</h2>
        <div class="muted small">${esc(r.channel.title)} · <span class="num">${fmt(v.views)}</span> مشاهدة · ${ago(v.age_days)} · ${clock(v.duration)}${v.is_short ? ' · شورت' : ''}</div>
        <form class="row-inline wrap" id="report-kw-form">
          <span class="small">الكلمة المستهدفة: <b>${esc(r.keyword || 'مش محددة')}</b><span class="muted">${kwNote}</span></span>
          <input id="report-kw" class="narrow" placeholder="غيّرها">
          <button class="btn small" type="submit">قيّم بيها</button>
        </form>
      </div>
      <div class="report-overall">
        <span class="verdict-score ${t} num">${r.overall ?? '—'}</span>
        <span class="muted small">${r.overall == null ? '' : verdictOf(r.overall)}</span>
      </div>
    </div>
    <p class="source">كل التقييمات دي محسوبة من بيانات يوتيوب للفيديو ده ولآخر 50 فيديو على القناة. «المعتاد» = الوسيط لفيديوهات القناة من نفس النوع (طويل أو شورت) اللي عمرها أسبوع أو أكتر.</p>
    <div class="parts">${Object.values(r.parts).map(partCard).join('')}</div>
    <div class="grid two">
      <div class="panel">
        <h2>أهم التصليحات</h2>
        ${r.fixes.length ? `<ol class="fixes">${r.fixes.map((f) => `
          <li><span class="badge">${esc(f.part)}</span> ${esc(f.tip)}</li>`).join('')}</ol>` : '<p class="muted small">مفيش تصليحات مهمة. الفيديو ده متظبط.</p>'}
      </div>
      <div class="panel" id="review-panel">${renderReview(r)}</div>
    </div>
    <details class="more">
      <summary>التاجز والوصف الحاليين</summary>
      <div class="more-body">
        <div class="panel-head"><h3>التاجز (${v.tags.length})</h3>${v.tags.length ? `<button class="btn small" data-copy="${esc(v.tags.join(', '))}">انسخ الكل</button>` : ''}</div>
        ${v.tags.length ? `<div class="chips">${v.tags.map((tg) => `<button class="chip" data-copy="${esc(tg)}">${esc(tg)}</button>`).join('')}</div>` : '<p class="muted small">مفيش تاجز.</p>'}
        <h3>الوصف</h3><div class="pre">${esc(v.description) || '<span class="muted">مفيش وصف.</span>'}</div>
      </div>
    </details>
    <div class="row-inline wrap">
      <button class="btn small" id="video-to-seo">عدّل العنوان والوصف في SEO</button>
      <button class="btn small" id="video-comments">حلل الكومنتات</button>
      <button class="btn small" id="video-retention" title="لفيديوهات قناتك بس، ومحتاج تربط القناة">الناس بتمشي فين؟</button>
    </div>
    <div id="video-extra"></div>`;
}

$('#video-result').addEventListener('submit', (e) => {
  if (e.target.id !== 'report-kw-form') return;
  e.preventDefault();
  loadReport(currentReport.video.id, $('#report-kw').value);
});

$('#video-result').addEventListener('click', async (e) => {
  const r = currentReport;
  if (!r) return;
  const id = e.target.id;
  if (id === 'report-reload') {
    loadReport(r.video.id, r.keyword_source === 'manual' ? r.keyword : '');
  } else if (id === 'video-to-seo') {
    fillSeoForm({ title: r.video.title, description: r.video.description, tags: r.video.tags }, r.keyword);
    location.hash = '#seo';
  } else if (id === 'video-comments') {
    const box = $('#video-extra');
    box.innerHTML = loading('بيقرا الكومنتات');
    try {
      box.innerHTML = renderComments(await api(`/api/comments?url=${r.video.id}&ai=${status.has_ai ? 1 : 0}`));
    } catch (err) { box.innerHTML = errorBox(err.message); }
  } else if (id === 'video-retention') {
    const box = $('#video-extra');
    box.innerHTML = loading();
    try {
      box.innerHTML = renderRetention(await api(`/api/retention?url=${r.video.id}`));
    } catch (err) {
      box.innerHTML = errorBox(err.message) + (err.auth ? '<p><a class="btn primary" href="/auth/login">اربط قناتك</a></p>' : '');
    }
  }
});
