// 결과 대시보드 (교사/학생 공용 스크립트)
let classBarChart = null;
let radarChart = null;

// ────────────────────────── 교사용 ──────────────────────────
async function initTeacher() {
  const [classes, me] = await Promise.all([api('/api/admin/classes'), api('/api/me')]);
  const classSel = document.getElementById('class-select');
  const semSel = document.getElementById('semester-select');
  semSel.value = String(me.semester); // 기본값: 현재 학기
  classSel.innerHTML = classes.map(c =>
    `<option value="${c.id}" ${c.id === me.class_id ? 'selected' : ''}>
       ${c.grade}학년 ${c.class_number}반 (학생 ${c.student_count}명)</option>`).join('');
  const reload = () => loadClass(classSel.value, semSel.value);
  classSel.addEventListener('change', reload);
  semSel.addEventListener('change', reload);
  if (classes.length) reload();
}

async function loadClass(classId, semester) {
  const data = await api(`/api/dashboard/class?class_id=${encodeURIComponent(classId)}&semester=${semester}`);

  // 바 차트: 취약(60% 미만) 영역은 붉게
  const labels = data.class_stats.map(s => s.label.split(' (')[0]);
  const rates = data.class_stats.map(s => s.rate);
  const colors = data.class_stats.map(s => s.weak ? '#e03131' : '#3b5bdb');
  if (classBarChart) classBarChart.destroy();
  classBarChart = new Chart(document.getElementById('class-bar-chart'), {
    type: 'bar',
    data: {
      labels,
      datasets: [{ label: '평균 정답률(%)', data: rates, backgroundColor: colors, borderRadius: 8 }],
    },
    options: {
      scales: { y: { min: 0, max: 100, ticks: { callback: v => v + '%' } } },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: ctx => ` 평균 정답률 ${ctx.parsed.y}%` } },
      },
    },
  });

  document.getElementById('attempt-summary').textContent =
    `${data.class.label} · ${data.semester}학기(${data.subject}) · 응시 ${data.attempted_count} / ${data.students.length}명`;

  const tbody = document.querySelector('#student-table tbody');
  tbody.innerHTML = data.students.map(s => {
    const score = s.attempted
      ? `<span class="${s.total_score / s.max_score < 0.6 ? 'score-low' : 'score-strong'}">${s.total_score}/${s.max_score}</span>`
      : '<span class="muted">-</span>';
    const weak = s.attempted
      ? (s.weak_categories.length
          ? s.weak_categories.map(w => `<span class="badge-weak">${w.split(' (')[0]}</span>`).join('')
          : '<span class="badge-ok">없음</span>')
      : '<span class="muted">-</span>';
    return `
      <tr class="${s.attempted ? 'clickable' : ''}" ${s.attempted ? `onclick="openStudentModal('${s.id}', ${data.semester})"` : ''}>
        <td>${escapeHtml(s.student_number || '-')}</td>
        <td>${escapeHtml(s.name)}</td>
        <td>${s.attempted ? '<span class="badge-ok">응시</span>' : '<span class="muted">미응시</span>'}</td>
        <td>${score}</td>
        <td>${weak}</td>
        <td>${s.remedial_distributed ? '<span class="badge-ok">배부됨</span>' : '<span class="muted">-</span>'}</td>
      </tr>`;
  }).join('');
}

async function openStudentModal(userId, semester) {
  const data = await api(`/api/dashboard/student/${encodeURIComponent(userId)}?semester=${semester}`);
  const a = data.analysis;
  document.getElementById('modal-title').textContent =
    `${data.student.name} (${data.student.student_number || ''}) — ${data.semester}학기 ${data.subject} 연계 분석`;

  const body = document.getElementById('modal-body');
  body.innerHTML = `
    <p><strong>총점:</strong> ${a.total_score} / ${a.max_score}점
       <span class="muted">(${(a.submitted_at || '').slice(0, 16)})</span></p>
    <div style="max-width:420px;margin:0 auto"><canvas id="modal-radar"></canvas></div>
    <h3 style="font-size:.95rem">영역별 성취도</h3>
    <div>${a.categories.map(c => catBarHtml(c)).join('')}</div>
    <h3 style="font-size:.95rem">문항별 정오답</h3>
    ${answerGridHtml(a.details, 'modal')}
  `;
  document.getElementById('student-modal').classList.remove('hidden');
  drawRadar('modal-radar', a.categories);
  typesetMath(body);
}

function closeModal() {
  document.getElementById('student-modal').classList.add('hidden');
}

