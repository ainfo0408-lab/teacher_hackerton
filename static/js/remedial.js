// AI 맞춤형 보충 자료 (교사: 미리보기·배부 / 학생: 뷰어)

function sheetHtml(content, studentName, opts = {}) {
  const showAnswers = opts.showAnswers !== false;
  const answerClass = opts.answersHidden ? 'sheet-answer hidden-answer' : 'sheet-answer';
  let html = `
    <div class="sheet-header">
      <h3>맞춤형 「${escapeHtml(content.subject || '')}」 연계 보충 학습지</h3>
      <div class="sheet-meta">
        대상: <strong>${escapeHtml(studentName)}</strong>
        · ${content.semester || ''}학기 진단 기준
        ${opts.meta ? ' · ' + opts.meta : ''}
        · 취약 영역 ${content.sections.length}개 (성취도 60% 미만)
      </div>
    </div>`;
  content.sections.forEach(sec => {
    html += `
      <div class="sheet-section">
        <div class="sheet-section-title">
          <span>${escapeHtml(sec.title)}</span>
          <span class="rate-chip">진단 성취도 ${sec.rate}%</span>
        </div>
        <div class="sheet-concept">
          <span class="concept-label">📘 개념 정리</span>${sec.concept}
        </div>
        ${sec.questions.map((q, i) => `
          <div class="sheet-q">
            <span class="sq-no">문항 ${i + 1}</span> ${q.text}
            ${showAnswers ? `<div class="${answerClass}">정답: ${q.answer}</div>` : ''}
          </div>`).join('')}
      </div>`;
  });
  return html;
}

// ────────────────────────── 교사용 ──────────────────────────
let selectedStudentId = null;

async function initTeacher() {
  const me = await api('/api/me');
  const data = await api(`/api/dashboard/class${me.class_id ? '?class_id=' + me.class_id : ''}`);
  const list = document.getElementById('remedial-student-list');
  list.innerHTML = data.students.map(s => {
    const sub = !s.attempted
      ? '미응시'
      : (s.weak_categories.length
          ? `취약 ${s.weak_categories.length}개 영역` + (s.remedial_distributed ? ' · 배부됨 ✓' : '')
          : '취약 영역 없음');
    return `
      <div class="picker-item ${!s.attempted ? 'disabled' : ''}" data-id="${s.id}"
           ${s.attempted ? `onclick="selectStudent('${s.id}')"` : ''}>
        <div>
          <div class="picker-name">${escapeHtml(s.name)}</div>
          <div class="picker-sub">${escapeHtml(s.student_number || '')} · ${sub}</div>
        </div>
        ${s.remedial_distributed ? '<span class="badge-ok">배부</span>' : ''}
      </div>`;
  }).join('');
}

async function selectStudent(userId) {
  selectedStudentId = userId;
  document.querySelectorAll('.picker-item').forEach(el =>
    el.classList.toggle('active', el.dataset.id === String(userId)));

  const body = document.getElementById('preview-body');
  const actions = document.getElementById('preview-actions');
  body.innerHTML = '<p class="muted center-note">AI가 취약 영역을 분석하여 보충 학습지를 조합하는 중...</p>';
  actions.classList.add('hidden');

  try {
    const data = await api(`/api/remedial/preview/${userId}`);
    document.getElementById('preview-title').textContent =
      `${data.student.name} 학생 보충 학습지 미리보기`;

    if (data.no_weak_area) {
      body.innerHTML = `
        <div class="center-note">
          <p style="font-size:1.05rem;font-weight:700">🎉 모든 영역 성취도가 60% 이상입니다.</p>
          <p class="muted">보충 자료가 필요하지 않은 학생입니다.</p>
        </div>`;
      return;
    }

    let html = sheetHtml(data.content, data.student.name, {
      meta: `생성 시각 ${data.content.generated_at.replace('T', ' ')}`,
    });
    if (data.already_distributed) {
      html = `<div class="distributed-note">✓ ${(data.distributed_at || '').slice(0, 16)} 에 배부 완료된 학생입니다. 다시 배부하면 최신 결과 기준으로 갱신됩니다.</div>` + html;
    }
    body.innerHTML = html;
    actions.classList.remove('hidden');
    document.getElementById('distribute-btn').textContent =
      data.already_distributed ? '다시 배부' : '학생에게 배부';
    typesetMath(body);
  } catch (e) {
    body.innerHTML = `<p class="form-error center-note">${escapeHtml(e.message)}</p>`;
  }
}

document.addEventListener('click', async (e) => {
  if (e.target.id !== 'distribute-btn') return;
  if (!selectedStudentId) return;
  const btn = e.target;
  btn.disabled = true;
  btn.textContent = '배부 중...';
  try {
    const res = await api(`/api/remedial/distribute/${selectedStudentId}`, { method: 'POST' });
    btn.textContent = '배부 완료 ✓';
    const body = document.getElementById('preview-body');
    body.insertAdjacentHTML('afterbegin',
      `<div class="distributed-note">✓ 배부되었습니다 (${res.distributed_at}). 학생의 '맞춤 보충 자료' 탭이 활성화되었습니다.</div>`);
    initTeacher(); // 목록의 배부 상태 갱신
    setTimeout(() => { btn.disabled = false; btn.textContent = '다시 배부'; }, 1500);
  } catch (err) {
    alert(err.message);
    btn.disabled = false;
    btn.textContent = '학생에게 배부';
  }
});

// ────────────────────────── 학생용 ──────────────────────────
let answersHidden = true;

async function initStudent() {
  const view = document.getElementById('remedial-view');
  try {
    const data = await api('/api/remedial/my');
    const me = await api('/api/me');
    view.innerHTML = sheetHtml(data.content, me.name, {
      meta: `배부: ${escapeHtml(data.teacher_name || '')} 선생님 · ${(data.distributed_at || '').slice(0, 16)}`,
      answersHidden: true,
    });
    document.getElementById('student-actions').classList.remove('hidden');
    typesetMath(view);
  } catch (e) {
    view.innerHTML = `
      <div class="center-note">
        <p style="font-size:1.05rem;font-weight:700">아직 배부된 보충 자료가 없습니다</p>
        <p class="muted">선생님이 맞춤 보충 자료를 배부하면 이곳에서 확인할 수 있습니다.</p>
      </div>`;
  }

  const toggleBtn = document.getElementById('toggle-answers');
  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      answersHidden = !answersHidden;
      document.querySelectorAll('.sheet-answer').forEach(el =>
        el.classList.toggle('hidden-answer', answersHidden));
      toggleBtn.textContent = answersHidden ? '정답 보기' : '정답 숨기기';
    });
  }
}

if (ROLE === 'teacher') initTeacher();
else initStudent();
