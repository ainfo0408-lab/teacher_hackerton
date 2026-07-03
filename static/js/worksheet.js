// 단원별 학습지 제작 (교사 전용)
// 왼쪽에서 단원별 개념·예제를 보고 문제를 클릭해 담으면, 오른쪽 '내 학습지'에
// 순서대로 쌓이고 순서 조정·삭제 후 인쇄(PDF 저장)할 수 있다.

let unitsData = [];                 // 현재 학기의 단원 목록
let activeCategory = null;          // 왼쪽에 펼쳐진 단원
const problemIndex = {};            // id → {problem, unitLabel} (학기 전환해도 유지)
let selected = [];                  // 담긴 문제 id 배열 (순서 = 학습지 순서)

const unitTabsEl = document.getElementById('ws-unit-tabs');
const unitBodyEl = document.getElementById('ws-unit-body');
const selectedEl = document.getElementById('ws-selected');
const countEl = document.getElementById('ws-count');
const printBtn = document.getElementById('ws-print-btn');

async function loadUnits(semester) {
  unitBodyEl.innerHTML = '<p class="muted center-note">불러오는 중...</p>';
  const data = await api(`/api/worksheet/units?semester=${semester}`);
  unitsData = data.units;
  unitsData.forEach(u => u.problems.forEach(p => {
    problemIndex[p.id] = { problem: p, unitLabel: u.label, unitTitle: u.title };
  }));
  activeCategory = unitsData[0].category;
  renderUnitTabs();
  renderUnit();
}

function renderUnitTabs() {
  unitTabsEl.innerHTML = unitsData.map(u => `
    <button class="ws-tab ${u.category === activeCategory ? 'active' : ''}"
            onclick="switchUnit('${u.category}')">${escapeHtml(u.label)}</button>`).join('');
}

function switchUnit(cat) {
  activeCategory = cat;
  renderUnitTabs();
  renderUnit();
}

function renderUnit() {
  const unit = unitsData.find(u => u.category === activeCategory);
  if (!unit) return;
  unitBodyEl.innerHTML = `
    <div class="sheet-concept">
      <span class="concept-label">&#128216; 개념 정리 — ${escapeHtml(unit.title)}</span>${unit.concept}
    </div>
    <div class="ws-problems">
      ${unit.problems.map(p => `
        <div class="ws-problem ${selected.includes(p.id) ? 'picked' : ''}" id="wsp-${p.id}"
             onclick="toggleProblem('${p.id}')">
          <div class="ws-problem-head">
            <span class="ws-level ${p.level === '심화' ? 'lv-adv' : 'lv-basic'}">${p.level}</span>
            <span class="ws-pick-mark">${selected.includes(p.id) ? '✓ 담김' : '+ 담기'}</span>
          </div>
          <div class="ws-problem-text">${p.text}</div>
          <div class="ws-problem-answer">정답: ${p.answer}</div>
        </div>`).join('')}
    </div>`;
  typesetMath(unitBodyEl);
}

function toggleProblem(id) {
  const i = selected.indexOf(id);
  if (i >= 0) selected.splice(i, 1);
  else selected.push(id);
  refreshProblemCard(id);
  renderSelection();
}

function refreshProblemCard(id) {
  const card = document.getElementById(`wsp-${id}`);
  if (!card) return;
  const picked = selected.includes(id);
  card.classList.toggle('picked', picked);
  card.querySelector('.ws-pick-mark').textContent = picked ? '✓ 담김' : '+ 담기';
}

function renderSelection() {
  countEl.textContent = selected.length ? `(${selected.length}문항)` : '';
  printBtn.disabled = selected.length === 0;
  if (!selected.length) {
    selectedEl.innerHTML = `<p class="muted center-note">아직 담긴 문제가 없습니다.<br>왼쪽에서 예제 문제를 클릭해 담아보세요.</p>`;
    return;
  }
  selectedEl.innerHTML = selected.map((id, i) => {
    const { problem, unitLabel } = problemIndex[id];
    return `
      <div class="ws-sel-item">
        <div class="ws-sel-main">
          <div class="ws-sel-meta">${i + 1}. [${escapeHtml(unitLabel)}] <span class="ws-level ${problem.level === '심화' ? 'lv-adv' : 'lv-basic'}">${problem.level}</span></div>
          <div class="ws-sel-text">${problem.text}</div>
        </div>
        <div class="ws-sel-btns">
          <button title="위로" onclick="moveSel(${i}, -1)" ${i === 0 ? 'disabled' : ''}>&#9650;</button>
          <button title="아래로" onclick="moveSel(${i}, 1)" ${i === selected.length - 1 ? 'disabled' : ''}>&#9660;</button>
          <button title="빼기" class="ws-del" onclick="removeSel(${i})">&#10005;</button>
        </div>
      </div>`;
  }).join('');
  typesetMath(selectedEl);
}

function moveSel(i, dir) {
  const j = i + dir;
  [selected[i], selected[j]] = [selected[j], selected[i]];
  renderSelection();
}

function removeSel(i) {
  const [id] = selected.splice(i, 1);
  refreshProblemCard(id);
  renderSelection();
}

document.getElementById('ws-clear').addEventListener('click', () => {
  if (selected.length && !confirm('담긴 문제를 모두 비울까요?')) return;
  const ids = [...selected];
  selected = [];
  ids.forEach(refreshProblemCard);
  renderSelection();
});

// ── 인쇄: 인쇄 전용 영역을 구성한 뒤 print ──
document.getElementById('ws-print-btn').addEventListener('click', async () => {
  const title = document.getElementById('ws-title').value.trim() || '수학 보충 학습지';
  const withAnswers = document.getElementById('ws-answers').checked;
  const today = new Date().toISOString().slice(0, 10);

  let html = `
    <div class="sheet-header">
      <h3>${escapeHtml(title)}</h3>
      <div class="sheet-meta">
        자운고등학교 · ${today} · 총 ${selected.length}문항
        &nbsp;&nbsp;|&nbsp;&nbsp; 학년 ____ 반 ____ 번호 ____ 이름 ____________
      </div>
    </div>`;
  html += selected.map((id, i) => {
    const { problem, unitLabel } = problemIndex[id];
    return `
      <div class="ws-print-q">
        <div class="ws-print-q-head">문항 ${i + 1} <span class="ws-print-unit">[${escapeHtml(unitLabel)} · ${problem.level}]</span></div>
        <div>${problem.text}</div>
      </div>`;
  }).join('');
  if (withAnswers) {
    html += `
      <div class="ws-print-answers">
        <div class="ws-print-ans-title">■ 정답지</div>
        ${selected.map((id, i) => `<div class="ws-print-ans">${i + 1}. ${problemIndex[id].problem.answer}</div>`).join('')}
      </div>`;
  }

  const area = document.getElementById('ws-print-area');
  area.innerHTML = html;
  await typesetMath(area);
  document.body.classList.add('ws-printing');
  window.print();
  document.body.classList.remove('ws-printing');
});

// ── 학기 전환 ──
document.getElementById('ws-semester').addEventListener('change', (e) => {
  loadUnits(e.target.value);
});

(async () => {
  const me = await api('/api/me');
  document.getElementById('ws-semester').value = me.semester;
  loadUnits(me.semester);
})();
