// 계정 관리 (관리자: 교사+학생 / 교사: 자기 학급 학생만)
const roleLabels = { teacher: '교사', student: '학생' };
const IS_TEACHER = typeof ROLE !== 'undefined' && ROLE === 'teacher';

async function loadAccounts() {
  const rows = await api('/api/admin/accounts');
  const tbody = document.querySelector('#account-table tbody');
  document.getElementById('account-count').textContent = `총 ${rows.length}명`;
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td><span class="badge ${r.role === 'teacher' ? 'badge-teacher' : 'badge-student'}">${roleLabels[r.role] || r.role}</span></td>
      <td>${escapeHtml(r.name)}</td>
      <td>${escapeHtml(r.username)}</td>
      <td>${r.grade ? `${r.grade}학년 ${r.class_number}반` : '-'}</td>
      <td>${escapeHtml(r.student_number || '-')}</td>
      <td>${r.email ? escapeHtml(r.email) : '<span class="muted">-</span>'}
          <button class="btn-email-edit" title="이메일 등록/수정"
                  onclick="editEmail('${r.id}', '${escapeHtml(r.name)}', '${escapeHtml(r.email || '')}')">&#9998;</button></td>
      <td>${r.ethics_agreed_at
            ? `<span title="${escapeHtml(r.ethics_agreed_at)}" style="color:var(--success);font-weight:700">✓ ${escapeHtml(r.ethics_agreed_at.slice(0, 10))}</span>`
            : '<span class="muted">미서약</span>'}</td>
      <td class="muted">${(r.created_at || '').slice(0, 10)}</td>
      ${IS_TEACHER ? '' : `<td><button class="btn-danger-ghost" onclick="deleteAccount('${r.id}', '${escapeHtml(r.name)}')">삭제</button></td>`}
    </tr>`).join('');
}

async function editEmail(id, name, current) {
  const input = prompt(
    `'${name}' 계정의 구글 로그인 이메일을 입력하세요.\n(비워서 확인하면 이메일 등록이 해제됩니다)`, current);
  if (input === null) return; // 취소
  try {
    const res = await api(`/api/admin/accounts/${id}/email`, {
      method: 'PATCH', body: JSON.stringify({ email: input.trim() }),
    });
    alert(res.email ? `✓ 이메일이 등록되었습니다: ${res.email}` : '✓ 이메일 등록이 해제되었습니다.');
    loadAccounts();
  } catch (e) { alert(e.message); }
}

async function deleteAccount(id, name) {
  if (!confirm(`'${name}' 계정을 삭제할까요?\n응시 기록과 보충 자료도 함께 삭제됩니다.`)) return;
  try {
    await api(`/api/admin/accounts/${id}`, { method: 'DELETE' });
    loadAccounts();
  } catch (e) { alert(e.message); }
}

// 교사: 자기 학급 학년/반을 기본값으로 채움
async function prefillTeacherClass() {
  if (!IS_TEACHER) return;
  try {
    const [me, classes] = await Promise.all([api('/api/me'), api('/api/admin/classes')]);
    const mine = classes.find(c => c.id === me.class_id);
    if (mine) {
      document.getElementById('c-grade').value = mine.grade;
      document.getElementById('c-class').value = mine.class_number;
    }
  } catch (e) { /* 무시 */ }
}

// ── 단일 생성 ──
document.getElementById('create-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const msg = document.getElementById('create-msg');
  msg.classList.add('hidden');
  const roleSel = document.getElementById('c-role');
  const payload = {
    role: IS_TEACHER ? 'student' : roleSel.value,
    name: document.getElementById('c-name').value.trim(),
    username: document.getElementById('c-username').value.trim(),
    password: document.getElementById('c-password').value,
    grade: document.getElementById('c-grade').value || null,
    class_number: document.getElementById('c-class').value || null,
    student_number: document.getElementById('c-number').value.trim(),
    email: document.getElementById('c-email').value.trim(),
  };
  try {
    await api('/api/admin/accounts', { method: 'POST', body: JSON.stringify(payload) });
    msg.textContent = `✓ '${payload.name}' 계정이 생성되었습니다.`;
    msg.className = 'form-msg ok';
    e.target.reset();
    prefillTeacherClass();
    loadAccounts();
  } catch (err) {
    msg.textContent = err.message;
    msg.className = 'form-msg err';
  }
});

// ── 일괄 업로드 ──
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('file-input');

dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
dropzone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropzone.classList.remove('dragover');
  if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
});
fileInput.addEventListener('change', () => {
  if (fileInput.files.length) handleFile(fileInput.files[0]);
  fileInput.value = '';
});

async function handleFile(file) {
  const name = file.name.toLowerCase();
  try {
    let result;
    if (name.endsWith('.xlsx') || name.endsWith('.xls')) {
      // 엑셀: 브라우저에서 SheetJS로 파싱 후 rows JSON 전송
      const buf = await file.arrayBuffer();
      const wb = XLSX.read(buf, { type: 'array' });
      const sheet = wb.Sheets[wb.SheetNames[0]];
      const rows = XLSX.utils.sheet_to_json(sheet, { header: 1, raw: false, defval: '' });
      const dataRows = rows.slice(1).filter(r => r.some(c => String(c).trim() !== ''));
      result = await api('/api/admin/accounts/bulk', {
        method: 'POST', body: JSON.stringify({ rows: dataRows }),
      });
    } else {
      const fd = new FormData();
      fd.append('file', file);
      const res = await fetch('/api/admin/accounts/bulk', { method: 'POST', body: fd });
      result = await res.json();
      if (!res.ok) throw new Error(result.error || '업로드 실패');
    }
    const box = document.getElementById('bulk-result');
    box.classList.remove('hidden');
    let html = `<div class="ok-line">✓ ${result.created}개 계정이 생성되었습니다.</div>`;
    if (result.errors && result.errors.length) {
      html += `<div style="margin-top:6px;font-weight:700;color:var(--danger)">건너뛴 행 ${result.errors.length}건:</div>`;
      html += '<ul>' + result.errors.map(e => `<li>${escapeHtml(e)}</li>`).join('') + '</ul>';
    }
    box.innerHTML = html;
    loadAccounts();
  } catch (err) {
    alert('업로드 실패: ' + err.message);
  }
}

prefillTeacherClass();
loadAccounts();
