// 학생: 진단평가 응시
let QUESTIONS = [];
const answers = {};

// 학기·연계 과목 안내 (3~8월=1학기 공통수학1, 9~2월=2학기 공통수학2)
api('/api/me').then(me => {
  document.getElementById('intro-subject').textContent =
    `${me.semester}학기 과목 「${me.subject}」`;
  document.getElementById('intro-scope').innerHTML =
    `총 <strong>12문항</strong> · ${me.subject} 연계 4개 영역`;
}).catch(() => {});

document.getElementById('start-btn').addEventListener('click', async () => {
  try {
    const data = await api('/api/test/questions');
    QUESTIONS = data.questions;
    renderQuestions();
    document.getElementById('test-intro').classList.add('hidden');
    document.getElementById('test-main').classList.remove('hidden');
  } catch (e) {
    if (e.data && e.data.attempted) location.href = '/dashboard';
    else alert(e.message);
  }
});

function renderQuestions() {
  const form = document.getElementById('test-form');
  form.innerHTML = QUESTIONS.map((q, idx) => {
    let body;
    if (q.options) {
      body = `<div class="q-options">` + q.options.map((opt, oi) => `
        <label class="q-option" data-qid="${q.id}" data-val="${oi + 1}">
          <input type="radio" name="q${q.id}" value="${oi + 1}">
          <span class="opt-label">${OPTION_LABELS[oi] || (oi + 1)}</span>
          <span>${opt}</span>
        </label>`).join('') + `</div>`;
    } else {
      body = `<input class="q-input" type="text" data-qid="${q.id}" placeholder="답을 입력하세요">`;
    }
    return `
      <div class="q-card" id="qcard-${q.id}">
        <div class="q-head">
          <span class="q-no">${idx + 1}</span>
          <span class="q-cat">${escapeHtml(q.category_label)}</span>
          <span class="q-tag">${escapeHtml(q.concept_tag || '')}</span>
        </div>
        <div class="q-text">${q.question_text}</div>
        ${body}
      </div>`;
  }).join('');

  form.querySelectorAll('.q-option').forEach(label => {
    label.addEventListener('click', () => {
      const qid = label.dataset.qid;
      answers[qid] = label.dataset.val;
      form.querySelectorAll(`.q-option[data-qid="${qid}"]`).forEach(l => l.classList.remove('selected'));
      label.classList.add('selected');
      updateProgress();
    });
  });
  form.querySelectorAll('.q-input').forEach(input => {
    input.addEventListener('input', () => {
      const qid = input.dataset.qid;
      if (input.value.trim()) answers[qid] = input.value.trim();
      else delete answers[qid];
      updateProgress();
    });
  });

  updateProgress();
  typesetMath(form);
}

function updateProgress() {
  const done = Object.keys(answers).length;
  const total = QUESTIONS.length;
  document.getElementById('progress-label').textContent = ` — ${done} / ${total} 문항 응답`;
  document.getElementById('progress-fill').style.width = (total ? (done / total) * 100 : 0) + '%';
}

document.getElementById('submit-btn').addEventListener('click', async () => {
  const warn = document.getElementById('unanswered-warn');
  const unanswered = QUESTIONS.filter(q => !answers[q.id]);
  if (unanswered.length) {
    const list = unanswered.map(q => QUESTIONS.indexOf(q) + 1).join(', ');
    if (!confirm(`아직 답하지 않은 문항이 있습니다 (${list}번).\n그래도 제출할까요? 미응답 문항은 오답 처리됩니다.`)) {
      warn.textContent = `미응답 문항: ${list}번`;
      warn.classList.remove('hidden');
      return;
    }
  }
  const btn = document.getElementById('submit-btn');
  btn.disabled = true;
  btn.textContent = '채점 중...';
  try {
    const result = await api('/api/test/submit', {
      method: 'POST', body: JSON.stringify({ answers }),
    });
    document.getElementById('test-main').classList.add('hidden');
    document.getElementById('done-score').textContent =
      `${result.total_score}점 / ${result.max_score}점`;
    document.getElementById('test-done').classList.remove('hidden');
    window.scrollTo(0, 0);
  } catch (e) {
    alert(e.message);
    btn.disabled = false;
    btn.textContent = '답안 제출하기';
  }
});