// ────────────────────────── 학생용 ──────────────────────────
async function initStudent() {
  const me = await api('/api/me');
  document.getElementById('semester-chip').textContent =
    `${me.semester}학기 · ${me.subject} 연계`;
  if (!me.remedial_available) {
    const nav = document.getElementById('nav-remedial');
    if (nav) { nav.classList.add('disabled'); nav.title = '교사가 배부하면 활성화됩니다'; }
  }
  if (!me.attempted) {
    document.getElementById('not-attempted').classList.remove('hidden');
    return;
  }
  const data = await api(`/api/dashboard/student/${encodeURIComponent(me.id)}`);
  const a = data.analysis;
  document.getElementById('student-result').classList.remove('hidden');
  document.getElementById('my-score').textContent = `${a.total_score} / ${a.max_score}점`;

  drawRadar('radar-chart', a.categories);

  const weak = a.categories.filter(c => c.weak);
  if (weak.length) {
    const banner = document.getElementById('weak-banner');
    banner.innerHTML = `⚠ 취약 영역: ${weak.map(c => c.label.split(' (')[0]).join(', ')}
      <span class="muted">— 선생님이 ${data.subject} 맞춤 보충 자료를 배부하면 학습할 수 있어요.</span>`;
    banner.classList.remove('hidden');
  }

  document.getElementById('category-bars').innerHTML =
    a.categories.map(c => catBarHtml(c)).join('');

  renderAnswerGrid(a.details);
}

// ────────────────────────── 공용 렌더링 ──────────────────────────
function catBarHtml(c) {
  return `
    <div class="cat-bar-row">
      <div class="cat-bar-head">
        <span>${escapeHtml(c.label)} <span class="muted">(${c.correct}/${c.total})</span>
          ${c.weak ? '<span class="badge-weak">취약</span>' : ''}</span>
        <span class="rate" style="color:${c.weak ? '#e03131' : '#3b5bdb'}">${c.rate}%</span>
      </div>
      <div class="cat-bar-track"><div class="cat-bar-fill ${c.weak ? 'weak' : ''}" style="width:${c.rate}%"></div></div>
    </div>`;
}

function drawRadar(canvasId, categories) {
  const el = document.getElementById(canvasId);
  if (!el) return;
  const chart = new Chart(el, {
    type: 'radar',
    data: {
      labels: categories.map(c => c.label.split(' (')[0]),
      datasets: [{
        label: '성취도(%)',
        data: categories.map(c => c.rate),
        backgroundColor: 'rgba(59, 91, 219, .18)',
        borderColor: '#3b5bdb',
        pointBackgroundColor: categories.map(c => c.weak ? '#e03131' : '#3b5bdb'),
        pointRadius: 5,
      }],
    },
    options: {
      scales: { r: { min: 0, max: 100, ticks: { stepSize: 25 } } },
      plugins: { legend: { display: false } },
    },
  });
  if (canvasId === 'radar-chart') radarChart = chart;
  return chart;
}

function answerGridHtml(details, prefix) {
  const cells = details.map(d => `
    <div class="answer-cell ${d.is_correct ? 'correct' : 'wrong'}"
         onclick="showAnswerDetail('${prefix}', ${d.no})" id="${prefix}-cell-${d.no}"
         title="${escapeHtml(d.category_label)}">${d.no}</div>`).join('');
  window[`__details_${prefix}`] = details;
  return `<div class="answer-grid">${cells}</div><div id="${prefix}-answer-detail"></div>`;
}

function renderAnswerGrid(details) {
  document.getElementById('answer-grid').innerHTML = details.map(d => `
    <div class="answer-cell ${d.is_correct ? 'correct' : 'wrong'}"
         onclick="showAnswerDetail('main', ${d.no})" id="main-cell-${d.no}"
         title="${escapeHtml(d.category_label)}">${d.no}</div>`).join('');
  window['__details_main'] = details;
}

function showAnswerDetail(prefix, no) {
  const details = window[`__details_${prefix}`];
  const d = details.find(x => x.no === no);
  if (!d) return;
  document.querySelectorAll(`[id^="${prefix}-cell-"]`).forEach(c => c.classList.remove('active'));
  document.getElementById(`${prefix}-cell-${no}`).classList.add('active');

  const target = prefix === 'main'
    ? document.getElementById('answer-detail')
    : document.getElementById(`${prefix}-answer-detail`);

  const fmt = (v) => {
    if (!v) return '<span class="muted">미응답</span>';
    if (d.options && /^[1-5]$/.test(v)) return `${OPTION_LABELS[v - 1]} ${d.options[v - 1]}`;
    return v;
  };
  target.innerHTML = `
    <div class="answer-detail-card">
      <div class="ad-status ${d.is_correct ? 'ok' : 'no'}">${d.no}번 — ${d.is_correct ? '정답 ✓' : '오답 ✗'}</div>
      <div class="muted" style="font-size:.8rem">${escapeHtml(d.category_label)} · ${escapeHtml(d.concept_tag || '')}</div>
      <div class="ad-row" style="margin-top:10px">${d.question_text}</div>
      <div class="ad-row"><span class="lbl">제출한 답</span> ${fmt(d.student_answer)}</div>
      <div class="ad-row"><span class="lbl">정답</span> ${fmt(d.correct_answer)}</div>
    </div>`;
  typesetMath(target);
}

// ────────────────────────── 초기화 ──────────────────────────
if (ROLE === 'teacher') initTeacher();
else initStudent();
